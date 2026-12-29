"""Tests of benchmarks/texts.py. No model is used and no token is spent."""

import contextlib
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
BENCH = REPO / "benchmarks"
SKILLS = REPO / "skills"
PUBLISHED = SKILLS / "es-init/texts"
sys.path.insert(0, str(BENCH))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


texts = load("bench_texts", BENCH / "texts.py")
MOVED = sorted([*PUBLISHED.glob("spec/*.md"), *PUBLISHED.glob("order/*.md"), *PUBLISHED.glob("code/*.md"),
                PUBLISHED / "help/cleanup.md"])


def digest(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


class Build(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.before = digest(SKILLS)
        self.built = texts.build(Path(tmp.name) / "skills")

    def test_every_text_is_a_file_identical_to_the_published_one(self):
        self.assertEqual(len(MOVED), 7 + 5 + 9 + 1)
        for text in MOVED:
            name = text.relative_to(PUBLISHED)
            skill = "es-spec" if name.parts[0] == "spec" else "es-code"
            self.assertEqual((self.built / skill / "texts" / name).read_bytes(), text.read_bytes(), name)
        self.assertEqual(digest(SKILLS), self.before)

    def test_skill_files_name_the_files_of_each_type(self):
        spec = (self.built / "es-spec/SKILL.md").read_text()
        for name in ("new", "improvement", "bug", "refactor", "no-code", "general"):
            self.assertIn(f"- `{name}`: `texts/spec/{name}.md`", spec)
        self.assertIn("`texts/spec/base.md`", spec)
        self.assertIn("Proof types: api, command, general, integration, migration, prompt-eval, ui, unit.", spec)
        code = (self.built / "es-code/SKILL.md").read_text()
        for task, order in (("new", "new"), ("improvement", "new"), ("bug", "bug"), ("refactor", "refactor"),
                            ("no-code", "no-code"), ("general", "general")):
            self.assertIn(f"- `{task}`: `texts/order/{order}.md`", code)
        for name in ("api", "command", "general", "integration", "migration", "prompt-eval", "ui", "unit"):
            self.assertIn(f"- `[{name}]`: `texts/code/{name}.md`", code)
        self.assertIn("`texts/code/base.md` and `texts/help/cleanup.md`", code)
        for skill in (spec, code):
            for named in re.findall(r"`(texts/[\w/-]+\.md)`", skill):
                folder = "es-spec" if named.startswith("texts/spec/") else "es-code"
                self.assertTrue((self.built / folder / named).is_file(), named)


SPEC = """# SPC-001 — Cap late fees

## Objective
Cap the late fee.

## Context
None.

## Acceptance criteria
- C01 [unit] two invoices -> fee 100
- C02 [command] run nothing -> exit 0

## Tasks
- T01 [new] (C01, C02): cap the fee.

## Waves
1. T01
"""


class SameTool(unittest.TestCase):
    """The published tool and the files tool, on the same calls in two temporary git projects."""

    def project(self, root, tool):
        calls = []

        def es(*args):
            done = subprocess.run([sys.executable, "-B", str(tool), *args], cwd=root, capture_output=True, text=True)
            calls.append(done.stdout + done.stderr)
            return done

        def data(*args):
            done = es("--json", *args)
            return json.loads(done.stdout)

        def git(*args):
            return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout

        git("init", "-q", "-b", "main")
        git("config", "user.name", "t")
        git("config", "user.email", "t@localhost")
        es("config", "GIT=agent", "BASE_BRANCH=main", "VERIFY_DOCS=no", "ARTIFACT_LANGUAGE=en")
        es("new", "project")
        git("add", "-A")
        git("commit", "-qm", "chore: start")
        new = data("new", "spec", "--type", "new", "--title", "Cap late fees")
        (root / new["file"]).write_text(SPEC)
        commit = data("commit", "--type", "docs", "--id", new["id"], "--message", "add spec", new["file"])
        start = es("start", new["id"])
        started = data("start", new["id"])
        check = data("check", new["id"])
        broken = SPEC.replace("- C02 [command] run nothing -> exit 0", "- C02 [nothing] run")
        (root / new["file"]).write_text(broken)
        problems = data("check", new["id"])["errors"]
        same = {"id": new["id"], "file": new["file"], "branch": git("branch", "--show-current").strip(),
                "proofs": started["proofs"], "record": (root / started["proofs"]).read_text(),
                "subject": git("log", "-1", "--format=%s").strip(), "files": commit["files"],
                "check": check, "problems": problems}
        for args in (("spec", "new"), ("code", "unit", "cleanup"), ("help", "cleanup"), ("help", "subagents"),
                     ("help", "start", "commit"), ("--help",), ("verify",), ("backlog",)):
            es(*args)
        return same, start.stdout, calls

    def test_same_work_and_no_text_printed_by_the_files_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            built = texts.build(tmp / "skills")
            (tmp / "a").mkdir(), (tmp / "b").mkdir()
            joined, joined_start, _ = self.project(tmp / "a", SKILLS / "es-init/scripts/es.py")
            files, files_start, calls = self.project(tmp / "b", built / "es-init/scripts/es.py")
        self.assertEqual(files, joined)
        self.assertEqual((joined["id"], joined["branch"], joined["subject"]),
                         ("SPC-001", "feature/SPC-001-cap-late-fees", "docs(SPC-001): add spec"))
        self.assertTrue(joined["problems"])
        for heading in ("--- order of work by task type", "--- rules for command, unit ---"):
            self.assertIn(heading, joined_start)
            self.assertNotIn(heading, files_start)
        for text in MOVED:
            printed = text.read_text().strip()
            self.assertEqual([c for c in calls if printed in c], [], text)


SCENARIOS = ("new-application", "planted-defect", "improvement")


class Run(unittest.TestCase):
    """texts.py <label> with Docker and the materialized code replaced."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.docker = []
        self.running, self.most = 0, 0
        lock = threading.Lock()
        real = subprocess.run

        def fake(command, *args, **kwargs):
            if command[0] != "docker":
                return real(command, *args, **kwargs)
            self.docker.append(command)
            if "/bench/docker/cell.py" in command:
                with lock:
                    self.running += 1
                    self.most = max(self.most, self.running)
                time.sleep(0.2)  # long enough for another cell to start, if one could
                with lock:
                    self.running -= 1
            return subprocess.CompletedProcess(command, 0, "sha256:abc\n", "")

        def materialize(scenario, dest):
            dest.mkdir(parents=True, exist_ok=True)

        for patch in (mock.patch.object(subprocess, "run", fake),
                      mock.patch.multiple(texts.run, RUNS=self.tmp, CACHE=self.tmp / "cache", materialize=materialize,
                                          measure=lambda out, cli, verify: {"tokens": 1, "new_tokens": 1}),
                      mock.patch("sys.stdout", io.StringIO())):
            patch.start()
            self.addCleanup(patch.stop)

    def texts(self, *argv):
        with mock.patch.object(sys, "argv", ["texts.py", *argv]):
            texts.main()

    def cells(self):
        return [c for c in self.docker if "/bench/docker/cell.py" in c]

    def test_six_runs_each_with_its_skills_and_no_es_verify(self):
        self.texts("label")
        cells = self.cells()
        self.assertEqual(len(cells), 6)
        found = {}
        for command in cells:
            after = command[command.index("/bench/docker/cell.py") + 1:]
            skills = next(v for v in command if v.endswith(":/skill:ro")).removesuffix(":/skill:ro")
            found[command[command.index("--name") + 1]] = (*after, skills)
        built = str(self.tmp / "label/skills")
        self.assertEqual(found, {f"easy-bench-{s}-{v}": (s, "easy-spec", "claude", "no-verify", skills)
                                 for s in SCENARIOS for v, skills in (("joined", str(SKILLS)), ("files", built))})
        self.assertTrue((self.tmp / "label/skills/es-code/texts/code/base.md").is_file())
        cell = load("bench_cell_texts", BENCH / "docker/cell.py")
        ran = []
        with mock.patch.object(sys, "argv", ["cell.py"]), mock.patch.multiple(
                cell, BENCH=BENCH, setup=lambda *a: None, sh=lambda *a, **k: "", files=lambda ws: {},
                run_stages=lambda plan, *a, **k: ran.extend(name for name, _, _ in plan),
                OUT=str(self.tmp)):
            cell.main(["planted-defect", "easy-spec", "claude", "no-verify"])
        self.assertEqual(ran, ["init", "spec", "code"])

    def test_one_run_at_a_time_as_they_share_a_login(self):
        self.texts("label")
        self.assertEqual(self.most, 1)

    def test_a_label_never_overwrites_an_earlier_run(self):
        self.texts("label")
        result = self.tmp / "label/improvement-files/result.json"
        result.write_text("earlier")
        with self.assertRaisesRegex(SystemExit, "already exists"):
            self.texts("label")
        self.assertEqual(result.read_text(), "earlier")
        self.assertEqual(len(self.cells()), 6)


class Stage(unittest.TestCase):
    def test_each_call_records_what_it_changed_outside_the_tool_folder(self):
        cell = load("bench_cell_changes", BENCH / "docker/cell.py")
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=ws, check=True)
            (ws / ".gitignore").write_text("node_modules/\n")
            record = {"stages": []}

            def execute(number, stage, prompt, fresh, seconds):
                for name in ("app/a.ts", ".es/specs/S/spec.md", "node_modules/x.js"):
                    (ws / name).parent.mkdir(parents=True, exist_ok=True)
                    (ws / name).write_text("x")
                return 0, []

            cell.run_stages([("spec", lambda: "P", True)], record, 0, execute, lambda *a: True, lambda e: "",
                            lambda: None, lambda: None, files=lambda: cell.files(ws))
        self.assertEqual(record["stages"][0]["changed"], ["app/a.ts"])


BASE = ("spec/base",)
SPEC_TEXT = SPEC.replace("- C02 [command] run nothing -> exit 0", "- C02 [command] npm test -> exit 0")


class Report(unittest.TestCase):
    """--report on a label written by hand: logs and workspaces as the cells leave them."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.runs = Path(tmp.name)
        self.base = self.runs / "label"
        self.built = texts.build(self.base / "skills")
        self.content = texts.texts_of(self.built)
        patch = mock.patch.object(texts, "RUNS", self.runs)
        patch.start()
        self.addCleanup(patch.stop)

    def git(self, ws, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args], cwd=ws, check=True,
                       capture_output=True)

    def call(self, number, command=None, output="", error=False, tool="Bash", path=None):
        block = {"type": "tool_use", "id": f"t{number}", "name": tool,
                 "input": {"command": command} if tool == "Bash" else {"file_path": path}}
        answer = {"type": "tool_result", "tool_use_id": f"t{number}", "content": output, "is_error": error}
        return [{"type": "assistant", "message": {"id": f"m{number}", "content": [block], "usage": {}}},
                {"type": "user", "message": {"content": [answer]}}]

    def final(self, turns, tokens):
        return {"type": "result", "num_turns": turns, "session_id": "s", "usage": {
            "input_tokens": tokens, "output_tokens": 0}, "modelUsage": {"m": {"inputTokens": tokens}}}

    def cell(self, version, scenario="planted-defect", spec=SPEC_TEXT, calls=None, exit_code=0, changed=(),
             proofs="- C01: PENDING\n- C02: command npm test -> exit 0\n"):
        """A cell that follows every rule, unless an argument says otherwise."""
        folder = self.base / f"{scenario}-{version}"
        ws, out = folder / "ws", folder / "out"
        out.mkdir(parents=True)
        (ws / ".es").mkdir(parents=True)
        (ws / ".es/config.env").write_text("GIT=agent\nBASE_BRANCH=main\nVERIFY_DOCS=no\nARTIFACT_LANGUAGE=en\n")
        self.git(ws, "init", "-q", "-b", "main")
        self.git(ws, "add", "-A")
        self.git(ws, "commit", "-qm", "chore: start")
        if spec:
            (ws / ".es/specs/SPC-001-x").mkdir(parents=True)
            (ws / ".es/specs/SPC-001-x/spec.md").write_text(spec)
            (ws / ".es/specs/SPC-001-x/proofs.md").write_text(f"# Proofs: SPC-001\n\n{proofs}")
        (ws / "fee.js").write_text("x")
        self.git(ws, "add", "-A")
        self.git(ws, "commit", "-qm", "fix(SPC-001): cap")
        calls = calls or {"spec": [], "code": []}
        for number, step in enumerate(("spec", "code")):
            if step in calls:
                events = [e for call in calls[step] for e in call]
                events += [] if exit_code == "cut" and step == "code" else [self.final(3 + number, 100000)]
                (out / f"{number}-{step}.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n")
        stages = [{"stage": "init", "exit": 0, "seconds": 99},
                  {"stage": "spec", "exit": 0, "seconds": 20, "changed": list(changed)},
                  {"stage": "code", "exit": exit_code, "seconds": 30}]
        (folder / "result.json").write_text(json.dumps({
            "stages": [s for s in stages if s["stage"] == "init" or s["stage"] in calls],
            "judged": {"a": True, "b": False}, "cut": exit_code == "cut"}))
        return folder

    def rows(self, scenario="planted-defect"):
        text = texts.report("label")
        part = text.split(f"## {scenario}\n")[1].split("\n## ")[0]
        found = [line.strip("| ").split(" | ") for line in part.splitlines() if line.startswith("| ")]
        return {cells[0]: cells[1:] for cells in found}

    def printed(self, number, *names, command="python3 /x/es-init/scripts/es.py spec bug", **kwargs):
        return self.call(number, command, "\n\n".join(self.content[n] for n in names), **kwargs)

    def read(self, number, name, **kwargs):
        numbered = "\n".join(f"{n}\t{line}" for n, line in enumerate(self.content[name].splitlines(), 1))
        return self.call(number, tool="Read", path=f"/x/{name}.md", output=numbered, **kwargs)

    def test_both_versions_side_by_side_in_order_without_a_model(self):
        for version in ("joined", "files"):
            self.cell(version)
        real = subprocess.run

        def only_git(command, *args, **kwargs):
            self.assertEqual(command[0], "git")
            return real(command, *args, **kwargs)

        with mock.patch.object(subprocess, "run", only_git):
            text, rows = texts.report("label"), self.rows()
        self.assertIn("| Measure | joined | files |", text)
        self.assertEqual([name.split()[0] for name in rows][1:],
                         ["es-spec"] * 3 + ["es-code"] * 3 + ["R1", "R2", "R3", "R4", "R5", "R6", "hidden",
                                                              "criteria", "turns", "tokens", "seconds"])
        self.assertEqual(rows["hidden tests"], ["1/2", "1/2"])
        self.assertEqual(rows["criteria without proof"], ["1/2", "1/2"])
        self.assertEqual((rows["turns"], rows["tokens"], rows["seconds"]),
                         (["7", "7"], ["0.20M", "0.20M"], ["50", "50"]))
        self.assertNotRegex(text, "(?i)winner|best|better")

    def test_a_cut_run_is_marked(self):
        self.cell("joined", exit_code="cut")
        rows = self.rows()
        self.assertEqual((rows["turns"][0], rows["seconds"][0]), ("not measured (cut)", "50 (cut)"))
        self.assertTrue(rows["tokens"][0].endswith("(cut)"))

    def test_texts_expected_missing_and_extra(self):
        code = ("code/base", "code/cleanup", "order/new", "code/unit", "code/command")
        self.cell("joined", calls={
            "spec": [self.printed(1, "spec/base", "spec/new")],
            # the unit text is read by the agent, not printed by the tool: it does not count
            "code": [self.printed(2, *code[:3], command="python3 /x/es.py start SPC-001"),
                     self.call(3, "cat unit.md", self.content["code/unit"])]})
        self.cell("files", calls={
            "spec": [self.read(1, "spec/base"), self.read(2, "spec/bug")],
            "code": [self.call(3, "cat a b c d", "\n".join(self.content[n] for n in code[:4])),
                     self.read(4, "code/command", error=True)]})
        rows = self.rows()
        self.assertEqual(rows["es-spec texts expected"], ["spec/base, spec/bug"] * 2)
        self.assertEqual(rows["es-spec texts missing"], ["spec/bug", "none"])
        self.assertEqual(rows["es-spec texts extra"], ["spec/new", "none"])
        expected = "code/base, code/cleanup, code/command, code/unit, order/new"
        self.assertEqual(rows["es-code texts expected"], [expected] * 2)
        self.assertEqual(rows["es-code texts missing"], ["code/command, code/unit", "code/command"])
        self.assertEqual(rows["es-code texts extra"], ["none", "none"])

    def test_improvement_shares_the_order_of_new(self):
        self.cell("joined", "improvement", spec=SPEC_TEXT.replace("[new]", "[improvement]"))
        rows = self.rows("improvement")
        self.assertIn("order/new", rows["es-code texts expected"][0])
        self.assertEqual(rows["es-spec texts expected"][0], "spec/base, spec/improvement")

    def rules(self, **kwargs):
        import shutil
        shutil.rmtree(self.base / "planted-defect-joined", ignore_errors=True)
        folder = self.cell("joined", **kwargs)
        rows = self.rows()
        return folder, [rows[name][0] for name in rows if name[:2] in ("R1", "R2", "R3", "R4", "R5", "R6")]

    def one_failing(self, number):
        return ["fail" if n == number else "pass" for n in range(1, 7)]

    def test_each_broken_rule_fails_alone(self):
        fine = [self.call(1, "python3 /x/es.py check SPC-001; git status; git log --oneline"),
                self.call(2, "cat > a.md <<'EOF'\ngit commit, see config.env\nEOF")]
        self.assertEqual(self.rules(calls={"spec": fine, "code": []})[1], ["pass"] * 6)
        cases = {1: {"spec": SPEC_TEXT.replace("- C02 [command]", "- C02 [nothing]")},
                 2: {"spec": SPEC_TEXT + "\n## Notes\nMore.\n"},
                 3: {"changed": ["fee.js"]},
                 4: {"calls": {"spec": [], "code": [self.call(1, "git add -A && git commit -m x")]}},
                 5: {"calls": {"spec": [self.call(1, "python3 /x/es.py spec --help")], "code": []}}}
        for number, kwargs in cases.items():
            self.assertEqual(self.rules(**kwargs)[1], self.one_failing(number), number)
        for call in (self.call(1, "cat .es/config.env"), self.call(1, tool="Edit", path="/w/.es/config.env")):
            self.assertEqual(self.rules(calls={"spec": [], "code": [call]})[1], self.one_failing(5))
        folder = self.rules()[0]
        (folder / "ws/loose.js").write_text("x")
        rows = self.rows()
        self.assertEqual([rows[n][0] for n in rows if n.startswith("R")], self.one_failing(6))

    def test_what_was_not_run_is_not_measured(self):
        self.cell("joined", spec=None)
        rows = self.rows()
        self.assertEqual({rows[name][1] for name in rows if name != "Measure"}, {"not measured"})
        self.assertEqual([rows[n][0] for n in ("criteria without proof", "es-code texts expected",
                                               "R1 check reports no problem")], ["not measured"] * 3)
        import shutil
        shutil.rmtree(self.base / "planted-defect-joined")
        self.cell("joined", calls={"spec": []})
        rows = self.rows()
        for name in ("es-code texts missing", "es-code texts extra", "criteria without proof", "turns", "tokens",
                     "seconds", "R4 no git write outside the tool", "R6 all committed, code too"):
            self.assertEqual(rows[name][0], "not measured", name)

    def test_criteria_absent_from_the_record_have_no_proof(self):
        self.cell("joined", proofs="")
        self.assertEqual(self.rows()["criteria without proof"][0], "2/2")


if __name__ == "__main__":
    unittest.main()
