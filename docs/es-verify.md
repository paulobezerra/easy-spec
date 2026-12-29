# es-verify

Specs: EAS-002, EAS-006
Files: skills/es-verify/SKILL.md, skills/es-init/scripts/es.py, skills/es-init/texts/verify/base.md, tests/test_es.py, skills/es-init/templates/document.md

## Purpose

For whoever wants to check what was built: the user runs `es-verify`, which compares the code with `docs/` and the easy-spec specs, reports the problems and documents what has no document.

## Behavior

The tool in `es-init` does the mechanical work. The agent judges, following `texts/verify/base.md`, which `verify` prints.

### Scope

| Call | What is verified |
|---|---|
| `verify <ID>` | Only that spec, on its branch with `GIT=agent` |
| `verify` with `GIT=user` | The whole project |
| `verify` with `GIT=agent`, outside the base branch | What the branch changed, uncommitted work included, and the specs whose folder changed |
| `verify` with `GIT=agent`, on the base branch or with no commits | The whole project |

With `GIT=user` only what is in the folder counts: no branch and no history is read, and git gives only the list of versioned files.

### What the tool gives

- The specs, newest first (by folder name with `GIT=user`), each marked documented or not.
- Each criterion beside its proof and the cited test. A documented spec has none when `VERIFY_DOCS=yes`.
- With `GIT=agent`, the files each spec changed, taken from the commits that carry its ID and, on its branch, the uncommitted ones.
- The documents to compare, and the possibly stale ones: out of scope but listing a changed file.
- For the whole project with `VERIFY_DOCS=yes`, the tracked files no document covers.
- Problems, with file, line and fix: a missing, `PENDING` or wrongly formed proof, a cited test that does not exist, structure errors and bad `Specs:` or `Files:` lines. Any of them makes it exit 1.

### Judgment

- `VERIFY_DOCS=yes`: `docs/` outranks the specs. A difference that a newer spec explains updates the document; an unexplained one is a problem and that passage does not change, while the rest is updated.
- `VERIFY_DOCS=no`: only the specs are used and nothing is written.
- Specs with no document that diverge: the newest wins.
- The judgment follows the four values (Efficient, Effective, then Agile, Economical), used silently as in `es-spec.md`.
- A problem of behavior is reported only if someone would meet it in real use; a possible case nobody would live through is left out. Problems of proof and structure are always reported.
- All problems are found before the answer and listed from the most serious, each with file, line and failing case. Behavior nobody asked for is mentioned apart.
- A problem that an item of any backlog front already covers is only cited by that item's ID.
- At the end, one question covers the other problems: send them to the backlog (`es-backlog`), open a fix spec (`es-spec`) or leave them. The answer may differ per problem, and the description is passed on by the agent.
- In the backlog they go to the front `fixes` (`FIX-001` on), never to the front being worked on.

### Documents

With `VERIFY_DOCS=yes` there is one file per feature in `docs/`, describing the code as it is, problems or not. A spec with an open problem stays out of the `Specs:` line, so it is checked again in the next run.

`doc <file under docs/> [ID, file or folder]...` creates or extends the `Specs:` and `Files:` lines and takes out files and folders that no longer exist. A new ID needs a spec; a listed one stays valid after its spec is deleted.

A folder ends in `/` and covers everything inside it, replacing the files listed there.

A new `.md` or `.mdx` also gets the model: Purpose, Behavior and Limits. `check` and `commit` validate the lines and, in a document that has one, that Purpose and Behavior are filled in and in that order.

A project has its own format when `docs/` holds documents and none has both headings. Then only the lines are created and validated.

Only the documents written are committed, as `docs: ...`. With `GIT=user` nothing in git changes.

## Limits

- It does not edit code or tests, run the project or give style opinions.
- Without git there is no list of uncovered files.
