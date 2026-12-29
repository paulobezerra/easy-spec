# es-verify

Specs: EAS-002
Files: skills/es-verify/SKILL.md, skills/es-init/scripts/es.py, skills/es-init/texts/verify/base.md, tests/test_es.py

`es-verify` compares what was built with the documents in `docs/` and the easy-spec specs, reports the problems and documents the current behavior of what has no document. It is run by the user. It only reads and compares: it does not edit code or tests, does not run the project and gives no style opinion. A problem is fixed with `es-code <ID>`.

The skill is only a `SKILL.md`. The mechanical work is in the tool in `es-init`; the rules the agent follows are in `texts/verify/base.md`, printed by `verify`.

## Scope

| Call | What is verified |
|---|---|
| `verify <ID>` | Only that spec, on any branch. With `GIT=agent` the tool switches to its branch, as `start` does |
| `verify` on a branch other than the base | What the branch changed relative to the base, committed, uncommitted and untracked, and the specs whose folder is among those changes |
| `verify` on the base branch, or with no commits to compare | The whole project: every spec and every document with a `Specs:` or `Files:` line |

## What `verify` prints

- The scope and the config values.
- The specs from newest to oldest, by the commit that added `spec.md`; one not committed yet is the newest. Each is marked documented or not.
- Each criterion beside its proof, with the file and line of the cited test. With `VERIFY_DOCS=yes`, a documented spec has no criteria listed: its documents are compared instead.
- The files each spec changed: those of the commits whose subject carries its whole ID, plus the uncommitted ones when the current branch is the spec's. Files under `.es/` and `docs/` are left out. With none, the tool says to search the code.
- With `VERIFY_DOCS=yes`, the documents to compare, by path and title, and the possibly stale ones: documents outside the scope that list a changed file.
- On the base branch, without an ID and with `VERIFY_DOCS=yes`, the files git tracks that no document covers, except those under `.es/` and `docs/`. Without git there is no list.
- The problems it found, each with file, line and fix. With any, it exits 1 and the rest of the output is complete.

## Problems the tool finds

- A missing proof record, a missing or `PENDING` proof, and the other structure errors of `spec.md` and `proofs.md`.
- A proof whose form does not match the criterion's type: `unit`, `integration`, `api`, `ui` and `migration` start with a file of the project, `prompt-eval` with a file or folder, `command` with the word `command`; `general` takes any form.
- A cited test name that is not in its file. A name is found as written or, without spaces, by its last part (`Class.test`, `file::test`).
- With `VERIFY_DOCS=yes`, a repeated `Specs:` or `Files:` line, an empty or repeated entry, and a listed file that does not exist.

## What the agent compares

- `VERIFY_DOCS=yes`: `docs/` outranks the specs. A difference that a newer spec in scope explains updates the document; one that no spec explains is a problem and the document does not change.
- `VERIFY_DOCS=no`: only the specs in scope are used and nothing is written.
- Specs with no document that diverge: the newest wins.
- A problem is reported only with file, line and failing case. Behavior nobody asked for is mentioned apart, only for features that have a spec or a document in scope.

## Documents

With `VERIFY_DOCS=yes` there is one file per feature in `docs/`. A feature with an open problem is not written or updated; the others are. On the whole project, features that never had a spec are documented from the code.

A document has up to two lines: `Specs:`, the IDs it covers, and `Files:`, the files it covers, relative to the project root. Only the tool creates and adds to them:

- `doc <file under docs/> [ID or file]...` creates the document or adds to its lines and takes out listed files that no longer exist. An ID is refused when it has no spec; an ID already listed stays valid after its spec is deleted.
- `check <file under docs/>` validates the two lines.

A document is a `.md`, `.mdx`, `.rst`, `.txt` or `.adoc` file under `docs/`.

## Commit

Only the documents written are committed, as `docs: ...`. `commit` refuses a document with a bad line or a missing listed file. It also refuses a `proofs.md` among the committed files that cites a test missing from its file; records of other specs stop nothing. After committing a `proofs.md`, the tool ends with `Next step: es-verify <ID>`.

With `GIT=user` the calls work and touch nothing in git.

## Configuration

`.es/config.env` holds four keys, all required: `GIT`, `BASE_BRANCH`, `VERIFY_DOCS` and `ARTIFACT_LANGUAGE`. A file with any other key is refused.
