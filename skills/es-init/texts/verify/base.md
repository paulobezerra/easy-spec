# es-verify

## Static
Read and compare. Never edit code or tests, never start the application or run tests or any command of the project, give no style opinion. You do not fix: the answer points to `es-code <ID>`.

## Read
Open in one command what the output names: the changed or listed files, the cited tests, the linked documents. Open a possibly stale document only if its title is about behavior the change altered: a file many documents list does not make you read them all. An unknown file list means searching the code.

## What to compare
- `VERIFY_DOCS=yes`: `docs/` outranks the specs. A documented spec is ignored: compare its documents with the code. A difference that a newer spec in scope explains updates the document; one that no spec explains is a problem and that document does not change, also when the document lists no spec.
- `VERIFY_DOCS=no`: use only the specs in scope and write nothing. Where two diverge, the newest wins (they are listed newest first).
- A spec with no document: the code does what each criterion says, and its proof exists, is of the requested type and compares against the spec's value (read the cited test). A PENDING or missing proof is a problem.

## Report
The result goes only in the answer.
- A problem only with file, line and the case where it goes wrong, then `es-code <ID>` (a difference no spec covers: the ID of the work that changed that code, from the branch or its commit). Include those the tool found. Do not list what is right.
- Behavior nobody asked for, apart from the problems: look for it only in features that have a spec or a document in scope; ignore code with neither. It blocks no document and is left out of it.

## Document (only `VERIFY_DOCS=yes`)
- One file per feature in `docs/`, with the current behavior as checked in the code, in the format the project already uses, if there is one.
- An open problem blocks only the document of its own feature; write or update the others.
- Each document has up to two lines: `Specs: EAS-001, SPC-002`, the specs it covers, and `Files: src/fees.py, tests/test_fees.py`, the files it covers. Only the tool creates and adds to them, before you write the text (a new file holds only those lines: write the whole file, keeping them). Give it the IDs and files together; a feature with no spec gets only files:
  `python3 es.py doc docs/late-fees.md SPC-001 src/fees.py tests/test_fees.py`
- A listed file that no longer exists: run `doc` on that document with no other argument.
- Then check each document written: `python3 es.py check docs/late-fees.md`
- Write in `ARTIFACT_LANGUAGE`; the keys `Specs:` and `Files:` stay in English.

## Whole project
When the output lists files no document covers, group them by feature and document each feature, those that never had a spec included: that code is what already exists, not behavior nobody asked for. Tests, configuration and generated files need no document of their own; list them in the `Files:` line of the feature they belong to, if any.
Too big for one run: commit what you finished and say what is missing. Running again goes on from there, since only what no document covers is listed.

## Commit
Run on its own, commit only the documents you wrote; if none, commit nothing:
`python3 es.py commit --type docs --message "document late fees" docs/late-fees.md`
Called by es-code before its commit, a problem es-code fixes is no longer open: write that feature's document after the fix, from the fixed code. Do not commit: es-code commits the documents with its own files.
