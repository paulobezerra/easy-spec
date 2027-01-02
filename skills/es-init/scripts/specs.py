"""Specs and proof records: where they are and every rule that reads them."""

import re
from pathlib import Path

from common import Fail, SEPARATOR, TEXTS, code, folder_name, inside, named_after, plain, proof_types, rel, task_types
from gitops import full_ref, git, local_branches
from markdown import Doc, entries, scan


CRITERION = re.compile(r"^(?:\*\*)?C(\d+)(?!\d)(?:\*\*)?\s*[:.—–-]?\s*(.*)$", re.I)
TASK = re.compile(r"^(?:\[[ xX]?\]\s*)?(?:\*\*)?T(\d+)(?!\d)(?:\*\*)?(.*)$")
ARROW = re.compile(r"->|→|=>")
PENDING = re.compile(r"^\W*(PENDING|PENDENTE)\b", re.I)
PROOF_LINE = re.compile(r"^\s*[-*]\s+(?:\*\*)?C(\d+)(?:\*\*)?\s*(?::|—|–)?(?:\*\*)?\s*(.*)$", re.I)
# Proof types whose record starts with a file of the project and may name tests in it.
TESTED = ("unit", "integration", "api", "ui", "migration")
# Words agents have used for the same thing.
SPEC_ALIASES = {"fix": "bug", "bugfix": "bug", "feat": "new", "feature": "new"}


def owner(folder, text):
    """The ID a spec folder belongs to, as a folder name: the one in the spec's title line when the
    folder is named after it, else the folder's own name (ID-only folders)."""
    heading = next((m.group(1) for line in scan(text, "spec")[0]
                    if (m := re.match(r"^ {0,3}#\s+(\S.*)$", line))), "")
    title_id = SEPARATOR.split(heading, maxsplit=1)[0].strip("*` ")
    if re.search(r"[A-Za-z0-9_]", plain(title_id)) and named_after(folder, folder_name(title_id)):
        return folder_name(title_id)
    return folder


def specs_in(root, ref=None, name=None):
    """{folder: owner} of the specs in the working tree or on a branch (a local name or a full ref);
    with a name, only of the folders named after it."""
    found = {}
    if ref is None:
        for path in (root / ".es" / "specs").glob("*/spec.md"):
            folder = path.parent.name
            if not name or named_after(folder, name):
                found[folder] = owner(folder, inside(root, path).read_bytes().decode("utf-8-sig", "replace"))
        return found
    for line in git(root, "ls-tree", "-r", full_ref(ref), "--", ".es/specs").stdout.splitlines():
        meta, _, path = line.partition("\t")
        parts = path.split("/")
        if len(parts) == 4 and parts[3] == "spec.md" and (not name or named_after(parts[2], name)):
            found[parts[2]] = owner(parts[2], git(root, "cat-file", "blob", meta.split()[2]).stdout)
    return found


def spec_folder(root, item_id, ref=None):
    """The folder holding the spec of this ID, here or on a branch, or None."""
    name = folder_name(item_id)
    return min((f for f, o in specs_in(root, ref, name).items() if o == name), default=None)


def spec_dir(root, item_id):
    """The folder of the ID's spec here; with no spec here, the ID-only path."""
    return root / ".es" / "specs" / (spec_folder(root, item_id) or folder_name(item_id))


def order_of_work(kinds):
    """The order for each task type in the spec; improvement shares the text of new."""
    names = dict.fromkeys("new" if k == "improvement" else k for k in kinds)
    return "\n\n".join((TEXTS / "order" / f"{n}.md").read_text(encoding="utf-8").strip() for n in names)


def references(letter, text):
    """Codes such as C01 or T02 named in a text, ranges expanded."""
    found = set()
    for first, last in re.findall(rf"\b{letter}(\d+)\s*(?:-|–|\.\.)\s*{letter}(\d+)\b", text):
        found.update(range(int(first), min(int(last), int(first) + 200) + 1))
    found.update(int(n) for n in re.findall(rf"\b{letter}(\d+)\b", text))
    return {f"{letter}{n:02d}" for n in found}


