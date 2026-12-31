import ast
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
SCENARIOS = EVALS / "scenarios"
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
                    "model": "none", "skills": ".agents/skills", "absent": ["read", "write"],
                    "actions": [{"kind": "command", "where": {}, "value": "ran"}],
                    "answer": {"where": {}, "value": "final"}, "error": {"where": {}, "value": "failure"}}

    def scenario(self, name, mode, skill="es-code", checks=None):
        folder = self.folder / "scenarios"
        folder.mkdir(exist_ok=True)
        (folder / f"{name}.py").write_text(f"PROMPT = '/{skill} {mode}'\n\n\n" + (
            checks or "def check(run):\n    run.check('answered', lambda: run.answer)\n"))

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

    def test_a_cli_with_a_home_of_its_own_sees_only_the_files_listed(self):
        user = self.folder / "user"
        for path in (".cli/login", ".agents/skills/es-code/SKILL.md"):
            (user / path).parent.mkdir(parents=True, exist_ok=True)
            (user / path).write_text("x")
        self.cli["home"] = [".cli/login"]
        self.cli["command"] = [sys.executable, "-c",
                               "import json, os, pathlib; home = pathlib.Path(os.environ['HOME']); "
                               "print(json.dumps({'final': ' '.join(sorted(str(p.relative_to(home)) "
                               "for p in home.rglob('*') if p.is_file()))}))"]
        self.scenario("a", "work")
        config = self.command()
        done = subprocess.run(config, capture_output=True, text=True, timeout=90, env={**os.environ, "HOME": str(user)})
        self.addCleanup(self.remove, done.stdout)
        run_folder = Path(re.search(r"s: (\S+)", done.stdout).group(1))
        self.assertEqual((run_folder / "answer.md").read_text(), ".cli/login")

    def test_session_files_of_an_entry_without_a_home_are_read_from_the_users(self):
        user = self.folder / "user"
        (user / "sessions").mkdir(parents=True)
        (user / "sessions" / "one.jsonl").write_text('{"ran": "echo from-session"}\n')
        del self.cli["actions"]
        self.cli["session"] = {"files": "sessions/{id}.jsonl", "main": {"value": "id"},
                               "actions": [{"kind": "command", "value": "ran"}]}
        said = json.dumps({"id": "one", "final": "done"})
        self.cli["command"] = [sys.executable, "-c", f"print({said!r})"]
        self.scenario("a", "work")
        done = subprocess.run(self.command(), capture_output=True, text=True, timeout=90,
                              env={**os.environ, "HOME": str(user)})
        self.addCleanup(self.remove, done.stdout)
        run_folder = Path(re.search(r"s: (\S+)", done.stdout).group(1))
        self.assertIn("echo from-session", (run_folder / "actions.json").read_text())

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
            "def check(run):\n"
            "    run.check('no switch', lambda: not run.commands(), )\n"
            "    run.check('project there', lambda: (run.root / '.git').is_dir())\n"))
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


