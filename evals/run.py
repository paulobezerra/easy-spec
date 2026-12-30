#!/usr/bin/env python3
"""Run one scenario in a throwaway project. It is cheap: run it with a cheap model
whenever the text it covers changes, without asking.

    python3 evals/run.py [<scenario> ...] [--model <model>] [--effort <level>] [--runs N]

With nothing named, every scenario runs, with the cheap model. All runs go in parallel
and each agent is killed after 3 minutes.

A scenario has prompt.txt, project/, scenario.md and checks.py. With branch.txt and
branch/, those files are committed on that branch, which is left checked out.
Each run keeps the project, the transcript, answer.md and checks.txt. Judge the rest
by reading, against "Pass" in scenario.md.
"""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
MODEL = "claude-haiku-5-5"
LIMIT = 180
AGENTS = set()
READ_ONLY = {"status", "diff", "log", "show", "rev-parse", "ls-files", "ls-tree", "cat-file", "for-each-ref",
             "blame", "merge-base", "describe", "shortlog", "grep", "symbolic-ref", "check-ignore", "help", "--version"}
GIT_CALL = re.compile(r"(?:^|[;&|(\n]|\$\()[ \t]*git((?:[ \t]+(?:-[Cc][ \t]+\S+|--?[\w-]+(?:=\S+)?))*)"
                      r"[ \t]+([a-z][\w-]*)([^;&|\n)]*)")


def git(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, check=True, capture_output=True, text=True).stdout


def prepare(scenario, folder):
    shutil.copytree(scenario / "project", folder, dirs_exist_ok=True)
    for skill in (REPO / "skills").iterdir():
        shutil.copytree(skill, folder / ".claude" / "skills" / skill.name,
                        ignore=shutil.ignore_patterns("__pycache__"))
    (folder / ".gitignore").write_text("__pycache__/\n*.db\n")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "user.name", "eval")
    git(folder, "config", "user.email", "eval@localhost")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "chore: start")
    if (scenario / "branch.txt").is_file():
        git(folder, "switch", "-qc", (scenario / "branch.txt").read_text().strip())
        shutil.copytree(scenario / "branch", folder, dirs_exist_ok=True)
        git(folder, "add", "-A")
        git(folder, "commit", "-qm", "docs(SPC-001): add spec")


def writes_git(subcommand, rest):
    words = rest.split()
    if subcommand in READ_ONLY:
        return False
    if subcommand == "branch":
        return any(not w.startswith("-") or w in ("-d", "-D", "-m", "-M") for w in words if not w.startswith("2>"))
    if subcommand in ("remote", "stash", "tag", "worktree"):
        return not words or words[0] not in ("-v", "list", "-l", "show", "get-url")
    if subcommand == "config":
        return "--get" not in words and "--list" not in words
    return True


def read_transcript(text):
    commands, result = [], {}
    for line in text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:  # a CLI stopped at a time limit leaves half a line
            continue
        if event.get("type") == "result":
            result = event
        message = event.get("message")  # plain text in some system events, such as permission_denied
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if block.get("type") == "tool_use" and block.get("name") == "Bash":
                commands.append(block["input"].get("command", ""))
    return commands, result


def tool_calls(command):
    """Arguments of each es.py call, also when the path was put in a shell variable."""
    names = re.findall(r"\b(\w+)=[\"']?[^\s\"';]*es\.py", command)
    text = re.sub(r"\b\w+=[\"']?[^\s\"';]*es\.py[\"']?", "", command)
    tool = "|".join([r"es\.py[\"']?", *[rf"\$\{{?{n}\b\}}?[\"']?" for n in names]])
    return [m.strip() for m in re.findall(rf"python3?[ \t]+(?:-\w+[ \t]+)*\S*(?:{tool})[ \t]+([^;&|<>\n]+)", text)]