def parse_spec(root, path):
    doc = Doc(root, path, "spec")
    if not any(re.match(r"^#\s+\S", line) and SEPARATOR.search(line) for line in doc.lines):
        doc.add(1, "Missing title line.", "Write '# <ID> — <title>'.")
    doc.require("Objective", "Context", "Acceptance criteria", "Tasks", "Waves")
    criteria = {}
    part = doc.section("Acceptance criteria")
    types = proof_types()
    for number, text in entries(part[1]) if part else []:
        match = CRITERION.match(text)
        if not match:
            doc.add(number, "Criterion without a code.", "Start it with '- C01 [type] action -> expected result'.")
            continue
        name, rest = code(match.group(1)), match.group(2)
        if name in criteria:
            doc.add(number, f"{name} is used twice.", "Give each criterion its own code.")
        criteria[name] = number
        tag = re.match(r"^\[([^\]]*)\]\s*(.*)$", rest)
        if not tag or tag.group(1).strip().lower() not in types:
            doc.add(number, f"{name} has no valid proof type.", f"Add one of [{'] ['.join(types)}] after the code.")
        sides = ARROW.split(tag.group(2) if tag else rest, maxsplit=1)
        if len(sides) < 2 or not sides[1].strip():
            doc.add(number, f"{name} has no expected result.", "End it with '-> expected result'.")
    if part and not criteria:
        doc.add(part[0], "No acceptance criteria.", "Add '- C01 [type] action -> expected result'.")

    covered, tasks = set(), {}
    doc.task_types = []
    part = doc.section("Tasks")
    for number, text in entries(part[1]) if part else []:
        match = TASK.match(text)
        if not match:
            continue
        rest = match.group(2)
        tasks[f"T{int(match.group(1)):02d}"] = number
        tag = re.match(r"^\s*(?:\([^)]*\)\s*)?\[([^\]]*)\]", rest)
        kind = tag.group(1).strip().lower() if tag else "general"
        kind = SPEC_ALIASES.get(kind, kind)
        if kind not in task_types():
            doc.add(number, f"Task T{int(match.group(1)):02d} has no valid type.",
                    f"Use one of [{'] ['.join(task_types())}], or none for general.")
            kind = "general"
        if kind not in doc.task_types:
            doc.task_types.append(kind)
        group = re.search(r"\(([^)]*\bC\d+[^)]*)\)", rest)
        cited_in = group.group(1) if group else rest
        cited = references("C", cited_in)
        for name in sorted(cited - set(criteria)):
            doc.add(number, f"Task T{int(match.group(1)):02d} cites {name}, which does not exist.",
                    "Cite an existing criterion.")
        covered |= cited
    scheduled = set()
    part = doc.section("Waves")
    for number, line in part[1] if part else []:
        named = references("T", line)
        for name in sorted(named - set(tasks)):
            doc.add(number, f"A wave cites {name}, which is not a task.", "Cite an existing task.")
        scheduled |= named
    for name, number in tasks.items():
        if name not in scheduled:
            doc.add(number, f"{name} is in no wave.", "Add it to a wave in '## Waves'.")
    for name, number in criteria.items():
        if name not in covered:
            doc.add(number, f"{name} has no task.", "Cite it in a task: '- T01 (" + name + "): ...'.")
    return doc, criteria


def cited_file(proof):
    """The file a proof line starts with, if it cites one."""
    span = re.match(r"^`([^`]+)`(.*)$", proof)
    if span:
        token, rest = span.group(1), span.group(2)
    else:
        parts = proof.split(None, 1)
        token, rest = parts[0], " " + parts[1] if len(parts) > 1 else ""
    if " " in token or "://" in token:
        return None
    ends_like_name = token.endswith((",", ";"))
    token = token.rstrip(",;")
    named = "::" in token
    token = re.sub(r"(:\d+)+$", "", token.split("::")[0]).rstrip(":")
    if not re.search(r"\.[A-Za-z][A-Za-z0-9]{0,7}$", token):
        return None
    if "/" in token or named or ends_like_name or not rest.strip() or re.match(r"^\s*(-|—|–|::)", rest):
        return token
    return None


def proof_lines(lines):
    """(line number, code, proof, what follows the code) of each line of a record; an empty proof is ''."""
    for number, line in enumerate(lines, 1):
        if match := PROOF_LINE.match(line):
            proof = match.group(2).strip()
            yield number, code(match.group(1)), proof if proof.strip("` ") else "", line[match.end(1):]


def criterion_lines(lines):
    """'C01 text' of every list item that is a criterion, continuation lines joined, in any section."""
    sections = [[]]
    for number, line in enumerate(lines, 1):
        if re.match(r"^ {0,3}#{1,6}\s", line):
            sections.append([])
        else:
            sections[-1].append((number, line))
    return [f"{code(m.group(1))} {m.group(2)}" for body in sections for _, text in entries(body)
            if (m := CRITERION.match(text))]


def listed_criteria(lines):
    """The codes of the list items of a spec, in any section: what a backlog status counts."""
    return {code(m.group(1)) for line in lines
            if (m := re.match(r"^(?:[-*+]|\d+[.)])\s+(?:\*\*)?C(\d+)", line, re.I))}


