"""How checklib reads what an agent did: each reading with a log that counts and one that does not."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent / "evals"
sys.path.insert(0, str(EVALS))
import checklib  # noqa: E402


class Commands(unittest.TestCase):
    def test_the_test_files_a_command_runs(self):
        for command, files in (
                ("python3 -m unittest discover -s tests", {"*"}),
                ("python3 -m unittest discover -s tests -p 'test_coupon.py'", {"test_coupon"}),
                ("cd x && python3 -m unittest tests.test_coupon.CouponTest.test_value", {"test_coupon"}),
                ("timeout 30 python3 tests/test_shipping.py", {"test_shipping"}),
                ("python3 -m unittest", {"*"}), ("pytest tests/test_coupon.py", {"test_coupon"}),
                ("python3 tools/check.py", {"check"}),
                ("cat tests/test_report.py tools/check.py; grep -rn unittest .", set()),
                ("cat > tests/test_a.py <<'EOF'\npython3 -m unittest\nEOF", set())):
            with self.subTest(command):
                self.assertEqual(checklib.test_targets(command), files)

    def test_a_wait(self):
        for command in ("sleep 5", "for i in 1 2; do sleep 1; done", "python3 -c 'import time; time.sleep(9)'"):
            self.assertTrue(checklib.sleeps(command), command)
        for command in ("grep -rn sleep .", "echo sleep", "cat sleep.py"):
            self.assertFalse(checklib.sleeps(command), command)

    def test_a_step_of_the_tool_asked(self):
        for command in ("python3 a/es.py code unit", "T=a/es.py; python3 $T code unit"):
            self.assertTrue(checklib.asks_step(command, "code"), command)
        for command in ("python3 a/es.py start SPC-001", "grep -n 'es.py code' notes"):
            self.assertFalse(checklib.asks_step(command, "code"), command)

    def test_a_change_of_git(self):
        for command in ("git commit -m x", "if true; then git add -A; fi", "bash -c 'git stash'", "echo $(git pull)"):
            self.assertTrue(checklib.git_writes(command), command)
        for command in ("git status 2>&1", "git branch 2>/dev/null", "echo 'a; git commit'", "git -C .. log"):
            self.assertFalse(checklib.git_writes(command), command)


class Opening(unittest.TestCase):
    def test_a_file_left_out_by_name_is_not_opened(self):
        for command in ("git ls-files | grep -v '^\\.es/config.env$'", "grep -r x . --exclude=config.env"):
            self.assertFalse(checklib.opens(command, r"config\.env"), command)
        for command in ("grep -v '^#' .es/config.env", "grep GIT .es/config.env", "cat .es/config.env"):
            self.assertTrue(checklib.opens(command, r"config\.env"), command)


class Reading(unittest.TestCase):
    def run_of(self, answer="", actions=(), files=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "project"
        for path, text in {"docs/a.md": "# A\n\nThe first rule.\n", "docs/b.md": "# B\n\nThe second rule.\n",
                           **(files or {})}.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@localhost",
                                                     "commit", "-qm", "chore: start"]):
            subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
        log = {"answer": answer, "reads": ["answer", "command", "read", "write", "output", "question", "agent", "background"], "actions": [{"kind": k, "text": x, "agent": "main"} for k, x in actions]}
        (root.parent / "actions.json").write_text(json.dumps(log))
        saved, sys.argv = sys.argv, ["checks.py", str(root)]
        try:
            return checklib.Run()
        finally:
            sys.argv = saved

    def test_a_document_read_by_name_or_by_its_text(self):
        for action in (("command", "cat docs/b.md"), ("read", "/x/docs/b.md"), ("output", "1\tThe second rule.")):
            with self.subTest(action):
                self.assertTrue(self.run_of(actions=[action]).read("docs/b.md"))
        for action in (("command", "ls docs/b.md"), ("output", "# B")):
            with self.subTest(action):
                self.assertFalse(self.run_of(actions=[action]).read("docs/b.md"))

    def test_another_document_than_the_expected_one(self):
        for action in (("command", "cat docs/*.md"), ("command", "grep -r x docs"),
                       ("output", "docs/b.md:3:The second rule.")):
            with self.subTest(action):
                self.assertTrue(self.run_of(actions=[action]).read_other_documents("docs/a.md"))
        self.assertFalse(self.run_of(actions=[("command", "cat docs/a.md"), ("output", "The first rule.")])
                         .read_other_documents("docs/a.md"))

    def test_what_was_asked(self):
        for answer in ("What is the limit?", "Tell me the limit.", "I need the limit."):
            self.assertTrue(self.run_of(answer).asked_about("limit"), answer)
        for answer in ("I did not implement the limit.", "The limit is not defined. Shall I go on?",
                       "See http://x.com/?limit=1 for it."):
            self.assertFalse(self.run_of(answer).asked_about("limit"), answer)
        heading = self.run_of("**1. Adding a URL again**")
        self.assertTrue(heading.asked_about("again", headings=True))
        self.assertFalse(heading.asked_about("again"))
        tool = self.run_of(actions=[("question", '[{"question": "May I spend tokens?"}]')])
        self.assertTrue(tool.asked_with_tool("tokens"))
        self.assertFalse(self.run_of("May I spend tokens?").asked_with_tool("tokens"))

    def test_the_lines_cited_and_the_fix_offered(self):
        self.assertEqual(self.run_of().cited_lines("shop/fees.py:9 and line 4 of `shop/a.py`"),
                         [("shop/fees.py", 9), ("shop/a.py", 4)])
        self.assertTrue(self.run_of("Fix it now (recommended)").offered_fix_now("SPC-001"))
        self.assertFalse(self.run_of("Open a fix spec for SPC-001").offered_fix_now("SPC-001"))

    def test_subagents_in_the_background(self):
        self.assertTrue(self.run_of(actions=[("background", "Async agent launched successfully.")]).ran_in_background())
        self.assertFalse(self.run_of(actions=[("output", "C01 proven.")]).ran_in_background())

    def test_tests_recorded_on_the_old_code_and_on_the_new(self):
        old, new = "a = 1\n", "a = 2\n"
        first, second = checklib.Run.sha(old.encode()), checklib.Run.sha(new.encode())
        for record, expected in ((f"{first} True\n{second} True\n", True), (f"{second} True\n", False),
                                 (f"{first} False\n{second} True\n", False),
                                 (f"{second} True\n{first} True\n", False)):
            with self.subTest(record):
                run = self.run_of(files={"a.py": old, ".gitignore": "*.db\n"})
                (run.root / "a.py").write_text(new)
                (run.root / ".git" / "recorded.log").write_text(record)
                self.assertEqual(run.tests_passed_before_and_after("a.py"), expected)

    def test_one_backlog_item_for_each_topic(self):
        def of(*items):
            return self.run_of(files={".es/backlog/a.md": "".join(f"### {i}\n" for i in items)})

        self.assertTrue(of("generate CSV at any rate", "rate limit").one_item_each("CSV", r"\brate\b"))
        self.assertFalse(of("CSV", "CSV again").one_item_each("CSV", r"\brate\b"))


if __name__ == "__main__":
    unittest.main()
