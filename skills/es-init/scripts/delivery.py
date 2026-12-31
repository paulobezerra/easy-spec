"""`check` and `commit`: what they refuse."""

import re
from pathlib import Path

from backlog import check_backlog
from common import Fail, call, inside, rel, render
from configuration import CONFIG, check_project, config_problems, lines_of, required_config
from documents import document_problems, is_document
from gitops import git, refused
from specs import cited_tests, criterion_texts, form_problems, missing_test, parse_proofs, parse_spec, proof_type, require_spec, spec_dir, specs_in


# Conventional Commits types, as in @commitlint/config-conventional.
COMMIT_TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert")
COMMIT_ALIASES = {"bug": "fix", "bugfix": "fix", "new": "feat", "feature": "feat"}
FOOTER = re.compile(r"^(?:BREAKING CHANGE|[A-Za-z][A-Za-z-]*)(?:: | #)\S.*$")


def make_commit(root, kind, item_id, message, files, footers=()):
    values = required_config(root)
    owner, language = values["GIT"], "\n" + lines_of(values, "ARTIFACT_LANGUAGE")
    message, kind = (message or "").strip(), COMMIT_ALIASES.get(kind, kind)
    if owner == "agent":
        if kind not in COMMIT_TYPES:
            raise Fail(f"--type must be one of: {', '.join(COMMIT_TYPES)}. Copy:\n  " + call("commit"))
        if not message or "\n" in message or "co-authored-by" in message.lower():
            raise Fail("--message is one line saying what changed; signatures go in --footer. Copy:\n  " + call("commit"))
        if any(not FOOTER.match(f) for f in footers):
            raise Fail('Each --footer is one line such as "Co-Authored-By: Name <mail>".')
        if not files:
            raise Fail("Name the files to commit. Copy:\n  " + call("commit"))
    problems, pending = check_before_commit(root, item_id, files)
    note = f" PENDING: {', '.join(pending)}." if pending else ""
    owners = specs_in(root)
    spec_of = [owners.get(Path(f).parent.name, Path(f).parent.name) for f in files if Path(f).name == "spec.md" and ".es" in Path(f).parts]
    proven = [owners.get(Path(f).parent.name, Path(f).parent.name) for f in files
              if Path(f).name == "proofs.md" and ".es" in Path(f).parts]
    step = f"es-code {item_id or spec_of[0]}" if kind == "docs" and spec_of and not proven else None
    if proven:
        step = f"es-{'code' if pending else 'verify'} {item_id or proven[0]}"
    after = f" Next step: {step}" if step else ""
    if problems:
        return {"commit": None, "action": "none", "errors": problems, "pending": pending, "next": None,
                "message": "\n".join(["Nothing was committed. Fix these and run it again:",
                                      *[render(p) for p in problems]]) + language}
    if owner == "user":
        return {"commit": None, "action": "none", "pending": pending, "next": step,
                "message": "Structure OK. Git belongs to the user; nothing was committed." + note + after + language}
    wanted = []
    for name in files:
        path = Path(name) if Path(name).is_absolute() else root / name
        inside(root, path)
        if path.is_dir():
            raise Fail(f"'{name}' is a folder.", "Name files, so that nothing else is committed.")
        wanted.append(rel(root, path))
    scope = f"({item_id.strip()})" if item_id else ""
    subject = f"{kind}{scope}: {message}"
    body = ["-m", "\n".join(footers)] if footers else []
    for args in (("add", "-A", "--", *wanted), ("commit", "-m", subject, *body, "--", *wanted)):
        result = git(root, "--literal-pathspecs", *args)
        if result.returncode != 0:
            raise Fail("git refused: " + refused(result), "Nothing was committed. Tell the user; never skip hooks.")
    sha = git(root, "rev-parse", "--short", "HEAD").stdout.strip()
    return {"commit": sha, "action": "committed", "files": wanted, "pending": pending, "next": step,
            "message": f"{sha} {subject}{note}{after}{language}"}