def proven_codes(lines):
    """The codes a backlog status counts as proven: any line with something after the code that does
    not start with PENDING."""
    return {name for _, name, proof, rest in proof_lines(lines) if rest and not PENDING.match(proof or rest)}


def used_types(text):
    """The proof types the criteria of a spec's text name."""
    return [t for t in proof_types() if re.search(rf"(?i)\bC\d+\b\W*\[{re.escape(t)}\]", text)]


def parse_proofs(root, path, criteria):
    doc = Doc(root, path, "proofs")
    proofs, pending = {}, []
    doc.proofs = {}  # {code: (line, proof)}
    for number, name, proof, _ in proof_lines(doc.lines):
        if name in proofs:
            doc.add(number, f"{name} appears twice.", "Keep one line per criterion.")
        proofs[name] = proof
        doc.proofs[name] = (number, proof)
        if not proof:
            doc.add(number, f"{name} has no proof.", "Write the proof or 'PENDING, reason'.")
        elif PENDING.match(proof):
            pending.append(name)
        else:
            cited = cited_file(proof)
            if cited:
                target = root / cited.lstrip("/")
                if not target.is_file() and Path(cited).is_absolute() and Path(cited).is_file():
                    target = Path(cited)
                resolved = target.resolve()
                if not resolved.is_file() or root not in resolved.parents:
                    doc.add(number, f"{name} cites '{cited}', which does not exist in the project.",
                            "Fix the path, or drop it if the test was discarded.")
        if name not in criteria:
            doc.add(number, f"{name} is not a criterion of the spec.", "Remove the line or fix the code.")
    for name in criteria:
        if name not in proofs:
            doc.add(1, f"{name} is missing from the proof record.", f"Add '- {name}: ...'.")
    return doc, pending


def named_branches(root, item_id):
    """Local branches named <type>/<ID> or <type>/<ID>-<anything> that are not of a longer ID, as
    far as the specs here tell: FUN-1 matches neither FUN-10 nor the branch of FUN-1-2."""
    name = folder_name(item_id)
    branches = local_branches(root)
    matching = [b for b in branches if re.fullmatch(rf"[^/]+/{re.escape(name)}(-.*)?", b)]
    if not matching:
        return []
    known = specs_in(root, None, name)

    def owner_of(branch):
        tail = branch.split("/", 1)[1]
        if tail in known:
            return known[tail]
        return max((o for o in known.values() if named_after(tail, o)), key=len, default=name)

    return [b for b in matching if owner_of(b) == name]


def with_spec(root, branches, item_id):
    return [b for b in branches if spec_folder(root, item_id, b)]


def spec_id(root, folder, name):
    """The ID as the spec writes it (PROJ/12), where the folder name is adapted."""
    text = (root / ".es" / "specs" / folder / "spec.md").read_bytes().decode("utf-8-sig", "replace")
    for line in scan(text, "spec")[0]:
        if match := re.match(r"^ {0,3}#\s+(\S.*)$", line):
            title_id = SEPARATOR.split(match.group(1), maxsplit=1)[0].strip("*` ")
            return title_id if re.search(r"[A-Za-z0-9]", title_id) and folder_name(title_id) == name else name
    return name


def tests_named(root, proof):
    """[(file, name)] of the tests a proof line cites: 'file - a, b' or 'file::Class::test'."""
    text = re.split(r"\s*(?:->|→|=>)", proof)[0].replace("`", "").strip()

    def exists(token):
        target = (root / token.lstrip("/")).resolve()
        return target.is_file() and root in target.parents

    match = re.match(r"^([^\s,;]+?)(?::\d+)*(::[^\s]+.*?)?(?:\s+[-—–]\s+(.*))?$", text)
    if not match or not exists(match.group(1).rstrip(":,;")):
        return []
    path = match.group(1).rstrip(":,;")
    names = (match.group(2) or "")[2:] or match.group(3) or ""
    names = names.strip().rstrip(".;,")
    if not names:
        return []
    content = (root / path.lstrip("/")).read_bytes().decode("utf-8-sig", "replace")
    if names in content:
        return [(path, names)]
    found = []
    for name in (n.strip() for n in names.split(",")):
        other = re.match(r"^([^\s:]+)(?:::|\s+[-—–]\s+)(.+)$", name)
        if other and exists(other.group(1)):
            path, name = other.group(1), other.group(2)
        if name:
            found.append((path, name))
    return found


