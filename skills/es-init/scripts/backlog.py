"""Backlog fronts, the status of their items and the next free ID."""

import re

from common import Fail, SEPARATOR, inside, plain, read, render, slug
from configuration import git_is_agents
from gitops import base_refs, full_ref, git
from markdown import Doc, scan
from specs import listed_criteria, proven_codes, spec_dir, specs_in


def item_headings(lines):
    """(line number, text) of each heading that opens an item, with an ID or not."""
    return [(number, match.group(1)) for number, line in enumerate(lines, 1)
            if (match := re.match(r"^ {0,3}###\s+(.*?)\s*$", line))]


def backlog_items(doc):
    items = []
    for number, heading in item_headings(doc.lines):
        parts = SEPARATOR.split(heading, maxsplit=1)
        if len(parts) < 2 or not parts[0].strip():
            doc.add(number, "Item heading without an ID.", "Write '### <ID> — <title>'.")
            continue
        items.append({"id": parts[0].strip().strip("*`"), "title": parts[1].strip(), "line": number})
    for number, line in doc.hidden:
        match = re.match(r"^ {0,3}###\s+(\S+)\s+[—–-]\s+", line)
        if match:
            doc.add(number, f"Item '{match.group(1)}' is hidden inside a code block or comment.",
                    "Close the block before this heading.")
    return items


def check_backlog(root, path):
    doc = Doc(root, path, "backlog")
    backlog_items(doc)
    if not doc.section("Items"):
        doc.add(1, "Missing section '## Items'.", "Add it with that exact heading.")
    return doc.problems


def used_ids(root):
    ids = set()

    def headings(text):
        for match in re.finditer(r"(?m)^\s*#{1,6}\s*(.+)$", text):
            ids.add(SEPARATOR.split(match.group(1).strip(), maxsplit=1)[0].strip("*` "))

    for path in (root / ".es").glob("backlog/*.md"):
        headings(inside(root, path).read_bytes().decode("utf-8", "replace"))
    for path in (root / ".es").glob("specs/*"):
        ids.add(path.name)
    ids.update(specs_in(root).values())
    if git_is_agents(root):
        for branch in base_refs(root):
            ids.update(specs_in(root, branch).values())
            listed = git(root, "ls-tree", "-r", "--name-only", full_ref(branch), "--", ".es")
            for name in listed.stdout.splitlines():
                parts = name.split("/")
                if len(parts) > 2 and parts[1] == "specs":
                    ids.add(parts[2])
                elif len(parts) == 3 and parts[1] == "backlog":
                    headings(git(root, "show", f"{full_ref(branch)}:./{name}").stdout)
    return ids


def next_id(root, front):
    prefix = re.sub(r"[^A-Za-z0-9]", "", plain(front))[:3].upper()
    if not prefix:
        raise Fail(f"'{front}' has no letters or digits.", "Give the front a name.")
    numbers = [int(m.group(1)) for i in used_ids(root)
               if (m := re.fullmatch(rf"{prefix}-(\d+)", i, re.I))]
    return f"{prefix}-{max(numbers, default=0) + 1:03d}"


def item_status(root, item_id):
    folder = spec_dir(root, item_id)
    spec, proofs = folder / "spec.md", folder / "proofs.md"
    if not spec.is_file():
        return {"status": "no-spec", "pending": []}
    result = {"status": "spec", "pending": []}
    if not proofs.is_file():
        return result
    criteria = listed_criteria(scan(read(root, spec), "spec")[0])
    proven = proven_codes(scan(read(root, proofs), "proofs")[0])
    result["pending"] = sorted(criteria - proven)
    result["status"] = "pending" if result["pending"] or not criteria else "proven"
    return result


def backlog(root, front):
    paths = sorted((root / ".es" / "backlog").glob("*.md"))
    if front:
        paths = [p for p in paths if p.stem == slug(front)]
        if not paths:
            raise Fail(f"No backlog front '{front}'.", f"Create it with: new backlog \"{front}\".")
    items, problems = [], []
    for path in paths:
        try:
            doc = Doc(root, path, "backlog")
            for item in backlog_items(doc):
                entry = {"front": path.stem, "id": item["id"], "title": item["title"]}
                try:
                    entry.update(item_status(root, item["id"]))
                except Fail as fail:
                    entry.update({"status": "unreadable", "pending": []})
                    problems.append(fail.item)
                items.append(entry)
            problems.extend(doc.problems)
        except Fail as fail:
            problems.append(fail.item)
    lines = []
    for item in items:
        note = f" ({', '.join(item['pending'])})" if item["pending"] else ""
        lines.append(f"{item['front']}  {item['id']}  {item['status']}{note}  {item['title']}")
    lines += [render(p) for p in problems]
    return {"items": items, "errors": problems}, "\n".join(lines) or "No backlog items."
