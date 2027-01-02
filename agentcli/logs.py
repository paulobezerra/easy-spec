"""Reads what a CLI printed and, when its entry names them, its session files."""

import json
import shlex

from .commands import entry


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


def read_transcript(text, cli):
    """Commands and result of a CLI's output. The benchmark reads its cells with it."""
    cli, commands, result = entry(cli), [], {}
    for event in events_of(text):
        commands += [value for rule in cli["actions"] if rule["kind"] == "command" for value in picks(event, rule)]
        if all(get(event, k) == v for k, v in cli["answer"]["where"].items()):
            result = event
    return commands, result


def final_answer(cli, events):
    """The text the CLI ended with, or ''."""
    cli = entry(cli)
    rule = cli["answer"]
    for event in reversed(events) if cli.get("answer_last") else events:
        if all(get(event, k) == v for k, v in rule["where"].items()):
            return get(event, rule["value"]) or ""
    return ""


def wrote_plan(cli, events):
    """Whether, in a run asked only to plan, a plan was handed over or written."""
    used = json.dumps([e for e in events if e.get("type") == "assistant"])
    return any(mark in used for mark in entry(cli).get("plan_marks", []))


def question_texts(texts):
    """The questions in what was recorded of a question tool."""
    asked = []
    for text in texts:
        try:
            asked += [q.get("question") or q.get("title", "") for q in json.loads(text)]
        except (ValueError, AttributeError, TypeError):
            asked.append(text)
    return asked