def line_of(root, path, name):
    """The line of a test in its file, by the name as written or by its last part; None if absent."""
    lines = (root / path.lstrip("/")).read_bytes().decode("utf-8-sig", "replace").splitlines()
    wanted = [name]
    if not re.search(r"\s", name):
        wanted.append(re.split(r"::|\.", name)[-1])
    for candidate in wanted:
        pattern = re.compile((r"(?<!\w)" if re.match(r"\w", candidate) else "") + re.escape(candidate)
                             + (r"(?!\w)" if re.search(r"\w$", candidate) else ""))
        for number, line in enumerate(lines, 1):
            if pattern.search(line):
                return number
    return None


def form_problem(root, kind, proof):
    """What is wrong with the form of a proof of this type, or None."""
    if kind == "general":
        return None
    if kind == "command":
        return None if re.match(r"^`?command\b", proof, re.I) else "starts with the word 'command'"
    token = re.sub(r"(::.*|(:\d+)+)$", "", proof.replace("`", " ").split()[0].rstrip(",;")).rstrip(":")
    target = (root / token.lstrip("/")).resolve()
    if root in target.parents and (target.is_file() or (kind == "prompt-eval" and target.is_dir())):
        return None
    return "starts with a file or folder of the project" if kind == "prompt-eval" \
        else "starts with a file of the project"


def cited_tests(root, kind, proof):
    """[(file, name, line or None)] of the tests a proof of this type cites."""
    if kind not in TESTED or PENDING.match(proof):
        return []
    return [(path, name, line_of(root, path, name)) for path, name in tests_named(root, proof)]


def proof_type(criterion):
    """The type a criterion's text starts with: '[unit] ...' -> 'unit'."""
    tag = re.match(r"^\[([^\]]*)\]", criterion)
    return tag.group(1).strip().lower() if tag else ""


def missing_test(criterion, path, name):
    return {"message": f"{criterion} cites the test '{name}', which is not in {path}.",
            "fix": "Cite a test that exists."}


def criterion_texts(doc):
    """{code: text} of the acceptance criteria of a parsed spec."""
    part = doc.section("Acceptance criteria")
    matches = (CRITERION.match(text) for _, text in (entries(part[1]) if part else []))
    return {code(m.group(1)): m.group(2) for m in matches if m}


def wrong_form(root, kind, proof):
    """What is wrong with the form of the proof, or None. A cited file that is not there is told apart."""
    wrong = form_problem(root, kind, proof) if kind in proof_types() else None
    cited = cited_file(proof)
    return None if wrong and cited and kind != "command" and not (root / cited.lstrip("/")).exists() else wrong


def form_problems(root, record, doc):
    """The proofs of a record being checked or delivered whose form verify refuses."""
    problems = []
    for name, text in criterion_texts(doc).items():
        number, proof = record.proofs.get(name, (None, ""))
        kind = proof_type(text)
        if proof and not PENDING.match(proof):
            wrong = wrong_form(root, kind, proof)
            if wrong:
                problems.append({"file": record.name, "line": number,
                                 "message": f"{name} is [{kind}], and such a proof {wrong}.",
                                 "fix": "Write 'command <what ran> -> <result>'." if kind == "command"
                                        else "Prove it as the type asks."})
    return problems


def criteria_of(root, folder):
    """Each criterion beside its proof and the lines of the cited tests, with what the tool finds wrong."""
    doc, criteria = parse_spec(root, folder / "spec.md")
    problems = list(doc.problems)
    texts = criterion_texts(doc)
    record = folder / "proofs.md"
    proofs, name = {}, rel(root, record)
    if record.is_file():
        parsed = parse_proofs(root, record, criteria)[0]
        problems += parsed.problems
        proofs = parsed.proofs
    elif criteria:
        problems.append({"file": name, "line": 1, "message": "There is no proof record.",
                         "fix": "Every criterion needs a proof."})
    found = []
    for criterion, text in texts.items():
        number, proof = proofs.get(criterion, (None, ""))
        entry = {"code": criterion, "text": text, "proof": proof, "line": number, "test": []}
        found.append(entry)
        if not proof:
            continue

        def add(message, fix):
            problems.append({"file": name, "line": number, "message": message, "fix": fix})

        kind = proof_type(text)
        if PENDING.match(proof):
            add(f"{criterion} is PENDING.", "It has no proof.")
            continue
        wrong = wrong_form(root, kind, proof)
        if wrong:
            add(f"{criterion} is [{kind}], and such a proof {wrong}.", "Prove it as the type asks.")
        for path, test, at in cited_tests(root, kind, proof):
            if at:
                entry["test"].append(f"{path}:{at}")
            else:
                add(**missing_test(criterion, path, test))
    return found, problems


def not_here(item_id):
    return Fail(f"No spec for {item_id} here.",
                "Tell the user: Go to its branch or update with git pull; with no spec yet, write it with es-spec.")


def require_spec(root, item_id):
    if not spec_folder(root, item_id):
        raise not_here(item_id)
