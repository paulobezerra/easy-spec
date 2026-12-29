"""Tool tests. They run the copies shipped inside the skills, as a user would."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PROJECT = """# Project: demo

## Settings
- git: {git}
- base-branch: main
- verify-on-commit: no
- verify-docs: no

## Context
A demo.

## Practices
None special.

## Checks
true

## Test requirements
none
"""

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


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def es(self, *args, skill="es-code", cwd=None):
        script = REPO / "skills" / skill / "scripts" / "es.py"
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

    def spec(self, item_id="SPC-001", text=None):
        return self.write(f".es/specs/{item_id}/spec.md", text or SPEC.format(id=item_id))

    def proofs(self, *lines, item_id="SPC-001"):
        return self.write(f".es/specs/{item_id}/proofs.md",
                          f"# Proofs: {item_id}\n\n" + "".join(f"{line}\n" for line in lines))

    def messages(self, data):
        return " | ".join(e["message"] for e in data["errors"])


class Context(Base):
    def test_every_parameter_of_each_skill_answers(self):
        for skill, command in (("es-spec", "spec"), ("es-code", "code")):
            names = [p.stem for p in (REPO / "src/texts" / command).glob("*.md") if p.stem != "base"]
            result = self.es(command, *names, "git", skill=skill)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_or_missing_parameter_lists_options(self):
        for args in (("code", "unitt"), ("code",), ("code", "cleanup"), ("help", "nope")):
            result = self.es(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertIn("topics:", result.stderr)
            self.assertIn("Never guess", result.stderr)

    def test_skill_without_the_texts_says_which_skill(self):
        self.assertIn("es-code", self.es("code", "unit", skill="es-spec").stderr)


class Files(Base):
    def test_new_never_overwrites(self):
        self.assertEqual(self.es("new", "project").returncode, 0)
        path = self.root / ".es/project.md"
        path.write_text("mine")
        code, data = self.js("new", "project")
        self.assertEqual((code, data["ok"]), (1, False))
        self.assertEqual(path.read_text(), "mine")

    def test_new_files_report_unfilled_fields(self):
        self.es("new", "project")
        code, data = self.js("check", ".es/project.md")
        self.assertEqual(code, 1)
        self.assertIn("<agent or user>", self.messages(data))
        self.es("new", "spec")
        self.assertIn("<objective>", self.messages(self.js("check", "SPC-001")[1]))

    def test_spec_ids_take_the_next_free_number(self):
        self.assertEqual(self.js("new", "spec")[1]["id"], "SPC-001")
        self.assertEqual(self.js("new", "spec")[1]["id"], "SPC-002")

    def test_front_prefix_looks_at_all_fronts_and_specs(self):
        self.write(".es/backlog/fundacao.md", "# B\n\n## Items\n\n### FUN-004 — a\n")
        self.spec("FUN-009")
        self.assertEqual(self.js("id", "Fundação")[1]["id"], "FUN-010")
        self.assertEqual(self.js("id", "Funil")[1]["id"], "FUN-010")

    def test_source_id_is_kept_and_only_the_folder_is_adapted(self):
        code, data = self.js("new", "spec", "--id", "PROJ/12")
        self.assertEqual((data["id"], data["file"]), ("PROJ/12", ".es/specs/PROJ-12/spec.md"))
        self.assertIn("# PROJ/12", (self.root / data["file"]).read_text(encoding="utf-8"))

    def test_nothing_is_written_outside_the_project(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root / ".es").mkdir()
            os.symlink(outside, self.root / ".es/specs")
            code, data = self.js("new", "spec", "--id", "A-1")
            self.assertEqual(code, 1)
            self.assertEqual(os.listdir(outside), [])
            (self.root / ".es/specs").unlink()
        self.assertEqual(self.js("new", "spec", "--id", "../../x")[1]["file"], ".es/specs/x/spec.md")

    def test_new_proofs_lists_every_criterion_as_pending(self):
        self.spec()
        code, data = self.js("new", "proofs", "SPC-001")
        self.assertEqual(data["criteria"], ["C01", "C02"])
        code, data = self.js("check", "SPC-001")
        self.assertEqual((code, data["pending"]), (0, ["C01", "C02"]))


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

    def test_proofs_without_a_file_are_valid(self):
        self.spec()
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

    def repo(self, owner="agent", commit=True):
        self.git("init", "-q", "-b", "main")
        self.identify()
        self.write("app.txt", "one\n")
        self.git("add", "app.txt")
        self.git("commit", "-qm", "start")
        self.write(".es/project.md", PROJECT.format(git=owner))
        if commit:
            self.git("add", ".es")
            self.git("commit", "-qm", "init")

    def current(self):
        return self.git("branch", "--show-current")

    def make(self, item_id="SPC-001", kind="new", title="Short links"):
        return self.js("branch", item_id, "--type", kind, "--title", title)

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
            self.assertEqual((data["action"], data["branch"]), ("created", expected))
        long_title = self.make("B-1", title="um título muito comprido que não cabe inteiro no nome da branch")[1]
        self.assertLessEqual(len(long_title["branch"].split("B-1-")[1]), 40)
        self.assertEqual(self.make("B-2", kind="nope")[0], 1)

    def test_switches_by_id_whatever_the_rest_of_the_name(self):
        self.repo()
        self.spec_on_branch("FUN-10", "ten")
        self.spec_on_branch("FUN-1", "one")
        code, data = self.js("branch", "FUN-1")
        self.assertEqual((code, data["action"], data["branch"]), (0, "switched", "feature/FUN-1-one"))
        self.assertTrue((self.root / ".es/specs/FUN-1/spec.md").is_file())
        self.git("switch", "-q", "main")
        self.git("branch", "-m", "feature/FUN-1-one", "fix/FUN-1-renamed")
        self.assertEqual(self.js("branch", "FUN-1")[1]["branch"], "fix/FUN-1-renamed")

    def test_without_type_nothing_is_created(self):
        self.repo()
        code, data = self.js("branch", "A-1")
        self.assertEqual(code, 1)
        self.assertIn("No spec for A-1 in any local branch", self.messages(data))
        self.spec("A-1")
        code, data = self.js("branch", "A-1")
        self.assertEqual((code, data["action"]), (0, "none"))
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_missing_spec_points_to_the_branch_that_has_it(self):
        self.repo()
        self.spec_on_branch("A-1")
        for command in (("check", "A-1"), ("new", "proofs", "A-1")):
            code, data = self.js(*command)
            self.assertIn("is on branch feature/A-1-x", self.messages(data))
            self.assertIn("es.py branch A-1", data["errors"][0]["fix"])

    def test_branch_starts_from_local_base_not_origin(self):
        self.repo(commit=False)
        with tempfile.TemporaryDirectory() as remote:
            self.git("init", "-q", "--bare", remote)
            self.git("remote", "add", "origin", remote)
            self.git("push", "-q", "origin", "main")
        self.git("add", ".es")
        self.git("commit", "-qm", "init, not pushed")
        self.write("app.txt", "edited\n")
        code, data = self.make()
        self.assertEqual((code, data["action"], data["from"]), (0, "created", "main"))
        self.assertTrue((self.root / ".es/project.md").is_file())
        self.assertEqual((self.root / "app.txt").read_text(), "edited\n")
        self.git("switch", "-q", "main")
        self.assertEqual(self.make()[1]["action"], "switched")
        self.assertEqual(self.current(), "feature/SPC-001-short-links")

    def test_falls_back_to_the_current_branch_and_says_so(self):
        self.repo(commit=False)
        self.git("switch", "-qc", "work")
        self.git("add", ".es")
        self.git("commit", "-qm", "init")
        code, data = self.make("A-1")
        self.assertEqual((code, data["from"]), (0, "work"))
        self.assertIn("current branch (work)", data["message"])

    def test_stops_when_neither_has_the_project_file(self):
        self.repo(commit=False)
        self.assertEqual(self.make("A-1")[0], 1)
        self.assertEqual(self.current(), "main")

    def test_git_refusal_is_shown_and_nothing_changes(self):
        self.repo()
        self.make("A-1")
        self.write("app.txt", "on branch\n")
        self.git("commit", "-qam", "change")
        self.git("switch", "-q", "main")
        self.write("app.txt", "mine\n")
        code, data = self.js("branch", "A-1")
        self.assertEqual(code, 1)
        self.assertIn("git refused", self.messages(data))
        self.assertEqual((self.current(), (self.root / "app.txt").read_text()), ("main", "mine\n"))

    def test_user_git_is_never_touched(self):
        self.repo(owner="user")
        self.write("new.txt", "x")
        head = self.git("rev-parse", "HEAD")
        for args in (("branch", "A-1"), ("branch", "A-1", "--type", "new", "--title", "t"),
                     ("commit", "--type", "feat", "--message", "m", "new.txt")):
            code, data = self.js(*args)
            self.assertEqual((code, data["action"]), (0, "none"), args)
            self.assertIn("Git belongs to the user", data["message"])
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)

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
        self.assertEqual(self.commit("b.txt", kind="feature")[0], 1)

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
        self.assertEqual(code, 0, data)
        self.assertEqual(self.committed(), ["gone.txt", "mine.txt"])
        self.assertIn("never-existed.txt", data["message"])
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
        self.write(".es/project.md", PROJECT.format(git="agent"))
        self.assertEqual(self.commit(".es/project.md", kind="chore", item_id=None)[0], 0)

    def test_ids_and_status_see_specs_on_other_branches(self):
        self.repo()
        self.spec_on_branch("SPC-001")
        self.assertEqual(self.js("id", "spc")[1]["id"], "SPC-002")
        self.write(".es/backlog/s.md", "# B\n\n## Items\n\n### SPC-001 — x\n")
        item = self.js("backlog")[1]["items"][0]
        self.assertEqual((item["status"], item["branch"]), ("spec", "feature/SPC-001-x"))


class Sync(unittest.TestCase):
    def test_skill_copies_match_the_source(self):
        result = subprocess.run([sys.executable, str(REPO / "tools/sync.py"), "--check"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
