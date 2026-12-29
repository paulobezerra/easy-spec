"""Benchmark tests. No model is used and no token is spent."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "benchmarks"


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


if __name__ == "__main__":
    unittest.main()
