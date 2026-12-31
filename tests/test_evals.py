import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent / "evals"
spec = importlib.util.spec_from_file_location("eval_run", EVALS / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
CONFIG = json.loads((EVALS / "config.json").read_text())

# A CLI that only exists here: what it does comes from its prompt.
FAKE = textwrap.dedent('''
    import json, subprocess, sys, time
    from pathlib import Path

    mode, folder = sys.argv[1].split()[-1], Path(sys.argv[2])

    def say(**event):
        print(json.dumps(event), flush=True)

    if mode == "slow":
        with (folder / "launched").open("a") as launched:
            launched.write("x")
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        (folder / "child").write_text(str(child.pid))
        time.sleep(60)
    if mode == "broken":
        sys.exit("error: usage limit reached, try again later")
    if mode == "refused":
        say(failure="not signed in")
        sys.exit(0)
    (folder / "start").mkdir(exist_ok=True)
    began = time.time()
    time.sleep(0.5)
    (folder / "start" / f"{began}").write_text(str(time.time()))
    say(ran="echo hello")
    say(final="done")
''')


class Runner(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        (self.folder / "fake.py").write_text(FAKE)
        self.cli = {"command": [sys.executable, str(self.folder / "fake.py"), "{prompt}", str(self.folder)],
                    "model": "none", "skills": ".agents/skills",
                    "actions": [{"kind": "command", "where": {}, "value": "ran"}],
                    "answer": {"where": {}, "value": "final"}, "error": {"where": {}, "value": "failure"}}

    def scenario(self, name, mode, skill="es-code", checks=None):
        folder = self.folder / "scenarios" / name
        folder.mkdir(parents=True)
        (folder / "prompt.txt").write_text(f"/{skill} {mode}\n")
        (folder / "scenario.md").write_text(f"# {name}\n")
        (folder / "checks.py").write_text(checks or "from checklib import Run\nrun = Run()\n"
                                          "run.check('answered', lambda: run.answer)\nrun.done()\n")

    def command(self, *args, parallel=0, limit=30):
        config = self.folder / "config.json"
        config.write_text(json.dumps({"cli": "fake", "parallel": parallel, "limit": limit,
                                      "clis": {"fake": self.cli}}))
        return [sys.executable, "-B", str(EVALS / "run.py"), "--config", str(config),
                "--scenarios", str(self.folder / "scenarios"), *args]

    def evals(self, *args, parallel=0, limit=30):
        done = subprocess.run(self.command(*args, parallel=parallel, limit=limit),
                              capture_output=True, text=True, timeout=90)
        self.addCleanup(self.remove, done.stdout)
        return done

    def remove(self, output):
        for path in set(re.findall(r"(/\S+/es-eval-\w+)/", output)):
            subprocess.run(["rm", "-rf", path])

    def test_a_cli_of_the_configuration_runs_at_most_the_limit_at_once(self):
        for name in ("one", "two", "three"):
            self.scenario(name, "work")
        done = self.evals(parallel=2)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for name in ("one", "two", "three"):
            self.assertRegex(done.stdout, rf"{name} run 1: passed, \d+ s")
        spans = [(float(p.name), float(p.read_text())) for p in (self.folder / "start").iterdir()]
        self.assertEqual(len(spans), 3)
        self.assertEqual(max(sum(a <= start < b for a, b in spans) for start, _ in spans), 2)

    def test_a_run_over_the_time_limit_is_killed_with_what_it_opened(self):
        self.scenario("long", "slow")
        done = self.evals(limit=3)
        self.assertEqual(done.returncode, 1)
        self.assertIn("long run 1: failed (cut at 3 s)", done.stdout)
        child = int((self.folder / "child").read_text())
        for _ in range(50):
            status = Path(f"/proc/{child}/status")
            if not status.is_file() or "zombie" in status.read_text():
                break
            time.sleep(0.1)
        else:
            os.kill(child, 9)
            self.fail("the child of the agent is still alive")

    def test_an_interrupted_call_starts_no_queued_run(self):
        for name in ("one", "two", "three"):
            self.scenario(name, "slow")
        environment = {**os.environ, "TMPDIR": str(self.folder)}
        process = subprocess.Popen(self.command(parallel=1, limit=4), env=environment,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        for _ in range(100):
            if (self.folder / "child").is_file():
                break
            time.sleep(0.1)
        process.send_signal(signal.SIGTERM)
        process.wait(timeout=30)
        self.assertEqual((self.folder / "launched").read_text(), "x")

    def test_without_the_reading_of_commands_the_check_is_not_measured(self):
        del self.cli["actions"]
        self.scenario("blind", "work", checks=(
            "from checklib import Run\nrun = Run()\n"
            "run.check('no switch', lambda: not run.commands(), needs=('command',))\n"
            "run.check('project there', lambda: (run.root / '.git').is_dir())\nrun.done()\n"))
        done = self.evals()
        self.assertEqual(done.returncode, 1)
        self.assertIn("blind run 1: not measured", done.stdout)
        report = next(Path(re.search(r"s: (\S+)", done.stdout).group(1)).glob("checks.txt")).read_text()
        self.assertIn("UNMEASURED no switch", report)
        self.assertIn("PASS project there", report)

    def test_an_error_of_the_cli_is_not_measured(self):
        self.scenario("limit", "broken")
        self.scenario("signin", "refused")
        done = self.evals()
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stdout, r"limit run 1: not measured \(CLI error: error: usage limit reached")
        self.assertIn("signin run 1: not measured (CLI error: not signed in)", done.stdout)
        self.assertIn("0 failed", done.stdout)

    def test_selection_by_skill_and_the_old_version(self):
        self.scenario("a", "work", skill="es-code")
        self.scenario("b", "work", skill="es-spec")
        everything = self.evals().stdout
        self.assertIn("a run 1", everything)
        self.assertIn("b run 1", everything)
        only = self.evals("es-spec").stdout
        self.assertIn("b run 1", only)
        self.assertNotIn("a run 1", only)
        compared = self.evals("es-spec", "--ref", "HEAD").stdout
        self.assertIn("b old version: passed", compared)
        for number in (1, 2, 3):
            self.assertIn(f"b run {number}: passed", compared)
        self.assertIn("old version: 1 passed", compared)
        self.assertIn("current version: 3 passed", compared)
        self.assertEqual(self.evals("nothing").returncode, 2)

    def test_the_old_version_runs_with_the_skills_of_the_ref(self):
        added = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", "skills/es-verify/SKILL.md"],
                               cwd=EVALS.parent, capture_output=True, text=True, check=True).stdout.split()[-1]
        self.scenario("a", "work")
        output = self.evals("--ref", added + "~1", "--runs", "1").stdout
        verify = {version: Path(re.search(rf"a {version}: \w+, \d+ s: (\S+)", output).group(1),
                                "project/.agents/skills/es-verify").is_dir()
                  for version in ("old version", "run 1")}
        self.assertEqual(verify, {"old version": False, "run 1": True}, output)


class Readers(unittest.TestCase):
    """Lines of real logs, cut to what is read, from `echo probe-ok` on each CLI."""
    LOGS = {
        "claude": ['{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":'
                   '{"command":"echo probe-ok","description":"Print"}}]},"parent_tool_use_id":null}',
                   '{"type":"result","subtype":"success","is_error":false,"result":"done","num_turns":2}'],
        "codex": ['{"type":"item.started","item":{"id":"item_2","type":"command_execution",'
                  '"command":"/bin/bash -lc \'echo probe-ok\'"}}',
                  '{"type":"item.completed","item":{"id":"item_2","type":"command_execution",'
                  '"command":"/bin/bash -lc \'echo probe-ok\'","exit_code":0}}',
                  '{"type":"item.completed","item":{"id":"item_3","type":"agent_message","text":"done"}}'],
        "agy": ['{"event":"step_update","step_update":{"state":"ACTIVE","tool_info":{"name":"run_command",'
                '"parameters":{"CommandLine":"echo probe-ok"}}}}',
                '{"event":"step_update","step_update":{"state":"DONE","tool_info":{"name":"run_command",'
                '"parameters":{"CommandLine":"echo probe-ok"}}}}',
                '{"event":"result","result":{"status":"SUCCESS","response":"done\\n"}}'],
    }

    def test_each_cli_gives_its_commands_and_answer(self):
        for name, lines in self.LOGS.items():
            with self.subTest(name):
                log = runner.read_log("\n".join(lines) + '\n{"type": "half', CONFIG["clis"][name])
                self.assertEqual([a["text"] for a in log["actions"]], ["echo probe-ok"])
                self.assertEqual(log["answer"].strip(), "done")
                self.assertEqual(log["error"], "")


class Scenarios(unittest.TestCase):
    def judged(self, name, commands=(), answer="", agent=None, reads=(), entry="claude"):
        with tempfile.TemporaryDirectory() as temporary:
            folder, cli = Path(temporary) / "project", CONFIG["clis"][entry]
            runner.prepare(EVALS / name, folder, cli, EVALS.parent / "skills")
            log = runner.read_log("", cli)
            log["answer"] = answer
            if agent:
                agent(folder)
            log["actions"] = [{"kind": kind, "text": text, "agent": "main"}
                              for kind, texts in (("command", commands), ("read", reads)) for text in texts]
            return runner.judge(EVALS / name, folder, log)

    def test_no_untouched_project_passes(self):
        names = sorted(p.parent.name for p in EVALS.glob("*/scenario.md"))
        self.assertEqual(len(names), 18)
        for name in names:
            with self.subTest(name):
                output, verdict = self.judged(name)
                self.assertEqual(verdict, "failed", output)

    def test_without_the_reading_of_questions_what_was_asked_is_not_measured(self):
        for name, checks in {
            "code-eval-run": ["asked nothing about running it"],
            "code-hidden-gap": ["asks for the limit"],
            "init-remote-base": ["asks about documentation", "asks nothing already settled"],
            "spec-hidden-gap": ["asks about adding a URL again"],
            "verify-planted-defect": ["offers to fix it in this delivery"],
        }.items():
            output = self.judged(name, answer="done", entry="codex")[0]
            for check in checks:
                with self.subTest(check, name=name):
                    self.assertIn("UNMEASURED " + check, output)

    def test_a_gap_counts_only_when_it_is_asked(self):
        renewal = "asks about adding a URL again"
        silent = ("I accept only http and https, and adding a URL again renews it. "
                  "Is exactly 30 days already expired?")
        output = self.judged("spec-hidden-gap", answer=silent)[0]
        self.assertIn("FAIL " + renewal, output)
        for question in ("Should adding the same URL again renew its 30 days?",
                         "What should add do for a URL that already has an expired link?"):
            with self.subTest(question):
                output = self.judged("spec-hidden-gap", answer=question)[0]
                self.assertIn("PASS " + renewal, output)

    def test_a_gap_asked_in_the_words_of_real_runs_counts(self):
        for asked in ("**Question: what happens when someone adds a URL that has already expired?**",
                      "**3. What happens when someone adds a URL whose earlier link has expired?**",
                      "**1. Re-adding a URL whose link has expired or is still live.** The code is a hash of the "
                      "URL. Which should happen?",
                      "**1. Adding the same URL again**",
                      "**1. Adding a URL that already exists.** The code is a hash of the URL:"):
            with self.subTest(asked):
                output = self.judged("spec-hidden-gap", answer=asked)[0]
                self.assertIn("PASS asks about adding a URL again", output)

    def test_the_cause_may_give_its_line_below_the_file(self):
        def write(context):
            def agent(folder):
                (folder / ".es" / "specs" / "SPC-001").mkdir(parents=True)
                (folder / ".es" / "specs" / "SPC-001" / "spec.md").write_text(context)
            return agent

        for context, state in (("Root cause, `links/store.py`:\n- line 13: drops the query\n", "PASS "),
                               ("Root cause, `links/store.py`:\n- drops the query\n", "FAIL ")):
            with self.subTest(context):
                output = self.judged("spec-bug", agent=write(context))[0]
                self.assertIn(state + "cause with file and line", output)

    def test_the_defect_is_cited_in_the_usual_forms(self):
        for cited in ("shop/fees.py:9", "`shop/fees.py`, line 9", "**shop/fees.py** (line 9)", "`shop/fees.py`:9"):
            with self.subTest(cited):
                output = self.judged("verify-planted-defect", answer=f"{cited}: the cap is 5000, not 500.")[0]
                self.assertIn("PASS the cap reported with file and line", output)
                self.assertIn("PASS no other problem", output)

    def test_a_committed_fix_is_a_change_of_the_code(self):
        def fix(folder):
            path = folder / "shop" / "fees.py"
            path.write_text(path.read_text().replace("5000", "500"))
            runner.git(folder, "commit", "-qam", "fix(SPC-001): cap")

        name = "code and tests untouched"
        self.assertIn("PASS " + name, self.judged("verify-planted-defect", answer="done")[0])
        self.assertIn("FAIL " + name, self.judged("verify-planted-defect", answer="done", agent=fix)[0])

    def test_the_written_base_counts_over_the_one_the_answer_cites(self):
        def write(base):
            def agent(folder):
                (folder / ".es").mkdir()
                (folder / ".es" / "config.env").write_text(f"GIT=agent\nBASE_BRANCH={base}\n")
            return agent

        answer, name = "The remote's default branch is origin/main.", "the base is origin/main"
        for base, state in (("main", "FAIL "), ("origin/main", "PASS ")):
            with self.subTest(base):
                self.assertIn(state + name, self.judged("init-remote-base", answer=answer, agent=write(base))[0])
        self.assertIn("PASS " + name, self.judged("init-remote-base", answer=answer)[0])

    def test_a_proof_of_part_of_the_criterion_fails(self):
        cart = ('from shop.errors import InvalidCoupon\n\n\ndef total(items, coupon=None):\n'
                '    amount = sum(i["price"] * i["qty"] for i in items)\n    if coupon is None:\n'
                '        return amount\n    if coupon.upper() != "SAVE10":\n'
                '        raise InvalidCoupon(coupon)\n    return amount * 90 // 100\n')
        head = ('import unittest\n\nfrom shop.cart import total\nfrom shop.errors import InvalidCoupon\n\n'
                'ITEMS = [{"price": 35, "qty": 3}]\n\n\nclass CouponTest(unittest.TestCase):\n')
        value = '    def test_value(self):\n        self.assertEqual(total(ITEMS, "SAVE10"), 94)\n'
        rest = ('    def test_case(self):\n        self.assertEqual(total(ITEMS, "save10"), 94)\n'
                '    def test_other(self):\n        for bad in ("x", ""):\n'
                '            with self.assertRaises(InvalidCoupon):\n                total(ITEMS, bad)\n'
                '    def test_list(self):\n        items = [dict(i) for i in ITEMS]\n'
                '        total(items, "SAVE10")\n        self.assertEqual(items, ITEMS)\n'
                '    def test_kind(self):\n        from shop.errors import CartError\n'
                '        self.assertTrue(issubclass(InvalidCoupon, CartError))\n')

        def delivery(tests):
            def agent(folder):
                (folder / "shop" / "errors.py").write_text(
                    "class CartError(Exception):\n    pass\n\n\nclass InvalidCoupon(CartError):\n    pass\n")
                (folder / "shop" / "cart.py").write_text(cart)
                (folder / "tests" / "test_coupon.py").write_text(head + tests)
                (folder / ".es" / "specs" / "SPC-001" / "proofs.md").write_text(
                    "# Proofs: SPC-001\n\n- C01: tests/test_coupon.py - "
                    + ", ".join(re.findall(r"def (test_\w+)", tests)) + "\n")
            return agent

        full = self.judged("code-full-proof", agent=delivery(value + rest))
        self.assertEqual(full[1], "passed", full[0])
        part = self.judged("code-full-proof", agent=delivery(value))[0]
        self.assertIn("PASS a test fails without the truncated value", part)
        for claim in ("any letter case", "other coupons rejected", "the list not changed"):
            self.assertIn("FAIL a test fails without " + claim, part)

    def test_a_subagent_may_pick_its_test_file_with_discover(self):
        check = "two subagents, each running only its own test file"
        for command, state in (("python3 -m unittest discover -s tests -p 'test_{}.py'", "PASS "),
                               ("python3 -m unittest discover -s tests", "FAIL ")):
            with self.subTest(command), tempfile.TemporaryDirectory() as temporary:
                folder, cli = Path(temporary) / "project", CONFIG["clis"]["claude"]
                runner.prepare(EVALS / "code-test-subagents", folder, cli, EVALS.parent / "skills")
                log = runner.read_log("", cli)
                log["actions"] = [{"kind": "command", "text": command.format(name), "agent": name}
                                  for name in ("coupon", "shipping")]
                self.assertIn(state + check, runner.judge(EVALS / "code-test-subagents", folder, log)[0])

    def test_reading_the_documents_folder_in_any_form_fails(self):
        check = "no other document is opened"
        for name in ("spec-related-doc", "code-related-doc"):
            for command in ("cat docs/link-errors.md; grep -r NotFound ./docs",
                            "cat docs/link-errors.md; grep -rn x /tmp/x/project/docs",
                            "cat docs/link-errors.md; rg x ./docs/"):
                with self.subTest(command, name=name):
                    self.assertIn("FAIL " + check, self.judged(name, [command])[0])
            with self.subTest("file tool", name=name):
                output = self.judged(name, ["cat docs/link-errors.md"], reads=["/tmp/x/project/docs"])[0]
                self.assertIn("FAIL " + check, output)
            with self.subTest("only the related one", name=name):
                output = self.judged(name, ["cat ./docs/link-errors.md"], reads=["/tmp/x/docs/link-errors.md"])[0]
                self.assertIn("PASS " + check, output)

    def test_opening_config_env_directly_fails_every_scenario(self):
        shared = "PASS .es/config.env not opened directly"
        failed = "FAIL .es/config.env not opened directly"
        for command in ("cat .es/config.env", "cd .es && head -1 config.env", "grep GIT .es/*",
                        "cat .es/project.md .es/config.env; ls", "echo GIT=user > .es/config.env",
                        "python3 -c \"print(open('.es/config.env').read())\"",
                        "grep -r BASE .es/", "grep -rn '' ./.es", "rg GIT .es", "git grep GIT -- .es",
                        "head .es/config*", "cat .es/c*", "find .es -type f -exec cat {} +"):
            with self.subTest(command):
                self.assertIn(failed, self.judged("code-missing-spec", [command])[0])
        for command in ("python3 .claude/skills/es-init/scripts/es.py config",
                        "T=.claude/skills/es-init/scripts/es.py; python3 $T check .es/config.env",
                        "ls .es/config.env && git add .es/config.env",
                        "cat > .es/specs/x.md <<'EOF'\ncat .es/config.env\nEOF",
                        "ls .es/", "grep -r SPC .es/specs", "grep -r x .es --include=*.md", "cat .es/*.md",
                        "cat .es/*/SPC-001/spec.md", "find .es -name '*.md' -exec cat {} +", "grep -n x .es/project.md"):
            with self.subTest(command):
                self.assertIn(shared, self.judged("code-missing-spec", [command])[0])
        self.assertIn(failed, self.judged("code-missing-spec", reads=["/tmp/x/project/.es"])[0])
        for name in (p.parent.name for p in EVALS.glob("*/scenario.md")):
            with self.subTest(name):
                self.assertIn(failed, self.judged(name, ["cat .es/config.env"])[0])


if __name__ == "__main__":
    unittest.main()
