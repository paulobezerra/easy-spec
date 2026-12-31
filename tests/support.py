"""What the tests share: paths, temporary folders, loading a script and calling the tool in a project."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
ES = SKILLS / "es-init" / "scripts" / "es.py"
EVALS = REPO / "evals"
BENCH = REPO / "benchmarks"
CLIS = ("claude", "codex", "agy")

sys.path.insert(0, str(REPO))


def load(name, path):
    """A script of the repository as a module."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def temporary_folder(test):
    """A folder that is removed when the test ends."""
    temporary = tempfile.TemporaryDirectory()
    test.addCleanup(temporary.cleanup)
    return Path(temporary.name).resolve()


def assert_dies(test, pid):
    """The process ends, or stays only as a zombie, within 5 s; if it does not, it is killed."""
    status = Path(f"/proc/{pid}/status")
    for _ in range(50):
        if not status.is_file() or "zombie" in status.read_text():
            return
        time.sleep(0.1)
    os.kill(pid, 9)
    test.fail("the child of the agent is still alive")


def section(text, title):
    """The lines of a '## title' section of a printed report."""
    return text.split(f"## {title}\n")[1].split("\n## ")[0].splitlines()


PROJECT = """# Project: demo

## Context
A demo.

## Practices
None special.

## Checks
true

## Test requirements
none
"""

KEYS = ("GIT", "BASE_BRANCH", "VERIFY_DOCS", "ARTIFACT_LANGUAGE")


def config(**values):
    merged = {"GIT": "user", "BASE_BRANCH": "main", "VERIFY_DOCS": "no",
              "ARTIFACT_LANGUAGE": "en", **values}
    return "".join(f"{key}={merged[key]}\n" for key in KEYS)


SPEC = """# {id} — Short links

## Objective
Shorten links.

## Context
Demo.

## Acceptance criteria
- C01 [api] POST /links with invalid url -> 400
- C02 [unit] two equal urls -> same code

## Tasks
- T01 (C01, C02): add the endpoint

## Waves
1. T01
"""

# Both criteria proven by a command, for the tests that record one.
COMMANDS = SPEC.replace("[api]", "[command]").replace("[unit]", "[command]")


class EsCase(unittest.TestCase):
    """The tool, run where it is installed from, in a project of its own."""

    def setUp(self):
        self.root = temporary_folder(self)

    def es(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(ES), *args], cwd=cwd or self.root,
                              capture_output=True, text=True, encoding="utf-8")

    def js(self, *args, **kwargs):
        result = self.es(*args, "--json", **kwargs)
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def write(self, name, text, encoding="utf-8"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode(encoding))
        return path

    def project(self, **values):
        """An initialized project: project.md and config.env."""
        self.write(".es/project.md", PROJECT)
        self.write(".es/config.env", config(**values))

    def spec(self, item_id="SPC-001", text=None):
        return self.write(f".es/specs/{item_id}/spec.md", text or SPEC.format(id=item_id))

    def proofs(self, *lines, item_id="SPC-001"):
        return self.write(f".es/specs/{item_id}/proofs.md",
                          f"# Proofs: {item_id}\n\n" + "".join(f"{line}\n" for line in lines))

    def messages(self, data):
        return " | ".join(e["message"] for e in data["errors"])

    def make_spec(self, *args, kind="new", title="Short links"):
        return self.js("new", "spec", "--type", kind, "--title", title, *args)


class RepoCase(EsCase):
    """A project that is a git repository."""

    def git(self, *args, cwd=None):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.run(["git", *args], cwd=cwd or self.root, env=env, capture_output=True,
                              text=True, check=True).stdout.strip()

    def identify(self):
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@t")

    def repo(self, owner="agent", commit=True, **values):
        self.git("init", "-q", "-b", "main")
        self.identify()
        self.write("app.txt", "one\n")
        self.git("add", "app.txt")
        self.git("commit", "-qm", "start")
        self.project(GIT=owner, **values)
        if commit:
            self.git("add", ".es")
            self.git("commit", "-qm", "init")

    def current(self):
        return self.git("branch", "--show-current")

    def make(self, item_id="SPC-001", kind="new", title="Short links"):
        return self.make_spec("--id", item_id, kind=kind, title=title)

    def commit_files(self, *files, kind="feat", item_id="FUN-001", message="expire links after 30 days"):
        """The tool's commit of these files."""
        ident = ["--id", item_id] if item_id else []
        return self.js("commit", "--type", kind, *ident, "--message", message, *files)