def check(root, target):
    path = Path(target)
    path = path if path.is_absolute() else root / path
    pending, files, notes = [], [], []
    if path.is_file():
        inside(root, path)
        if rel(root, path) == CONFIG:
            problems = config_problems(root)[1]
        elif path.name == "project.md":
            problems = check_project(root)
        elif path.name == "spec.md":
            problems = parse_spec(root, path)[0].problems
        elif path.name == "proofs.md":
            doc, criteria = parse_spec(root, path.parent / "spec.md")
            record, pending = parse_proofs(root, path, criteria)
            problems = record.problems + form_problems(root, record, doc)
        elif path.parent.name == "backlog":
            problems = check_backlog(root, path)
        elif is_document(root, path):
            problems = document_problems(root, path)
        else:
            raise Fail("Not an easy-spec file.", "Check config.env, project.md, spec.md, proofs.md, a backlog front or a document under docs/.")
        files = [rel(root, path)]
    else:
        require_spec(root, target)
        folder = spec_dir(root, target)
        doc, criteria = parse_spec(root, folder / "spec.md")
        problems, files = list(doc.problems), [doc.name]
        if (folder / "proofs.md").is_file():
            record, pending = parse_proofs(root, folder / "proofs.md", criteria)
            problems += record.problems + form_problems(root, record, doc)
            files.append(record.name)
        else:
            pending = list(criteria)
            notes.append("No proof record yet.")
    lines = [render(p) for p in problems] + notes
    if pending:
        lines.append(f"PENDING: {', '.join(pending)}")
    if not problems:
        lines.insert(0, f"Structure OK: {', '.join(files)}")
    data = {"files": files, "errors": problems, "pending": pending}
    return data, "\n".join(lines)


def check_before_commit(root, item_id, files):
    """Structure of what this commit is about. PENDING is reported, not an error."""
    folders, problems, pending, records = set(), [], [], set()
    if item_id:
        folders.add(spec_dir(root, item_id))
    for name in files:
        path = Path(name) if Path(name).is_absolute() else root / name
        if not path.is_file():
            continue
        parts = Path(rel(root, path)).parts
        if parts == (".es", "project.md"):
            problems += check_project(root)
        elif parts[:2] == (".es", "specs") and len(parts) == 4:
            folders.add(path.parent)
            if parts[3] == "proofs.md":
                records.add(path.parent)
        elif parts[:2] == (".es", "backlog"):
            problems += check_backlog(root, path)
        elif is_document(root, path):
            problems += document_problems(root, path)
    for folder in sorted(folders):
        if not (folder / "spec.md").is_file():
            continue
        doc, criteria = parse_spec(root, folder / "spec.md")
        problems += doc.problems
        if (folder / "proofs.md").is_file():
            record, left = parse_proofs(root, folder / "proofs.md", criteria)
            problems += record.problems
            pending += left
            if folder in records:  # other records, older ones included, stop nothing
                problems += form_problems(root, record, doc)
                for name, text in criterion_texts(doc).items():
                    number, proof = record.proofs.get(name, (None, ""))
                    problems += [{"file": record.name, "line": number, **missing_test(name, path, test)}
                                 for path, test, at in cited_tests(root, proof_type(text), proof) if not at]
    return problems + left_out(root, item_id, files), pending


def left_out(root, item_id, files):
    """What this commit would leave out: a file that is not there, or the record of the spec it delivers."""
    problems, listed = [], []
    for name in files:
        path = Path(name) if Path(name).is_absolute() else root / name
        relative = rel(root, path)
        listed.append(relative)
        if not path.exists() and git(root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--",
                                     relative).returncode and git(root, "cat-file", "-e", f"HEAD:{relative}").returncode:
            problems.append({"file": relative, "line": None, "message": "does not exist and git does not track it.",
                             "fix": "Correct the path, or take it off the list."})
    folder = spec_dir(root, item_id) if item_id else None
    if folder and (folder / "spec.md").is_file() and any(Path(f).parts[:1] != (".es",) for f in listed):
        record = rel(root, folder / "proofs.md")
        if record not in listed or not (folder / "proofs.md").is_file():
            problems.append({"file": record, "line": None,
                             "message": f"the commit delivers files of {item_id} without its proof record.",
                             "fix": f"Fill it in and add {record} to the files."})
    return problems
