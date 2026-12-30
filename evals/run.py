#!/usr/bin/env python3
"""Run one scenario in a throwaway project. It is cheap: run it with a cheap model
whenever the text it covers changes, without asking.

    python3 evals/run.py <scenario> --model <model> [--runs N]

A scenario has prompt.txt, project/, scenario.md and checks.py. With branch.txt and
branch/, those files are committed on that branch, which is left checked out.
The runs of one call go in parallel.
Each run keeps the project, the transcript, answer.md and checks.txt. Judge the rest
by reading, against "Pass" in scenario.md.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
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


def run(scenario, prompt, model, target):
    folder = target / "project"
    folder.mkdir(parents=True)
    prepare(scenario, folder)
    try:
        done = subprocess.run(
            ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
             "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
             "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill"],
            cwd=folder, capture_output=True, text=True, timeout=1200, stdin=subprocess.DEVNULL,
            env=environment())
        output, errors, code = done.stdout, done.stderr, done.returncode
    except subprocess.TimeoutExpired as cut:
        output, errors, code = (cut.stdout or b"").decode("utf-8", "replace"), "cut at 1200 s", "cut"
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
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=sorted(p.parent.name for p in EVALS.glob("*/scenario.md")))
    parser.add_argument("--model", required=True)
    parser.add_argument("--runs", type=int, default=1)
    options = parser.parse_args()
    scenario = EVALS / options.scenario
    prompt = (scenario / "prompt.txt").read_text(encoding="utf-8").strip()
    out = Path(tempfile.mkdtemp(prefix=f"es-eval-{options.scenario}-"))
    with ThreadPoolExecutor(max_workers=options.runs) as pool:
        for folder in pool.map(lambda number: run(scenario, prompt, options.model, out / f"run{number}"),
                               range(1, options.runs + 1)):
            print(f"run {folder.name[3:]}: {folder}", flush=True)
    print(f"model {options.model}, runs {options.runs}")


if __name__ == "__main__":
    main()
