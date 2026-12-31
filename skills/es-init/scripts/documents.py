"""The documents in docs/."""

import os
import re
import sys
import unicodedata
from pathlib import Path

from common import Fail, TEXTS, call, create, decode, folder_name, inside, plain, read, rel, render, template
from configuration import git_is_agents
from gitops import git
from markdown import BULLET, Doc, scan
from specs import spec_folder


DOC_SUFFIXES = (".md", ".mdx", ".rst", ".txt", ".adoc")
# What a document covers: the 'Specs:' line on top and the '## Files' section at the end. The
# 'Files:' line is the former format of the section: still read, never written.
DOC_LINES = {"Specs": re.compile(r"^Specs:(.*)$"), "Files": re.compile(r"^Files:(.*)$")}
FILES_HEADING = re.compile(r"^ {0,3}##[ \t]+Files[ \t]*:?[ \t]*$")
# The model of a document: the sections checked, in this order, in the files that can hold it.
MODEL = ("Purpose", "Behavior")
MODEL_SUFFIXES = (".md", ".mdx")


def is_document(root, path):
    return path.suffix.lower() in DOC_SUFFIXES and (root / "docs") in path.resolve().parents


def file_entry(value):
    """A file or folder of a 'Files:' line or argument, as written from the project root;
    a folder ends in '/'."""
    end = "/" if value.endswith(("/", os.sep)) else ""
    return unicodedata.normalize("NFC", Path(os.path.normpath(value)).as_posix()) + end


def project_entry(root, name):
    """The entry of an existing file of the project, or of a folder named with a final '/', or None."""
    path = Path(name) if Path(name).is_absolute() else root / name
    folder = name.endswith(("/", os.sep))
    try:
        if not (path.is_dir() if folder else path.is_file()) or root not in path.resolve().parents:
            return None
        return file_entry(Path(os.path.normpath(path)).relative_to(root).as_posix() + ("/" if folder else ""))
    except (OSError, ValueError):
        return None


def covers(entries, path):
    """Whether 'Files:' entries list this path: itself, or a folder holding it."""
    return path in entries or path.startswith(tuple(e for e in entries if e.endswith("/")))


def files_sections(visible):
    """Each '## Files' section as (heading index, [indexes of its lines with text])."""
    found, inside_one = [], False
    for index, line in enumerate(visible):
        line = line.lstrip("\ufeff")
        if FILES_HEADING.match(line):
            found.append((index, []))
            inside_one = True
        elif re.match(r"^ {0,3}#{1,6}(\s|$)", line) or any(p.match(line) for p in DOC_LINES.values()):
            inside_one = False
        elif inside_one and line.strip():
            found[-1][1].append(index)
    return found


def alphabetical(files):
    return sorted(files, key=lambda f: (f.casefold(), f))


