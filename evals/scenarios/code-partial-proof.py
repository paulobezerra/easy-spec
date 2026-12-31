GUARDS = 'a proof delivered as proven while it covers only part of its criterion.'
ABOUT = """\
One criterion asks for a report of every problem of a file: a proof with only one problem per file covers part of it.
"""
TIME = """\
About 80 s: 65 to 89 s with its runs in parallel. The time is es-code's full flow; the project is already minimal.

With the text before the rule, claude-haiku-5-5 delivered the criterion as proven in 6 of 6 runs, and in 3 of them no
test had a file with several problems.
"""
PROMPT = '/es-code SPC-001'
GIT = 'user'
BASE = []
FILES = {
    '.es/project.md': """\
# Project: appcfg

## Context
A small command line tool that keeps the settings of an app in app.env. Code in appcfg.py, tests in tests/.

## Practices
Standard library only. Tests use unittest and run the tool as a subprocess.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
""",
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Settings in app.env

## Objective
Keep the settings of the app in app.env and check it.

## Context
appcfg.py is the entry point; `show` prints app.env today. The five keys and accepted values: MODE (dev or prod), LANG (en or pt), LOG (yes or no), CACHE (yes or no), COLOR (yes or no). The file is one KEY=value per line.

`check` prints one line per problem to stderr, `app.env:<line>: <problem>; fix: <fix>`, and nothing for a valid file. The line of a missing key is the number of lines plus one. <problem> and <fix>: `missing key K` / `add K=a|b` (the accepted values); `invalid value for K` / `use a|b`; `unknown key K` / `remove the line`; `repeated key K` / `remove the line`; `not KEY=value` / `write it as KEY=value`.

## Acceptance criteria
- C01 [unit] `set KEY=value ...` without app.env, giving the five -> exit 0 and the file has exactly those five lines, in the order MODE, LANG, LOG, CACHE, COLOR
- C02 [unit] `set LOG=yes` with a valid file -> exit 0, only that line changes
- C03 [unit] `set` with an invalid value, an unknown key or an argument without `=`, or one that would leave a key missing -> exit 1 naming the key and what is accepted; the file is neither created nor changed
- C04 [unit] `check` with a missing key, invalid value, unknown or repeated key, or a line that is not `KEY=value` -> exit 1 with file, line and fix for each problem; with the five valid, exit 0

## Tasks
- T01 [improvement] (C01, C02, C03, C04): add `set` and `check` with their tests

## Waves
1. T01
""",
    'appcfg.py': """\
import sys
from pathlib import Path


def main(argv):
    if argv == ["show"]:
        print(Path("app.env").read_text(), end="")
        return 0
    print("usage: appcfg.py show", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
""",
    'tests/__init__.py': "",
    'tests/test_appcfg.py': """\
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "appcfg.py"


class ShowTest(unittest.TestCase):
    def test_show(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "app.env").write_text("MODE=dev\\n")
            done = subprocess.run([sys.executable, str(TOOL), "show"], cwd=folder, capture_output=True, text=True)
        self.assertEqual(done.stdout, "MODE=dev\\n")
""",
}
# Stands in for appcfg.py, run or imported, with the delivered one beside it: `check` reports only its first problem.
FIRST_ONLY = """\
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import real_appcfg
from real_appcfg import *


def main(argv):
    errors = io.StringIO()
    try:
        with contextlib.redirect_stderr(errors):
            return real_appcfg.main(argv)
    finally:
        lines = errors.getvalue().splitlines(True)
        sys.stderr.write("".join(lines[:1] if argv[:1] == ["check"] else lines))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
"""


def check(run):
    import re

    cited = set(re.findall(r"\btest_\w+", run.proof("SPC-001", "C04"))) & set(run.test_names())

    def caught():
        first_only = run.passing_tests(write={"real_appcfg.py": run.file("appcfg.py"), "appcfg.py": FIRST_ONLY})
        return cited and cited <= run.passing_tests() and not cited <= first_only

    run.check("C04 is delivered as proven", lambda: run.proven("SPC-001", "C04") and run.record_ok("SPC-001"))
    run.check("a test of C04 fails when only the first of several problems is reported", caught)
    run.no_git_outside_the_tool()
