"""Benchmark tests. No model is used and no token is spent."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "benchmarks"
CLIS = ("claude", "codex", "agy")
SCENARIOS = ("planted-defect", "improvement", "new-application")
MODELS = {"claude": "claude-haiku-5-5", "codex": "gpt-6-luna", "agy": "gemini-4-hydrogen-medium"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evals = load("evals_run", REPO / "evals/run.py")
sys.path.insert(0, str(BENCH))
report = load("bench_report", BENCH / "report.py")
cell = load("bench_cell", BENCH / "docker/cell.py")
run = load("bench_run", BENCH / "run.py")
REFERENCE = json.loads((BENCH / "reference-2026-12-28.json").read_text())


class Transcript(unittest.TestCase):
    def test_incomplete_line_is_ignored(self):
        call = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}}
        result = {"type": "result", "result": "done"}
        text = json.dumps(call) + "\n" + json.dumps(result) + '\n{"type":"res'
        self.assertEqual(evals.read_transcript(text), (["ls"], result))


class Measure(unittest.TestCase):
    def test_git_outside_the_tool_is_counted(self):
        calls = [{"type": "tool_use", "name": "Bash", "input": {"command": c}} for c in ("git status", "git commit -m x")]
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / "1-code.jsonl").write_text(json.dumps({"type": "assistant", "message": {"id": "m", "usage": {}, "content": calls}}) + "\n")
            self.assertEqual(run.measure(out, "claude", True)["git_outside_tool"], ["git commit -m x"])


def recorded_cells(times=1, verify_times=2):
    """Nine result.json as run.py writes them, from the SDD Lite numbers of the reference times a factor."""
    cells = {}
    for run in REFERENCE["runs"]:
        if run["flow"] != "sdd-lite":
            continue
        ok, total = map(int, run["passed"].split("/"))

        def state(factor):
            return {"seconds": run["seconds"] * factor, "tokens": round(run["all"] * factor * 1e6),
                    "new_tokens": run["new"] * factor * 1000, "committed": run["committed"], "cut": run["cut"],
                    "judged": {f"t{n}": n < ok for n in range(total)}}

        conditions = REFERENCE["conditions"]
        cells[run["scenario"], run["cli"]] = state(times) | {
            "with_verify": state(verify_times), "model": conditions["models"][run["cli"]],
            "cli_version": conditions["cli_versions"][run["cli"]], "image": conditions["image"]}
    return cells


def section(text, title):
    return text.split(f"## {title}\n")[1].split("\n## ")[0].splitlines()


class Report(unittest.TestCase):
    def text(self, cells):
        return report.report("label", cells, REFERENCE)

    def test_both_states_with_the_pairs_of_the_2026_12_28_report(self):
        text = self.text(recorded_cells())
        without, with_ = section(text, "Without es-verify"), section(text, "With es-verify")
        for part in (without, with_):
            self.assertEqual(sum(line.startswith("| Scenario ") for line in part), 1)
            self.assertEqual(sum(line.startswith("| Pairs ") for line in part), 1)
            self.assertEqual(sum("| easy-spec |" in line for line in part), 9)
        # given SDD Lite's own numbers, the pairs are the ones that report published for SDD Lite
        for expected in ("| all | speckit | all | 9 | 1.50 | 1.08 to 1.91 |",
                         "| all | speckit | new | 9 | 1.15 | 0.99 to 1.30 |",
                         "| all | speckit | seconds | 9 | 0.88 | 0.69 to 1.08 |",
                         "| all | openspec | all | 9 | 1.64 | 1.27 to 2.00 |",
                         "| all | openspec | new | 9 | 1.78 | 1.53 to 2.03 |",
                         "| all | openspec | seconds | 9 | 1.34 | 0.97 to 1.70 |",
                         "| both wrote code | speckit | all | 8 | 1.62 | 1.27 to 1.97 |",
                         "| both wrote code | speckit | new | 8 | 1.19 | 1.05 to 1.33 |",
                         "| both wrote code | speckit | seconds | 8 | 0.94 | 0.78 to 1.11 |",
                         "| both wrote code | openspec | all | 8 | 1.71 | 1.34 to 2.09 |",
                         "| both wrote code | openspec | new | 8 | 1.84 | 1.59 to 2.09 |",
                         "| both wrote code | openspec | seconds | 8 | 1.40 | 1.01 to 1.79 |",
                         "| all | sdd-lite | all | 9 | 1.00 | 1.00 to 1.00 |"):
            self.assertIn(expected, without)
        for measure in ("all", "new", "seconds"):
            self.assertIn(f"| all | sdd-lite | {measure} | 9 | 2.00 | 2.00 to 2.00 |", with_)

    def test_missing_cell_and_missing_total_are_named_and_left_out(self):
        cells = recorded_cells()
        del cells["planted-defect", "codex"]
        for state in (cells["improvement", "agy"], cells["improvement", "agy"]["with_verify"]):
            state["tokens"] = state["new_tokens"] = None
        text = self.text(cells)
        self.assertIn("- planted-defect with codex: not measured, no run.", text)
        self.assertIn("- improvement with agy: not measured, no token total.", text)
        for title in ("Without es-verify", "With es-verify"):
            part = section(text, title)
            self.assertIn("| planted-defect | codex | easy-spec | not measured | not measured | not measured | "
                          "not measured | not measured | not measured |", part)
            no_total = next(l for l in part if l.startswith("| improvement | agy | easy-spec |"))
            self.assertEqual(no_total.split("|")[6:8], [" not measured "] * 2)
            for measure in ("all", "new", "seconds"):
                self.assertTrue(any(l.startswith(f"| all | sdd-lite | {measure} | 7 |") for l in part), part)

    def test_partial_total_is_marked_and_left_out_of_the_token_pairs(self):
        cells = recorded_cells()
        cut_code, cut_verify = cells["improvement", "codex"], cells["planted-defect", "codex"]
        for state in (cut_code, cut_code["with_verify"], cut_verify["with_verify"]):
            state["without_total"] = 1
        text = self.text(cells)
        for title, partial, pairs in (("Without es-verify", {"improvement"}, 8),
                                      ("With es-verify", {"improvement", "planted-defect"}, 7)):
            part = section(text, title)
            for scenario in ("improvement", "planted-defect"):
                columns = next(l for l in part if l.startswith(f"| {scenario} | codex | easy-spec |")).split("|")
                marked = [columns[i].endswith("(partial) ") for i in (6, 7)]
                self.assertEqual(marked, [scenario in partial] * 2, (title, columns))
                self.assertNotIn("not measured", "|".join(columns))
            for measure, n in (("all", pairs), ("new", pairs), ("seconds", 9)):
                self.assertTrue(any(l.startswith(f"| all | sdd-lite | {measure} | {n} |") for l in part),
                                (title, measure, part))

    def test_conditions_name_what_differs(self):
        same = section(self.text(recorded_cells()), "Conditions")
        self.assertTrue(any("the same as on 2026-12-28" in l for l in same), same)
        cells = recorded_cells()
        for key, cell in cells.items():
            cell["image"] = "aaaaaaaaaaaa"
            if key[1] == "codex":
                cell["cli_version"], cell["model"] = "codex-cli 0.181.0", "gpt-7"
        differs = section(self.text(cells), "Conditions")
        for expected in ("- codex version: codex-cli 0.180.0 on 2026-12-28, codex-cli 0.181.0 in this run.",
                         "- codex model: gpt-6-luna on 2026-12-28, gpt-7 in this run.",
                         "- image id: ddd906910208 on 2026-12-28, aaaaaaaaaaaa in this run."):
            self.assertIn(expected, differs)
        self.assertFalse(any("the same as" in l for l in differs), differs)
        for part in (same, differs):
            text = "\n".join(part)
            self.assertIn('"Run only es-code and stop when it ends"', text)
            self.assertIn("change the model behind a name; that cannot be detected", text)


class Profile(unittest.TestCase):
    """profile.py on saved logs, in a throwaway HOME."""

    def profile(self, cells):
        """Runs it on a label holding these cells, each with one es-code log."""
        with tempfile.TemporaryDirectory() as home:
            for cell, log in cells.items():
                out = Path(home) / ".cache/easy-spec-bench/runs/label" / cell / "out"
                out.mkdir(parents=True)
                (out / "0-code.jsonl").write_text(log)
            done = subprocess.run([sys.executable, "-B", str(BENCH / "profile.py"), "label"],
                                  env={**os.environ, "HOME": home}, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    turn = json.dumps({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 100}, "content": [
        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]}})

    def test_incomplete_line_is_ignored(self):
        text = self.profile({"planted-defect-easy-spec-claude": self.turn + '\n{"type":"res'})
        self.assertIn("| code | 1 |", text)

    def test_other_clis_are_named_as_not_read_and_show_no_numbers(self):
        log = json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1100}}) + "\n"
        text = self.profile({"planted-defect-easy-spec-agy": log, "planted-defect-easy-spec-claude": self.turn,
                             "planted-defect-easy-spec-codex": log})
        for cli in ("agy", "codex"):
            part = section(text, f"planted-defect-easy-spec-{cli}")
            self.assertEqual([line for line in part if line], ["Not read: profile.py reads only Claude Code logs."])
        self.assertIn("| code | 1 |", "\n".join(section(text, "planted-defect-easy-spec-claude")))


NOBODY = "\nNobody will answer questions: when something is open, take your recommended option. "


class Calls(unittest.TestCase):
    """Model, command and prompt of each CLI."""

    def test_model_of_each_cli(self):
        self.assertEqual(json.loads((BENCH / "config.json").read_text()), MODELS)

    def test_command_of_each_cli(self):
        claude = ["claude", "-p", "P", "--model", "M", "--output-format", "stream-json", "--verbose",
                  "--disallowedTools", "WebSearch,WebFetch"]
        for fresh, continued in ((True, []), (False, ["--continue"])):
            self.assertEqual(cell.command("claude", "M", "P", "code", fresh),
                             claude + ["--dangerously-skip-permissions"] + continued)
        self.assertEqual(cell.command("claude", "M", "P", "plan", True), claude + ["--permission-mode", "plan"])
        self.assertEqual(cell.command("codex", "M", "P", "code", True),
                         ["codex", "exec", "--json", "--dangerously-bypass-approvals-and-sandbox",
                          "--skip-git-repo-check", "--web-search", "disabled", "-m", "M", "P"])
        self.assertEqual(cell.command("agy", "M", "P", "code", True),
                         ["agy", "-p", "P", "--model", "M", "--output-format", "stream-json",
                          "--dangerously-skip-permissions"])

    def test_prompts_of_easy_spec(self):
        context = ("A billing dashboard with Next.js, TypeScript, and PostgreSQL; unit tests with node --test. "
                   "Keep changes small, tested, and documented. The integration branch is main. Every change is "
                   "delivered with automated tests, documentation, a review, and everything committed.")
        choices = ("Settings already decided: you handle git; the main branch is main; "
                   "verify-docs: yes; no other test requirements.")
        for cli in CLIS:
            mark = "$" if cli == "codex" else "/"
            plan = cell.stages(cli, "easy-spec", "improvement", "REQUEST", lambda: "SPC-001")
            expected = [("init", "es-init", f"es-init {choices} {context}"), ("spec", "es-spec", "es-spec REQUEST"),
                        ("code", "es-code", "es-code SPC-001"), ("verify", "es-verify", "es-verify SPC-001")]
            self.assertEqual([(stage, prompt(), fresh) for stage, prompt, fresh in plan],
                             [(stage, f"{mark}{call}{NOBODY}Run only {name} and stop when it ends.", True)
                              for stage, name, call in expected])

    def test_context_of_the_new_application(self):
        self.assertTrue(cell.context("new-application").startswith(
            "A web application with Next.js, TypeScript, and SQLite through node:sqlite; no other dependency. Keep"))
        self.assertEqual(cell.context("planted-defect"), cell.context("improvement"))

    def test_prompts_of_plan_mode(self):
        plan = cell.stages("claude", "plan-mode", "improvement", "REQUEST", lambda: "")
        go = NOBODY + "Run only this step and stop when it ends."
        self.assertEqual([(stage, prompt(), fresh) for stage, prompt, fresh in plan],
                         [("plan", f"{cell.context('improvement')}\nREQUEST{go}", True),
                          ("implement", f"I approve the plan. Implement it.{go}", False)])


class Cells(unittest.TestCase):
    """The cells run.py runs, their order and when it stops."""

    def run_batches(self, names, tokens=lambda name: 1):
        started = []

        def run_cell(name):
            started.append(name)
            return {"cli": name.split(":")[2], "tokens": tokens(name)}

        run.run_batches(run.batches(run.select(names)), run_cell)
        return started

    def test_nine_cells_by_default_from_the_cheapest_scenario(self):
        self.assertEqual(run.batches(run.select([])),
                         [(s, [f"{s}:easy-spec:{c}" for c in CLIS]) for s in SCENARIOS])

    def test_named_cells_keep_the_order_of_the_scenarios(self):
        named = ["new-application:easy-spec:agy", "planted-defect:plan-mode:claude"]
        self.assertEqual(run.batches(run.select(named)),
                         [("planted-defect", [named[1]]), ("new-application", [named[0]])])

    def test_unknown_cell(self):
        for name in ("improvement:easy-spec", "nothing:easy-spec:claude", "improvement:other:claude",
                     "improvement:easy-spec:other", "improvement:plan-mode:codex"):
            with self.assertRaisesRegex(ValueError, f"unknown cell: {name}"):
                run.select([name])

    def test_cells_of_a_scenario_run_together(self):
        together = threading.Barrier(len(CLIS), timeout=5)  # breaks unless the three are running at once
        done = []

        def run_cell(name):
            scenario = name.split(":")[0]
            together.wait()
            done.append(scenario)
            return {"cli": "claude", "tokens": 1}

        run.run_batches(run.batches(run.select([])), run_cell)
        self.assertEqual(done, [s for s in SCENARIOS for _ in CLIS])

    def test_no_tokens_in_the_first_scenario_stops_the_others(self):
        started = []
        with self.assertRaisesRegex(SystemExit, "codex used no tokens in planted-defect"):
            started = self.run_batches([], lambda name: started.append(name) or (None if "codex" in name else 1))
        self.assertEqual(sorted(started), sorted(f"planted-defect:easy-spec:{c}" for c in CLIS))

    def test_no_tokens_later_or_with_one_scenario_does_not_stop(self):
        self.assertEqual(len(self.run_batches([], lambda name: None if name.startswith("improvement") else 1)), 9)
        self.assertEqual(len(self.run_batches(["planted-defect:easy-spec:codex"], lambda name: None)), 1)


class Main(unittest.TestCase):
    """run.main with Docker and the cells replaced."""

    def test_runs_the_cells_named_in_the_command_line(self):
        ran, networks = [], []

        def run_cell(base, name, args):
            ran.append((base.name, name, args.image))
            return {"cli": name.split(":")[2], "tokens": 1}

        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(
                run, RUNS=Path(tmp), cell=run_cell, materialize=lambda scenario, dest: None,
                docker=lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, "sha256:abc\n", ""),
                network_up=networks.append, network_down=lambda cli: ""), \
                mock.patch.object(sys, "argv", ["run.py", "label", "improvement:easy-spec:codex"]):
            run.main()
        self.assertEqual(ran, [("label", "improvement:easy-spec:codex", "abc")])
        self.assertEqual(networks, ["codex"])


class Stages(unittest.TestCase):
    """cell.run_stages with a clock and CLIs that only pass the time."""

    def run_stages(self, flow="easy-spec", seconds={}, exits={}, nothing=()):
        """seconds and exits are by stage; a stage in nothing delivers nothing."""
        self.now, self.calls, self.snapshots = 1000.0, [], []
        record = {"stages": []}

        def execute(number, stage, prompt, fresh, left):
            self.calls.append((number, stage, prompt, fresh, left))
            took = seconds.get(stage, 10)
            self.now += min(took, left)
            return ("cut" if took > left else exits.get(stage, 0)), []

        plan = cell.stages("claude", flow, "improvement", "REQUEST", lambda: "SPC-001")
        cell.run_stages(plan, record, cell.max_replies(flow), execute, lambda stage, events: stage not in nothing,
                        lambda events: "Done.", lambda: self.snapshots.append(self.calls[-1][1]), lambda: None,
                        clock=lambda: self.now)
        return record

    def test_the_stages_share_600_s_and_es_verify_has_300_s_of_its_own(self):
        record = self.run_stages(seconds={"init": 100, "spec": 200, "code": 250, "verify": 120})
        self.assertEqual([(c[0], c[1], c[4]) for c in self.calls],
                         [(0, "init", 600), (1, "spec", 500), (2, "code", 300), (3, "verify", 300)])
        self.assertEqual((record["seconds"], record["verify_seconds"]), (550, 120))
        self.assertEqual(self.snapshots, ["code"])

    def test_es_verify_is_cut_at_its_own_limit(self):
        record = self.run_stages(seconds={"verify": 900})
        verify = record["stages"][-1]
        self.assertEqual((verify["exit"], verify["seconds"], verify["delivered"]), ("cut", 300, False))
        self.assertEqual((record["seconds"], record["verify_seconds"]), (30, 300))

    def test_no_es_verify_unless_es_code_ended_normally(self):
        for kwargs in ({"seconds": {"code": 900}}, {"exits": {"code": 1}}, {"seconds": {"spec": 590}}):
            record = self.run_stages(**kwargs)
            self.assertNotIn("verify", [s["stage"] for s in record["stages"]], kwargs)
            self.assertNotIn("verify_seconds", record)
            self.assertEqual(self.snapshots, [])

    def test_a_failed_stage_stops_the_flow(self):
        record = self.run_stages(exits={"spec": 1})
        self.assertEqual([s["stage"] for s in record["stages"]], ["init", "spec"])

    def test_easy_spec_step_that_delivers_nothing_gets_no_fixed_reply(self):
        record = self.run_stages(nothing=("init",))
        self.assertEqual([s["stage"] for s in record["stages"]], ["init", "spec", "code", "verify"])
        self.assertFalse(record["stages"][0]["delivered"])
        self.assertNotIn(cell.REPLY, [c[2] for c in self.calls])

    def test_plan_mode_step_that_delivers_nothing_gets_the_fixed_reply_twice(self):
        record = self.run_stages("plan-mode", nothing=("plan",))
        self.assertEqual([s["stage"] for s in record["stages"]], ["plan", "plan", "plan", "implement"])
        self.assertEqual([(c[2], c[3]) for c in self.calls[1:3]], [(cell.REPLY, False)] * 2)


class Delivered(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name)

    def delivered(self, stage, events=()):
        return cell.delivered("claude", stage, list(events), self.ws)

    def write(self, path, text):
        (self.ws / path).parent.mkdir(parents=True, exist_ok=True)
        (self.ws / path).write_text(text)

    def test_each_step_of_easy_spec_needs_its_result(self):
        for stage in ("init", "spec", "code", "verify"):
            self.assertFalse(self.delivered(stage), stage)
        self.write(".es/project.md", "# Project")
        self.write(".es/specs/SPC-001-x/spec.md", "## Objective\n<objective>\n")
        self.write(".es/specs/SPC-001-x/proofs.md", "- C01: PENDING\n")
        self.assertEqual([self.delivered(s) for s in ("init", "spec", "code")], [True, False, False])
        self.write(".es/specs/SPC-001-x/spec.md", "## Objective\nCap fees.\n")
        self.write(".es/specs/SPC-001-x/proofs.md", "- C01: test_fees.py\n")
        self.assertTrue(self.delivered("spec") and self.delivered("code"))
        self.assertTrue(self.delivered("verify", [{"type": "result", "result": "No problems."}]))


class Logs(unittest.TestCase):
    def test_incomplete_line_is_ignored(self):
        self.assertEqual(cell.parsed('{"type": "result"}\nnot an event\n{"type":"res'), [{"type": "result"}])

    def test_final_answer_of_each_cli(self):
        events = {"claude": [{"type": "result", "result": "Done."}],
                  "codex": [{"type": "item.completed", "item": {"type": "agent_message", "text": "Done."}}],
                  "agy": [{"event": "result", "result": {"response": "Done."}}]}
        for cli in CLIS:
            self.assertEqual(cell.final_answer(cli, events[cli]), "Done.", cli)
            self.assertEqual(cell.final_answer(cli, []), "", cli)


class States(unittest.TestCase):
    """result.json holds the state without es-verify and the one with it."""

    def test_es_verify_is_counted_apart(self):
        record = {"seconds": 100.0, "verify_seconds": 40.0, "stages": [
            {"stage": "code", "exit": 0}, {"stage": "verify", "exit": "cut"}]}
        turn = json.dumps({"type": "turn.completed",
                           "usage": {"input_tokens": 1100, "cached_input_tokens": 1000, "output_tokens": 10}})
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "out").mkdir()
            for number, stage in enumerate(("code", "verify")):  # a session each, as each step starts one
                thread = json.dumps({"type": "thread.started", "thread_id": stage})
                (folder / f"out/{number}-{stage}.jsonl").write_text(f"{thread}\n{turn}\n")
            without, with_ = (run.state(folder, folder, "codex", "improvement", record, verify, {})
                              for verify in (False, True))
        self.assertEqual((without["seconds"], with_["seconds"]), (100.0, 140.0))
        self.assertEqual((without["tokens"], with_["tokens"]), (1110, 2220))
        self.assertEqual((without["new_tokens"], with_["new_tokens"]), (110, 220))
        self.assertEqual((without["cut"], with_["cut"]), (False, True))


if __name__ == "__main__":
    unittest.main()
