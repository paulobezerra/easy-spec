"""The entries of the CLIs and the command line of each."""

import json
import re
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config.json"


def entries():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def entry(cli):
    """The entry of a CLI, given by its name; an entry is returned as it is."""
    return cli if isinstance(cli, dict) else entries()[cli]


def command(cli, prompt, model, permission=None, effort=None, continued=False):
    """The arguments that run the CLI. permission names one of the entry's permissions; an option
    the entry has no arguments for adds nothing."""
    cli = entry(cli)
    parts = []
    for part in cli["command"]:
        parts += cli["permissions"][permission] if part == "{permission}" else [part]
    parts += cli.get("effort", []) if effort else []
    parts += cli.get("continue", []) if continued else []
    values = {"prompt": prompt, "model": model, "effort": effort}
    return [re.sub(r"\{(prompt|model|effort)\}", lambda m: values[m[1]], part) for part in parts]
