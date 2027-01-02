"""Runs a CLI and leaves nothing of it alive when it is cut."""

import os
import signal
import subprocess
from pathlib import Path

AGENTS = set()  # the processes running now, for whoever is interrupted to kill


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


def run_process(command, cwd, env, limit, output, errors, sweep=True):
    """Runs the command with its output and errors going to these files; the exit code, or "cut".
    With sweep, what it opened is killed however it ended; else only its process group, when cut."""
    process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=errors,
                               start_new_session=True)
    AGENTS.add(process)
    try:
        code = process.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        code = "cut"
    if sweep:
        kill(process)
        process.wait()
    elif code == "cut":
        os.killpg(process.pid, signal.SIGKILL)
    AGENTS.discard(process)
    return code
