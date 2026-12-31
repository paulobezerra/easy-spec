"""Tool tests. They run the tool where it is installed from: inside es-init."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PROJECT = """# Project: demo

## Context
A demo.

## Practices
None special.

## Checks
true

## Test requirements
none
"""

KEYS = ("GIT", "BASE_BRANCH", "VERIFY_DOCS", "ARTIFACT_LANGUAGE")


def config(**values):
    merged = {"GIT": "user", "BASE_BRANCH": "main", "VERIFY_DOCS": "no",
              "ARTIFACT_LANGUAGE": "en", **values}
    return "".join(f"{key}={merged[key]}\n" for key in KEYS)


SPEC = """# {id} — Short links

## Objective
Shorten links.

## Context
Demo.

## Acceptance criteria
- C01 [api] POST /links with invalid url -> 400
- C02 [unit] two equal urls -> same code

## Tasks
- T01 (C01, C02): add the endpoint

## Waves
1. T01
"""

# Both criteria proven by a command, for the tests that record one.
COMMANDS = SPEC.replace("[api]", "[command]").replace("[unit]", "[command]")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def es(self, *args, cwd=None):
        script = REPO / "skills" / "es-init" / "scripts" / "es.py"
        return subprocess.run([sys.executable, str(script), *args], cwd=cwd or self.root,
                              capture_output=True, text=True, encoding="utf-8")

    def js(self, *args, **kwargs):
        result = self.es(*args, "--json", **kwargs)
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def write(self, name, text, encoding="utf-8"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode(encoding))
        return path

    def project(self, **values):
        """An initialized project: project.md and config.env."""
        self.write(".es/project.md", PROJECT)
        self.write(".es/config.env", config(**values))

    def spec(self, item_id="SPC-001", text=None):
        return self.write(f".es/specs/{item_id}/spec.md", text or SPEC.format(id=item_id))

    def proofs(self, *lines, item_id="SPC-001"):
        return self.write(f".es/specs/{item_id}/proofs.md",
                          f"# Proofs: {item_id}\n\n" + "".join(f"{line}\n" for line in lines))

    def messages(self, data):
        return " | ".join(e["message"] for e in data["errors"])

    def make_spec(self, *args, kind="new", title="Short links"):
        return self.js("new", "spec", "--type", kind, "--title", title, *args)


class Config(Base):
    ARGS = ("GIT=agent", "BASE_BRANCH=main", "VERIFY_DOCS=no", "ARTIFACT_LANGUAGE=en")

    def stored(self):
        return (self.root / ".es/config.env").read_text(encoding="utf-8")

    def test_config_creates_the_five_lines_in_order(self):  # four now; SPC-001's proof cites this name
        self.assertEqual(self.es("config", *self.ARGS).returncode, 0)
        self.assertEqual(self.stored(), "".join(f"{line}\n" for line in self.ARGS))
        self.assertEqual(self.es("check", ".es/config.env").returncode, 0)
        self.assertEqual(self.es("new", "project").returncode, 0)

    def test_config_changes_one_line_and_shows_the_values(self):
        self.es("config", *self.ARGS)
        self.assertEqual(self.es("config", "VERIFY_DOCS=yes").returncode, 0)
        expected = "".join(f"{line}\n" for line in self.ARGS).replace("VERIFY_DOCS=no", "VERIFY_DOCS=yes")
        self.assertEqual(self.stored(), expected)
        shown = self.es("config")
        self.assertEqual((shown.returncode, shown.stdout), (0, expected))

    def test_config_accepts_a_remote_base(self):
        self.assertEqual(self.es("config", *self.ARGS, "BASE_BRANCH=origin/main").returncode, 0)
        self.assertIn("BASE_BRANCH=origin/main\n", self.stored())

    def test_config_refuses_and_writes_nothing(self):
        cases = ((("ARTIFACT_LANGUAGE=English",), "ARTIFACT_LANGUAGE must be en or pt-BR"),
                 (("ARTIFACT_LANGUAGE=es",), "ARTIFACT_LANGUAGE must be en or pt-BR"),
                 (("TOKEN=abc",), "Unknown key TOKEN. Accepted: GIT, BASE_BRANCH"),
                 (("VERIFY_DOCS",), "'VERIFY_DOCS' is not KEY=value"),
                 (("BASE_BRANCH=-x",), "BASE_BRANCH must be"),
                 (("BASE_BRANCH=my branch",), "BASE_BRANCH must be"),
                 (("BASE_BRANCH=",), "BASE_BRANCH must be"))
        for extra, expected in cases:
            result = self.es("config", *self.ARGS, *extra)
            self.assertEqual(result.returncode, 1, extra)
            self.assertIn(expected, result.stderr, extra)
            self.assertFalse((self.root / ".es/config.env").exists(), extra)
        result = self.es("config", *self.ARGS[:3])
        self.assertEqual(result.returncode, 1)
        self.assertIn("Missing key ARTIFACT_LANGUAGE (en or pt-BR)", result.stderr)
        self.assertFalse((self.root / ".es/config.env").exists())
        self.es("config", *self.ARGS)
        before = self.stored()
        for extra, expected in cases:
            self.assertEqual(self.es("config", *extra).returncode, 1, extra)
            self.assertEqual(self.stored(), before, extra)

    def test_check_names_file_line_and_fix_of_each_problem(self):
        self.write(".es/config.env", "GIT=robot\n# note\nTOKEN=abc\nVERIFY_DOCS=no\nVERIFY_DOCS=no\n"
                                     "loose\nBASE_BRANCH=main\nARTIFACT_LANGUAGE=en\n")
        code, data = self.js("check", ".es/config.env")
        self.assertEqual(code, 1)
        found = [(e["line"], e["message"].split(".")[0]) for e in data["errors"]]
        self.assertEqual(found, [(1, "GIT must be agent or user"), (2, "Line is not KEY=value"),
                                 (3, "Unknown key TOKEN"), (5, "Key VERIFY_DOCS is repeated"),
                                 (6, "Line is not KEY=value")])
        for error in data["errors"]:
            self.assertEqual(error["file"], ".es/config.env")
            self.assertIn("es.py config ", error["fix"])
        self.write(".es/config.env", config().replace("VERIFY_DOCS=no\n", ""))
        code, data = self.js("check", ".es/config.env")
        self.assertEqual(code, 1)
        self.assertEqual([(e["file"], e["line"], e["message"]) for e in data["errors"]],
                         [(".es/config.env", 1, "Missing key VERIFY_DOCS (yes or no).")])
        self.assertIn("es.py config VERIFY_DOCS=", data["errors"][0]["fix"])
        self.write(".es/config.env", "\n" + config())
        self.assertEqual(self.js("check", ".es/config.env")[0], 0)

    def test_project_needs_only_its_four_sections(self):
        self.write(".es/config.env", config())
        self.assertEqual(self.es("new", "project").returncode, 0)
        self.assertNotIn("## Settings", (self.root / ".es/project.md").read_text(encoding="utf-8"))
        self.write(".es/project.md", PROJECT)
        self.assertEqual(self.js("check", ".es/project.md")[0], 0)

    def test_new_project_needs_a_valid_config(self):
        for text in (None, config(GIT="robot")):
            if text:
                self.write(".es/config.env", text)
            result = self.es("new", "project")
            self.assertEqual(result.returncode, 1, text)
            self.assertIn("es.py config ", result.stderr)
            self.assertFalse((self.root / ".es/project.md").exists())

    def test_steps_that_write_give_the_values(self):
        self.project(ARTIFACT_LANGUAGE="pt-BR")
        line = "ARTIFACT_LANGUAGE=pt-BR"
        out = self.es("new", "spec", "--type", "new", "--title", "t").stdout.splitlines()
        self.assertIn("GIT=user", out)
        self.assertIn(line, out)
        self.spec()
        self.assertIn("GIT=user\nVERIFY_DOCS=no\nARTIFACT_LANGUAGE=pt-BR", self.es("start", "SPC-001").stdout)
        self.assertIn(line, self.es("spec", "bug").stdout.splitlines())
        self.assertIn(line, self.es("new", "backlog", "Payments").stdout.splitlines())
        self.assertIn(line, self.es("commit", "--type", "docs", "--message", "m", ".es/specs/SPC-001/spec.md").stdout.splitlines())
        (self.root / ".es/project.md").unlink()
        self.assertIn(line, self.es("new", "project").stdout.splitlines())


class Context(Base):
    def test_every_parameter_of_each_skill_answers(self):
        for command in ("spec", "code"):
            folder = REPO / "skills/es-init/texts" / command
            names = [p.stem for p in folder.glob("*.md") if p.stem != "base"]
            result = self.es(command, *names, "git")  # "git" is accepted and ignored
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_or_missing_parameter_lists_options(self):
        for args in (("code", "unitt"), ("code",), ("code", "cleanup"), ("help", "nope")):
            result = self.es(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertIn("topics:", result.stderr)
            self.assertIn("Copy: python3", result.stderr)
            self.assertIn("Never guess", result.stderr)

    def test_help_and_wrong_calls_print_a_call_to_copy(self):
        for args in (("--help",), ("new", "--help"), ("commit", "--help"), ("help", "commit")):
            result = self.es(*args)
            self.assertEqual(result.returncode, 0, args)
            self.assertIn("es.py", result.stdout)
        for args in (("start",), ("branch", "A-1"), ("new", "spec")):
            self.assertIn("python3 ", self.es(*args).stderr, args)

    def test_words_agents_used_are_accepted(self):
        self.assertIn("## Bug", self.es("spec", "fix").stdout)


class Files(Base):
    def test_new_never_overwrites(self):
        self.write(".es/config.env", config())
        self.assertEqual(self.es("new", "project").returncode, 0)
        path = self.root / ".es/project.md"
        path.write_text("mine")
        code, data = self.js("new", "project")
        self.assertEqual((code, data["ok"]), (1, False))
        self.assertEqual(path.read_text(), "mine")

    def test_new_files_report_unfilled_fields(self):
        self.write(".es/config.env", config())
        self.es("new", "project")
        code, data = self.js("check", ".es/project.md")
        self.assertEqual(code, 1)
        self.assertIn("<conventions that guide specs and code>", self.messages(data))
        self.write(".es/project.md", PROJECT)
        self.make_spec()
        self.assertIn("<objective>", self.messages(self.js("check", "SPC-001")[1]))

    def test_spec_ids_take_the_next_free_number(self):
        self.assertEqual(self.make_spec()[1]["id"], "SPC-001")
        self.assertEqual(self.make_spec()[1]["id"], "SPC-002")
        self.assertEqual(self.make_spec("--front", "Fundação")[1]["id"], "FUN-001")

    def test_front_prefix_looks_at_all_fronts_and_specs(self):
        self.write(".es/backlog/fundacao.md", "# B\n\n## Items\n\n### FUN-004 — a\n")
        self.spec("FUN-009")
        self.assertEqual(self.js("id", "Fundação")[1]["id"], "FUN-010")
        self.assertEqual(self.js("id", "Funil")[1]["id"], "FUN-010")

    def test_source_id_is_kept_and_only_the_folder_is_adapted(self):
        code, data = self.make_spec("--id", "PROJ/12")
        self.assertEqual((data["id"], data["file"]), ("PROJ/12", ".es/specs/PROJ-12-short-links/spec.md"))
        self.assertIn("# PROJ/12", (self.root / data["file"]).read_text(encoding="utf-8"))

    def test_nothing_is_written_outside_the_project(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root / ".es").mkdir()
            os.symlink(outside, self.root / ".es/specs")
            code, data = self.make_spec("--id", "A-1")
            self.assertEqual(code, 1)
            self.assertEqual(os.listdir(outside), [])
            (self.root / ".es/specs").unlink()
        self.assertEqual(self.make_spec("--id", "../../x")[1]["file"], ".es/specs/x-short-links/spec.md")

    def test_new_prints_the_template_to_write_over(self):
        out = self.es("new", "spec", "--type", "bug", "--title", "t").stdout
        self.assertIn("## Acceptance criteria", out)
        self.assertIn("nothing to read again", out)

    def test_start_creates_the_record_and_shows_the_spec(self):
        self.project()
        self.spec()
        code, data = self.js("start", "SPC-001")
        self.assertEqual((code, data["criteria"], data["types"]), (0, ["C01", "C02"], ["api", "unit"]))
        self.proofs("- C01: command true -> 0", "- C02: PENDING")
        shown = self.es("start", "SPC-001").stdout
        for expected in ("## Acceptance criteria", "- C01: command true", "## unit", "## api", "## cleanup"):
            self.assertIn(expected, shown)


class TaskTypes(Base):
    def start(self, tasks, waves="1. T01, T02, T03"):
        self.project()
        self.spec(text=SPEC.format(id="SPC-001").replace("- T01 (C01, C02): add the endpoint", tasks)
                  .replace("1. T01", waves))
        return self.js("start", "SPC-001")

    def shown(self):
        return self.es("start", "SPC-001").stdout

    def test_start_gives_the_order_of_each_type_present(self):
        code, data = self.start("- T01 [bug] (C01): a\n- T02 [improvement] (C02): b\n- [ ] **T03** [Feat] (C02): c")
        self.assertEqual((code, data["task_types"]), (0, ["bug", "improvement", "new"]))
        out = self.shown()
        self.assertEqual((out.count("## bug"), out.count("## new, improvement")), (1, 1))
        for absent in ("## refactor", "## no-code", "## general\nYou choose"):
            self.assertNotIn(absent, out)

    def test_refactor_gets_characterization(self):
        self.start("- T01 [refactor] (C01, C02): a", "1. T01")
        self.assertIn("see them pass: a step of its own, ended before the code changes.", self.shown())

    def test_task_without_type_is_general(self):
        code, data = self.start("- T01 (C01): fix a[0]\n- T02 (C02) [no-code]: b", "1. T01, T02")
        self.assertEqual((code, data["task_types"]), (0, ["general", "no-code"]))
        self.assertIn("You choose the order", self.shown())

    def test_unknown_type_is_an_error(self):
        code, data = self.start("- T01 [chore] (C01, C02): a", "1. T01")
        self.assertEqual(code, 1)
        self.assertIn("T01 has no valid type", self.messages(data))
        self.assertEqual(self.js("check", "SPC-001")[0], 1)


class Check(Base):
    def test_valid_spec_with_loose_formatting(self):
        text = SPEC.format(id="SPC-001").replace("- C01 [api]", "* **C1** [API]").replace(
            "same code", "\n  same code").replace("(C01, C02)", "(C01-C02)").replace("-> 400", "→ 400")
        self.write(".es/specs/SPC-001/spec.md", "\ufeff" + text.replace("\n", "\r\n"))
        code, data = self.js("check", "SPC-001")
        self.assertEqual((code, data["errors"]), (0, []))

    def test_waves_and_tasks_must_match(self):
        text = SPEC.format(id="SPC-001")
        self.spec(text=text.replace("1. T01", "1. T01, T07"))
        self.assertIn("cites T07", self.messages(self.js("check", "SPC-001")[1]))
        more = text.replace("- T01 (C01, C02): add the endpoint", "- T01 (C01): a\n- T02 (C02): b")
        self.spec(text=more)
        code, data = self.js("check", "SPC-001")
        self.assertEqual(code, 1)
        self.assertIn("T02 is in no wave", self.messages(data))
        for waves in ("1. T01, T02", "1. T01\n2. T02", "Wave 1: T01-T02"):
            self.spec(text=more.replace("1. T01", waves))
            self.assertEqual(self.js("check", "SPC-001")[1]["errors"], [], waves)

    def test_structure_errors_name_file_line_and_fix(self):
        text = SPEC.format(id="SPC-001").replace("## Context\nDemo.\n\n", "")
        text = text.replace("- C02 [unit] two equal urls -> same code", "- C02 [magic] two equal urls\n- loose one")
        text = text.replace("(C01, C02)", "(C02, C07)")
        self.spec(text=text)
        code, data = self.js("check", "SPC-001")
        found = self.messages(data)
        for expected in ("Missing section '## Context'", "no valid proof type", "no expected result",
                         "without a code", "C01 has no task", "cites C07"):
            self.assertIn(expected, found)
        for error in data["errors"]:
            self.assertTrue(error["file"] and error["line"] and error["fix"], error)

    def test_literal_angle_brackets_in_code_pass(self):
        self.spec(text=SPEC.format(id="SPC-001").replace("-> 400", "-> page `<title>` and Vec<String>"))
        self.assertEqual(self.js("check", "SPC-001")[0], 0)

    def test_pending_is_reported_and_is_not_an_error(self):
        self.spec()
        self.proofs("- C01: PENDING, no format", "- C02: PENDENTE")
        code, data = self.js("check", "SPC-001")
        self.assertEqual((code, data["ok"], data["pending"]), (0, True, ["C01", "C02"]))
        self.assertIn("PENDING: C01, C02", self.es("check", "SPC-001").stdout)

    def test_a_command_criterion_takes_the_command_and_not_a_test(self):
        self.project()
        self.spec(text=SPEC.format(id="SPC-001").replace("[api]", "[command]"))
        self.write("tests/t.py", "def test_count(): pass\n")
        self.proofs("- C01: tests/t.py - test_count", "- C02: PENDING")
        for target in (".es/specs/SPC-001/proofs.md", "SPC-001"):
            code, data = self.js("check", target)
            self.assertEqual(code, 1, data)
            self.assertIn("C01 is [command]", self.messages(data))
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        done = self.es("commit", "--type", "feat", "--id", "SPC-001", "--message", "count",
                       ".es/specs/SPC-001/proofs.md")
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("C01 is [command]", done.stdout + done.stderr)
        self.proofs("- C01: command python3 tests/t.py -> exit 0", "- C02: PENDING")
        self.assertEqual(self.js("check", "SPC-001")[0], 0)

    def test_proofs_without_a_file_are_valid(self):
        self.spec(text=SPEC.format(id="SPC-001").replace("[api]", "[general]"))
        for line in ("characterization, passed before and after, discarded",
                     "command `npm run build` -> exit 0", "`pytest tests/x.py` -> 3 passed",
                     "prompt-eval, sonnet, 3 runs, 3 as expected", "Node.js 22 check passed",
                     "GET /links.json -> 400"):
            self.proofs(f"- C01: {line}", "- C02: PENDING")
            code, data = self.js("check", "SPC-001")
            self.assertEqual(data["errors"], [], line)

    def test_cited_files_must_exist(self):
        self.spec()
        self.write("tests/x.test.ts", "x")
        self.proofs("- C01: /tests/x.test.ts - testX", "- C02: `tests/x.test.ts::a b`")
        self.assertEqual(self.js("check", "SPC-001")[0], 0)
        for line in ("tests/gone.ts - testX", "`tests/gone.ts` - testX", "tests/gone.py::test_x",
                     "../outside.py - x"):
            self.proofs(f"- C01: {line}", "- C02: PENDING")
            self.assertIn("does not exist", self.messages(self.js("check", "SPC-001")[1]), line)

    def test_record_must_hold_exactly_the_criteria(self):
        self.spec()
        self.proofs("- C01: PENDING", "- C05: PENDING")
        found = self.messages(self.js("check", "SPC-001")[1])
        self.assertIn("C02 is missing", found)
        self.assertIn("C05 is not a criterion", found)


class Reading(Base):
    """Defects found while reading files in sdlc-lite (items 010, 013 and 016)."""

    def front(self, body):
        self.write(".es/backlog/pay.md", "# Backlog: pay\n\n## Items\n\n" + body)
        return self.js("backlog")[1]

    def test_inline_comment_marker_hides_nothing(self):
        data = self.front("### A-1 — one\nthe `<!--` marker\n\n### A-2 — two\n")
        self.assertEqual([i["id"] for i in data["items"]], ["A-1", "A-2"])
        self.assertEqual(data["errors"], [])

    def test_unclosed_blocks_are_reported(self):
        for opener in ("```", "<!-- note"):
            data = self.front(f"### A-1 — one\n{opener}\n\n### A-2 — two\n")
            self.assertIn("never closed", self.messages(data), opener)
            self.assertIn("'A-2' is hidden", self.messages(data), opener)

    def test_field_like_prose_is_just_prose(self):
        data = self.front("### A-1 — one\n- **ID:** customer number\n- C09: not a criterion\n")
        self.assertEqual([i["id"] for i in data["items"]], ["A-1"])
        self.assertEqual(data["errors"], [])

    def test_heading_without_space_is_reported(self):
        for body in ("### A-1 — one\n###A-2 — two\n", "##Items\n### A-1 — one\n"):
            self.assertIn("without a space", self.messages(self.front(body)), body)

    def test_invalid_utf8_names_file_and_line_and_spares_the_rest(self):
        self.write(".es/backlog/legacy.md", "# B\n## Items\n### OLD-1 - é\n", "latin-1")
        data = self.front("### A-1 — one\n")
        self.assertEqual([i["id"] for i in data["items"]], ["A-1"])
        self.assertEqual((data["errors"][0]["file"], data["errors"][0]["line"]), (".es/backlog/legacy.md", 3))
        self.assertEqual(self.js("id", "old")[1]["id"], "OLD-002")
        self.write(".es/specs/A-1/spec.md", "é", "latin-1")
        code, data = self.js("check", "A-1")
        self.assertEqual(code, 1)
        self.assertIn("UTF-8", self.messages(data))


class Backlog(Base):
    def test_status_of_each_item(self):
        self.write(".es/backlog/pay.md", "# B\n\n## Items\n\n" +
                   "".join(f"### P-{n} — item\n\n" for n in (1, 2, 3, 4)))
        for item_id in ("P-2", "P-3", "P-4"):
            self.spec(item_id)
        self.proofs("- C01: PENDING", "- C02: command true -> 0", item_id="P-3")
        self.proofs("- C01: command true -> 0", "- C02: command true -> 0", item_id="P-4")
        items = self.js("backlog", "pay")[1]["items"]
        self.assertEqual([i["status"] for i in items], ["no-spec", "spec", "pending", "proven"])


class Git(Base):
    def git(self, *args, cwd=None):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.run(["git", *args], cwd=cwd or self.root, env=env, capture_output=True,
                              text=True, check=True).stdout.strip()

    def identify(self):
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@t")

    def repo(self, owner="agent", commit=True, **values):
        self.git("init", "-q", "-b", "main")
        self.identify()
        self.write("app.txt", "one\n")
        self.git("add", "app.txt")
        self.git("commit", "-qm", "start")
        self.project(GIT=owner, **values)
        if commit:
            self.git("add", ".es")
            self.git("commit", "-qm", "init")

    def current(self):
        return self.git("branch", "--show-current")

    def make(self, item_id="SPC-001", kind="new", title="Short links"):
        return self.make_spec("--id", item_id, kind=kind, title=title)

    def spec_on_branch(self, item_id, title="x"):
        """What es-spec leaves behind: a committed spec on its own branch, and main checked out."""
        self.make(item_id, title=title)
        self.spec(item_id)
        self.git("add", ".es")
        self.git("commit", "-qm", "spec")
        self.git("switch", "-q", "main")

    def test_branch_names_follow_conventional_branch(self):
        self.repo()
        for item_id, kind, expected in (
                ("FUN-001", "new", "feature/FUN-001-expirar-links-apos-30-dias"),
                ("A-2", "improvement", "feature/A-2-expirar-links-apos-30-dias"),
                ("A-3", "general", "feature/A-3-expirar-links-apos-30-dias"),
                ("A-4", "bug", "bugfix/A-4-expirar-links-apos-30-dias"),
                ("A-5", "no-code", "chore/A-5-expirar-links-apos-30-dias"),
                ("A-6", "refactor", "refactor/A-6-expirar-links-apos-30-dias")):
            data = self.make(item_id, kind, "Expirar links após 30 dias!")[1]
            self.assertEqual(data["branch"], expected)
            self.git("add", ".es")
            self.git("commit", "-qm", item_id)
        long_title = self.make("B-1", title="um título muito comprido que não cabe inteiro no nome da branch")[1]
        self.assertLessEqual(len(long_title["branch"].split("B-1-")[1]), 40)
        self.assertEqual(self.make("B-2", kind="fix")[1]["branch"], "bugfix/B-2-short-links")

    def test_start_and_verify_stay_on_the_current_branch(self):
        self.repo()
        self.spec_on_branch("A-1")
        for args in (("start", "A-1"), ("verify", "A-1"), ("check", "A-1")):
            code, data = self.js(*args)
            self.assertEqual((code, self.current()), (1, "main"), args)
            self.assertIn("No spec for A-1 here", self.messages(data), args)
            self.assertIn("Go to its branch or update with git pull", data["errors"][0]["fix"], args)
        self.git("switch", "-q", "feature/A-1-x")
        self.assertEqual(self.js("start", "A-1")[0], 0)
        self.assertEqual(self.current(), "feature/A-1-x")

    def test_start_creates_no_branch(self):
        self.repo()
        code, data = self.js("start", "A-1")
        self.assertEqual(code, 1)
        self.assertIn("No spec for A-1 here", self.messages(data))
        self.spec("A-1")
        self.assertEqual(self.js("start", "A-1")[0], 0)
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_new_spec_needs_type_and_title(self):
        self.repo()
        for args in (("--title", "t"), ("--type", "new"), ("--type", "nope", "--title", "t")):
            self.assertEqual(self.js("new", "spec", *args)[0], 1, args)
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_new_spec_never_switches_to_an_existing_one(self):
        self.repo()
        self.spec_on_branch("A-1")
        code, data = self.make("A-1")
        self.assertEqual((code, self.current()), (1, "main"))
        self.assertIn("already has a spec on branch feature/A-1-x", self.messages(data))
        self.git("branch", "feature/A-2-short-links")
        code, data = self.make("A-2")
        self.assertEqual((code, self.current()), (1, "main"))
        self.assertIn("git refused", self.messages(data))

    def assert_stopped(self, expected):
        self.spec("A-1")
        head = self.git("rev-parse", "HEAD")
        self.write("a.txt", "a")
        for args in (("new", "spec", "--type", "new", "--title", "t"), ("new", "backlog", "Payments"),
                     ("start", "A-1"), ("commit", "--type", "fix", "--message", "m", "a.txt")):
            result = self.es(*args)
            self.assertEqual(result.returncode, 1, args)
            self.assertIn(expected, result.stderr, args)
        self.assertEqual(sorted(p.name for p in (self.root / ".es/specs").iterdir()), ["A-1"])
        self.assertEqual(os.listdir(self.root / ".es/specs/A-1"), ["spec.md"])
        self.assertFalse((self.root / ".es/backlog").exists())
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_missing_config_points_to_es_init(self):
        self.repo()
        (self.root / ".es/config.env").unlink()
        self.write(".es/project.md", PROJECT + "\n## Settings\n- git: agent\n- base-branch: main\n")
        self.assert_stopped("Run es-init")

    def test_invalid_config_stops_every_step(self):
        self.repo()
        self.write(".es/config.env", config(GIT="agent", VERIFY_DOCS="maybe"))
        self.assert_stopped("VERIFY_DOCS must be yes or no")

    def test_branch_starts_from_the_configured_base(self):
        self.repo(BASE_BRANCH="trunk")
        self.git("branch", "trunk")
        self.write("app.txt", "two\n")
        self.git("commit", "-qam", "only on main")
        self.assertEqual(self.make("A-1")[0], 0)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "trunk"))

    def test_base_without_the_config_is_not_used(self):
        self.repo(commit=False, BASE_BRANCH="trunk")
        self.git("add", ".es/project.md")
        self.git("commit", "-qm", "project only")
        self.git("branch", "trunk")
        self.git("add", ".es")
        self.git("commit", "-qm", "config")
        code, data = self.make("A-1")
        self.assertEqual(code, 1)
        self.assertIn("'trunk' does not have .es/project.md and .es/config.env committed", self.messages(data))
        self.assertEqual(self.current(), "main")
        self.assertFalse((self.root / ".es/specs").exists())

    def test_a_missing_base_branch_is_said_to_be_missing(self):
        self.repo(BASE_BRANCH="develop")
        code, data = self.make("A-1")
        self.assertEqual(code, 1)
        self.assertIn("The base branch 'develop' does not exist", self.messages(data))
        self.assertIn("config BASE_BRANCH=<name>", data["errors"][0]["fix"])
        self.assertEqual(self.current(), "main")
        self.assertFalse((self.root / ".es/specs").exists())

    def test_invalid_git_setting_stops_new_spec(self):
        self.repo(owner="<agent or user>")
        code, data = self.make("A-1")
        self.assertEqual(code, 1)
        self.assertIn("GIT must be agent or user", self.messages(data))
        self.assertFalse((self.root / ".es/specs/A-1").exists())

    def test_no_branch_or_file_when_branching_fails(self):
        self.repo(commit=False)
        self.assertEqual(self.make("A-1")[0], 1)
        self.assertFalse((self.root / ".es/specs/A-1").exists())

    def test_branch_starts_from_local_base_not_origin(self):
        self.repo(commit=False)
        self.remote()
        self.git("add", ".es")
        self.git("commit", "-qm", "init, not pushed")
        self.write("app.txt", "edited\n")
        code, data = self.make()
        self.assertEqual((code, data["branch"]), (0, "feature/SPC-001-short-links"))
        self.assertTrue((self.root / ".es/project.md").is_file())
        self.assertEqual((self.root / "app.txt").read_text(), "edited\n")
        self.assertEqual(self.current(), "feature/SPC-001-short-links")

    def test_stops_when_neither_has_the_project_file(self):
        self.repo(commit=False)
        self.assertEqual(self.make("A-1")[0], 1)
        self.assertEqual(self.current(), "main")

    def test_git_refusal_is_shown_and_nothing_changes(self):
        self.repo()
        self.git("switch", "-qc", "work")
        self.write("app.txt", "on work\n")
        self.git("commit", "-qam", "change")
        self.write("app.txt", "mine\n")
        code, data = self.make("A-1")
        self.assertEqual(code, 1)
        self.assertIn("git refused", self.messages(data))
        self.assertEqual((self.current(), (self.root / "app.txt").read_text()), ("work", "mine\n"))
        self.assertFalse((self.root / ".es/specs").exists())

    def test_user_git_is_never_touched_and_calls_still_work(self):
        self.repo(owner="user")
        head = self.git("rev-parse", "HEAD")
        self.assertIsNone(self.make("A-1")[1]["branch"])
        self.spec("A-1")
        self.assertEqual(self.js("start", "A-1")[0], 0)
        code, data = self.js("commit", "--type", "feat", "--id", "A-1", "--message", "m",
                             ".es/specs/A-1/spec.md")
        self.assertEqual((code, data["action"], data["pending"]), (0, "none", ["C01", "C02"]))
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)

    def remote(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.git("init", "-q", "--bare", "-b", "main", folder.name)
        self.git("remote", "add", "origin", folder.name)
        self.git("push", "-q", "origin", "main")
        return folder.name

    def push_ahead(self, url, name, text="x\n"):
        """A commit on the remote's main that this project has not fetched."""
        with tempfile.TemporaryDirectory() as other:
            self.git("clone", "-q", url, other)
            path = Path(other) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            self.git("add", name, cwd=other)
            self.git("commit", "-qm", "ahead", cwd=other)
            self.git("push", "-q", "origin", "main", cwd=other)
            return self.git("rev-parse", "HEAD", cwd=other)

    def branches(self):
        return self.git("branch", "--format=%(refname:short)").splitlines()

    def test_a_remote_base_is_fetched_and_the_branch_starts_from_it(self):
        self.repo(BASE_BRANCH="origin/main")
        newest = self.push_ahead(self.remote(), "upstream.txt")
        self.write("app.txt", "not pushed\n")
        self.git("commit", "-qam", "not pushed")
        main = self.git("rev-parse", "main")
        code, data = self.make()
        self.assertEqual(code, 0, data)
        self.assertEqual(self.git("rev-parse", "HEAD"), newest)
        self.assertEqual(self.git("for-each-ref", "--format=%(upstream)", f"refs/heads/{data['branch']}"), "")
        self.assertEqual(self.git("rev-parse", "main"), main)

    def test_a_failed_fetch_creates_nothing_and_user_git_does_not_fetch(self):
        self.repo()
        self.remote()
        self.git("remote", "set-url", "origin", str(self.root / "gone"))
        for base in ("main", "origin/main"):
            self.write(".es/config.env", config(GIT="agent", BASE_BRANCH=base))
            code, data = self.make()
            self.assertEqual(code, 1, base)
            self.assertIn("git fetch failed", self.messages(data))
            self.assertIn("gone", self.messages(data))
            self.assertEqual(self.branches(), ["main"])
            self.assertFalse((self.root / ".es/specs").exists())
        self.write(".es/config.env", config(GIT="user"))
        head = self.git("rev-parse", "HEAD")
        self.assertEqual(self.make()[0], 0)
        self.assertEqual((self.branches(), self.git("rev-parse", "HEAD")), (["main"], head))

    def test_specs_only_on_the_remote_base_keep_their_ids(self):
        self.repo(BASE_BRANCH="origin/main")
        self.push_ahead(self.remote(), ".es/specs/SPC-001-x/spec.md", SPEC.format(id="SPC-001"))
        code, data = self.make("SPC-001")
        self.assertEqual(code, 1)
        self.assertIn("already has a spec on branch origin/main", self.messages(data))
        self.assertIn("go to its branch or update with git pull", data["errors"][0]["fix"])
        code, data = self.make_spec()
        self.assertEqual((code, data["id"]), (0, "SPC-002"))

    def test_any_branch_starts_a_spec_from_the_base(self):
        self.repo()
        self.spec_on_branch("A-1")
        self.git("branch", "release/1.2")
        for item_id, branch in (("A-2", "feature/A-1-x"), ("A-3", "release/1.2")):
            self.git("switch", "-q", branch)
            self.write("app.txt", branch + "\n")
            self.git("commit", "-qam", branch)
            code, data = self.make(item_id)
            self.assertEqual(code, 0, data)
            self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "main"))

    def test_a_remote_base_in_verify(self):
        self.repo(BASE_BRANCH="origin/main")
        self.push_ahead(self.remote(), "upstream.txt")
        made = self.make()[1]
        self.write(made["file"], SPEC.format(id="SPC-001"))
        self.write("feature.txt", "x\n")
        self.git("add", ".es", "feature.txt")
        self.git("commit", "-qm", "feature")
        data = self.js("verify")[1]
        self.assertEqual(data["scope"], f"what {made['branch']} changed relative to origin/main")
        self.assertEqual(data["changed"], sorted([made["file"], "feature.txt"]))
        self.git("switch", "-q", "main")
        self.assertTrue(self.js("verify")[1]["scope"].startswith("the whole project"))

    def test_start_stops_on_a_spec_that_only_the_remote_base_has(self):
        self.repo(BASE_BRANCH="origin/main")
        url = self.remote()
        self.push_ahead(url, ".es/specs/SPC-007-x/spec.md", SPEC.format(id="SPC-007"))
        self.git("fetch", "-q")
        code, data = self.js("start", "SPC-007")
        self.assertEqual(code, 1, data)
        self.assertIn("No spec for SPC-007 here", self.messages(data))
        self.assertIn("Go to its branch or update with git pull", data["errors"][0]["fix"])
        self.assertEqual((self.branches(), self.current()), (["main"], "main"))

    def commit(self, *files, kind="feat", item_id="FUN-001", message="expire links after 30 days"):
        ident = ["--id", item_id] if item_id else []
        return self.js("commit", "--type", kind, *ident, "--message", message, *files)

    def committed(self):
        return sorted(self.git("show", "--name-only", "--format=", "HEAD").split())

    def test_commit_message_follows_conventional_commits(self):
        self.repo()
        self.write("a.txt", "a")
        self.assertEqual(self.commit("a.txt")[0], 0)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "feat(FUN-001): expire links after 30 days")
        self.write("b.txt", "b")
        self.commit("b.txt", kind="chore", item_id=None, message="set up easy-spec")
        self.assertEqual(self.git("log", "-1", "--format=%s"), "chore: set up easy-spec")
        self.assertEqual(self.commit("b.txt", kind="nope")[0], 1)

    def test_committing_a_spec_shows_the_next_step(self):
        self.repo()
        self.spec("A-1")
        code, data = self.js("commit", "--type", "docs", "--id", "A-1", "--message", "add spec",
                             ".es/specs/A-1/spec.md")
        self.assertIn("Next step: es-code A-1", data["message"])

    def test_commit_checks_the_structure_first(self):
        self.repo()
        self.spec("A-1", SPEC.format(id="A-1").replace("1. T01", "1. T09"))
        head = self.git("rev-parse", "HEAD")
        code, data = self.commit(".es/specs/A-1/spec.md", item_id="A-1")
        self.assertEqual(code, 1)
        self.assertIn("T09", self.messages(data))
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.spec("A-1", COMMANDS.format(id="A-1"))
        self.proofs("- C01: command true -> 0", "- C02: PENDING, x", item_id="A-1")
        code, data = self.commit(".es/specs/A-1/spec.md", ".es/specs/A-1/proofs.md", item_id="A-1")
        self.assertEqual((code, data["pending"]), (0, ["C02"]))

    def test_signature_goes_in_the_footer(self):
        self.repo()
        self.write("a.txt", "a")
        line = "Co-Authored-By: A Model <noreply@example.com>"
        self.assertEqual(self.commit("a.txt", message=f"x {line}")[0], 1)
        code = self.js("commit", "--type", "fix", "--message", "x", "--footer", line, "a.txt")[0]
        self.assertEqual(code, 0)
        self.assertEqual(self.git("log", "-1", "--format=%s|%b").strip(), f"fix: x|{line}")

    def test_commit_takes_only_the_named_files(self):
        self.repo()
        self.write("gone.txt", "g")
        self.git("add", "gone.txt")
        self.git("commit", "-qm", "g")
        (self.root / "gone.txt").unlink()
        self.write("staged.txt", "user staged")
        self.git("add", "staged.txt")
        self.write("app.txt", "user edit\n")
        self.write("mine.txt", "m")
        code, data = self.commit("mine.txt", "gone.txt", "never-existed.txt")
        self.assertEqual((code, data["commit"]), (1, None), data)
        self.assertIn("never-existed.txt", data["message"])
        code, data = self.commit("mine.txt", "gone.txt")
        self.assertEqual(code, 0, data)
        self.assertEqual(self.committed(), ["gone.txt", "mine.txt"])
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "staged.txt")
        self.assertIn("app.txt", self.git("diff", "--name-only"))
        self.assertEqual(self.commit(".")[0], 1)

    def test_commit_stops_on_a_hook_and_never_skips_it(self):
        self.repo()
        hook = self.write(".git/hooks/pre-commit", "#!/bin/sh\necho 'lint failed' >&2\nexit 1\n")
        hook.chmod(0o755)
        head = self.git("rev-parse", "HEAD")
        self.write("a.txt", "a")
        code, data = self.commit("a.txt")
        self.assertEqual(code, 1)
        self.assertIn("lint failed", self.messages(data))
        self.assertEqual(self.git("rev-parse", "HEAD"), head)

    def test_first_commit_of_a_repository(self):
        self.git("init", "-q", "-b", "main")
        self.identify()
        self.project(GIT="agent")
        self.assertEqual(self.commit(".es/project.md", ".es/config.env", kind="chore", item_id=None)[0], 0)

    def test_ids_and_status_see_specs_on_other_branches(self):
        self.repo()
        self.spec_on_branch("SPC-001")
        self.assertEqual(self.js("id", "spc")[1]["id"], "SPC-002")
        self.write(".es/backlog/s.md", "# B\n\n## Items\n\n### SPC-001 — x\n")
        self.assertEqual(self.js("backlog")[1]["items"][0]["status"], "no-spec")  # status reads the folder
        self.git("switch", "-q", "feature/SPC-001-x")
        self.write(".es/backlog/s.md", "# B\n\n## Items\n\n### SPC-001 — x\n")
        self.assertEqual(self.js("backlog")[1]["items"][0]["status"], "spec")