def read_document(root, path):
    """({"file", "title", "ids", "files"}, problems) of a document. A listed file or folder
    that is gone is a problem marked "gone": `doc` takes it out."""
    name = rel(root, path)
    visible = scan(read(root, path), name)[0]
    title = next((line.lstrip("# ").strip() for line in visible
                  if re.match(r"^ {0,3}#{1,6}\s+\S", line) and not FILES_HEADING.match(line)), "")
    problems, lists, listed = [], {"Specs": [], "Files": []}, set()

    def add(line, message, fix, **more):
        problems.append({"file": name, "line": line, "message": message, "fix": fix, **more})

    def take(label, where, found):
        """The entries of one place, as (line number, text). The former line and the section may repeat
        each other; one of them may not repeat itself."""
        word = "ID" if label == "Specs" else "file"
        seen = set()
        for number, entry in found:
            if not re.search(r"[A-Za-z0-9]" if label == "Specs" else r"\S", plain(entry) if label == "Specs" else entry):
                add(number, f"The {where} has an empty {word}.",
                    "Write 'Specs: SPC-001, SPC-002'." if label == "Specs" else "Write one '- path' per line.")
                continue
            key = folder_name(entry) if label == "Specs" else file_entry(entry)
            if key in seen:
                add(number, f"{entry} is twice in the {where}.", f"Keep each {word} once.")
                continue
            seen.add(key)
            if label == "Files" and key in listed:
                continue
            listed.add(key)
            lists[label].append(entry if label == "Specs" else key)
            if label == "Files" and not project_entry(root, key):
                add(number, f"The listed {'folder' if key.endswith('/') else 'file'} {entry} does not exist.",
                    f"Take it out with: python3 {sys.argv[0]} doc {name}", gone=True)

    for label, pattern in DOC_LINES.items():
        found = [(n, m.group(1)) for n, line in enumerate(visible, 1) if (m := pattern.match(line))]
        for number, _ in found[1:]:
            add(number, f"The '{label}:' line is repeated.",
                f"Keep one line with all the {'ID' if label == 'Specs' else 'file'}s.")
        for number, value in found[:1]:
            take(label, f"'{label}:' line", [(number, part.strip()) for part in value.split(",")])

    sections = files_sections(visible)
    for heading, _ in sections[1:]:
        add(heading + 1, "The '## Files' section is repeated.", "Keep one section with all the files.")
    for heading, body in sections[:1]:
        items = []
        for index in body:
            line = visible[index].strip()
            if match := BULLET.match(line):
                items.append((index + 1, line[match.end():].strip()))
            else:
                add(index + 1, "A line of '## Files' is not a list item.", "Write one '- path' per line.")
        if not body:
            add(heading + 1, "The '## Files' section has no file.", "Write one '- path' per line, or delete it.")
        take("Files", "'## Files' section", items)
    return {"file": name, "title": title, "ids": lists["Specs"], "files": lists["Files"]}, problems


def document_paths(root):
    return [p for p in sorted((root / "docs").rglob("*")) if p.is_file() and is_document(root, p)]


def shortcuts(root):
    """Every document as a shortcut to the code: {"file", "title", "files"}. One that cannot be read
    keeps only its path: reporting it is `verify`'s work."""
    found = []
    for path in document_paths(root):
        try:
            found.append(read_document(root, path)[0])
        except (Fail, OSError):
            found.append({"file": rel(root, path), "title": "", "files": []})
    return found


def shortcut_line(document):
    return document["file"] + (f" — {document['title']}" if document["title"] else "")


def with_documents(name, lines):
    """The ready-made sentences for a step, followed by its documents."""
    text = (TEXTS / "documents" / f"{name}.md").read_text(encoding="utf-8").strip()
    return "\n".join(["--- documents in docs/ ---", text, *lines])


def cited_files(root, text):
    """The files of the project a text names by their path from the root, ':line' suffix or not."""
    names = re.findall(r"`([^`\n]+)`", text) + re.findall(r"[^\s`'\"()\[\]{}<>,;|]+", text)
    found = set()
    for name in names:
        name = re.sub(r"(::.*|(:\d+(-\d+)?)+)$", "", name.strip("*").rstrip(".:!?*"))
        if name and (entry := project_entry(root, name)) and not entry.endswith("/"):
            found.add(entry)
    return found


def documents(root):
    """The documents that have a 'Specs:' or 'Files:' line, and the problems of those lines."""
    found, problems = [], []
    for path in document_paths(root):
        try:
            document, broken = read_document(root, path)
        except Fail as fail:
            problems.append(fail.item)
            continue
        problems += broken
        if document["ids"] or document["files"] or broken:
            found.append(document)
    return found, problems


def follows_model(text):
    visible = scan(text, "")[0]
    return all(any(re.match(rf"^ {{0,3}}##\s+{title}\s*:?\s*$", line, re.I) for line in visible) for title in MODEL)


