"""What es-verify needs."""

import sys
import unicodedata

from common import Fail, TEXTS, folder_name, render
from configuration import git_is_agents, required_config, step_values
from documents import covers, documents, record_file, uncovered
from gitops import carries, changed_from, git, history, local_base, uncommitted
from specs import criteria_of, named_branches, not_here, spec_folder, spec_id, specs_in


def verify(root, item_id):
    """What es-verify needs: the scope, the criteria beside their proofs, the documents and the files."""
    values = required_config(root)
    docs_on, base = values["VERIFY_DOCS"] == "yes", values["BASE_BRANCH"]
    head = []
    everything = item_id == "all"  # the whole project, whatever the branch
    item_id = None if everything else item_id
    agents = git_is_agents(root)  # else only the folder counts: no branch and no history
    try:
        in_git = agents and git(root, "rev-parse", "--verify", "-q", "HEAD").returncode == 0
    except Fail:  # git is not installed
        in_git = False
    current = git(root, "branch", "--show-current").stdout.strip() if in_git else ""
    on_base = in_git and current in (base, local_base(root, base))
    specs = specs_in(root)
    changed = []
    if item_id:
        folder = spec_folder(root, item_id)
        if not folder:
            raise not_here(item_id)
        chosen = [folder]
        scope = f"only {item_id}"
    elif in_git and not on_base and not everything:
        changed = sorted(changed_from(root, base))
        chosen = [f for f in specs if any(p.startswith(f".es/specs/{f}/") for p in changed)]
        scope = f"what {current or 'this checkout'} changed relative to {base}"
    else:
        chosen = list(specs)
        scope = "the whole project"
        if agents:
            scope += f" (on {current or 'this checkout'})" if in_git else " (no commits to compare)"

    commits = history(root, "HEAD") if in_git else []
    local = uncommitted(root) if in_git else set()
    added = {}  # {spec.md path: (time, position)} of the newest commit that added it
    for position, (time, _, files) in enumerate(history(root, "--diff-filter=A", "HEAD") if in_git else []):
        for path in files:
            added.setdefault(path, (time, -position))
    newest = sorted(chosen, reverse=True,
                    key=lambda f: (added.get(f".es/specs/{f}/spec.md", (float("inf"), 0)), f))

    docs, problems = documents(root) if docs_on else ([], [])
    every = documents(root)[0] if not docs_on else docs  # with docs off, only to say what is documented
    listing = {}
    for document in every:
        for listed in document["ids"]:
            listing.setdefault(folder_name(listed), []).append(document["file"])

    report, spec_files = [], set()
    for folder in newest:
        name = specs[folder]
        identifier = item_id or spec_id(root, folder, name)
        touched = {p for _, subject, files in commits if carries(subject, identifier) for p in files}
        if current and current in named_branches(root, identifier):
            touched |= local
        touched = sorted(p for p in touched if not record_file(p))
        spec_files.update(touched)
        entry = {"id": identifier, "file": f".es/specs/{folder}/spec.md", "documented": name in listing,
                 "documents": listing.get(name, []) if docs_on else [], "files": touched, "criteria": []}
        if not (docs_on and entry["documented"]):
            entry["criteria"], broken = criteria_of(root, root / ".es" / "specs" / folder)
            problems += broken
        report.append(entry)

    linked, stale = [], []
    whole = not item_id and (everything or not (in_git and not on_base))
    in_scope = {specs[f] for f in chosen}
    crossed = {unicodedata.normalize("NFC", p) for p in (spec_files if item_id else changed) if not record_file(p)}
    for document in docs:
        short = {"file": document["file"], "title": document["title"]}
        if whole or {folder_name(i) for i in document["ids"]} & in_scope:
            linked.append(short)
        elif any(covers(document["files"], p) for p in crossed):
            stale.append(short)
    asked = whole and docs_on
    loose = uncovered(root, {f for d in docs for f in d["files"]}) if asked else None

    # the delivery still open: with git in the user's hands, the ID asked for; else the spec of the current branch
    if agents:
        ids = [entry["id"] for entry in report] if item_id else [spec_id(root, f, n) for f, n in specs.items()]
        opened = sorted(i for i in ids if current and current in named_branches(root, i))
    else:
        opened = [entry["id"] for entry in report] if item_id else []

    head += [f"Scope: {scope}.", f"Open delivery: {', '.join(opened) or 'none'}.", step_values(values)]
    if changed:
        head.append("Changed:\n" + "\n".join(f"  {p}" for p in changed))
    for entry in report:
        mark = "documented" if entry["documented"] else "not documented"
        if entry["documents"]:
            mark += f" by {', '.join(entry['documents'])}: compare the documents, ignore the spec"
        lines = [f"--- {entry['id']}  {entry['file']}  [{mark}] ---"]
        for one in entry["criteria"]:
            lines.append(f"{one['code']} {one['text']}")
            where = f" (proofs.md:{one['line']})" if one["line"] else ""
            tests = f"  => {', '.join(one['test'])}" if one["test"] else ""
            lines.append(f"    proof{where}: {one['proof'] or 'none'}{tests}")
        why = ", no commit carries its ID and nothing uncommitted is its own" if agents else ""
        lines.append("Files it changed: " + ", ".join(entry["files"]) if entry["files"] else
                     f"Files it changed: unknown{why}; search the code.")
        head.append("\n".join(lines))
    if not report:
        head.append("No spec in scope.")
    for title, found in (("documents to compare with the code", linked),
                         ("possibly stale documents: open only those about behavior the change altered", stale)):
        if found:
            head.append(f"--- {title} ---\n" + "\n".join(f"{d['file']} — {d['title']}" for d in found))
    if asked:
        head.append("No list of uncovered files: this is not a git repository." if loose is None else
                    "--- tracked files no document covers ---\n" + ("\n".join(loose) or "none"))
    if problems:
        head.append("--- problems found by the tool ---\n" + "\n".join(render(p) for p in problems))
    rules = (TEXTS / "verify" / "base.md").read_text(encoding="utf-8").strip()
    head.append("--- rules ---\n" + rules.replace("python3 es.py", f"python3 {sys.argv[0]}"))
    data = {"scope": scope, "open": opened, "changed": changed, "specs": report, "documents": linked, "stale": stale,
            "uncovered": loose, "errors": problems}
    return data, "\n\n".join(head)
