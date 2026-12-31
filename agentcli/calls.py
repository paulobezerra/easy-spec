"""One call of a CLI: what goes in, what comes back."""

import os
import tempfile
from pathlib import Path

from .commands import command, entry
from .logs import question_texts, read_log
from .process import environment, home_of, run_process

FINISHED, ERROR, CUT, LIMIT = "finished", "error", "cut off", "usage limit"


def plain(text):
    return text.replace("’", "'")


def call(cli, prompt, model, permission, cwd=None, limit=180, effort=None, continued=False, env=None, home=None):
    """Runs the request and returns {"status", "answer", "questions", "actions", "error"}.

    cli is the name of an entry of config.json, or an entry. continued goes on with the last session
    of the folder, for a CLI whose entry can. env replaces the environment the entry would pass on;
    home is a folder to be the CLI's HOME, holding only the files the entry lists."""
    cli = entry(cli)
    env = dict(environment(cli) if env is None else env)
    if home is not None:
        home = home_of({**cli, "home": cli.get("home", [])}, Path(home))
        env["HOME"] = str(home)
    line = command(cli, prompt, model, permission, effort, continued)
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        try:
            code = run_process(line, cwd or os.getcwd(), env, limit, output, errors)
        except OSError as problem:
            return {"status": ERROR, "answer": "", "questions": [], "actions": [], "error": str(problem)}
        texts = []
        for stream in (output, errors):
            stream.seek(0)
            texts.append(stream.read().decode("utf-8", "replace"))
    output, errors = texts
    log = read_log(output, cli, home or Path(env.get("HOME") or Path.home()))
    status, message = FINISHED, ""
    if code == "cut":
        status = CUT
    elif code != 0 or log["error"]:
        # what was printed outside the events: never the answer of the agent, which may quote a limit
        loose = "\n".join(l for l in output.splitlines() if not l.startswith("{"))
        said = "\n".join(filter(None, (log["error"], errors.strip(), loose.strip())))
        status = LIMIT if any(plain(m) in plain(said) for m in cli.get("limits", [])) else ERROR
        message = said or output.strip() or f"exit {code}"
    return {"status": status, "answer": log["answer"],
            "questions": question_texts([a["text"] for a in log["actions"] if a["kind"] == "question"]),
            "actions": log["actions"], "error": message}