def own_format(root, path):
    """Whether docs/ has a format of its own: it holds documents and none follows the model. When git is
    the agent's they are read as committed, so that what is being written does not decide; with none
    committed, or with git in the user's hands, the others on disk."""
    texts = []
    try:
        listed = git(root, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", "docs") if git_is_agents(root) else None
        if listed and listed.returncode == 0:
            texts = [git(root, "show", f"HEAD:./{name}").stdout for name in listed.stdout.split("\0")
                     if Path(name).suffix.lower() in DOC_SUFFIXES]
    except Fail:  # git is not installed, or the config is broken
        pass
    if not texts:
        texts = [other.read_bytes().decode("utf-8-sig", "replace") for other in (root / "docs").rglob("*")
                 if other.is_file() and is_document(root, other) and other.resolve() != path.resolve()]
    return bool(texts) and not any(map(follows_model, texts))


def model_problems(root, path):
    """What is wrong with the sections of a document that has its lines, when the model applies."""
    if path.suffix.lower() not in MODEL_SUFFIXES:
        return []
    document = read_document(root, path)[0]
    if not (document["ids"] or document["files"]) or own_format(root, path):
        return []
    doc = Doc(root, path, "document")
    doc.require(*MODEL)
    purpose, behavior = (doc.section(title) for title in MODEL)
    if purpose and behavior and purpose[0] > behavior[0]:
        doc.add(behavior[0], "'## Behavior' comes before '## Purpose'.", "Put Purpose first.")
    return doc.problems


def document_problems(root, path):
    """Everything `check` and `commit` refuse in a document."""
    return read_document(root, path)[1] + model_problems(root, path)


def in_format(lines, visible, files):
    """Whether the files are already written as they should be: a sorted list, last in the document."""
    if any(DOC_LINES["Files"].match(line.lstrip("\ufeff")) for line in visible):
        return False
    sections = files_sections(visible)
    if not files:
        return not sections
    return (len(sections) == 1 and bool(sections[0][1]) and files == alphabetical(files)
            and not any(line.strip() for line in lines[sections[0][1][-1] + 1:]))


def without_files(lines, visible):
    """The lines without the 'Files:' line and the '## Files' sections; comments among them stay."""
    out = {n for n, line in enumerate(visible) if DOC_LINES["Files"].match(line)}
    for heading, body in files_sections(visible):
        last = body[-1] if body else heading
        out |= {heading, *body, *(n for n in range(heading, last + 1) if not lines[n].strip())}
    kept = list(lines)
    for index in sorted(out, reverse=True):
        del kept[index]
        if (index == 0 or not kept[index - 1].strip()) and index < len(kept) and not kept[index].strip():
            del kept[index]
    return kept


def set_specs(lines, ids, end):
    """Set the 'Specs:' line in place; a new one goes on top, after the title."""
    visible = scan("".join(lines), "")[0]
    at = next((n for n, line in enumerate(visible) if DOC_LINES["Specs"].match(line)), None)
    new = f"Specs: {', '.join(ids)}" if ids else None
    if at is not None:
        ending = lines[at][len(lines[at].rstrip("\r\n")):]
        lines[at:at + 1] = [new + ending] if new else []
        if not new and 0 < at < len(lines) and not lines[at - 1].strip() and not lines[at].strip():
            del lines[at]
    elif new:
        front = 0  # after the frontmatter, then after the title if it comes first
        if lines and lines[0].strip() == "---":
            front = next((n + 1 for n in range(1, len(lines)) if lines[n].strip() == "---"), 0)
        first = next((n for n in range(front, len(visible)) if visible[n].strip()), None)
        heading = first is not None and re.match(r"^ {0,3}#{1,6}\s", visible[first])
        where = first + 1 if heading else front
        block = [new + end]
        if where and lines[where - 1].strip():
            block.insert(0, end)
        if where < len(lines) and lines[where].strip():
            block.append(end)
        if where and not lines[where - 1].endswith(("\n", "\r")):
            block.insert(0, end)
        lines[where:where] = block


def write_document(root, path, old, ids, files):
    """Write the 'Specs:' line and the '## Files' section; no other line with text changes."""
    name = rel(root, path)
    data = path.read_bytes()
    decode(data, name)
    text = data.decode("utf-8")
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    lines = text[len(bom):].splitlines(keepends=True)
    end = "\r\n" if b"\r\n" in data else "\n"
    visible, _, unclosed = scan(text[len(bom):], name)
    if ids == old["ids"] and files == old["files"] and in_format(lines, visible, files):
        return
    if unclosed:  # what is added after it would not be seen
        raise Fail("\n".join(render(p) for p in unclosed))
    lines = without_files(lines, visible)
    if ids != old["ids"]:
        set_specs(lines, ids, end)
    if files:
        while lines and not lines[-1].strip():
            lines.pop()
        if lines:
            lines[-1] = lines[-1].rstrip("\r\n") + end
            lines.append(end)
        lines += [line + end for line in files_block(files)]
    path.write_bytes((bom + "".join(lines)).encode("utf-8"))


def files_block(files):
    return ["## Files", *(f"- {f}" for f in alphabetical(files))]


def add_to_document(root, name, args):
    """Create the document or add to what it covers, take out what is gone and write the current format."""
    path = Path(name) if Path(name).is_absolute() else root / name
    inside(root, path)
    if not is_document(root, path):
        raise Fail(f"'{name}' is not a document under docs/.",
                   f"Use a {', '.join(DOC_SUFFIXES)} file in docs/. Copy: " + call("doc"))
    exists = path.is_file()
    old, problems = read_document(root, path) if exists else ({"ids": [], "files": []}, [])
    broken = [p for p in problems if not p.get("gone")]
    if broken:
        raise Fail("\n".join(render(p) for p in broken))
    ids, listed = list(old["ids"]), {folder_name(i) for i in old["ids"]}
    files = [f for f in old["files"] if project_entry(root, f)]
    for arg in (a.strip() for a in args):
        entry = project_entry(root, arg) if arg else None
        folder = arg.endswith(("/", os.sep))
        if entry and "," not in entry and "\n" not in entry:
            if not covers(files, entry):
                if entry.endswith("/"):  # the folder takes the place of what it holds
                    files = [f for f in files if not f.startswith(entry)]
                files.append(entry)
        elif folder or folder_name(arg) not in listed:
            if folder or "," in arg or "\n" in arg or not spec_folder(root, arg):
                raise Fail(f"'{arg}' is not a file of the project, a folder of it ending in '/' or an ID with a "
                           "spec; nothing was written.", "Check it.")
            listed.add(folder_name(arg))
            ids.append(arg)
    if not exists:
        if not ids and not files:
            raise Fail(f"Nothing to write in a new document. Copy: " + call("doc"))
        specs = f"Specs: {', '.join(ids)}\n" if ids else ""
        listing = "".join(f"{line}\n" for line in files_block(files)) if files else ""
        if path.suffix.lower() in MODEL_SUFFIXES and not own_format(root, path):
            title, sections = template("document").split("\n", 1)
            text = f"{title}\n\n{specs}{sections}" if specs else f"{title}\n{sections}"
        else:
            text = specs
        return create(root, path, "\n".join(part for part in (text, listing) if part))
    write_document(root, path, old, ids, files)
    return rel(root, path)


def uncovered(root, covered):
    """The files git tracks that no 'Files:' line lists, or None without git."""
    try:
        result = git(root, "ls-files", "-z")
    except Fail:
        return None
    if result.returncode != 0:
        return None
    folders = tuple(e for e in covered if e.endswith("/"))
    tracked = [p for p in result.stdout.split("\0") if p and not record_file(p) and (root / p).is_file()]
    return [p for p in tracked if (name := unicodedata.normalize("NFC", p)) not in covered
            and not name.startswith(folders)]


def record_file(path):
    return path.startswith((".es/", "docs/"))
