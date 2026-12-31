"""Paths, names, errors and ready-made texts, used by every module."""

import re
import sys
import unicodedata
from pathlib import Path


SKILL = Path(__file__).resolve().parent.parent
TEXTS = SKILL / "texts"
TEMPLATES = SKILL / "templates"
# Every call, ready to copy. Errors and --help print these.
CALLS = {
    "spec": "spec <new|improvement|bug|refactor|no-code|general>...",
    "code": "code <unit|integration|api|ui|migration|prompt-eval|command|general>... cleanup",
    "help": "help <cleanup|questions|subagents>...",
    "config": "config GIT=agent BASE_BRANCH=main VERIFY_DOCS=no ARTIFACT_LANGUAGE=en",
    "new project": "new project",
    "new spec": 'new spec --type bug --title "Cap late fees" [--id PAY-7 | --front payments]',
    "new backlog": 'new backlog "Payments"',
    "start": "start SPC-001",
    "commit": 'commit --type fix --id SPC-001 --message "cap late fees" [--footer "Key: value"] <file>...',
    "id": 'id "Payments"',
    "check": "check SPC-001",
    "backlog": "backlog [front]",
    "verify": "verify [SPC-001|all]",
    "doc": "doc docs/late-fees.md [SPC-001 src/fees.py ...]",
}
SEPARATOR = re.compile(r"\s+[—–-]\s+|:\s+")


def call(name):
    return f"python3 {sys.argv[0]} {CALLS[name]}"


def usage():
    return "\n".join(f"  {call(name)}" for name in CALLS)


class Fail(Exception):
    def __init__(self, message, fix="", file=None, line=None):
        super().__init__(message)
        self.item = {"file": file, "line": line, "message": message, "fix": fix}


def render(problem):
    where = problem.get("file") or ""
    if where and problem.get("line"):
        where += f":{problem['line']}"
    text = f"{where}: {problem['message']}" if where else problem["message"]
    return f"{text} Fix: {problem['fix']}" if problem.get("fix") else text


def inside(root, path):
    """Refuse any path that resolves outside the project, symlinks included."""
    resolved = path.resolve()
    if resolved != root and root not in resolved.parents:
        raise Fail(f"'{path}' is outside the project folder.", "Use a path inside the project.")
    return path


def rel(root, path):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def decode(data, name):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        line = data[: error.start].count(b"\n") + 1
        raise Fail("The file is not valid UTF-8.", "Save it as UTF-8.", name, line)
    return unicodedata.normalize("NFC", text)


def read(root, path):
    name = rel(root, path)
    if not inside(root, path).is_file():
        raise Fail("File not found.", "Create it first.", name)
    return decode(path.read_bytes(), name)


def create(root, path, text):
    inside(root, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError:
        raise Fail("The file already exists and was not changed.", "Edit it instead.", rel(root, path))
    return rel(root, path)


def template(name):
    return (TEMPLATES / f"{name}.md").read_text(encoding="utf-8")


def plain(text):
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def slug(front):
    value = re.sub(r"[^a-z0-9]+", "-", plain(front).lower()).strip("-")
    if not value:
        raise Fail(f"'{front}' has no letters or digits.", "Give the front a name.")
    return value


def folder_name(item_id):
    """Folder and branch name for an ID; the ID itself is never changed."""
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", plain(item_id.strip()))
    value = re.sub(r"\.{2,}", ".", value).strip(".-")
    if value.endswith(".lock"):
        value = value[:-5] + "-lock"
    if not value:
        raise Fail(f"'{item_id}' cannot name a folder.", "Use an ID with letters or digits.")
    return value


def short_title(title):
    """The title as folder and branch names end: at most six words and 40 characters."""
    words = slug(title).split("-")
    short = words[0]
    for word in words[1:6]:
        if len(short) + len(word) >= 40:
            break
        short += "-" + word
    return short


def named_after(value, name):
    """Whether a folder or branch name is this one, alone or followed by a title."""
    return value == name or value.startswith(name + "-")


def code(number):
    return f"C{int(number):02d}"


def proof_types():
    return topics("code")


def task_types():
    return topics("spec")


def topics(folder):
    return sorted(p.stem for p in (TEXTS / folder).glob("*.md") if p.stem != "base")
