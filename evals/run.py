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
import shlex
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
sys.path.insert(0, str(EVALS))
from checklib import GIT_CALL, writes_git  # noqa: E402,F401  the benchmark reads them from here
AGENTS = set()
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


def get(value, path):
    for key in path.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def picks(event, rule):
    """The values a reading rule of the configuration takes from one line of a log. With "containing",
    only the ones holding that text; with "keys", the keys of what is there; with "decode", a text
    logged as a JSON string."""
    items = get(event, rule["each"]) if "each" in rule else [event]
    for item in items if isinstance(items, list) else []:
        if not (isinstance(item, dict) and all(get(item, k) == v for k, v in rule.get("where", {}).items())):
            continue
        value = get(item, rule["value"])
        for one in (value if rule.get("keys") and isinstance(value, dict) else [value]):
            if one in (None, ""):
                continue
            one = as_text(one, rule.get("decode"))
            if rule.get("containing", "") in one:
                yield one


def as_text(value, decode=False):
    if isinstance(value, list) and value and all(isinstance(v, dict) and "text" in v for v in value):
        return "\n".join(v["text"] for v in value)  # a result given in blocks
    if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
        return shlex.join(value)  # a command logged word by word
    if not isinstance(value, str):
        return json.dumps(value)
    if decode:
        try:
            decoded = json.loads(value)
        except ValueError:
            return value
        return decoded if isinstance(decoded, str) else value
    return value


def unwrap(command):
    """The script of a command logged as `<shell> -lc '<script>'`."""
    try:
        words = shlex.split(command)
    except ValueError:
        return command
    wrapped = len(words) == 3 and words[0].endswith("sh") and words[1] in ("-c", "-lc")
    return words[2] if wrapped else command


def events_of(text):
    for line in text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            yield json.loads(line)
        except ValueError:  # a CLI stopped at the time limit leaves half a line
            continue


def actions_of(event, rules, agent):
    for rule in rules:
        for value in picks(event, rule):
            value = unwrap(value) if rule["kind"] == "command" else value
            yield {"kind": rule["kind"], "text": value, "agent": agent}


def read_sessions(session, home, main, children):
    """The actions of the session files of a run, the main one first, and whether all were there."""
    actions, queue, complete = [], list(dict.fromkeys([*main, *children])), bool(main)
    for identifier in queue:  # grows: a subagent may start its own
        files = sorted(home.glob(session["files"].format(id=identifier)))
        complete = complete and bool(files)
        for path in files:
            for event in events_of(path.read_text(encoding="utf-8", errors="replace")):
                queue += [c for rule in session.get("children", []) for c in picks(event, rule) if c not in queue]
                actions += actions_of(event, session["actions"], "main" if identifier in main else identifier)
    return actions, complete


def read_log(text, cli, home=None):
    """What the CLI's entry can read from its output and, when it names them, from its session files
    under home: actions in order, answer, error and summary."""
    session = cli.get("session", {})
    in_sessions = {r["kind"] for r in session.get("actions", [])}
    tells_agents = "parent" in cli or "children" in session
    log = {"actions": [], "answer": "", "error": "", "summary": []}
    reads = ({r["kind"] for r in cli.get("actions", [])} | in_sessions | set(cli.get("absent", []))
             | ({"answer"} if "answer" in cli else set()) | ({"agent"} if tells_agents else set()))
    main, children = [], []
    for event in events_of(text):
        agent = get(event, cli["parent"]) if "parent" in cli else None
        log["actions"] += actions_of(event, cli.get("actions", []), agent or "main")
        for rule, found in ((session.get("main"), main), *((r, children) for r in session.get("children", []))):
            found += picks(event, rule) if rule else ()
        for name in ("answer", "error"):
            for value in picks(event, cli[name]) if name in cli else ():
                log[name] = value
        rule = cli.get("summary")
        if rule and all(get(event, k) == v for k, v in rule["where"].items()):
            log["summary"] = [f"{f}: {json.dumps(get(event, f))}" for f in rule["fields"]]
    if session and home:
        actions, complete = read_sessions(session, home, main, children)
        log["actions"] += actions
        if not complete:  # part of what was done is nowhere to be seen
            reads -= in_sessions | {"agent"}
    log["reads"] = sorted(reads)
    return log


def read_transcript(text):
    """Commands and result of a stream-json transcript. The benchmark reads its cells with it."""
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
    """Arguments of each es.py call, also when the path was put in a shell variable. For the benchmark."""
    names = re.findall(r"\b(\w+)=[\"']?[^\s\"';]*es\.py", command)
    text = re.sub(r"\b\w+=[\"']?[^\s\"';]*es\.py[\"']?", "", command)
    tool = "|".join([r"es\.py[\"']?", *[rf"\$\{{?{n}\b\}}?[\"']?" for n in names]])
    return [m.strip() for m in re.findall(rf"python3?[ \t]+(?:-\w+[ \t]+)*\S*(?:{tool})[ \t]+([^;&|<>\n]+)", text)]


def home_of(cli, folder):
    """A home of the run's own, holding only the files the entry lists, linked: a login and no skill."""
    for name in cli["home"]:
        source = Path.home() / name
        if source.exists():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).symlink_to(source)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def environment(cli):
    """The child session must not inherit what the entry names from this one."""
    unset, keep = tuple(cli.get("unset", [])), set(cli.get("keep", []))
    return {k: v for k, v in os.environ.items() if k in keep or not (unset and k.startswith(unset))}


def descendants(pid):
    """Every process below pid, also one that opened its own session."""
    try:
        table = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout
    except OSError:
        return []
    children = {}
    for line in table.split("\n"):
        if line.strip():
            child, parent = map(int, line.split())
            children.setdefault(parent, []).append(child)
    found, queue = [], [pid]
    while queue:
        below = children.get(queue.pop(), [])
        found += below
        queue += below
    return found


def kill(process):
    """The agent and what it opened: a command left running goes on spending."""
    below = descendants(process.pid) if process.poll() is None else []
    for send, target in [(os.killpg, process.pid), *[(os.kill, p) for p in below]]:
        try:
            send(target, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def agent(command, folder, env, limit):
    """Its output and errors go to files, so a process left behind cannot hold the run."""
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        try:
            process = subprocess.Popen(command, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=output,
                                       stderr=errors, start_new_session=True)
        except OSError as problem:
            return "", str(problem), 127
        AGENTS.add(process)
        try:
            code = process.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            code = "cut"
        kill(process)
        process.wait()
        AGENTS.discard(process)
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
    values = {"prompt": cli.get("mark", "/") + load(scenario)["PROMPT"][1:], "model": options["model"],
              "effort": options["effort"]}
    parts = cli["command"] + (cli.get("effort", []) if options["effort"] else [])
    command = [re.sub(r"\{(prompt|model|effort)\}", lambda m: values[m[1]], part) for part in parts]
    env, home = environment(cli), None
    if "home" in cli:
        home = home_of(cli, target / "home")
        env["HOME"] = str(home)
    output, errors, code = agent(command, folder, env, options["limit"])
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
    if name not in config["clis"]:
        parser.error(f"unknown CLI: {name}. Configured: {', '.join(config['clis'])}")
    cli = config["clis"][name]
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
    common = {"cli": cli, "model": options.model or cli["model"], "effort": options.effort, "limit": config["limit"]}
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