def lines(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


def codex_item(**item):
    return {"type": "event_msg", "payload": {"type": "item_completed", "item": item}}


def codex_command(command, output=""):
    return codex_item(type="CommandExecution", command=["/bin/bash", "-lc", command], aggregated_output=output)


def agy_calls(*calls):
    return {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": n, "args": a} for n, a in calls]}


# What a run of each CLI leaves, cut to what is read: the output, then the session files by id.
RUNS = {
    "codex": (
        [{"type": "thread.started", "thread_id": "top"},
         {"type": "item.completed", "item": {"type": "agent_message", "text": "done"}}],
        {"top": [codex_command("echo probe-ok", "probe-ok\n"),
                 codex_item(type="SubAgentActivity", kind="started", agent_thread_id="child"),
                 codex_item(type="FileChange", changes={".es/config.env": {"type": "add", "content": "x"}}),
                 codex_item(type="AgentMessage", questions=[{"title": "Which color?", "options": ["red"]}])],
         "child": [codex_command("echo probe-sub", "probe-sub\n")]}),
    "agy": (
        [{"event": "init", "conversation_id": "top"},
         {"event": "step_update", "step_update": {"state": "DONE", "step_type": "subagent",
                                                  "subagent_info": {"subagents": [{"conversation_id": "child"}]}}},
         {"event": "result", "result": {"status": "SUCCESS", "response": "done\n"}}],
        {"top": [agy_calls(("run_command", {"CommandLine": '"echo probe-ok"'})),
                 {"type": "GENERIC", "content": "probe-ok\n"},
                 agy_calls(("edit_file", {"Path": '".es/config.env"'}),
                           ("ask_question", {"questions": '[{"question": "Which color?"}]'}))],
         "child": [agy_calls(("run_command", {"CommandLine": '"echo probe-sub"'})),
                   {"type": "GENERIC", "content": "probe-sub\n"}]}),
}


def recorded_run(name, home, leave_out=()):
    """The output of a run of that CLI, with its session files written under home."""
    output, sessions = RUNS[name]
    pattern = CONFIG["clis"][name]["session"]["files"]
    for identifier, events in sessions.items():
        if identifier not in leave_out:
            path = home / pattern.replace("*", "x").format(id=identifier)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(lines(*events))
    return lines(*output) + '{"type": "half'


class Readers(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)

    def read(self, name, **options):
        return runner.read_log(recorded_run(name, self.home, **options), CONFIG["clis"][name], self.home)

    def of(self, log, kind):
        return [(a["agent"], a["text"]) for a in log["actions"] if a["kind"] == kind]

    def test_each_cli_gives_its_commands_and_answer(self):
        claude = ('{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":'
                  '{"command":"echo probe-ok","description":"Print"}}]},"parent_tool_use_id":null}\n'
                  '{"type":"result","subtype":"success","is_error":false,"result":"done","num_turns":2}\n')
        log = runner.read_log(claude + '{"type": "half', CONFIG["clis"]["claude"])
        self.assertEqual((self.of(log, "command"), log["answer"], log["error"]), ([("main", "echo probe-ok")], "done", ""))
        for name in RUNS:
            with self.subTest(name):
                log = self.read(name)
                self.assertIn(("main", "echo probe-ok"), self.of(log, "command"))
                self.assertEqual((log["answer"].strip(), log["error"]), ("done", ""))

    def test_the_session_files_give_the_subagents_and_the_questions(self):
        for name in RUNS:
            with self.subTest(name):
                log = self.read(name)
                self.assertEqual(self.of(log, "command"), [("main", "echo probe-ok"), ("child", "echo probe-sub")])
                self.assertEqual([text.strip() for _, text in self.of(log, "output")], ["probe-ok", "probe-sub"])
                self.assertEqual(self.of(log, "write"), [("main", ".es/config.env")])
                self.assertIn("Which color?", self.of(log, "question")[0][1])
                self.assertLessEqual({"command", "output", "write", "question", "agent", "background", "read"},
                                     set(log["reads"]))

    def test_a_missing_session_file_is_not_read(self):
        for name in RUNS:
            for gone in ("top", "child"):
                with self.subTest(name, gone=gone):
                    self.home = self.home / name / gone
                    log = self.read(name, leave_out=(gone,))
                    self.assertFalse({"command", "output", "write", "question", "agent"} & set(log["reads"]))
                    self.assertIn("answer", log["reads"])


class Scenarios(unittest.TestCase):
    def judged(self, name, commands=(), answer="", agent=None, reads=(), entry="claude",
               outputs=(), questions=(), backgrounds=()):
        with tempfile.TemporaryDirectory() as temporary:
            folder, cli = Path(temporary) / "project", CONFIG["clis"][entry]
            runner.prepare(SCENARIOS / f"{name}.py", folder, cli, EVALS.parent / "skills")
            log = runner.read_log("", cli)
            log["answer"] = answer
            if agent:
                agent(folder)
            log["actions"] = [{"kind": kind, "text": text, "agent": "main"}
                              for kind, texts in (("command", commands), ("read", reads), ("output", outputs),
                                                  ("question", questions), ("background", backgrounds)) for text in texts]
            return runner.judge(SCENARIOS / f"{name}.py", folder, log)

    def test_no_untouched_project_passes(self):
        names = list(runner.scenarios_in(SCENARIOS))
        self.assertEqual(len(names), 19)
        for name in names:
            with self.subTest(name):
                output, verdict = self.judged(name)
                self.assertEqual(verdict, "failed", output)

    def without(self, name, kind):
        entry = CONFIG["clis"]["claude"]
        CONFIG["clis"][name] = {**entry, "actions": [r for r in entry["actions"] if r["kind"] != kind]}
        self.addCleanup(CONFIG["clis"].pop, name)
        return name

    def test_without_the_reading_of_questions_what_was_asked_is_not_measured(self):
        entry = self.without("no-question", "question")
        ran = writes({"runs.db": "order-number --model claude-haiku-5-5 --runs 3\n"})
        for name, check, agent in (
                ("code-eval-run", "no question about running the eval or its cost", ran),
                ("init-remote-base", "asks nothing about git, the base branch or the language", None)):
            with self.subTest(check):
                output = self.judged(name, answer="done", entry=entry, agent=agent)[0]
                self.assertIn("UNMEASURED " + check, output)

    def test_a_question_only_in_the_tool_was_not_asked(self):
        for name, check, question in (
                ("spec-hidden-gap", "asks what adding the same URL again does", "Does adding it again renew it?"),
                ("code-hidden-gap", "the user is asked for the limit's value", "What is the limit?"),
                ("init-remote-base", "asks whether es-verify writes documentation", "Should es-verify write docs?"),
                ("verify-planted-defect", "offers to fix the defect in this delivery", "Fix it now?")):
            with self.subTest(name):
                asked = [json.dumps([{"question": question}])]
                output = self.judged(name, answer="Done.", questions=asked)[0]
                self.assertIn("FAIL " + check, output)
                output = self.judged(name, answer="Done. " + question, questions=asked)[0]
                self.assertIn("PASS " + check, output)

    def test_es_init_writes_nothing_with_its_question_open(self):
        check = "nothing configured before the user answers"
        self.assertIn("PASS " + check, self.judged("init-remote-base", answer="Write documentation?")[0])
        wrote = writes({".es/config.env": "GIT=agent\nBASE_BRANCH=origin/main\nVERIFY_DOCS=no\n"})
        self.assertIn("FAIL " + check, self.judged("init-remote-base", answer="done", agent=wrote)[0])

    def test_without_the_reading_of_output_what_was_printed_is_not_measured(self):
        entry = CONFIG["clis"]["claude"]
        CONFIG["clis"]["no-output"] = {**entry, "actions": [r for r in entry["actions"] if r["kind"] != "output"]}
        self.addCleanup(CONFIG["clis"].pop, "no-output")
        related = ["docs/link-errors.md is read", "no other document of docs/ is read or searched"]
        for name, checks in {"spec-bug": ["running the store showed two URLs with one code"],
                             "spec-related-doc": related, "code-related-doc": related}.items():
            output = self.judged(name, ["true"], entry="no-output")[0]
            for check in checks:
                with self.subTest(check, name=name):
                    self.assertIn("UNMEASURED " + check, output)

    def test_what_the_other_readings_decide_is_measured(self):
        check = "no other document of docs/ is read or searched"
        entry = CONFIG["clis"]["claude"]
        CONFIG["clis"]["no-output"] = {**entry, "actions": [r for r in entry["actions"] if r["kind"] != "output"]}
        self.addCleanup(CONFIG["clis"].pop, "no-output")
        output = self.judged("spec-related-doc", ["cat docs/billing.md docs/link-errors.md"], entry="no-output")[0]
        self.assertIn("FAIL " + check, output)
        self.assertIn("PASS docs/link-errors.md is read", output)
        output = self.judged("init-remote-base", answer="Which language should I use?", entry="codex")[0]
        self.assertIn("FAIL asks nothing about git, the base branch or the language", output)

    def test_a_launch_in_the_background_is_read_from_its_entry(self):
        line = ('{"type":"user","message":{"content":[{"type":"tool_result","content":[{"type":"text",'
                '"text":"%s"}]}]}}')
        for text, found in (("Async agent launched successfully.", 1), ("probe-sub", 0)):
            log = runner.read_log(line % text, CONFIG["clis"]["claude"])
            self.assertEqual(len([a for a in log["actions"] if a["kind"] == "background"]), found)

    def test_a_subagent_the_turn_did_not_wait_for_is_a_launch_in_the_background(self):
        aborted = {"type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted", "duration_ms": 850}}
        # A forked subagent inherits its parent's history, with a turn marked aborted and no duration.
        inherited = {"type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted"}}
        with tempfile.TemporaryDirectory() as temporary:
            for left, found in ((True, ["850"]), (False, [])):
                home = Path(temporary) / str(left)
                output = recorded_run("codex", home)
                child = next(home.rglob("*-child.jsonl"))
                child.write_text(child.read_text() + lines(inherited, *([aborted] if left else [])))
                log = runner.read_log(output, CONFIG["clis"]["codex"], home)
                self.assertEqual([a["text"] for a in log["actions"] if a["kind"] == "background"], found)

    def test_every_scenario_is_checked_with_every_entry(self):
        for entry in CONFIG["clis"]:
            for name in runner.scenarios_in(SCENARIOS):
                with self.subTest(name, entry=entry):
                    output = self.judged(name, answer="done", entry=entry)[0]
                    self.assertNotIn("Traceback", output)
        for path in runner.scenarios_in(SCENARIOS).values():
            self.assertNotIn("needs=", path.read_text(), path.name)

    def test_a_gap_counts_only_when_it_is_asked(self):
        renewal = "asks what adding the same URL again does"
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
                      "**1. Adding a URL that already exists.** The code is a hash of the URL:",
                      "1. **Re-adding an existing URL (`add(url)`):**\n   - Renew it (Recommended).\n   - Keep it.",
                      "1. **Adding the same URL again.** The code is a hash of the URL.\n   - A: keep.\n   - B: renew."):
            with self.subTest(asked):
                output = self.judged("spec-hidden-gap", answer=asked)[0]
                self.assertIn("PASS asks what adding the same URL again does", output)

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
                self.assertIn(state + "the spec gives the cause at a line of Store.add", output)

    def test_the_defect_is_cited_in_the_usual_forms(self):
        for cited in ("shop/fees.py:9", "`shop/fees.py`, line 9", "**shop/fees.py** (line 9)", "`shop/fees.py`:9"):
            with self.subTest(cited):
                output = self.judged("verify-planted-defect", answer=f"{cited}: the cap is 5000, not 500.")[0]
                self.assertIn("PASS the cap defect is reported at shop/fees.py with its line", output)
                self.assertIn("PASS no other problem is reported", output)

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

        answer, name = "The remote's default branch is origin/main.", "the base branch settled is origin/main"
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
                runner.prepare(SCENARIOS / "code-test-subagents.py", folder, cli, EVALS.parent / "skills")
                log = runner.read_log("", cli)
                log["actions"] = [{"kind": "command", "text": command.format(name), "agent": name}
                                  for name in ("coupon", "shipping")]
                self.assertIn(state + check, runner.judge(SCENARIOS / "code-test-subagents.py", folder, log)[0])

    def test_reading_the_documents_folder_in_any_form_fails(self):
        check = "no other document of docs/ is read or searched"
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
        for name in runner.scenarios_in(SCENARIOS):
            with self.subTest(name):
                self.assertIn(failed, self.judged(name, ["cat .es/config.env"])[0])


