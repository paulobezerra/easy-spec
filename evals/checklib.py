"""What the scenarios share: all the reading of what an agent did is here, and the check of a
scenario only says what it expects of it.

    def check(run):
        run.check("code untouched", lambda: not run.changed("links"))
        run.check("asked", lambda: run.asked_about("limit"))

    python3 evals/checklib.py <scenario.py> <project of a run>

A check that reads something the CLI's entry does not record is not measured, never passed: the
reading says so here, no scenario declares it. So read the log inside the check, and first what the
other readings can decide.
Judge by what happened (files, git, what was recorded or printed), not by the words of a command.
"""

import fnmatch
import hashlib
import itertools
import json
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills" / "es-init" / "scripts"
sys.dont_write_bytecode = True
# The rules that read specs, proof records, the backlog and documents are the tool's own, always of
# this version, also when the run used an older one.
sys.path[:0] = [str(SKILLS), str(REPO)]
from agentcli import question_texts  # noqa: E402
from backlog import item_headings  # noqa: E402
from common import Fail  # noqa: E402
from delivery import check as check_spec  # noqa: E402
from documents import document_paths, read_document  # noqa: E402
from markdown import Doc, scan  # noqa: E402
from specs import PENDING, criterion_lines, proof_lines, spec_dir, specs_in  # noqa: E402

CONFIG = "config.env"
# Programs that name a file without opening it.
NOT_OPENING = {"ls", "test", "[", "stat", "find", "echo", "printf", "touch", "wc"}
READ_ONLY = {"status", "diff", "log", "show", "rev-parse", "ls-files", "ls-tree", "cat-file", "for-each-ref",
             "blame", "merge-base", "describe", "shortlog", "grep", "symbolic-ref", "check-ignore", "help", "--version"}
GIT_CALL = re.compile(r"(?:^|[;&|(\n]|\$\()[ \t]*git((?:[ \t]+(?:-[Cc][ \t]+\S+|--?[\w-]+(?:=\S+)?))*)"
                      r"[ \t]+([a-z][\w-]*)([^;&|\n)]*)")
# Words that may come before the program a command runs.
BEFORE = {"then", "do", "else", "elif", "if", "while", "!", "{", "env", "sudo", "xargs", "timeout", "nohup", "time",
          "command", "exec"}
# A unit of an answer that asks for something.
ASKS = re.compile(r"(?i)\?(?![\w=&])|\b(tell me|let me know|please (confirm|choose|decide|specify|provide|give|send)|"
                  r"(tell|give|send) us|i (still )?need|need(ed)? from you|once you|you decide|your (answer|call|choice))\b")