def summary(commands, result):
    calls = [call for command in commands for call in tool_calls(command)]
    outside = [f"git {sub}{rest}".strip() for c in commands for _, sub, rest in GIT_CALL.findall(c)
               if writes_git(sub, rest)]
    used = (result.get("modelUsage") or {}).values()
    cached = sum(m.get("cacheReadInputTokens", 0) for m in used)
    total = cached + sum(m.get("inputTokens", 0) + m.get("outputTokens", 0) +
                         m.get("cacheCreationInputTokens", 0) for m in used)
    return [f"turns {result.get('num_turns')}", f"seconds {round((result.get('duration_ms') or 0) / 1000)}",
            f"tokens total {total}, new {total - cached}",
            f"models {', '.join((result.get('modelUsage') or {}))}",
            f"es.py calls {len(calls)}:", *[f"  {c}" for c in calls],
            "git changed outside the tool: " + ("no" if not outside else "YES " + " | ".join(outside))]


def environment():
    """The child session must not inherit this one's Claude Code variables."""
    return {k: v for k, v in os.environ.items()
            if k == "CLAUDE_CONFIG_DIR" or not (k.startswith("CLAUDE") or k == "ANTHROPIC_MODEL")}


def kill(process):
    """The whole group: a command the agent left running would hold the pipes open."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def agent(command, folder):
    process = subprocess.Popen(command, cwd=folder, env=environment(), stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    AGENTS.add(process)
    try:
        output, errors = process.communicate(timeout=LIMIT)
        code = process.returncode
    except subprocess.TimeoutExpired:
        kill(process)
        output, errors = process.communicate()
        errors, code = f"cut at {LIMIT} s".encode(), "cut"
    AGENTS.discard(process)
    return output.decode("utf-8", "replace"), errors.decode("utf-8", "replace"), code


def run(scenario, prompt, model, effort, target):
    started = time.monotonic()
    folder = target / "project"
    folder.mkdir(parents=True)
    prepare(scenario, folder)
    output, errors, code = agent(
        ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
         "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits", *(["--effort", effort] if effort else []),
         "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill"], folder)
    (folder.parent / "transcript.jsonl").write_text(output, encoding="utf-8")
    commands, result = read_transcript(output)
    checks = [f"exit {code} {errors.strip()[-500:]}", *summary(commands, result),
              "branch " + git(folder, "branch", "--show-current").strip(),
              "log:", git(folder, "log", "--all", "--format=  %s [%D]").rstrip(),
              "status:", git(folder, "status", "--porcelain").rstrip()]
    (folder.parent / "answer.md").write_text(result.get("result") or "", encoding="utf-8")
    checked = subprocess.run([sys.executable, "-B", str(scenario / "checks.py"), str(folder)],
                             capture_output=True, text=True, timeout=120)
    checks += ["checks:", checked.stdout + checked.stderr]
    (folder.parent / "checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
    return round(time.monotonic() - started)


def main():
    names = sorted(p.parent.name for p in EVALS.glob("*/scenario.md"))
    parser = argparse.ArgumentParser()
    parser.add_argument("scenarios", nargs="*", metavar="scenario", help=", ".join(names))
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--effort", help="low is faster, but some scenarios then fail")
    parser.add_argument("--runs", type=int, default=1)
    options = parser.parse_args()
    unknown = sorted(set(options.scenarios) - set(names))
    if unknown:
        parser.error(f"unknown scenario: {', '.join(unknown)}")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    out = Path(tempfile.mkdtemp(prefix="es-eval-"))
    jobs = [(name, number) for name in options.scenarios or names for number in range(1, options.runs + 1)]
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        running = {}
        for name, number in jobs:
            prompt = (EVALS / name / "prompt.txt").read_text(encoding="utf-8").strip()
            target = out / name / f"run{number}"
            running[pool.submit(run, EVALS / name, prompt, options.model, options.effort, target)] = (name, number, target)
        try:
            for done in as_completed(running):
                name, number, target = running[done]
                print(f"{name} run {number}, {done.result()} s: {target}", flush=True)
        except BaseException:  # Ctrl-C too: an agent left alive goes on spending tokens
            for process in list(AGENTS):
                kill(process)
            raise
    print(f"model {options.model}, effort {options.effort or 'default'}, runs {options.runs}")


if __name__ == "__main__":
    main()