class TitledFolders(Base):
    git, identify, repo = Git.git, Git.identify, Git.repo
    current, make, commit = Git.current, Git.make, Git.commit

    def filled(self, folder, item_id):
        self.write(f".es/specs/{folder}/spec.md", SPEC.format(id=item_id))

    def committed_spec(self, item_id, title, old=False):
        """A spec committed on its own branch, titled or ID-only, and main checked out."""
        file = Path(self.make(item_id, title=title)[1]["file"])
        folder = file.parent.name
        if old:
            (self.root / file).unlink()
            (self.root / file).parent.rmdir()
            folder = item_id
        self.filled(folder, item_id)
        self.git("add", ".es")
        self.git("commit", "-qm", item_id)
        self.git("switch", "-q", "main")
        return folder

    def test_new_spec_folder_carries_the_title(self):
        for owner in ("agent", "user"):
            with self.subTest(owner):
                self.setUp()
                self.repo(owner=owner)
                code, data = self.make_spec("--id", "SPC-001")
                self.assertEqual((code, data["file"]), (0, ".es/specs/SPC-001-short-links/spec.md"))
                branch = "feature/SPC-001-short-links" if owner == "agent" else None
                self.assertEqual(data["branch"], branch)
                self.assertEqual(self.current(), branch or "main")
                before = self.git("branch", "--format=%(refname:short)")
                self.assertEqual(self.make_spec("--id", "SPC-002", title="!!!")[0], 1)
                self.assertEqual(os.listdir(self.root / ".es/specs"), ["SPC-001-short-links"])
                self.assertEqual(self.git("branch", "--format=%(refname:short)"), before)

    def test_calls_find_titled_and_old_folders_by_id(self):
        for old in (False, True):
            with self.subTest(old=old):
                self.setUp()
                self.repo()
                folder = self.committed_spec("SPC-001", "Short links", old=old)
                self.git("switch", "-q", "feature/SPC-001-short-links")
                self.write(".es/backlog/s.md", "# B\n\n## Items\n\n### SPC-001 — x\n")
                self.assertEqual(self.js("backlog")[1]["items"][0]["status"], "spec")
                code, data = self.js("start", "SPC-001")
                self.assertEqual((code, data["spec"], data["proofs"]),
                                 (0, f".es/specs/{folder}/spec.md", f".es/specs/{folder}/proofs.md"))
                self.assertEqual(self.js("check", "SPC-001")[1]["pending"], ["C01", "C02"])
                item = self.js("backlog")[1]["items"][0]
                self.assertEqual((item["status"], item["pending"]), ("pending", ["C01", "C02"]))
                code, data = self.commit(data["proofs"], item_id="SPC-001")
                self.assertEqual((code, data["pending"]), (0, ["C01", "C02"]))

    def test_committing_a_new_spec_names_only_the_id(self):
        self.repo()
        file = self.make_spec("--id", "SPC-001")[1]["file"]
        self.filled("SPC-001-short-links", "SPC-001")
        for item_id in ("SPC-001", None):
            code, data = self.commit(file, kind="docs", item_id=item_id, message=f"add spec {item_id}")
            self.assertEqual(code, 0, data)
            self.assertIn("Next step: es-code SPC-001\n", data["message"])
            self.write(file, SPEC.format(id="SPC-001") + "\n")

    def test_used_ids_are_seen_in_titled_and_old_folders(self):
        for old in (False, True):
            for here in (False, True):
                with self.subTest(old=old, here=here):
                    self.setUp()
                    self.repo()
                    self.committed_spec("SPC-001", "Short links", old=old)
                    if here:
                        self.git("switch", "-q", "feature/SPC-001-short-links")
                    self.assertEqual(self.js("id", "spc")[1]["id"], "SPC-002")
                    before = self.git("status", "--porcelain", "-uall")
                    code, data = self.make_spec("--id", "SPC-001", title="Other title")
                    self.assertEqual(code, 1)
                    self.assertIn("already has a spec", self.messages(data))
                    self.assertEqual(self.git("status", "--porcelain", "-uall"), before)
                    self.assertNotIn("other-title", self.git("branch", "--format=%(refname:short)"))

    def test_similar_ids_are_not_mistaken(self):
        self.repo()
        specs = (("FUN-1", "2 factor"), ("FUN-10", "ten"), ("FUN-1-2", "nested"))
        for item_id, title in specs:
            self.committed_spec(item_id, title)
        code, data = self.js("start", "FUN")
        self.assertEqual((code, self.current()), (1, "main"))
        self.assertIn("No spec for FUN here", self.messages(data))
        for item_id, title in specs:
            tail = f"{item_id}-{title.replace(' ', '-')}"
            self.git("switch", "-q", f"feature/{tail}")
            code, data = self.js("start", item_id)
            self.assertEqual((code, data["spec"]), (0, f".es/specs/{tail}/spec.md"), data)
            (self.root / data["proofs"]).unlink()
        self.git("switch", "-q", "main")
        code, data = self.make_spec("--id", "FUN", title="Own")
        self.assertEqual((code, data["branch"], data["file"]),
                         (0, "feature/FUN-own", ".es/specs/FUN-own/spec.md"), data)

