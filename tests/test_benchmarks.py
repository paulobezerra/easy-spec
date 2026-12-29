"""Benchmark tests. No model is used and no token is spent.

The dry runs start Docker containers and take minutes, so they run only when asked:
    BENCH_DRY=1 python3 -m unittest tests.test_benchmarks
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "benchmarks"
APPS = Path.home() / ".cache/sdd-lite-bench/apps"
CLIS = ("claude", "codex", "agy")
SCENARIOS = ("planted-defect", "improvement", "new-application")
MODELS = {"claude": "claude-haiku-5-5", "codex": "gpt-6-luna", "agy": "gemini-4-hydrogen-medium"}


# Asked for, they need Docker, the sdd-bench:014 image and the cached example apps, and fail without them.
DRY_RUNS = os.environ.get("BENCH_DRY") == "1"
SKIPPED = "starts Docker and takes minutes: set BENCH_DRY=1"


class DryRun:
    """run.py with the fake CLIs, in a throwaway HOME: no model, no network, the real cache untouched."""

    def __init__(self, cells=(), behaviour=None, options=()):
        self.tmp = tempfile.TemporaryDirectory()
        home = Path(self.tmp.name)
        (home / ".cache/sdd-lite-bench").mkdir(parents=True)
        (home / ".cache/sdd-lite-bench/apps").symlink_to(APPS)
        shutil.copytree(BENCH / "fake", home / "fake", symlinks=True)
        if behaviour:
            (home / "fake/behaviour.json").write_text(json.dumps(behaviour))
        env = {**os.environ, "HOME": str(home),
               "DOCKER_CONFIG": os.environ.get("DOCKER_CONFIG", str(Path.home() / ".docker"))}
        self.done = subprocess.run(
            [sys.executable, "-B", str(BENCH / "run.py"), "dry", *cells, "--fake", str(home / "fake"), *options],
            env=env, capture_output=True, text=True, timeout=1800)
        self.base = home / ".cache/easy-spec-bench/runs/dry"

    def cells(self):
        return sorted(p.name for p in self.base.iterdir() if p.is_dir())

    def result(self, scenario, cli, flow="easy-spec"):
        path = self.base / f"{scenario}-{flow}-{cli}/result.json"
        if not path.exists():
            raise AssertionError(f"no {path.name} for {scenario} {cli}: {self.done.stdout}{self.done.stderr}")
        return json.loads(path.read_text())

    def calls(self, scenario, cli, flow="easy-spec"):
        path = self.base / f"{scenario}-{flow}-{cli}/out/calls.log"
        return [json.loads(line) for line in path.read_text().splitlines()]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evals = load("evals_run", REPO / "evals/run.py")
sys.path.insert(0, str(BENCH))
report = load("bench_report", BENCH / "report.py")
REFERENCE = json.loads((BENCH / "reference-2026-12-28.json").read_text())


class Transcript(unittest.TestCase):
    def test_incomplete_line_is_ignored(self):
        call = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}}
        result = {"type": "result", "result": "done"}
        text = json.dumps(call) + "\n" + json.dumps(result) + '\n{"type":"res'
        self.assertEqual(evals.read_transcript(text), (["ls"], result))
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


def prompt(call):
    return call["argv"][-1] if call["cli"] == "codex" else call["argv"][call["argv"].index("-p") + 1]


@unittest.skipUnless(DRY_RUNS, SKIPPED)
class NineCells(unittest.TestCase):
    """One dry run with no cell named."""

    @classmethod
    def setUpClass(cls):
        cls.run_ = DryRun()
        cls.addClassCleanup(cls.run_.tmp.cleanup)

    def test_cells_models_commands_and_order(self):
        self.assertEqual(self.run_.done.returncode, 0, self.run_.done.stderr)
        self.assertEqual(self.run_.cells(), sorted(f"{s}-easy-spec-{c}" for s in SCENARIOS for c in CLIS))
        times = {}
        for scenario in SCENARIOS:
            for cli in CLIS:
                result, calls = self.run_.result(scenario, cli), self.run_.calls(scenario, cli)
                self.assertEqual(result["model"], MODELS[cli])
                self.assertEqual([s["stage"] for s in result["stages"]], ["init", "spec", "code", "verify"])
                self.assertEqual([c["stage"] for c in calls], ["init", "spec", "code", "verify"])
                folder = ".claude" if cli == "claude" else ".agents"
                mark = "$" if cli == "codex" else "/"
                for call, step in zip(calls, ("es-init", "es-spec", "es-code", "es-verify")):
                    argv = call["argv"]
                    if cli == "codex":
                        self.assertEqual(argv[0], "exec")
                        self.assertEqual(argv[argv.index("-m") + 1], MODELS[cli])
                    else:
                        self.assertEqual(argv[argv.index("--model") + 1], MODELS[cli])
                        self.assertIn("--dangerously-skip-permissions", argv)
                    self.assertIn(f"{folder}/skills/{step}/SKILL.md", call["skills"])
                    self.assertTrue(prompt(call).startswith(f"{mark}{step}"), prompt(call))
                    self.assertTrue(prompt(call).endswith(f"Run only {step} and stop when it ends."), prompt(call))
                times[scenario, cli] = [c["time"] for c in calls]
        for scenario in SCENARIOS:  # the three cells of a scenario overlap
            self.assertLess(max(times[scenario, c][0] for c in CLIS), min(times[scenario, c][-1] for c in CLIS))
        for before, after in zip(SCENARIOS, SCENARIOS[1:]):
            self.assertLess(max(times[before, c][-1] for c in CLIS), min(times[after, c][0] for c in CLIS))

    def test_verify_is_measured_apart(self):
        for scenario in SCENARIOS:
            for cli in CLIS:
                init = prompt(self.run_.calls(scenario, cli)[0])
                self.assertIn("verify-docs: yes", init)
                self.assertNotIn("verify-on-commit", init)
                without = self.run_.result(scenario, cli)
                with_ = without["with_verify"]
                self.assertEqual((without["tokens"], with_["tokens"]), (3330, 4440), cli)
                self.assertEqual((without["new_tokens"], with_["new_tokens"]), (330, 440), cli)
                steps = [s["seconds"] for s in without["stages"]]
                self.assertAlmostEqual(with_["seconds"], without["seconds"] + steps[3], delta=0.11)
                self.assertGreaterEqual(without["seconds"], sum(steps[:3]) - 0.2)
                # nothing of es-verify: between the steps there is far less than half of its time
                self.assertLess(without["seconds"], sum(steps[:3]) + steps[3] / 2)
                self.assertEqual((without["committed"], with_["committed"]), (True, False))
                if scenario != "new-application":  # its skeleton has no app to build
                    self.assertEqual((without["judged"]["builds"], with_["judged"]["builds"]), (True, False))


@unittest.skipUnless(DRY_RUNS, SKIPPED)
class OneScenario(unittest.TestCase):
    def dry(self, *args, **kwargs):
        run = DryRun(*args, **kwargs)
        self.addCleanup(run.tmp.cleanup)
        return run

    def test_step_that_delivers_nothing_gets_no_fixed_reply(self):
        run = self.dry(["planted-defect:easy-spec:claude"], {"claude": {"nothing": True}})
        stages = run.result("planted-defect", "claude")["stages"]
        self.assertEqual([s["stage"] for s in stages], ["init", "spec", "code", "verify"])
        self.assertFalse(stages[0]["delivered"])
        self.assertEqual(len(run.calls("planted-defect", "claude")), 4)

    def test_verify_is_cut_at_its_own_limit(self):
        run = self.dry(["planted-defect:easy-spec:agy"], {"agy": {"hang": "verify"}},
                       ["--limit", "120", "--verify-limit", "5"])
        result = run.result("planted-defect", "agy")
        verify = result["stages"][-1]
        self.assertEqual((verify["stage"], verify["exit"]), ("verify", "cut"))
        self.assertAlmostEqual(verify["seconds"], 5, delta=2)
        self.assertEqual((result["cut"], result["with_verify"]["cut"]), (False, True))

    def test_half_a_line_at_the_time_limit_is_recorded(self):
        run = self.dry(["planted-defect:easy-spec:claude"], {"claude": {"half": "code"}}, ["--limit", "8"])
        result = run.result("planted-defect", "claude")
        self.assertNotIn("error", result)
        self.assertEqual([(s["stage"], s["exit"]) for s in result["stages"]],
                         [("init", 0), ("spec", 0), ("code", "cut")])
        self.assertTrue(result["cut"])

    def test_no_tokens_in_the_first_scenario_stops_the_others(self):
        run = self.dry(["planted-defect:easy-spec:claude", "planted-defect:easy-spec:codex",
                        "improvement:easy-spec:codex", "new-application:easy-spec:codex"],
                       {"codex": {"no_tokens": True}})
        self.assertNotEqual(run.done.returncode, 0)
        self.assertEqual(run.cells(), ["planted-defect-easy-spec-claude", "planted-defect-easy-spec-codex"])
        self.assertIsNone(run.result("planted-defect", "codex")["tokens"])

    def test_plan_mode_has_its_two_stages(self):
        run = self.dry(["planted-defect:plan-mode:claude"])
        result = run.result("planted-defect", "claude", "plan-mode")
        self.assertEqual([s["stage"] for s in result["stages"]], ["plan", "implement"])
        self.assertEqual(result["model"], MODELS["claude"])
        for call in run.calls("planted-defect", "claude", "plan-mode"):
            self.assertEqual(call["argv"][call["argv"].index("--model") + 1], MODELS["claude"])


if __name__ == "__main__":
    unittest.main()