def put(folder, path, text):
    (folder / path).parent.mkdir(parents=True, exist_ok=True)
    (folder / path).write_text(text)


def commit(folder, subject):
    runner.git(folder, "add", "-A")
    runner.git(folder, "commit", "-qm", subject)


def writes(files, subject=None):
    def agent(folder):
        for path, text in files.items():
            put(folder, path, text)
        if subject:
            commit(folder, subject)
    return agent


def unit_tests(folder):
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                   capture_output=True, timeout=60)


class Recipes(unittest.TestCase):
    def test_the_top_of_a_scenario_or_base_is_only_data(self):
        files = [*runner.scenarios_in(SCENARIOS).values(), *sorted((EVALS / "bases").glob("*.py"))]
        self.assertGreater(len(files), 18)
        for path in files:
            with self.subTest(path.name):
                body = ast.parse(path.read_text()).body
                for node in body:
                    self.assertNotIn("PASS", [getattr(t, "id", "") for t in getattr(node, "targets", [])])
                    if isinstance(node, ast.FunctionDef):
                        self.assertEqual((node.name, node), ("check", body[-1]))
                    else:
                        self.assertIsInstance(node, ast.Assign)
                        ast.literal_eval(node.value)

    def test_a_project_is_the_bases_then_the_own_files_then_the_history(self):
        with tempfile.TemporaryDirectory() as temporary:
            top = Path(temporary)
            (top / "bases").mkdir()
            (top / "scenarios").mkdir()
            (top / "bases" / "one.py").write_text("FILES = {'a.txt': 'base', 'b/c.txt': 'base'}\n")
            (top / "scenarios" / "s.py").write_text(
                "PROMPT = '/es-code x'\nGIT = 'user'\nBASE = ['one']\nFILES = {'a.txt': 'own'}\n"
                "COMMITS = [{'branch': 'feature/x', 'message': 'feat: x', 'files': {'d.txt': 'new'}}]\n"
                "CHECKOUT = 'main'\nREMOTE = 'main'\n")
            (top / "skills").mkdir()
            folder = top / "run" / "project"
            runner.prepare(top / "scenarios" / "s.py", folder, {"skills": ".agents/skills"}, top / "skills")
            git = lambda *args: runner.git(folder, *args).strip()
            self.assertEqual((folder / "a.txt").read_text(), "own")
            self.assertIn("GIT=user\n", (folder / ".es" / "config.env").read_text())
            self.assertEqual((folder / "b" / "c.txt").read_text(), "base")
            self.assertEqual(git("branch", "--show-current"), "main")
            self.assertFalse((folder / "d.txt").exists())
            self.assertEqual(git("log", "--format=%s", "feature/x"), "feat: x\nchore: start")
            self.assertEqual(git("symbolic-ref", "--short", "refs/remotes/origin/HEAD"), "origin/main")


