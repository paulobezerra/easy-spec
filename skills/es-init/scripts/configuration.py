"""The project's configuration: .es/config.env and .es/project.md."""

import re
import sys
from pathlib import Path

from common import Fail, call, inside, read, render
from markdown import Doc


# .es/config.env: the values the tool reads to decide. None means a branch name.
CONFIG = ".es/config.env"
KEYS = {"GIT": ("agent", "user"), "BASE_BRANCH": None,
        "VERIFY_DOCS": ("yes", "no"), "ARTIFACT_LANGUAGE": ("en", "pt-BR")}


def find_root(explicit):
    if explicit:
        return Path(explicit).resolve()
    here = Path.cwd().resolve()
    for folder in (here, *here.parents):
        if (folder / ".es" / "project.md").is_file() or (folder / CONFIG).is_file():
            return folder
        if (folder / ".git").exists():
            return folder
    return here


def accepted(key):
    options = KEYS[key]
    return " or ".join(options) if options else "a branch name, local or remote such as origin/main, without spaces, not starting with '-'"


def valid(key, value):
    if KEYS[key]:
        return value in KEYS[key]
    return bool(value) and not re.search(r"\s", value) and not value.startswith("-")


def parse_config(text):
    """(values of the keys found, problems as (line, message, key to set)). Never echoes a whole line."""
    values, problems = {}, []
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        key, sep, value = line.partition("=")
        if not sep or line.startswith("#"):
            problems.append((number, "Line is not KEY=value.", None))
        elif key not in KEYS:
            problems.append((number, f"Unknown key {key}. Accepted: {', '.join(KEYS)}.", None))
        elif key in values:
            problems.append((number, f"Key {key} is repeated.", key))
        else:
            values[key] = value
            if not valid(key, value):
                problems.append((number, f"{key} must be {accepted(key)}.", key))
    problems += [(1, f"Missing key {key} ({accepted(key)}).", key) for key in KEYS if key not in values]
    return values, problems


def config_problems(root):
    path = root / CONFIG
    values, problems = parse_config(read(root, path))
    found = []
    for line, message, key in problems:
        if key:
            fix = f"Run: python3 {sys.argv[0]} config {key}=<value>"
        else:
            fix = f"Rewrite the file without it: {call('config')}"
        found.append({"file": CONFIG, "line": line, "message": message, "fix": fix})
    return values, found


def config_of(root):
    """The valid values, or None in a folder easy-spec was never set up in."""
    if not (root / CONFIG).is_file():
        if (root / ".es" / "project.md").is_file():
            raise Fail(f"No {CONFIG} in this project.", "Run es-init first.")
        return None
    values, problems = config_problems(root)
    if problems:
        raise Fail("\n".join(render(p) for p in problems))
    return values


def required_config(root):
    values = config_of(root)
    if values is None:
        raise Fail(f"No {CONFIG} in this project.", "Run es-init first.")
    return values


def lines_of(values, *keys):
    return "\n".join(f"{key}={values[key]}" for key in keys or KEYS)


def step_values(values):
    """The values a step works by: with git in the user's hands, no branch counts."""
    return lines_of(values, *(k for k in KEYS if k != "BASE_BRANCH" or values["GIT"] == "agent"))


def configure(root, args):
    """Show the values, or write them. Nothing is written unless every key ends up valid."""
    path = root / CONFIG
    if not args:
        values = required_config(root)
        return {"values": values}, lines_of(values)
    updates = {}
    for arg in args:
        key, sep, value = arg.partition("=")
        if not sep:
            raise Fail(f"'{arg}' is not KEY=value. Keys: {', '.join(KEYS)}.", "Copy: " + call("config"))
        if key not in KEYS:
            raise Fail(f"Unknown key {key}. Accepted: {', '.join(KEYS)}.", "Copy: " + call("config"))
        updates[key] = value
    for key, value in updates.items():
        if not valid(key, value):
            raise Fail(f"{key} must be {accepted(key)}.", "Nothing was written.")
    old = read(root, path) if path.is_file() else ""
    current, broken = parse_config(old)
    merged = {**{k: v for k, v in current.items() if valid(k, v)}, **updates}
    missing = [f"Missing key {key} ({accepted(key)})." for key in KEYS if key not in merged]
    if missing:
        raise Fail(" ".join(missing), "Nothing was written. Copy: " + call("config"))
    if old and not broken:  # keep the file as it is, changing only the lines asked for
        lines = []
        for line in old.splitlines():
            key = line.strip().partition("=")[0]
            lines.append(f"{key}={updates[key]}" if key in updates else line)
    else:
        lines = [f"{key}={merged[key]}" for key in KEYS]
    inside(root, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8", newline="\n")
    return {"values": merged}, lines_of(merged)


def git_is_agents(root):
    """For calls that change git: an invalid value stops instead of silently meaning 'user'."""
    values = config_of(root)
    return bool(values) and values["GIT"] == "agent"


def check_project(root):
    path = root / ".es" / "project.md"
    if not path.is_file():
        raise Fail("No .es/project.md in this project.", "Run es-init first.")
    doc = Doc(root, path, "project")
    doc.require("Context", "Practices", "Checks", "Test requirements")
    return doc.problems
