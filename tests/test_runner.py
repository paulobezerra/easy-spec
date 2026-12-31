"""The parallel runner, on folders made for it."""

import subprocess
import sys
import unittest
from pathlib import Path

from support import temporary_folder

RUNNER = Path(__file__).resolve().parent / "run.py"
CASE = "import os, unittest\nclass A(unittest.TestCase):\n    def test_{}(self):\n        {}\n"


class Runner(unittest.TestCase):
    def run_folder(self, **modules):
        folder = temporary_folder(self)
        for name, text in modules.items():
            (folder / f"{name}.py").write_text(text)
        return subprocess.run([sys.executable, str(RUNNER), str(folder)], capture_output=True, text=True, timeout=60)

    def test_passing_tests_are_all_counted(self):
        done = self.run_folder(test_a=CASE.format("one", "pass"), test_b=CASE.format("two", "pass"))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("Ran 2 of 2 tests", done.stdout)

    def test_a_failing_test_is_named(self):
        done = self.run_folder(test_a=CASE.format("wrong", "self.fail('no')"), test_b=CASE.format("two", "pass"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("test_a.A.test_wrong", done.stdout)

    def test_a_test_that_ends_its_process_with_0_is_named_as_not_run(self):
        done = self.run_folder(test_a=CASE.format("leaves", "os._exit(0)"), test_b=CASE.format("two", "pass"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("Did not run: test_a.A.test_leaves", done.stdout)
        self.assertIn("Ran 1 of 2 tests", done.stdout)

    def test_a_module_that_does_not_import_is_named(self):
        done = self.run_folder(test_broken="import no_such_module\n", test_b=CASE.format("two", "pass"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("test_broken", done.stdout)
        self.assertIn("no_such_module", done.stdout)


if __name__ == "__main__":
    unittest.main()