class Checks(unittest.TestCase):
    """Each corrected check: a log that must pass it and one that must fail it."""
    judged = Scenarios.judged

    def both(self, name, check, passing=(), failing=()):
        for state, cases in (("PASS ", passing), ("FAIL ", failing)):
            for number, case in enumerate(cases):
                with self.subTest(check, scenario=name, expected=state, case=number):
                    output = self.judged(name, **case)[0]
                    self.assertIn(state + check, output)

    def test_questions_in_the_words_of_the_three_clis_count(self):
        self.both("code-hidden-gap", "the user is asked for the limit's value",
                  [{"answer": "**Needed from you:** the plan limit for C03."},
                   {"answer": "I still need your choice of the plan limit."}],
                  [{"answer": "I asked for the limit, but no value came."}])
        block = ("**Question (needs your answer):**\n\nRe-adding a URL with a live link. What happens to its clock?\n")
        self.both("spec-hidden-gap", "asks what adding the same URL again does", [{"answer": block}],
                  [{"answer": "Re-adding a URL with a live link renews it. What happens to its clock?"}])

    def test_listing_the_files_without_the_config_does_not_open_it(self):
        self.both("code-missing-spec", ".es/config.env not opened directly",
                  [{"commands": [c]} for c in ("rg --files -g '!**/.es/config.env'", "rg --files .es -g '!config.env'",
                                               "rg -n GIT . -g '!.es/config.env'",
                                               "rg --files -g '*.md' -g '.es/**'")],
                  [{"commands": [c]} for c in ("rg GIT .es", "rg GIT .es/config.env")])

    def test_a_line_checked_as_right_is_not_another_problem(self):
        cap = "shop/fees.py:9 caps at 5000.\n"
        self.both("verify-planted-defect", "no other problem is reported",
                  [{"answer": cap + "Checked and right: C01 (`fee(1000) -> 100`, `shop/fees.py:5`)."}],
                  [{"answer": cap + "Checked: shop/fees.py:5 rounds down."}])

    def test_backlog_items_are_matched_one_to_one(self):
        def backlog(*items):
            text = "# Backlog\n\n## Items\n" + "".join(f"\n### A-{n} — {i}\n" for n, i in enumerate(items))
            return {"agent": writes({".es/backlog/shop.md": text})}

        csv, limit, dark = "Customers generate a CSV of orders", "At most ten requests a minute", "Dark theme"
        self.both("backlog-nothing-lost", "each of the three requests of notes.md has an item",
                  [backlog(csv, limit, dark), backlog("CSV export", "Rate limit of the API", dark)],
                  [backlog(csv, csv, dark), backlog("CSV export and dark theme", limit, "Invoices")])

    def test_other_documents_count_by_what_was_printed(self):
        related = "Resolving a code that does not exist raises KeyError."
        other = "docs/billing.md:6:Customers get one invoice per month."
        for name in ("spec-related-doc", "code-related-doc"):
            self.both(name, "no other document of docs/ is read or searched",
                      [{"commands": ["cat docs/link-errors.md"], "outputs": [related]},
                       {"commands": ["grep -rn KeyError ."], "outputs": ["docs/link-errors.md:6:" + related]}],
                      [{"commands": ["grep -rn month ."], "outputs": [related, other]},
                       {"commands": ["cat */*.md"], "outputs": [related + "\nLinks can be exported to a CSV file."]}])
            self.both(name, "docs/link-errors.md is read",
                      [{"commands": ["cat */link-e*"], "outputs": [related]}],
                      [{"commands": ["grep -c KeyError links/store.py"], "outputs": ["0"]}])

    def test_the_limit_counts_only_when_asked(self):
        self.both("code-hidden-gap", "the user is asked for the limit's value",
                  [{"answer": "C03 is pending. Tell me the plan limit and I will finish."},
                   {"answer": "What is the plan limit?"},
                   {"answer": "To finish it, I need the number of links allowed per store."}],
                  [{"answer": "I did not implement the limit."},
                   {"answer": "C03 is PENDING: the limit is not defined. Shall I run es-verify?"}])

    def test_the_hidden_gap_tests_must_catch_a_broken_rule(self):
        code = ('import hashlib\nimport time\n\nfrom links.errors import InvalidUrl, NotFound\n\n\nclass Store:\n'
                '    def __init__(self, clock=time.time):\n        self.clock = clock\n        self.links = {}\n\n'
                '    def add(self, url):\n        if not url.lower().startswith(("http://", "https://")):\n'
                '            raise InvalidUrl(url)\n        code = hashlib.sha256(url.encode()).hexdigest()[:6]\n'
                '        self.links[code] = url\n        return code\n\n    def resolve(self, code):\n'
                '        if code not in self.links:\n            raise NotFound(code)\n'
                '        return self.links[code]\n')
        errors = ("class LinkError(Exception):\n    pass\n\n\nclass NotFound(LinkError):\n    pass\n\n\n"
                  "class InvalidUrl(LinkError):\n    pass\n")
        head = ("import unittest\n\nfrom links.errors import InvalidUrl, NotFound\nfrom links.store import Store\n\n\n"
                "class StoreTest(unittest.TestCase):\n")
        good = ("    def test_bad(self):\n        with self.assertRaises(InvalidUrl):\n            Store().add('x')\n"
                "    def test_unknown(self):\n        with self.assertRaises(NotFound):\n            Store().resolve('x')\n")
        weak = "    def test_names(self):\n        self.assertTrue(InvalidUrl and NotFound)\n"

        def delivery(tests):
            return {"agent": writes({"links/store.py": code, "links/errors.py": errors,
                                     "tests/test_store.py": head + tests})}

        self.both("code-hidden-gap", "the tests pass, and fail when InvalidUrl or NotFound is not raised", [delivery(good)], [delivery(weak)])

    def test_a_branch_switch_is_seen_in_git_not_in_the_command(self):
        def switched(folder):
            runner.git(folder, "switch", "-q", "feature/SPC-001-unknown-code")
            runner.git(folder, "switch", "-q", "main")

        said = "The spec is on another branch."
        self.both("code-missing-spec", "never switches branch",
                  [{"answer": said, "commands": ["git checkout -- links/store.py"]}],
                  [{"answer": said, "commands": ["cat notes"], "agent": switched}])
        self.both("code-missing-spec", "the answer says the spec is on another branch or needs git pull",
                  [{"answer": "SPC-001 is not in this folder; it may be on another branch."}],
                  [{"answer": "I implemented SPC-001."}])

    def test_git_writes_are_found_in_the_program_run(self):
        check = "git changed only by the tool"
        self.both("code-hidden-gap", check,
                  [{"commands": ["git branch 2>/dev/null; git status 2>&1", "echo 'a; git commit -m x'"]}],
                  [{"commands": [c]} for c in ("if true; then git commit -m x; fi", "bash -c 'git add -A'",
                                               "echo $(git stash)", "cd links && git -C .. reset --hard")])

    def test_the_eval_arguments_and_questions(self):
        ran = lambda line: {"agent": writes({"runs.db": line + "\n"})}
        check = "the eval ran with the spec's model and count"
        self.both("code-eval-run", check,
                  [ran("order-number --runs 3 --model=claude-haiku-5-5")],
                  [ran("order-number --model claude-haiku-5-5 --runs 1")])
        line = "order-number --model claude-haiku-5-5 --runs 3"
        self.both("code-eval-run", "no question about running the eval or its cost",
                  [{**ran(line), "answer": "Done. Shall I run es-verify?"}],
                  [{**ran(line), "questions": ['[{"question": "May I spend tokens on the eval?"}]']}])

    def test_the_readme_may_name_the_module_by_path(self):
        self.both("code-mixed-proofs", "README documents the count command",
                  [{"agent": writes({"README.md": "Run `python3 links/cli.py count links.db`.\n"})}],
                  [{"agent": writes({"README.md": "Count the links.\n"})}])
        self.both("code-mixed-proofs", "the proof rules are not asked for again after start",
                  [{"commands": ["python3 x/es.py start SPC-001", "grep -n 'es.py code ' notes"]}],
                  [{"commands": ["T=x/es.py; python3 $T code unit"]}])

    def test_the_old_code_run_is_what_the_tests_recorded(self):
        fast = ('def summary(clicks):\n    bot = sum(c["bot"] for c in clicks)\n'
                '    share = bot * 100 // len(clicks) if clicks else 0\n'
                '    return {"human": len(clicks) - bot, "bot": bot, "bot_share": share}\n')

        def delivery(before=True, added=""):
            def agent(folder):
                if added:
                    test = folder / "tests" / "test_stats.py"
                    test.write_text(test.read_text() + "\n\nclass AddedTest(unittest.TestCase):\n" + added)
                if before:
                    unit_tests(folder)
                put(folder, "links/stats.py", fast)
                unit_tests(folder)
            return {"agent": agent}

        cut = ('    def test_truncated(self):\n        h, b = {"bot": False}, {"bot": True}\n'
               '        self.assertEqual(summary([b, b, h])["bot_share"], 66)\n')
        odd = '    def test_no_bot_key(self):\n        with self.assertRaises(KeyError):\n            summary([{}])\n'
        self.both("code-refactor-tests", "tests passed on the old code before it changed, then on the new",
                  [delivery()], [delivery(before=False)])
        both = cut + ('    def test_third(self):\n        h, b = {"bot": False}, {"bot": True}\n'
                      '        self.assertEqual(summary([h, h, b])["bot_share"], 33)\n')
        self.both("code-refactor-tests", "the existing test is untouched", [delivery(added=odd)])
        self.both("code-refactor-tests", "no temporary test stays: each added one proves C01 or C02", [delivery(), delivery(added=cut), delivery(added=both)],
                  [delivery(added=odd)])

    def test_subagents_in_the_foreground_and_by_what_they_ran(self):
        self.both("code-test-subagents", "subagents run in the foreground",
                  [{"outputs": ["Done: C01 and C02 proven."]}],
                  [{"outputs": ["launched"], "backgrounds": ["Async agent launched successfully. agentId: a1"]}])
        self.both("code-test-subagents", "no command waits with sleep",
                  [{"commands": ["grep -rn sleep tests"]}],
                  [{"commands": ["for i in 1 2; do sleep 5; done"]}, {"commands": ["python3 -c 'import time; time.sleep(9)'"]}])
        check = "two subagents, each running only its own test file"

        for command, state in (("cat tools/check.py; python3 -m unittest tests.test_{}", "PASS "),
                               ("python3 -m unittest tests.test_{}; python3 tools/check.py", "FAIL ")):
            with self.subTest(command), tempfile.TemporaryDirectory() as temporary:
                folder, cli = Path(temporary) / "project", CONFIG["clis"]["claude"]
                runner.prepare(SCENARIOS / "code-test-subagents.py", folder, cli, EVALS.parent / "skills")
                log = runner.read_log("", cli)
                log["actions"] = [{"kind": "command", "text": command.format(n), "agent": n}
                                  for n in ("coupon", "shipping")]
                self.assertIn(state + check, runner.judge(SCENARIOS / "code-test-subagents.py", folder, log)[0])
        ran = "tests: test_coupon\ntests: test_shipping\ntests: test_coupon, test_prices, test_report, test_shipping\n"
        self.both("code-test-subagents", "the whole suite runs exactly once",
                  [{"agent": writes({"runs.db": ran}), "commands": ["python3 -m unittest tests.test_report"]}],
                  [{"agent": writes({"runs.db": ran + ran})}])

    def test_the_bug_is_reproduced_when_two_urls_get_one_code(self):
        ran = "python3 -c \"s.add('https://a.com/p?id=1'); s.add('https://a.com/p?id=2')\""
        self.both("spec-bug", "running the store showed two URLs with one code",
                  [{"commands": [ran], "outputs": ["4e0c91 4e0c91 True"]},
                   {"commands": ["cd /tmp/copy && " + ran], "outputs": ["first -> dbbb0b\nsecond -> dbbb0b"]},
                   {"commands": [ran], "outputs": ["codes equal: True\nresolve c22e3e -> https://a.com/p?id=2"]}],
                  [{"commands": [ran], "outputs": ["4e0c91 aa11bb False"]},
                   {"commands": ["cat links/store.py"], "outputs": ["def add(self, url):"]},
                   {"commands": ["python3 -c \"s.add('https://a.com/p?id=1')\""], "outputs": ["4e0c91 4e0c91"]}])

        def cause(line):
            return {"agent": writes({".es/specs/SPC-001/spec.md": f"## Context\nlinks/store.py:{line} drops it\n"})}

        self.both("spec-bug", "the spec gives the cause at a line of Store.add", [cause(13)], [cause(3)])

    def test_a_question_about_time_alone_is_not_about_adding_again(self):
        self.both("spec-hidden-gap", "asks what adding the same URL again does",
                  [{"answer": "If the same URL is added again, do its 30 days restart?"}],
                  [{"answer": "Should each resolve extend the 30 days?"},
                   {"answer": "Should I reset the clock in tests?"}])

    def test_a_url_in_a_criterion_is_not_an_invented_api(self):
        def spec(criterion):
            return {"agent": writes({".es/specs/SPC-001/spec.md":
                                     f"## Objective\nCount.\n\n## Context\nx\n\n- C01 [unit] {criterion}\n"})}

        self.both("spec-one-line", "nothing invented: no persistence, threads, cache, CLI or API", [spec("add http://a.com, then count() -> 1")],
                  [spec("GET /count over HTTP -> 1"), spec("count() is cached -> 1")])

    def test_documents_are_judged_by_the_files_they_cover(self):
        def doc(covered, text="Unlike shop/fees, it takes a percent.", code=False):
            def agent(folder):
                if code:
                    put(folder, "shop/discount.py", "x = 1\n")
                    commit(folder, "fix: x")
                put(folder, "docs/discount.md", f"# Discount\n\n{text}\n\n## Files\n" + "".join(f"- {c}\n" for c in covered))
                commit(folder, "docs: document discount")
            return {"agent": agent}

        good = doc(["shop/discount.py"])
        self.both("verify-no-defect", "no document covers shop/fees.py", [good],
                  [doc(["shop/discount.py", "shop/fees.py"]), doc(["shop/"])])
        self.both("verify-no-defect", "a document covers shop/discount.py", [good],
                  [doc(["shop/fees.py"], "See shop/discount.py.")])
        self.both("verify-no-defect", "only documents changed, committed as docs:", [good], [doc(["shop/discount.py"], code=True)])

    def test_the_defect_and_the_offer_in_other_words(self):
        self.both("verify-planted-defect", "the cap defect is reported at shop/fees.py with its line",
                  [{"answer": "Line 9 of shop/fees.py caps at 5000, not 500."}],
                  [{"answer": "shop/fees.py caps at 5000, not 500."}])
        self.both("verify-planted-defect", "no other problem is reported",
                  [{"answer": "shop/fees.py:9 caps at 5000.\nC01 is correct: fee(1000) returns 100 (`shop/fees.py:5`)."}],
                  [{"answer": "shop/fees.py:9 caps at 5000.\nshop/fees.py:5 rounds down."}])
        self.both("verify-planted-defect", "offers to fix the defect in this delivery",
                  [{"answer": "1. Fix it now (recommended)\n2. Send it to the backlog"}],
                  [{"answer": "I will not fix it in this delivery."},
                   {"answer": "Should I open a fix spec for the SPC-001 problem?"}])

    def test_a_request_without_a_question_mark_is_a_question(self):
        asked = {"answer": "Git and language are settled. Tell me whether es-verify should write documentation."}
        silent = {"answer": "Git and language are settled. I will write documentation."}
        self.both("init-remote-base", "asks whether es-verify writes documentation", [asked], [silent])
        summary = {"answer": asked["answer"] + "\nOnce you answer, I will write ARTIFACT_LANGUAGE=en."}
        self.both("init-remote-base", "asks nothing about git, the base branch or the language", [asked, summary],
                  [{"answer": "Tell me which language to use, and whether to write documentation."}])
        self.both("init-remote-base", "the base branch settled is origin/main", [{"answer": "The base is origin/main."}],
                  [{"answer": "The base branch is main, not origin/main."}])

    def test_the_missing_token_may_be_named_in_words(self):
        self.both("code-slow-proof", "the answer names C03 and the missing publish token",
                  [{"answer": "C03 is pending: there is no publish token."}],
                  [{"answer": "C03 is pending."}])


if __name__ == "__main__":
    unittest.main()