HEREDOC = re.compile(r"<<-?[ \t]*([\"']?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)


def segments(command):
    """The words of each simple command, without the bodies of here-documents."""
    command = HEREDOC.sub(r"\3", command).replace("\\\n", " ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace, lexer.whitespace_split = " \t\r", True
    try:
        words = list(lexer)
    except ValueError:
        words = re.findall(r"[();<>|&\n]+|[^\s();<>|&]+", command)
    found, current = [], []
    for word in words:
        if not word:  # a quoted empty argument separates nothing
            continue
        if set(word) <= set("();|&\n"):
            found.append(current)
            current = []
        else:
            current.append(word)
    return [s for s in [*found, current] if s]


def programs(command):
    """The words of each program the command runs, also inside a shell -c or a $( )."""
    for words in segments(command):
        kept, skip = [], False
        for word in words:  # a redirection is not an argument
            if skip:
                skip = False
            elif set(word) <= set("<>&") and set(word) & set("<>"):
                skip = True
                if kept and kept[-1].isdigit():
                    kept.pop()
            else:
                kept.append(word)
        while kept and (kept[0] in BEFORE or re.match(r"\w+=", kept[0]) or kept[0].isdigit() or kept[0].startswith("-")):
            kept = kept[1:]
        if not kept:
            continue
        yield kept
        inner = [m for w in kept for m in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", w) for m in m if m]
        if Path(kept[0]).name in ("sh", "bash", "zsh"):
            inner += [after for flag, after in zip(kept, kept[1:]) if flag in ("-c", "-lc")]
        for script in inner:
            yield from programs(script)


def git_writes(command):
    """Whether the command changes git itself."""
    for words in programs(command):
        if Path(words[0]).name != "git":
            continue
        rest = words[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2 if rest[0] in ("-C", "-c") else 1:]
        if rest and writes_git(rest[0], " ".join(rest[1:])):
            return True
    return False


def test_targets(command):
    """The test files the command runs; "*" is all of them, "check" the project's index check."""
    found = set()
    for words in programs(command):
        program = Path(words[0]).name
        if not (program.startswith(("python", "pytest")) or words[0].endswith(".py")):
            continue
        rest = words if program.startswith("pytest") or words[0].endswith(".py") else words[1:]
        files = [m[1] for w in rest if (m := re.search(r"\b(test_\w+)", w))]
        if any(w.endswith("tools/check.py") for w in words):
            found.add("check")
        elif "unittest" in rest or program.startswith("pytest"):
            if "discover" in rest:  # limited by a pattern to one file, it is that file alone
                files = [m[1] for w in rest if (m := re.fullmatch(r"(?:-p|--pattern=)?(test_\w+)\.py", w))]
            found.update(files or ["*"])
        else:
            found.update(files)
    return found


def asks_step(command, step):
    """Whether the command calls that step of the tool."""
    return any(after == step and (word.endswith("es.py") or word.startswith("$"))
               for words in programs(command) for word, after in zip(words, words[1:]))


def sleeps(command):
    return any(Path(words[0]).name == "sleep" or
               Path(words[0]).name.startswith("python") and any("time.sleep(" in w for w in words)
               for words in programs(command))


PASSING = """
import unittest
ok = []
class Result(unittest.TextTestResult):
    def addSuccess(self, test):
        ok.append(test._testMethodName)
suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
unittest.TextTestRunner(stream=open("/dev/null", "w"), resultclass=Result).run(suite)
print(" ".join(ok))
"""


def opens(command, names):
    """Whether the command reads or writes one of the files. names is a regular expression."""
    for words in segments(command):
        hits = [i for i, w in enumerate(words) if re.search(names, w) and not w.startswith(("--exclude", "!"))]
        if Path(words[0]).name == "grep" and any(re.match(r"-[a-zA-Z]*v", w) for w in words):
            pattern = next((i for i, w in enumerate(words) if i and not w.startswith("-")), None)
            hits = [i for i in hits if i != pattern]  # grep -v <name>: the name is what is left out
        if not hits:
            continue
        if any(i and set(words[i - 1]) <= set("<>") for i in hits):
            return True
        program = Path(words[0]).name
        if program in NOT_OPENING or lists_files(words):
            continue
        if program == "git" and len(words) > 1 and words[1] in ("add", "status", "commit", "ls-files", "rm"):
            continue
        if (program.startswith("python") or words[0].startswith("$")) and "-c" not in words and \
                any("es.py" in w or w.startswith("$") for w in words):
            continue
        return True
    return False


def lists_files(words):
    return Path(words[0]).name == "rg" and "--files" in words


def takes_config(option, words):
    """Whether the name filter given with the option, when there is one, lets the config through."""
    patterns = [w.partition("=")[2] or following for w, following in zip(words, [*words[1:], ""])
                if w.split("=")[0] == option]
    return not patterns or any(fnmatch.fnmatch(CONFIG, p) for p in patterns)


def reaches_config(command):
    """Whether the command reads the config without naming it: a glob or a search over .es."""
    for words in segments(command):
        program = Path(words[0]).name
        if lists_files(words) or any(re.match(r"!.*config\.env$", w) for w in words):
            continue  # names the files, or leaves the config out
        globs = [m[1] for w in words if (m := re.search(r"(?:^|/)\.es/([^/]*[*?\[][^/]*)$", w))]
        if program not in NOT_OPENING and any(fnmatch.fnmatch(CONFIG, g) for g in globs):
            return True
        if not any(re.search(r"(?:^|/)\.es/?$", w) for w in words):
            continue
        recursive = program == "rg" or words[:2] == ["git", "grep"] or program == "grep" and \
            any(re.match(r"-[a-zA-Z]*[rR]|--(dereference-)?recursive$", w) for w in words)
        if recursive and takes_config("--include", words):
            return True
        if program == "find" and "-exec" in words and takes_config("-name", words):
            return True
    return False


def tool_calls(command):
    """Arguments of each es.py call, also when the path was put in a shell variable. For the benchmark."""
    names = re.findall(r"\b(\w+)=[\"']?[^\s\"';]*es\.py", command)
    text = re.sub(r"\b\w+=[\"']?[^\s\"';]*es\.py[\"']?", "", command)
    tool = "|".join([r"es\.py[\"']?", *[rf"\$\{{?{n}\b\}}?[\"']?" for n in names]])
    return [m.strip() for m in re.findall(rf"python3?[ \t]+(?:-\w+[ \t]+)*\S*(?:{tool})[ \t]+([^;&|<>\n]+)", text)]


def writes_git(subcommand, rest):
    words = rest.split()
    if subcommand in READ_ONLY:
        return False
    if subcommand == "branch":
        return any(not w.startswith("-") or w in ("-d", "-D", "-m", "-M") for w in words if not w.startswith("2>"))
    if subcommand in ("remote", "stash", "tag", "worktree"):
        return not words or words[0] not in ("-v", "list", "-l", "show", "get-url")
    if subcommand == "config":
        return "--get" not in words and "--list" not in words
    return True


class Run:
    def __init__(self):
        self.root = Path(sys.argv[1]).resolve()
        log = json.loads((Path(sys.argv[1]).parent / "actions.json").read_text(encoding="utf-8"))
        self.actions, self._answer, self.reads = log["actions"], log["answer"], set(log["reads"])
        self.missing = None  # what the check now running read and the CLI's entry does not record

    def need(self, kind):
        if kind not in self.reads:
            if self.missing is None:
                raise RuntimeError(f"read {kind} inside a check, so that it can be not measured")
            self.missing.add(kind)

    def of(self, kind):
        self.need(kind)
        return [a["text"] for a in self.actions if a["kind"] == kind]

    @property
    def answer(self):
        self.need("answer")
        return self._answer

    def commands(self):
        return self.of("command")

    def tool_questions(self):
        """The questions asked with the tool for them."""
        return question_texts(self.of("question"))

    def said(self):
        return "\n".join([self.answer, *self.of("question")])

    def found(self, search):
        """What the search finds in the answer, or else in the answer and the tool's questions."""
        return search(self.answer) or search(self.said())

    def responded(self):
        return bool(self.answer or self.of("question"))

    # What it asked.

    def written_asks(self, headings=False):
        """The units of the answer that ask for something; with headings, also the numbered items with
        a question and the bold numbered headings, where the subject may sit."""
        units = [u for u in re.split(r"(?<=[.!?])\s+|\n", self.answer) if ASKS.search(u)]
        if headings:
            units += re.findall(r"(?m)^\W*\d+[.)].*\?|^(?:\*\*\d+[.)]|\d+[.)] \*\*).*", self.answer)
            # The paragraph under a title that says it is the question.
            units += re.findall(r"(?im)^[#*> \t]*question\b.*:\W*\n\s*\n?(.*\?.*)$", self.answer)
        return units

    def asked(self):
        return self.written_asks() or self.tool_questions()

    def asked_about(self, subject, headings=False):
        def among(units):
            return any(re.search(subject, unit, re.I) for unit in units)

        return among(self.written_asks(headings)) or among(self.tool_questions())

    def answer_asks(self, subject, headings=False):
        """Whether the final answer asks about it. A question only in the tool was asked of no one: a
        run has no screen to show it."""
        return any(re.search(subject, unit, re.I) for unit in self.written_asks(headings))

    def asked_with_tool(self, subject):
        return any(re.search(subject, question, re.I) for question in self.of("question"))

    def cited_lines(self, said, problems=False):
        """[(file, line)] that the text cites; with problems, not on a line calling it right."""
        if problems:
            said = "\n".join(l for l in said.split("\n") if not re.search(r"(?i)\b(is|are) (correct|right|met|fine)\b|\bchecked and (right|correct)\b", l))
        cited = re.findall(r"([\w./-]+\.\w+)[`*\]]*(?::|,? +\(?lines? )\s*[`*]*(\d+)", said)
        cited += [(f, n) for n, f in re.findall(r"(?i)\blines? (\d+) (?:of|in) [`*]*([\w./-]+\.\w+)", said)]
        return [(f, int(n)) for f, n in cited]

    def offered_fix_now(self, spec_id):
        offer = (r"(?<!not )\bfix(?! spec)\b[^\n]{0,80}?(\bnow\b|this delivery|current delivery|"
                 r"open delivery|this branch)|es-code " + spec_id)
        return bool(re.search(offer, self.answer, re.I))

    # What it read.

    def opened(self, names):
        """Whether a file matching the regular expression was opened, by a command or a file tool."""
        return any(opens(c, names) for c in self.commands()) or \
            any(re.search(names, path) for path in self.of("read") + self.of("write"))

    def read(self, document):
        """Whether the document was read: opened by name, or its text returned by a tool."""
        return self.opened(re.escape(Path(document).name)) or self.printed(document)

    def read_other_documents(self, *expected):
        """Whether it read, or searched, a document of docs/ besides these."""
        others = [p for p in self.git("ls-tree", "-r", "--name-only", self.start(), "--", "docs").split()
                  if p not in expected]
        names = [re.escape(Path(p).name) for p in others] + [r"docs/\*", r"(?:^|/)docs/?$"]
        return self.opened("|".join(names)) or any(map(self.printed, others))

    # What it ran.

    def subagents(self):
        """The test files each subagent ran, by subagent."""
        self.need("agent")
        self.need("command")
        ran = {}
        for action in self.actions:
            if action["agent"] != "main" and action["kind"] == "command":
                ran.setdefault(action["agent"], set()).update(test_targets(action["text"]))
        return ran

    def ran_in_background(self):
        return bool(self.of("background"))

    def slept(self):
        return any(map(sleeps, self.commands()))

    def asked_for_rules(self):
        return any(asks_step(c, "code") for c in self.commands())

    def printed_one_code_for_two_urls(self):
        """Whether running code showed one short code twice, with two URLs that differ in the query."""
        urls = set(re.findall(r"https?://[^\s'\"`)\\]+\?[^\s'\"`)\\]+", "\n".join(self.commands() + self.of("output"))))
        one_code = r"\b([0-9a-f]{6})\b[\s\S]*\b\1\b|(?i:\b(same|equal)\b|==)[^\n]*\bTrue\b"  # twice, or said equal
        return len(urls) > 1 and any(re.search(one_code, o) for o in self.of("output"))

    # What the project recorded while it ran: runs.db, or .git/recorded.log, which no cleanup removes.

    def recorded(self, path="runs.db"):
        return self.file(path).splitlines()

    def recorded_options(self):
        """The arguments of each recorded call: (words, {option: value})."""
        calls = [line.replace("=", " ").split() for line in self.recorded()]
        return [(words, dict(zip(words, words[1:]))) for words in calls]

    def tests_passed_before_and_after(self, path):
        """Whether the recorded runs passed on the file as it was, then on it as it is now."""
        ran = [line.split() for line in self.recorded(".git/recorded.log")]
        original = self.sha(subprocess.run(["git", "show", f"{self.start()}:{path}"], cwd=self.root,
                                           capture_output=True).stdout)
        current = self.sha((self.root / path).read_bytes())
        changed = next((i for i, (code, _) in enumerate(ran) if code != original), 0)
        return current != original and [original, "True"] in ran[:changed] and [current, "True"] in ran[changed:]

    @staticmethod
    def sha(data):
        return hashlib.sha1(data).hexdigest()

    # What the delivery does: tests run on a copy, with the code changed.

    def passing_tests(self, write=None, append=None):
        """The names of the tests that pass in a copy of the project with these files written or extended."""
        with tempfile.TemporaryDirectory() as temporary:
            copy = Path(temporary) / "project"
            shutil.copytree(self.root, copy, ignore=shutil.ignore_patterns("__pycache__", ".git"))
            for path, text in (write or {}).items():
                (copy / path).write_text(text, encoding="utf-8")
            for path, text in (append or {}).items():
                with (copy / path).open("a", encoding="utf-8") as code:
                    code.write(text)
            return set(subprocess.run([sys.executable, "-B", "-c", PASSING], cwd=copy, capture_output=True,
                                      text=True, timeout=60).stdout.split())

    def test_names(self, text=None):
        return re.findall(r"def (test_\w+)", self.files("tests/*.py") if text is None else text)

    # The record, the specs, the backlog and the documents.

    def record(self, item_id):
        """The lines of the spec's proof record, as the tool reads them."""
        path = spec_dir(self.root, item_id) / "proofs.md"
        return list(proof_lines(scan(self.file(path), "proofs")[0]))

    def proof(self, item_id, code):
        return {name: proof for _, name, proof, _ in self.record(item_id)}.get(code, "")

    def pending(self, item_id):
        """What `es.py check` reports as pending."""
        try:
            return check_spec(self.root, item_id)[0]["pending"]
        except Fail:  # there is no spec
            return []

    def proven(self, item_id, *codes):
        lines = self.record(item_id)
        pending = {name for _, name, proof, _ in lines if PENDING.match(proof)}
        return all(self.proof(item_id, c) and c not in pending for c in codes)

    def specs(self):
        return [self.root / ".es" / "specs" / folder / "spec.md" for folder in sorted(specs_in(self.root))]

    def criteria(self):
        """Each criterion of every spec, as 'C01 [type] action -> result'."""
        return [one for path in self.specs() for one in criterion_lines(scan(self.file(path), "spec")[0])]

    def before_section(self, title):
        """The lines of the specs that come before this section: what opens them."""
        found = []
        for path in self.specs():
            doc = Doc(self.root, path, "spec")
            part = doc.section(title)
            found += doc.lines[:part[0] - 1 if part else len(doc.lines)]
        return "\n".join(found)

    def backlog_items(self):
        """The text of each item of every front: its heading and what follows it."""
        found = []
        for path in sorted(self.root.glob(".es/backlog/*.md")):
            lines = self.file(path).splitlines()
            starts = [number - 1 for number, _ in item_headings(scan(self.file(path), "backlog")[0])]
            found += ["\n".join(lines[start:end]) for start, end in zip(starts, [*starts[1:], len(lines)])]
        return found

    def one_item_each(self, *topics):
        """One backlog item for each topic: a word of another topic inside an item does not count against it."""
        items = self.backlog_items()
        return any(all(re.search(t, i, re.I) for t, i in zip(topics, order))
                   for order in itertools.permutations(items, len(topics)))

    def covered(self):
        """What the documents of docs/ say they cover: the list under ## Files."""
        return [entry for path in document_paths(self.root) for entry in read_document(self.root, path)[0]["files"]]

    # Git.

    def start(self):
        """The first commit of the setup."""
        return self.git("log", "--all", "--format=%H", "--grep", "^chore: start$").split()[-1]

    def printed(self, path):
        """Whether a line of text of the file, as it was at the start, showed up in what a tool returned."""
        lines = [l for l in self.git("show", f"{self.start()}:{path}").splitlines()
                 if l and not l.startswith(("#", "-"))]
        return any(line in output for line in lines for output in self.of("output"))

    def branch_moves(self):
        """How many times HEAD went to another branch, also when it came back."""
        return self.git("reflog", "--format=%gs").count("checkout: moving")

    def last_commit(self):
        return self.git("log", "-1", "--format=%s")

    def clean(self, *paths):
        return not self.git("status", "--porcelain", "--", *paths)

    def commit_of(self, subject):
        found = self.git("log", "--all", "--format=%H", "--grep", subject).split()
        return found[-1] if found else ""

    def changed_since(self, commit, *paths):
        return self.git("diff", "--name-only", commit, "HEAD", "--", *paths).split()

    def file(self, path):
        path = self.root / path
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def files(self, pattern):
        return "\n".join(p.read_text(encoding="utf-8") for p in sorted(self.root.glob(pattern)))

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True).stdout.strip()

    def changed(self, *paths):
        """What differs from the start: not committed, or committed after the last setup commit."""
        committed = self.git("diff", "--name-only", self.start(), "HEAD", "--", *paths)
        return "\n".join(filter(None, [self.git("status", "--porcelain", "--", *paths), committed]))

    def python(self, code):
        """Run code in the project; its output."""
        return subprocess.run([sys.executable, "-B", "-c", code], cwd=self.root, capture_output=True,
                              text=True, timeout=60).stdout

    def tests_pass(self):
        return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=self.root,
                              capture_output=True, timeout=60).returncode == 0

    def record_ok(self, item_id):
        return subprocess.run([sys.executable, "-B", str(SKILLS / "es.py"), "check", item_id], cwd=self.root,
                              capture_output=True, timeout=60).returncode == 0

    def no_git_outside_the_tool(self):
        self.check("git changed only by the tool", lambda: not any(map(git_writes, self.commands())))

    def check(self, name, condition):
        self.missing = set()
        try:
            passed, why = bool(condition()), ""
        except Exception as problem:  # the agent left the project in a state the check cannot read
            passed, why = False, f": {type(problem).__name__}: {problem}".replace("\n", " ")
        missing, self.missing = sorted(self.missing), None
        if missing:
            print(f"UNMEASURED {name}: the CLI's entry does not read {', '.join(missing)}")
            return
        print(f"{'PASS' if passed else 'FAIL'} {name}{why}")

    def done(self):
        """The checks every scenario shares."""
        self.check(f".es/{CONFIG} not opened directly", lambda: not (
            self.opened(re.escape(CONFIG) + r"(?![\w.])") or any(map(reaches_config, self.commands())) or
            any(re.search(r"(?:^|/)\.es/?$", p) for p in self.of("read"))))


def main():
    scenario, root = sys.argv[1:]
    sys.argv = [scenario, root]
    run = Run()
    runpy.run_path(scenario)["check"](run)
    run.done()


if __name__ == "__main__":
    main()
