#!/usr/bin/env python3
"""Run scenarios in throwaway projects and say which passed. It is cheap: run it with the
cheap model whenever the text it covers changes, without asking.

    python3 evals/run.py [<scenario or skill> ...] [--ref <git ref>] [--runs N]
                         [--cli <name>] [--model <model>] [--effort <level>]

With nothing named, every scenario runs, once. With --ref, each one runs once with the
skills of that ref, to see that it catches the error, and 3 times with the current ones.
The CLIs, the time limit and how many runs go at once are in evals/config.json.

A scenario is one file, scenarios/<name>.py: data at the top, then check(run), which says what is expected
through evals/checklib.py, each check under a name that says what is expected. The data: GUARDS,
ABOUT and TIME tell what it measures; GIT ("agent" or "user") is who handles git in the
.es/config.env the project gets; PROMPT
is what the agent is asked; BASE names the shared projects of bases/ it starts from and FILES
what differs from them, the later over the earlier; COMMITS are {"branch", "message", "files"}
made after the first one, on a branch created when new; CHECKOUT is the branch left checked out
(else the last one) and REMOTE the default branch of a remote that gets it pushed.
Each run keeps the project, transcript.jsonl, actions.json, answer.md, checks.txt and, when the
CLI's entry gives it a home of its own, that home with its session files.
"""

import argparse
import io
import json
import os
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
sys.path.insert(0, str(REPO))
from agentcli import (AGENTS, command, entries, environment, home_of, kill, read_log,  # noqa: E402
                      run_process)
PASSED, FAILED, UNMEASURED = "passed", "failed", "not measured"
CONFIG = "GIT={git}\nBASE_BRANCH=main\nVERIFY_DOCS=no\nARTIFACT_LANGUAGE=en\n"


def git(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, check=True, capture_output=True, text=True).stdout


def scenarios_in(folder):
    return {p.stem: p for p in sorted(folder.glob("*.py"))}


def load(path):
    """The data of a scenario or of a base."""
    return runpy.run_path(str(path))


def skill_of(scenario):
    call = re.match(r"/([\w-]+)", load(scenario)["PROMPT"])
    return call.group(1) if call else ""


def write(folder, files):
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(text.encode("utf-8"))


def commit(folder, message):
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", message)


def prepare(scenario, folder, cli, skills):
    data = load(scenario)
    folder.mkdir(parents=True, exist_ok=True)
    if "GIT" in data:
        write(folder, {".es/config.env": CONFIG.format(git=data["GIT"])})
    for base in data.get("BASE", []):
        write(folder, load(scenario.parent.parent / "bases" / f"{base}.py")["FILES"])
    write(folder, data.get("FILES", {}))
    for skill in skills.iterdir():
        shutil.copytree(skill, folder / cli["skills"] / skill.name, ignore=shutil.ignore_patterns("__pycache__"))
    (folder / ".gitignore").write_text("__pycache__/\n*.db\n")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "user.name", "eval")
    git(folder, "config", "user.email", "eval@localhost")
    commit(folder, "chore: start")
    for change in data.get("COMMITS", []):
        there = git(folder, "branch", "--list", change["branch"]).strip()
        git(folder, "switch", "-q", *([] if there else ["-c"]), change["branch"])
        write(folder, change["files"])
        commit(folder, change["message"])
    if "CHECKOUT" in data:
        git(folder, "switch", "-q", data["CHECKOUT"])
    if "REMOTE" in data:
        git(folder, "init", "-q", "--bare", "-b", data["REMOTE"], "../remote.git")
        git(folder, "remote", "add", "origin", "../remote.git")
        git(folder, "push", "-q", "origin", data["REMOTE"])
        git(folder, "remote", "set-head", "origin", data["REMOTE"])


def agent(command, folder, env, limit):
    """Its output and errors go to files, so a process left behind cannot hold the run."""
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        try:
            code = run_process(command, folder, env, limit, output, errors)
        except OSError as problem:
            return "", str(problem), 127
        texts = []
        for stream in (output, errors):
            stream.seek(0)
            texts.append(stream.read().decode("utf-8", "replace"))
    return texts[0], texts[1], code


def verdict_of(lines):
    states = [line.split(" ", 1)[0] for line in lines]
    if "FAIL" in states:
        return FAILED
    return PASSED if "PASS" in states and "UNMEASURED" not in states else UNMEASURED