class Verify(Base):
    """es-verify: scope, proofs, documents and the next step, as `verify`, `doc`, `check` and `commit` see them."""

    git, identify, repo, current = Git.git, Git.identify, Git.repo, Git.current

    def commit(self, message, date=None):
        self.git("add", "-A")
        if date:
            os.environ["GIT_COMMITTER_DATE"] = os.environ["GIT_AUTHOR_DATE"] = f"2026-01-{date:02d}T00:00:00Z"
            self.addCleanup(os.environ.pop, "GIT_COMMITTER_DATE", None)
            self.addCleanup(os.environ.pop, "GIT_AUTHOR_DATE", None)
        self.git("commit", "-qm", message)

    def document(self, name, ids, title, files=""):
        lines = (f"Specs: {ids}\n" if ids else "") + (f"Files: {files}\n" if files else "")
        return self.write(f"docs/{name}.md", f"# {title}\n\n{lines}\nText of {title}.\n")

    def verify(self, *args):
        code, data = self.js("verify", *args)
        self.assertNotIn("Unknown command", str(data))
        return code, data, self.es("verify", *args).stdout

    def state(self):
        return self.git("status", "--porcelain", "-uall"), self.git("rev-parse", "HEAD"), self.current()

    def test_branch_scope_is_what_changed_and_base_is_the_whole_project(self):
        self.repo(VERIFY_DOCS="yes")
        self.spec("SPC-001")
        self.write("old.py", "one\n")
        self.write("free.py", "one\n")
        self.write("other.py", "one\n")
        self.commit("feat(SPC-001): old")
        self.document("old", "SPC-001", "Old behaviour", "old.py")
        self.document("free", "", "Free behaviour", "free.py")
        self.document("untouched", "", "Untouched", "other.py")
        self.commit("docs: old")
        self.git("switch", "-qc", "feature/SPC-002-new")
        self.spec("SPC-002")
        self.write("committed.py", "x\n")
        self.commit("feat(SPC-002): new")
        self.write("old.py", "two\n")
        self.write("free.py", "two\n")
        self.write("untracked.py", "x\n")
        before = self.state()
        code, data, out = self.verify()
        self.assertEqual(data["changed"], [".es/specs/SPC-002/spec.md", "committed.py", "free.py",
                                           "old.py", "untracked.py"])
        self.assertEqual([s["id"] for s in data["specs"]], ["SPC-002"])
        self.assertEqual(data["documents"], [])
        self.assertEqual(data["stale"], [{"file": "docs/free.md", "title": "Free behaviour"},
                                         {"file": "docs/old.md", "title": "Old behaviour"}])
        self.assertIsNone(data["uncovered"])
        self.assertIn("docs/old.md — Old behaviour", out)
        self.assertNotIn("Text of Old", out)
        self.assertIn("- src/fees.py", out)  # the rules keep file names
        self.assertNotIn("docs/untouched.md", out)
        self.assertEqual(self.state(), before)
        self.git("stash", "-q", "-u")
        self.git("switch", "-q", "main")
        self.spec("SPC-003")
        self.write("loose.py", "x\n")
        before = self.state()
        code, data, out = self.verify()
        self.assertIn("the whole project", out)
        self.assertEqual(sorted(s["id"] for s in data["specs"]), ["SPC-001", "SPC-003"])
        self.assertEqual(data["uncovered"], ["app.txt"])
        self.assertEqual(self.state(), before)
        self.assertEqual(self.es("doc", "docs/free.md", "app.txt").returncode, 0)
        self.assertEqual(self.verify()[1]["uncovered"], [])
        self.write(".es/config.env", config(GIT="agent", VERIFY_DOCS="no"))
        code, data, out = self.verify()
        self.assertIsNone(data["uncovered"])
        self.assertNotIn("no document covers ---", out)

    def test_all_is_the_whole_project_on_any_branch(self):
        self.repo(VERIFY_DOCS="yes")
        self.spec("SPC-001")
        self.write("old.py", "one\n")
        self.commit("feat(SPC-001): old")
        on_base = self.verify()[1]
        self.assertEqual(self.verify("all")[1], on_base)
        self.git("switch", "-qc", "docs/all")
        self.write("loose.py", "x\n")
        self.commit("chore: loose")
        before = self.state()
        code, data, out = self.verify("all")
        self.assertTrue(out.startswith("Scope: the whole project (on docs/all).\n"), out[:200])
        self.assertEqual((data["changed"], [s["id"] for s in data["specs"]]), ([], ["SPC-001"]))
        self.assertEqual(data["uncovered"], ["app.txt", "loose.py", "old.py"])
        self.assertEqual(data["open"], [])
        self.assertEqual(self.state(), before)
        self.assertEqual(self.verify()[1]["specs"], [])  # without the argument, only what the branch changed
        self.write("docs/all.md", "# All\n\nFiles: app.txt, loose.py, old.py\n\n## Purpose\n\nX.\n\n"
                                  "## Behavior\n\nY.\n")
        result = self.es("commit", "--type", "docs", "--message", "document all", "docs/all.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.current(), "docs/all")

    def test_all_keeps_the_open_delivery_of_the_branch(self):
        self.repo()
        self.spec("SPC-001")
        self.commit("docs(SPC-001): on the base")
        self.git("switch", "-qc", "feature/SPC-002-x")
        self.spec("SPC-002")
        self.commit("docs(SPC-002): add spec")
        self.assertEqual(self.open_delivery("all"), ["SPC-002"])
        self.assertEqual(sorted(s["id"] for s in self.verify("all")[1]["specs"]), ["SPC-001", "SPC-002"])

    def test_all_with_git_in_the_users_hands_is_the_same_as_no_argument(self):
        self.repo("user", VERIFY_DOCS="yes")
        self.spec("SPC-001")
        self.commit("feat(SPC-001): old")
        self.git("switch", "-qc", "docs/all")
        self.assertEqual(self.verify("all"), self.verify())

    def test_user_git_verifies_the_folder_and_never_compares_branches(self):
        self.repo("user", VERIFY_DOCS="yes")
        self.spec("SPC-001")
        self.write("old.py", "one\n")
        self.commit("feat(SPC-001): old")
        self.document("old", "", "Old behaviour", "old.py")
        self.git("switch", "-qc", "feature/SPC-002-new")
        self.spec("SPC-002")
        self.commit("feat(SPC-002): new")
        self.write("old.py", "two\n")
        before = self.state()
        for base in ("main", "gone"):
            self.write(".es/config.env", config(VERIFY_DOCS="yes", BASE_BRANCH=base))
            code, data, out = self.verify()
            self.assertEqual((code, data["scope"], data["changed"]), (1, "the whole project", []))
            self.assertEqual([s["id"] for s in data["specs"]], ["SPC-002", "SPC-001"])
            self.assertEqual([s["files"] for s in data["specs"]], [[], []])
            self.assertEqual(data["uncovered"], ["app.txt"])
            for outputs in (out, self.verify("SPC-001")[2], self.es("start", "SPC-001").stdout):
                self.assertNotRegex(outputs.split("--- rules")[0], "(?i)branch")
        self.git("checkout", "-q", "--", ".es/config.env")
        self.assertEqual(self.state()[1:], before[1:])

    def test_uncovered_files_without_git(self):
        self.project(VERIFY_DOCS="yes")
        code, data = self.js("verify")
        self.assertEqual((code, data["uncovered"]), (0, None))
        self.assertIn("not a git repository", self.es("verify").stdout)

    def open_delivery(self, *args):
        _, data, out = self.verify(*args)
        self.assertIn(f"\nOpen delivery: {', '.join(data['open']) or 'none'}.\n", out)
        return data["open"]

    def test_the_open_delivery_is_the_spec_of_the_current_branch(self):
        self.repo()
        self.spec("SPC-001")
        self.commit("docs(SPC-001): on the base")
        self.assertEqual((self.open_delivery(), self.open_delivery("SPC-001")), ([], []))
        self.git("switch", "-qc", "feature/SPC-002-x")
        self.spec("SPC-002")
        self.commit("docs(SPC-002): add spec")
        self.assertEqual((self.open_delivery(), self.open_delivery("SPC-002")), (["SPC-002"], ["SPC-002"]))
        self.assertEqual(self.open_delivery("SPC-001"), [])  # no branch of its own: verified from here
        self.git("switch", "-qc", "chore/tidy")
        self.assertEqual(self.open_delivery(), [])

    def test_with_git_in_the_users_hands_the_open_delivery_is_the_id_asked(self):
        self.project()
        self.spec("SPC-001")
        self.assertEqual((self.open_delivery("SPC-001"), self.open_delivery()), (["SPC-001"], []))

    def test_documented_specs_from_newest_to_oldest(self):
        self.repo(VERIFY_DOCS="yes")
        for day, item_id in ((1, "SPC-002"), (2, "SPC-003"), (3, "SPC-001")):
            self.spec(item_id)
            self.commit(f"docs({item_id}): add spec", date=day)
        self.spec("SPC-004")
        self.document("links", "SPC-002", "Links")
        data = self.verify()[1]
        self.assertEqual([(s["id"], s["documented"]) for s in data["specs"]],
                         [("SPC-004", False), ("SPC-001", False), ("SPC-003", False), ("SPC-002", True)])
        self.assertEqual(data["documents"], [{"file": "docs/links.md", "title": "Links"}])
        self.assertEqual([len(s["criteria"]) for s in data["specs"]], [2, 2, 2, 0])
        self.write(".es/config.env", config(GIT="agent", VERIFY_DOCS="no"))
        code, data, out = self.verify()
        self.assertEqual([s["id"] for s in data["specs"]], ["SPC-004", "SPC-001", "SPC-003", "SPC-002"])
        self.assertEqual([s["documented"] for s in data["specs"]], [False, False, False, True])
        self.assertEqual([len(s["criteria"]) for s in data["specs"]], [2, 2, 2, 2])
        self.assertEqual((data["documents"], data["stale"]), ([], []))
        self.assertNotIn("docs/links.md", out)

    def test_doc_creates_and_adds_to_the_lines(self):
        self.repo()
        for item_id in ("SPC-001", "SPC-002"):
            self.spec(item_id)
        self.write("src/a.py", "x\n")
        path = self.root / "docs/links.md"
        self.write("docs/guide.md", "# Guide\n")  # docs/ has a format of its own
        self.assertEqual(self.es("doc", "docs/links.md", "SPC-001").returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), "Specs: SPC-001\n")
        path.write_bytes(b"# Links\r\n\r\nSpecs: SPC-001\r\n\r\nSpecs are short.\r\n")
        self.assertEqual(self.es("doc", "docs/links.md", "SPC-002", "src/a.py").returncode, 0)
        self.assertEqual(path.read_bytes(), b"# Links\r\n\r\nSpecs: SPC-001, SPC-002\r\n\r\nSpecs are short.\r\n"
                                            b"\r\n## Files\r\n- src/a.py\r\n")
        other = self.write("docs/old.md", "# Old\n\nText.\nMore.\n")
        self.assertEqual(self.es("doc", "docs/old.md", "SPC-001", "src/a.py").returncode, 0)
        self.assertEqual(other.read_text(encoding="utf-8"),
                         "# Old\n\nSpecs: SPC-001\n\nText.\nMore.\n\n## Files\n- src/a.py\n")
        self.assertEqual(self.es("doc", "docs/new.md", "./src/a.py").returncode, 0)
        self.assertEqual((self.root / "docs/new.md").read_text(encoding="utf-8"), "## Files\n- src/a.py\n")
        self.assertEqual(self.es("check", "docs/new.md").returncode, 0)

        for args in (("notes.md", "SPC-001"), ("docs/../notes.md", "SPC-001"), ("docs/other.md", "SPC-009"),
                     ("docs/other.md", "src/none.py"), ("docs/links.md", "src/a.py", "SPC-009"), ("docs/other.md",)):
            before = path.read_bytes()
            self.assertEqual(self.es("doc", *args).returncode, 1, args)
            self.assertEqual(path.read_bytes(), before)
            self.assertFalse((self.root / "notes.md").exists())
            self.assertFalse((self.root / "docs/other.md").exists())

    def test_doc_alone_converts_the_former_line_into_the_files_section(self):
        self.repo()
        for name in ("b.py", "A.py", "lib/x.py"):
            self.write(name, "x\n")
        text = "# Own\n\nSpecs: SPC-001\nFiles: b.py, lib/, A.py\n\n## Overview\nKept  as is.\n\n\n- an item\n"
        path = self.write("docs/own.md", text)  # a format of the project: no Purpose or Behavior
        self.commit("docs: own")
        result = self.es("doc", "docs/own.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        converted = ("# Own\n\nSpecs: SPC-001\n\n## Overview\nKept  as is.\n\n\n- an item\n"
                     "\n## Files\n- A.py\n- b.py\n- lib/\n")
        self.assertEqual(path.read_text(encoding="utf-8"), converted)
        self.assertEqual(result.stdout.splitlines(),
                         ["docs/own.md", "  Specs: SPC-001", "  ## Files", "  - A.py", "  - b.py", "  - lib/"])
        self.assertEqual(self.es("doc", "docs/own.md").returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), converted)
        self.assertEqual(self.es("check", "docs/own.md").returncode, 0)

        # a section that is not last moves to the end; a comment after it stays
        self.write("docs/own.md", "# Own\n\n## Files\n\n- b.py\n\n<!-- note -->\n\n## Overview\nText.\n")
        self.assertEqual(self.es("doc", "docs/own.md", "A.py").returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"),
                         "# Own\n\n<!-- note -->\n\n## Overview\nText.\n\n## Files\n- A.py\n- b.py\n")

    def test_es_spec_and_es_code_read_the_files_section(self):
        self.repo()
        self.write("src/fees.py", "x\n")
        self.write("src/rules/a.py", "x\n")
        self.write("docs/fees.md", "# Late fees\n\nSpecs: SPC-001\n\n## Files\n- src/fees.py\n- src/rules/\n")
        self.spec("SPC-001", SPEC.format(id="SPC-001").replace("Demo.", "See `src/rules/a.py`."))
        listed = "docs/fees.md \u2014 Late fees (Files: src/fees.py, src/rules/)"
        self.assertIn(listed, self.es("spec", "new").stdout)
        self.assertIn("docs/fees.md \u2014 Late fees\n", self.es("start", "SPC-001").stdout)

    def test_the_files_section_is_read_like_the_former_line(self):
        self.repo(VERIFY_DOCS="yes")
        self.write("a.py", "x\n")
        self.write("lib/x.py", "x\n")
        self.commit("chore: files")
        self.write("docs/links.md", "## Files\n- a.py\n- lib/\n")
        data = self.verify()[1]
        self.assertEqual((data["uncovered"], data["errors"]), (["app.txt"], []))
        self.assertEqual(data["documents"], [{"file": "docs/links.md", "title": ""}])
        for body, line in (("- a.py\n- gone.py\n", 5), ("- a.py\n- a.py\n", 5), ("a.py\n", 4), ("", 3)):
            self.write("docs/links.md", f"# Links\n\n## Files\n{body}")
            code, data = self.js("check", "docs/links.md")
            self.assertEqual((code, data["errors"][0]["line"]), (1, line), (body, data))

    def test_doc_does_not_add_the_section_inside_an_unclosed_block(self):
        self.repo()
        self.write("a.py", "x\n")
        path = self.write("docs/x.md", "# X\n\n```\ncode\n")
        self.assertEqual(self.es("doc", "docs/x.md", "a.py").returncode, 1)
        self.assertEqual(path.read_text(encoding="utf-8"), "# X\n\n```\ncode\n")

    def test_bad_lines_and_removed_files_stop_check_and_commit(self):
        self.repo()
        self.spec("SPC-001")
        self.write("a.py", "x\n")
        self.write("b.py", "x\n")
        self.write("docs/guide.md", "# Guide\n")  # docs/ has a format of its own
        self.git("add", "-A")
        self.git("commit", "-qm", "start files")
        head = self.git("rev-parse", "HEAD")

        def refused(text, line):
            self.write("docs/links.md", f"# Links\n\n{text}")
            code, data = self.js("check", "docs/links.md")
            self.assertEqual(code, 1, text)
            error = data["errors"][0]
            self.assertEqual((error["file"], error["line"]), ("docs/links.md", line), data)
            self.assertTrue(error["fix"])
            code, data = self.js("commit", "--type", "docs", "--message", "m", "docs/links.md")
            self.assertEqual((code, data["commit"]), (1, None), text)
            self.assertEqual(self.git("rev-parse", "HEAD"), head)

        for label, one, two in (("Specs", "SPC-001", "SPC-002"), ("Files", "a.py", "b.py")):
            refused(f"{label}:\n", 3)
            refused(f"{label}: {one}\n{label}: {two}\n", 4)
            refused(f"{label}: {one}, {one}\n", 3)

        (self.root / "b.py").unlink()
        refused("Files: a.py, b.py\n", 3)
        code, data = self.js("verify")
        self.assertNotIn("docs/links.md", [e["file"] for e in data["errors"]])  # docs are not used
        self.write(".es/config.env", config(GIT="agent", VERIFY_DOCS="yes"))
        code, data = self.js("verify")
        self.assertIn(("docs/links.md", 3), [(e["file"], e["line"]) for e in data["errors"]])
        self.assertEqual(self.es("doc", "docs/links.md").returncode, 0)
        self.assertEqual((self.root / "docs/links.md").read_text(encoding="utf-8"), "# Links\n\n## Files\n- a.py\n")
        self.assertEqual(self.js("check", "docs/links.md")[0], 0)
        self.assertEqual(self.js("commit", "--type", "docs", "--message", "m", "docs/links.md")[0], 0)

        self.write("docs/links.md", "# Links\n\nSpecs: GONE-7\nFiles: b.py\n\nText.\n")
        self.assertEqual(self.es("doc", "docs/links.md").returncode, 0)
        self.assertEqual((self.root / "docs/links.md").read_text(encoding="utf-8"),
                         "# Links\n\nSpecs: GONE-7\n\nText.\n")
        self.assertEqual(self.js("check", "docs/links.md")[0], 0)
        self.assertEqual(self.js("commit", "--type", "docs", "--message", "m", "docs/links.md")[0], 0)

    def test_a_folder_in_the_files_line_covers_what_is_inside(self):
        self.repo(VERIFY_DOCS="yes")
        for name in ("lib/a.py", "lib/deep/b.py", "library.py"):
            self.write(name, "x\n")
        self.commit("feat: files")
        self.assertEqual(self.es("doc", "docs/lib.md", "lib/a.py", "library.py").returncode, 0)
        self.assertEqual(self.es("doc", "docs/lib.md", "./lib/", "lib/deep/b.py").returncode, 0)
        path = self.root / "docs/lib.md"
        self.assertTrue(path.read_text(encoding="utf-8").endswith("\n## Files\n- lib/\n- library.py\n"))
        self.assertEqual(self.verify()[1]["uncovered"], ["app.txt"])
        self.write("docs/lib.md", "# Lib\n\nFiles: lib/\n\n## Purpose\np\n\n## Behavior\nb\n")
        self.assertEqual(self.js("check", "docs/lib.md")[0], 0)
        self.commit("docs: lib")
        self.git("switch", "-qc", "work")
        self.write("lib/deep/new.py", "x\n")
        self.assertEqual([d["file"] for d in self.verify()[1]["stale"]], ["docs/lib.md"])

        before = path.read_bytes()
        for bad in ("gone/", "library.py/", "./", "lib"):
            self.assertEqual(self.es("doc", "docs/lib.md", bad).returncode, 1, bad)
            self.assertEqual(path.read_bytes(), before, bad)
        self.write("docs/lib.md", "# Lib\n\nFiles: library.py, gone/\n")
        code, data = self.js("check", "docs/lib.md")
        self.assertEqual((code, data["errors"][0]["line"]), (1, 3))
        self.assertIn("folder gone/ does not exist", data["errors"][0]["message"])
        self.assertEqual(self.es("doc", "docs/lib.md").returncode, 0)
        self.assertTrue(path.read_text(encoding="utf-8").endswith("\n## Files\n- library.py\n"))

    def proof_project(self, *proofs, item_id="FUN-1", types=("unit", "api")):
        text = SPEC.format(id=item_id).replace("C01 [api]", f"C01 [{types[0]}]").replace("C02 [unit]", f"C02 [{types[1]}]")
        self.spec(item_id, text)
        self.proofs(*proofs, item_id=item_id)

    def test_one_spec_with_its_proofs_files_and_documents(self):
        self.repo(VERIFY_DOCS="yes")
        self.write("app.py", "x\n")
        self.write("shared.py", "x\n")
        self.commit("feat(OLD-1): shared")
        self.document("shared", "OLD-1", "Shared", "shared.py")
        self.document("mine", "FUN-1", "Mine")
        self.commit("docs: documents")
        self.git("switch", "-qc", "feature/FUN-1-x")
        self.write("tests/t.py", "import x\n\ndef test_a():\n    pass\n")
        self.proof_project("- C01: tests/t.py - T.test_a", "- C02: tests/t.py::test_missing")
        self.write("shared.py", "y\n")
        self.commit("feat(FUN-1): mine")
        self.write("ten.py", "x\n")
        self.commit("feat(FUN-10): ten")
        self.write("part.py", "x\n")
        self.commit("feat(FUN-1-2): part")
        self.spec("FUN-10")
        self.write("loose.py", "x\n")

        code, data, out = self.verify("FUN-1")
        self.assertEqual(code, 0, data)  # a documented spec: its documents are compared, not its proofs
        self.assertEqual([s["id"] for s in data["specs"]], ["FUN-1"])
        self.assertEqual(data["documents"], [{"file": "docs/mine.md", "title": "Mine"}])
        self.assertEqual(data["stale"], [{"file": "docs/shared.md", "title": "Shared"}])

        (self.root / "docs/mine.md").unlink()
        code, data, out = self.verify("FUN-1")
        self.assertEqual(code, 1)
        first, second = data["specs"][0]["criteria"]
        self.assertEqual((first["code"], first["proof"], first["test"]),
                         ("C01", "tests/t.py - T.test_a", ["tests/t.py:3"]))
        self.assertIn("test_missing", self.messages(data))
        self.assertEqual({(e["file"], e["line"]) for e in data["errors"]}, {(".es/specs/FUN-1/proofs.md", 4)})
        self.assertEqual(data["specs"][0]["files"], ["loose.py", "shared.py", "tests/t.py"])
        self.assertIn("tests/t.py:3", out)

        self.proofs("- C01: command true -> 0", "- C02: PENDING", item_id="FUN-1")
        data = self.verify("FUN-1")[1]
        found = self.messages(data)
        self.assertIn("C01 is [unit]", found)
        self.assertIn("C02 is PENDING", found)

        self.git("stash", "-q", "-u")
        self.git("switch", "-q", "main")
        self.assertIn("No spec for FUN-1 here", self.messages(self.js("verify", "FUN-1")[1]))
        self.assertEqual(self.current(), "main")
        self.git("switch", "-q", "feature/FUN-1-x")
        data = self.js("verify", "FUN-1")[1]
        self.assertEqual(data["specs"][0]["files"], ["shared.py", "tests/t.py"])

        code, data = self.js("verify", "NO-1")
        self.assertEqual(code, 1)
        self.assertIn("No spec for NO-1", self.messages(data))

    def test_files_on_the_base_and_none_at_all(self):
        self.repo()
        self.proof_project("- C01: command true", "- C02: command true", types=("command", "general"))
        self.commit("docs: spec")
        self.write("loose.py", "x\n")
        code, data, out = self.verify("FUN-1")
        self.assertEqual((code, data["errors"], data["specs"][0]["files"]), (0, [], []))
        self.assertIn("search the code", out)
        self.write("app.py", "x\n")
        self.git("add", "app.py")
        self.git("commit", "-qm", "fix(FUN-1): on the base")
        self.assertEqual(self.verify("FUN-1")[1]["specs"][0]["files"], ["app.py"])

    def test_proof_forms_by_type(self):
        self.repo("user")
        self.write("tests/t.py", "test('caps the fee, per customer')\n")
        self.write("evals/one/prompt.txt", "x\n")
        good = (("unit", "tests/t.py - caps the fee, per customer"), ("ui", "`tests/t.py` -> 1 passed"),
                ("prompt-eval", "evals/one - sonnet, 3 runs"), ("command", "command make -> exit 0"),
                ("general", "seen by hand"))
        for kind, proof in good:
            self.proof_project(f"- C01: {proof}", "- C02: command true", types=(kind, "command"))
            self.assertEqual(self.verify("FUN-1")[1]["errors"], [], proof)
        bad = (("migration", "evals/one"), ("integration", "ran it"), ("prompt-eval", "sonnet, 3 runs"),
               ("command", "make -> exit 0"), ("unit", "tests/gone.py - x"))
        for kind, proof in bad:
            self.proof_project(f"- C01: {proof}", "- C02: command true", types=(kind, "command"))
            code, data = self.js("verify", "FUN-1")
            self.assertEqual((code, len(data["errors"]), data["errors"][0]["line"]), (1, 1, 3), (proof, data))

    def test_doc_on_a_document_without_a_final_newline(self):
        self.repo()
        self.spec("SPC-001")
        self.write("src/a.py", "x\n")
        for end in ("\n", "\r\n"):
            path = self.write("docs/x.md", f"# X{end}{end}Specs: SPC-001")
            self.assertEqual(self.es("doc", "docs/x.md", "src/a.py").returncode, 0)
            self.assertEqual(path.read_bytes().decode().splitlines(), ["# X", "", "Specs: SPC-001", "", "## Files", "- src/a.py"])

    def test_doc_creates_the_model_unless_docs_has_its_own_format(self):
        self.repo()
        self.spec("SPC-001")
        self.write("a.py", "x\n")
        self.assertEqual(self.es("doc", "docs/links.md", "SPC-001", "a.py").returncode, 0)
        text = (self.root / "docs/links.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# <Feature>\n\nSpecs: SPC-001\n\n## Purpose\n<"), text)
        self.assertTrue(text.endswith(">\n\n## Files\n- a.py\n"), text)
        self.assertEqual([line for line in text.splitlines() if line.startswith("## ")],
                         ["## Purpose", "## Behavior", "## Limits", "## Files"])
        self.assertEqual(self.es("doc", "docs/links.txt", "a.py").returncode, 0)
        self.assertEqual((self.root / "docs/links.txt").read_text(encoding="utf-8"), "## Files\n- a.py\n")

        for committed in (False, True):
            with self.subTest(committed=committed):
                self.setUp()
                self.repo()
                self.write("a.py", "x\n")
                self.write("docs/guide.md", "# Guide\n\n## Overview\nText.\n")
                if committed:
                    self.commit("docs: guide")
                self.assertEqual(self.es("doc", "docs/links.md", "a.py").returncode, 0)
                self.assertEqual((self.root / "docs/links.md").read_text(encoding="utf-8"), "## Files\n- a.py\n")
                self.assertEqual(self.es("check", "docs/links.md").returncode, 0)
                self.assertEqual(self.js("commit", "--type", "docs", "--message", "m", "docs/links.md")[0], 0)

    def test_check_and_commit_validate_purpose_and_behavior(self):
        self.repo()
        self.write("a.py", "x\n")
        head = self.git("rev-parse", "HEAD")
        top = "# Links\n\nFiles: a.py\n\n"
        bad = (("## Behavior\nb\n", 1), ("## Purpose\np\n", 1), ("## Objetivo\np\n\n## Behavior\nb\n", 1),
               ("## Purpose\n\n## Behavior\nb\n", 5), ("## Behavior\nb\n\n## Purpose\np\n", 5),
               ("## Purpose\n<what it does and for whom, in a few lines>\n\n## Behavior\nb\n", 6))
        for body, line in bad:
            self.write("docs/links.md", top + body)
            code, data = self.js("check", "docs/links.md")
            self.assertEqual((code, [(e["file"], e["line"]) for e in data["errors"]]),
                             (1, [("docs/links.md", line)]), (body, data))
            self.assertTrue(data["errors"][0]["fix"])
            code, data = self.js("commit", "--type", "docs", "--message", "m", "docs/links.md")
            self.assertEqual((code, data["commit"]), (1, None), body)
            self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.write("docs/notes.md", "# Notes\n\nNo lines, so not one of es-verify.\n")
        self.assertEqual(self.es("check", "docs/notes.md").returncode, 0)
        self.write("docs/links.md", top + "## Purpose\np\n\n## Behavior\n### Sorting\nb with `<Feature>`\n")
        self.assertEqual(self.es("check", "docs/links.md").returncode, 0)
        self.assertEqual(self.js("commit", "--type", "docs", "--message", "m", "docs/links.md", "docs/notes.md")[0], 0)
        self.write("docs/more.md", "# More\n\nFiles: a.py\n\nText.\n")  # a model document is committed
        self.assertEqual(self.es("check", "docs/more.md").returncode, 1)

    def test_empty_proof_is_no_proof(self):
        self.repo()
        head = self.git("rev-parse", "HEAD")
        record = ".es/specs/FUN-1/proofs.md"
        for empty in ("", "``", "` `"):
            self.proof_project(f"- C01: {empty}", "- C02: command true", types=("unit", "command"))
            for args in (("check", "FUN-1"), ("verify", "FUN-1"),
                         ("commit", "--type", "feat", "--message", "m", record)):
                code, data = self.js(*args)
                self.assertEqual(code, 1, (empty, args))
                self.assertEqual([(e["file"], e["line"], e["message"]) for e in data["errors"]],
                                 [(record, 3, "C01 has no proof.")], (empty, args))
            self.assertEqual(self.git("rev-parse", "HEAD"), head)

    def test_commit_never_leaves_a_file_or_the_record_out_in_silence(self):
        self.repo()
        self.spec(text=COMMANDS.format(id="SPC-001"))
        self.write("tests/t.py", "def test_a(): pass\n")
        self.write("app.py", "x = 1\n")
        record = ".es/specs/SPC-001/proofs.md"
        head = self.git("rev-parse", "HEAD")

        def commit(*files):
            done = self.es("commit", "--type", "feat", "--id", "SPC-001", "--message", "m", *files)
            return done.returncode, done.stdout + done.stderr

        for owner in ("agent", "user"):
            self.es("config", f"GIT={owner}")
            for files, said in ((("app.py", record), record), (("app.py", "gone.py"), "gone.py"),
                                (("app.py", "tests/t.py"), record)):
                with self.subTest(owner=owner, files=files):
                    code, output = commit(*files)
                    self.assertEqual(code, 1, output)
                    self.assertIn(said, output)
                    self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.es("config", "GIT=agent")
        self.proofs("- C01: command true", "- C02: command true")
        code, output = commit("app.py", "tests/t.py", record)
        self.assertEqual(code, 0, output)
        (self.root / "app.py").unlink()
        code, output = commit("app.py", record)
        self.assertEqual(code, 0, "a deleted file is part of the delivery: " + output)

    def test_next_step_after_each_commit(self):
        self.repo()
        self.spec(text=COMMANDS.format(id="SPC-001"))
        self.proofs("- C01: command true", "- C02: command true")
        data = self.js("commit", "--type", "feat", "--id", "SPC-001", "--message", "m",
                       ".es/specs/SPC-001/spec.md", ".es/specs/SPC-001/proofs.md")[1]
        first = data["message"].split("\nARTIFACT_LANGUAGE")[0]
        self.assertTrue(first.endswith("Next step: es-verify SPC-001"), first)
        self.spec("SPC-002", COMMANDS.format(id="SPC-002"))
        for owner in ("agent", "user"):
            self.es("config", f"GIT={owner}")
            self.proofs("- C01: command true", "- C02: PENDING, no token")
            data = self.js("commit", "--type", "feat", "--id", "SPC-001", "--message", "m",
                           ".es/specs/SPC-001/proofs.md")[1]
            first = data["message"].split("\nARTIFACT_LANGUAGE")[0]
            self.assertTrue(first.endswith("PENDING: C02. Next step: es-code SPC-001"), first)
        self.es("config", "GIT=agent")
        data = self.js("commit", "--type", "docs", "--id", "SPC-002", "--message", "add spec",
                       ".es/specs/SPC-002/spec.md")[1]
        self.assertTrue(data["message"].split("\nARTIFACT_LANGUAGE")[0].endswith("Next step: es-code SPC-002"))

    def test_check_and_commit_refuse_the_proof_forms_verify_refuses(self):
        self.repo()
        self.spec(text=SPEC.format(id="SPC-001").replace("[api]", "[prompt-eval]"))
        self.write("evals/real.py", "x = 1\n")
        record = ".es/specs/SPC-001/proofs.md"
        head = self.git("rev-parse", "HEAD")
        self.proofs("- C01: evals/gone - 3/3 with a model", "- C02: PENDING")
        for target in (record, "SPC-001"):
            code, data = self.js("check", target)
            self.assertEqual(code, 1, data)
            self.assertIn("C01 is [prompt-eval]", self.messages(data))
        done = self.es("commit", "--type", "feat", "--id", "SPC-001", "--message", "m", record)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("C01 is [prompt-eval]", done.stdout + done.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.spec("SPC-002")
        self.proofs("- C01: command true", "- C02: command true", item_id="SPC-002")
        done = self.es("commit", "--type", "feat", "--id", "SPC-002", "--message", "m",
                       ".es/specs/SPC-002/proofs.md")
        self.assertEqual(done.returncode, 1, "an [api] proof takes a file of the project")
        self.proofs("- C01: evals/real.py - 3/3 with a model", "- C02: PENDING")
        self.assertEqual(self.js("check", "SPC-001")[0], 0)
        done = self.es("commit", "--type", "feat", "--id", "SPC-001", "--message", "m", record)
        self.assertEqual(done.returncode, 0, "another record stops nothing: " + done.stdout + done.stderr)

    def test_commit_refuses_a_cited_test_that_is_not_in_the_file(self):
        self.repo()
        self.write("tests/t.py", "def test_a():\n    pass\n")
        self.proof_project("- C01: tests/t.py - test_a", "- C02: tests/t.py::test_gone")
        record = ".es/specs/FUN-1/proofs.md"
        head = self.git("rev-parse", "HEAD")
        for extra in ((), ("--id", "FUN-1")):
            code, data = self.js("commit", "--type", "feat", "--message", "m", *extra, record, "tests/t.py")
            self.assertEqual((code, data["commit"]), (1, None), extra)
            self.assertEqual([(e["file"], e["line"]) for e in data["errors"]], [(record, 4)])
            self.assertIn("test_gone", data["errors"][0]["message"])
            self.assertTrue(data["errors"][0]["fix"])
            self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.proofs("- C01: tests/t.py - test_a", "- C02: PENDING", item_id="FUN-1")
        self.proof_project("- C01: tests/t.py - test_old", "- C02: command true", item_id="OLD-1")
        self.assertEqual(self.js("commit", "--type", "feat", "--message", "m", record, "tests/t.py")[0], 0)
        self.write("FUN-1.py", "x\n")
        code, data = self.js("commit", "--type", "feat", "--id", "FUN-1", "--message", "m", "FUN-1.py", record)
        self.assertEqual(code, 0, data)


class Documents(Base):
    """docs/ as a shortcut to the code: listed by `spec`, crossed with the cited files by `start`."""

    def output(self, *args):
        result = self.es(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_spec_lists_every_document_with_title_and_files(self):
        self.project()
        before = self.output("spec", "improvement")
        self.write("docs/fees.md", "# Late fees\n\nSpecs: SPC-001\nFiles: src/fees.py, src/rules/\n")
        self.write("docs/api/guide.rst", "# Guide\n")
        self.write("docs/notes.txt", "Just text.\n")
        self.write("docs/bare.md", "Files: src/gone.py\n")
        self.write("docs/broken.md", "# Caf\u00e9\n", encoding="latin-1")
        self.write("docs/logo.png", "png")
        shown = self.output("spec", "improvement")
        self.assertTrue(shown.startswith(before), shown)
        self.assertTrue(shown.endswith("\n" + "\n".join((
            "docs/api/guide.rst \u2014 Guide",
            "docs/bare.md (Files: src/gone.py)",
            "docs/broken.md",
            "docs/fees.md \u2014 Late fees (Files: src/fees.py, src/rules/)",
            "docs/notes.txt",
        )) + "\n"), shown)

    def test_spec_list_says_how_to_use_the_documents(self):
        self.project()
        self.write("docs/fees.md", "# Late fees\n")
        shown = self.output("spec", "bug")
        for expected in ("Pick by title the documents related to the request and open only those, in one command.",
                         "Start from the files they list instead of searching the project.",
                         "Cite no document by hand in the spec", "do not check them against the code"):
            self.assertIn(expected, shown)

    def test_spec_without_documents_prints_nothing_about_them(self):
        self.project()
        before = self.output("spec", "new")
        self.assertTrue(before.endswith("\nARTIFACT_LANGUAGE=en\n"), before[-200:])
        self.assertNotIn("documents in docs/", before)
        (self.root / "docs").mkdir()
        self.assertEqual(self.output("spec", "new"), before)
        self.write("docs/logo.png", "png")
        self.assertEqual(self.output("spec", "new"), before)

    def cite(self):
        """A spec citing a file, one under a folder, one with a line number, and documents about them."""
        self.project()
        for name in ("lib/fees.js", "src/deep/a.py", "tool.py", "other.py"):
            self.write(name, "x\n")
        self.spec(text=SPEC.format(id="SPC-001").replace(
            "Demo.", "- `lib/fees.js`: change.\n- src/deep/a.py, read. See tool.py:12.\n- fees.js alone."))

    def test_start_names_the_documents_about_the_cited_files(self):
        self.cite()
        for name, files in (("fees", "lib/fees.js, src/"), ("folder", "src/"), ("tool", "tool.py"),
                            ("other", "other.py"), ("none", "")):
            self.write(f"docs/{name}.md", f"# About {name}\n\n" + (f"Files: {files}\n" if files else ""))
        shown = self.output("start", "SPC-001")
        for name in ("fees", "folder", "tool"):
            self.assertEqual(shown.count(f"docs/{name}.md \u2014 About {name}\n"), 1, shown)
        self.assertNotIn("docs/other.md", shown)
        self.assertNotIn("docs/none.md", shown)
        self.assertIn("together with the spec's files and before any code, each document below whose title "
                      "names what the spec changes, and no other",
                      shown)

    def test_start_without_related_documents_prints_nothing_about_them(self):
        self.cite()
        before = self.output("start", "SPC-001")  # the first call also creates the record
        before = self.output("start", "SPC-001")
        self.assertNotIn("docs/", before)
        self.write("docs/other.md", "# About other\n\nFiles: other.py\n")
        self.write("docs/broken.md", "# Caf\u00e9\n", encoding="latin-1")
        self.assertEqual(self.output("start", "SPC-001"), before)


class QuestionsRule(unittest.TestCase):
    """The rule for a question nobody answered is one text, which every skill asks the tool for."""

    SKILLS = Path(__file__).resolve().parent.parent / "skills"

    def test_every_skill_asks_the_tool_for_it(self):
        for skill in sorted(self.SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill.parent.name):
                self.assertIn("scripts/es.py help questions", skill.read_text(encoding="utf-8"))

    def test_the_tool_prints_it_with_no_project_set_up(self):
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(self.SKILLS / "es-init" / "scripts" / "es.py"), "help", "questions"],
                                  cwd=folder, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        self.assertIn("saying that you asked is not asking", done.stdout)

    def test_no_other_text_copies_it(self):
        copies = [str(p.relative_to(self.SKILLS)) for p in sorted(self.SKILLS.rglob("*.md"))
                  if re.search("(?i)no screen|saying that you asked", p.read_text(encoding="utf-8"))]
        self.assertEqual(copies, ["es-init/texts/help/questions.md"])


if __name__ == "__main__":
    unittest.main()
