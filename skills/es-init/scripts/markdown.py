"""How the tool reads Markdown: comments, code blocks, sections and list items."""

import re

from common import read, rel, template


CODE_SPAN = re.compile(r"(`+).+?\1")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
GLUED_HEADING = re.compile(r"^ {0,3}#{2,3}(?![#\s])(?!!)")
BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")


def scan(text, name):
    """Lines with comments and code blocks blanked. An unclosed block is a problem,
    never a silent way to hide what follows it."""
    visible, hidden, problems = [], [], []
    fence, comment, opened = None, False, 0
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            mark = FENCE.match(line)
            if mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = None
            else:
                hidden.append((number, line))
            visible.append("")
            continue
        if comment:
            if "-->" not in line:
                hidden.append((number, line))
                visible.append("")
                continue
            comment, line = False, line.split("-->", 1)[1]
        mark = FENCE.match(line)
        if mark and not (mark.group(1)[0] == "`" and "`" in mark.group(2)):
            fence, opened = mark.group(1), number
            visible.append("")
            continue
        spans = [m.span() for m in CODE_SPAN.finditer(line)]
        kept, position = "", 0
        while True:
            start = line.find("<!--", position)
            while start >= 0 and any(a <= start < b for a, b in spans):
                start = line.find("<!--", start + 4)
            if start < 0:
                kept += line[position:]
                break
            kept += line[position:start]
            end = line.find("-->", start + 4)
            if end < 0:
                comment, opened = True, number
                break
            position = end + 3
        visible.append(kept)
    if fence or comment:
        kind = "code block" if fence else "HTML comment"
        problems.append({"file": name, "line": opened, "message": f"This {kind} is never closed.",
                         "fix": "Close it."})
    return visible, hidden, problems


class Doc:
    def __init__(self, root, path, kind):
        self.name = rel(root, path)
        self.lines, self.hidden, self.problems = scan(read(root, path), self.name)
        for number, line in enumerate(self.lines, 1):
            if GLUED_HEADING.match(line):
                self.add(number, "Heading without a space after '#'.", "Write '## Title' or '### Title'.")
        markers = set(re.findall(r"<[^<>\n]+>", "\n".join(scan(template(kind), kind)[0])))
        for number, line in enumerate(self.lines, 1):
            bare = CODE_SPAN.sub("", line)
            for marker in sorted(markers):
                if marker in bare:
                    self.add(number, f"Unfilled template field {marker}.", "Replace it, or put it in backticks if it is literal.")

    def add(self, line, message, fix):
        self.problems.append({"file": self.name, "line": line, "message": message, "fix": fix})

    def section(self, title):
        """(heading line, [(line number, text)]) or None."""
        found, body = None, []
        for number, line in enumerate(self.lines, 1):
            if re.match(r"^ {0,3}#{1,2}\s", line):
                if found:
                    break
                if line.lstrip("# ").strip().rstrip(":").strip().lower() == title.lower():
                    found = number
            elif found:
                body.append((number, line))
        return (found, body) if found else None

    def require(self, *titles):
        for title in titles:
            part = self.section(title)
            if not part:
                self.add(1, f"Missing section '## {title}'.", "Add it with that exact heading.")
                continue
            number, body = part
            filled = any(line.strip() for _, line in body) or any(
                number < n <= (body[-1][0] if body else number) for n, _ in self.hidden)
            if not filled:
                self.add(number, f"Section '## {title}' is empty.", "Fill it in.")


def entries(body):
    """Top-level list items of a section, with their continuation lines joined."""
    found = []
    for number, line in body:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = BULLET.match(line)
        if match:
            found.append([number, line[match.end():].strip()])
        elif found:
            found[-1][1] += " " + line.strip()
        else:
            found.append([number, line.strip()])
    return found
