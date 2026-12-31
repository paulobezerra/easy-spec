#!/usr/bin/env python3
"""Runs the tests in parallel, each in a process of its own. Usage: python3 tests/run.py [folder]

It fails when a test fails and when fewer tests run than the folder holds: one that ends its
process, or a module that does not import, is named. The same tests also run one after another
with `python3 -m unittest discover -s tests`.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def flatten(suite):
    for test in suite:
        yield from flatten(test) if isinstance(test, unittest.TestSuite) else [test]


def child(mode, folder, out, name=None):
    """Lists the tests of the folder, or runs one; what it found goes to the file out."""
    sys.path[0] = folder
    if mode == "--list":
        loader = unittest.TestLoader()
        tests = [t.id() for t in flatten(loader.discover(folder))]
        found = {"tests": [t for t in tests if not t.startswith("unittest.loader.")], "broken": loader.errors}
    else:
        result = unittest.TestResult()
        result.buffer = True
        unittest.defaultTestLoader.loadTestsFromName(name).run(result)
        problems = [f"{test.id()}\n{text}" for test, text in result.errors + result.failures]
        problems += [f"{test.id()}\nunexpected success" for test in result.unexpectedSuccesses]
        found = {"ran": result.testsRun, "problems": problems}
    Path(out).write_text(json.dumps(found), encoding="utf-8")


def ask(*args):
    """What a child process found, or None when it ended without saying, and what it printed."""
    with tempfile.TemporaryDirectory() as temporary:
        out = Path(temporary) / "out.json"
        mode, folder, *name = args
        done = subprocess.run([sys.executable, __file__, mode, folder, str(out), *name], capture_output=True,
                              text=True, errors="replace", stdin=subprocess.DEVNULL)
        found = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None
    return found, f"exit {done.returncode} {(done.stdout + done.stderr)[-2000:]}"


def main(folder):
    started = time.monotonic()
    listed, said = ask("--list", folder)
    if listed is None:
        print(f"The tests of {folder} could not be listed: {said}")
        return 1
    with ThreadPoolExecutor(os.cpu_count() or 1) as pool:
        results = dict(zip(listed["tests"], pool.map(lambda name: ask("--one", folder, name), listed["tests"])))
    ran, problems = 0, [f"Not imported:\n{error}" for error in listed["broken"]]
    for name, (found, said) in results.items():
        if found is None or not (found["ran"] or found["problems"]):
            problems.append(f"Did not run: {name}\n{said}")
            continue
        ran += found["ran"]
        problems += found["problems"]
    for problem in problems:
        print("=" * 70, problem, sep="\n")
    print(f"Ran {ran} of {len(listed['tests'])} tests in {time.monotonic() - started:.1f} s")
    complete = ran == len(listed["tests"])
    print("OK" if complete and not problems else "FAILED")
    return 0 if complete and not problems else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] in (["--list"], ["--one"]):
        child(*args)
    else:
        sys.exit(main(str(Path(args[0] if args else Path(__file__).parent).resolve())))