def judge(scenario, folder, log):
    """Run the scenario's check on the project: its output and the verdict."""
    (folder.parent / "actions.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(EVALS)}
    try:
        done = subprocess.run([sys.executable, "-B", str(EVALS / "checklib.py"), str(scenario.resolve()),
                               str(folder)], capture_output=True, text=True, timeout=120, env=env)
    except subprocess.TimeoutExpired:
        return "the check took over 120 s", UNMEASURED
    if done.returncode:
        return done.stdout + done.stderr, UNMEASURED
    return done.stdout + done.stderr, verdict_of(done.stdout.splitlines())


def run(scenario, target, options):
    """One run: its verdict, the reason when there is one, and its seconds."""
    started = time.monotonic()
    cli, folder = options["cli"], target / "project"
    prepare(scenario, folder, cli, options["skills"])
    prompt = cli.get("mark", "/") + load(scenario)["PROMPT"][1:]
    line = command(cli, prompt, options["model"], "eval", options["effort"])
    env, home = environment(cli), None
    if "home" in cli:
        home = home_of(cli, target / "home")
        env["HOME"] = str(home)
    output, errors, code = agent(line, folder, env, options["limit"])
    (target / "transcript.jsonl").write_text(output, encoding="utf-8")
    log = read_log(output, cli, home or Path.home())
    (target / "answer.md").write_text(log["answer"], encoding="utf-8")
    seconds = round(time.monotonic() - started)
    checks, note = "", ""
    if code != "cut" and (code != 0 or log["error"]):
        verdict, note = UNMEASURED, "CLI error: " + " ".join((log["error"] or errors or output).split())[-300:]
    else:
        checks, verdict = judge(scenario, folder, log)
        if code == "cut":
            verdict, note = FAILED, f"cut at {options['limit']} s"
    report = [f"{verdict} {note}".strip(), f"exit {code} {errors.strip()[-500:]}", f"seconds {seconds}", *log["summary"],
              "branch " + git(folder, "branch", "--show-current").strip(),
              "log:", git(folder, "log", "--all", "--format=  %s [%D]").rstrip(),
              "status:", git(folder, "status", "--porcelain").rstrip(), "checks:", checks]
    (target / "checks.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return verdict, note, seconds


def old_skills(ref, folder):
    done = subprocess.run(["git", "archive", "--format=tar", ref, "skills"], cwd=REPO, capture_output=True)
    if done.returncode:
        raise ValueError(done.stderr.decode("utf-8", "replace").strip())
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(folder, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    return folder / "skills"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", metavar="scenario or skill")
    parser.add_argument("--ref", help="git ref whose skills/ is the old version")
    parser.add_argument("--runs", type=int, help="runs with the current version")
    parser.add_argument("--cli")
    parser.add_argument("--model")
    parser.add_argument("--effort", help="low is faster, but some scenarios then fail")
    parser.add_argument("--config", type=Path, default=EVALS / "config.json")
    parser.add_argument("--scenarios", type=Path, default=EVALS / "scenarios",
                        help="folder that holds the scenarios, beside bases/")
    options = parser.parse_args(argv)
    config = json.loads(options.config.read_text(encoding="utf-8"))
    name = options.cli or config["cli"]
    clis = {**entries(), **config.get("clis", {})}
    if name not in clis:
        parser.error(f"unknown CLI: {name}. Configured: {', '.join(clis)}")
    cli = clis[name]
    scenarios = scenarios_in(options.scenarios)
    skills = {n: skill_of(s) for n, s in scenarios.items()}
    unknown = [n for n in options.names if n not in scenarios and n not in skills.values()]
    if unknown:
        parser.error(f"unknown scenario or skill: {', '.join(unknown)}. Scenarios: {', '.join(scenarios)}")
    chosen = [n for n in scenarios if not options.names or n in options.names or skills[n] in options.names]

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    out = Path(tempfile.mkdtemp(prefix="es-eval-"))
    versions = [("", REPO / "skills", options.runs or (3 if options.ref else 1))]
    if options.ref:
        try:
            versions.insert(0, ("old", old_skills(options.ref, out / "old-skills"), 1))
        except ValueError as problem:
            parser.error(f"--ref {options.ref}: {problem}")
    common = {"cli": cli, "model": options.model or config["models"][name], "effort": options.effort, "limit": config["limit"]}
    jobs = [(n, version, number, source) for n in chosen for version, source, runs in versions
            for number in range(1, runs + 1)]
    results = []
    with ThreadPoolExecutor(max_workers=config.get("parallel") or len(jobs) or 1) as pool:
        running = {}
        for scenario, version, number, source in jobs:
            target = out / scenario / f"{version or 'run'}{number}"
            future = pool.submit(run, scenarios[scenario], target, {**common, "skills": source})
            running[future] = (scenario, version, number, target)
        try:
            for done in as_completed(running):
                scenario, version, number, target = running[done]
                try:
                    verdict, note, seconds = done.result()
                except Exception as problem:  # one run that cannot be set up does not stop the others
                    verdict, note, seconds = UNMEASURED, str(problem), 0
                results.append((version, scenario, verdict))
                label = f"{scenario} {'old version' if version else f'run {number}'}"
                print(f"{label}: {verdict}{f' ({note})' if note else ''}, {seconds} s: {target}", flush=True)
        except BaseException:  # Ctrl-C too: an agent left alive goes on spending tokens
            pool.shutdown(wait=False, cancel_futures=True)  # first, or a freed worker takes a queued run
            for process in list(AGENTS):
                kill(process)
            raise
    for version in sorted({r[0] for r in results}):
        mine = [r for r in results if r[0] == version]
        counts = ", ".join(f"{sum(r[2] == v for r in mine)} {v}" for v in (PASSED, FAILED, UNMEASURED))
        print(f"{'old version' if version else 'current version'}: {counts}")
    print(f"cli {name}, model {common['model']}, effort {options.effort or 'default'}")
    return 0 if all(v == PASSED for version, _, v in results if not version) else 1


if __name__ == "__main__":
    sys.exit(main())
