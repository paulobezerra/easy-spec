# es-verify

## Static
Read and compare. Never edit code or tests, never start the application or run tests or any command of the project, give no style opinion. You do not fix while verifying: the problems go to the question at the end.

## Values
A measure, not a sieve. First, is it right?
- Efficient: does it solve the problem?
- Effective: does it match the initial need?

Only then, what does it cost?
- Agile: is there a faster way?
- Economical: is it more than needed?

Think with them silently: invent no alternatives to compare, list no discarded options and write no value analysis anywhere.

## Read
Open in one command what the output names: the changed or listed files, the cited tests, the linked documents. Open a possibly stale document only if its title is about behavior the change altered: a file many documents list does not make you read them all. An unknown file list means searching the code.

## What to compare
- `VERIFY_DOCS=yes`: `docs/` outranks the specs. A documented spec is ignored: compare its documents with the code. A difference that a newer spec in scope explains updates the document; one that no spec explains is a problem, and that passage of the document does not change (also when the document lists no spec), so that a defect does not become the official behavior. The rest of the document is updated as usual.
- `VERIFY_DOCS=no`: use only the specs in scope and write nothing.
- Specs with no document, with `VERIFY_DOCS` `yes` or `no`: where two diverge, the newest wins (they are listed newest first). What it changed or removed is no problem in the older one, neither in the code nor in its proofs, and the older spec is not edited.
- A spec with no document: the code does what each criterion says, and its proof exists, is of the requested type and compares against the spec's value (read the cited test). A PENDING or missing proof is a problem.

## Report
The result goes only in the answer.
- Find every problem before answering: compare everything in scope, then list them all, the most serious first.
- Report a problem of behavior only if someone would meet it in real use: a possible case that nobody would live through is left out, and is no problem for the documents either. Problems of proof and structure (missing, `PENDING` or wrong proof, cited test that does not exist, structure error) are always reported.
- Each problem has its file, its line, checked by reading it, and the case where it goes wrong, plus the ID of the spec or work it belongs to, when known. Include those the tool found. Do not list what is right.
- Before answering, read the backlog, every front (`cat .es/backlog/*.md`): a problem that an item already covers is reported with that item's ID.
- Behavior nobody asked for, apart from the problems: look for it only in features that have a spec or a document in scope; ignore code with neither. It is not a problem and is left out of the documents.

## Document (only `VERIFY_DOCS=yes`)
- One file per feature in `docs/`, with the current behavior as checked in the code.
- A problem stops no document: document everything in scope as the code is today. The exception is the passage of an existing document that the code contradicts with no spec explaining it.
- A spec with an open problem stays out of the `Specs:` line: it keeps counting as not documented and is checked again in the next run. With no problem left, its ID goes in.
- A project with its own format in `docs/` keeps it. Otherwise `doc` creates each new `.md` with the model: `## Purpose`, `## Behavior` and `## Limits`, headings in English and in that order. Fill in every `<field>`; with nothing to say in Limits, delete that section.
- Each document says what it covers: on top, a `Specs: EAS-001, SPC-002` line with the specs; at the end, a `## Files` section with one file per list item (`- src/fees.py`), in alphabetical order. A folder, ending in `/` (`src/fees/`), covers everything inside it: use it when the whole folder belongs to the feature. Only the tool creates and adds to them, before you write the text (write the whole new file, keeping the `Specs:` line, the headings and `## Files` last, with its list). Give it the IDs and files together; a feature with no spec gets only files:
  `python3 es.py doc docs/late-fees.md SPC-001 src/fees.py tests/test_fees.py`
- A listed file or folder that no longer exists, or a `Files:` line, the former format: run `doc` on that document with no other argument.
- Then check each document written: `python3 es.py check docs/late-fees.md`
- Write in `ARTIFACT_LANGUAGE`; the keys `Specs:` and `## Files` stay in English.

## Text of a document
- Only what someone needs to use or change the feature without reading the code. Internal detail, lists of messages and rare cases stay in the code and the tests.
- Everything comes from the code as read now, never copied from the spec.
- A behavior is in one document only. When it belongs to another feature, cite that feature's document.
- Updating: change only what the code contradicts, what no longer exists or what matters and is missing. The rest stays identical.
- A failure the code does not handle, and that someone would meet in real use, is a defect: it goes in the problems.
- Never write a password, key or real personal data.

## Whole project
When the output lists files no document covers, group them by feature and document each feature, those that never had a spec included: that code is what already exists, not behavior nobody asked for. Tests, configuration and generated files need no document of their own; list them under `## Files` in the document of the feature they belong to, if any.
Too big for one run: commit what you finished and say what is missing. Running again goes on from there, since only what no document covers is listed.

## Commit
Commit only the documents you wrote; if none, commit nothing:
`python3 es.py commit --type docs --message "document late fees" docs/late-fees.md`

## Problems
A problem already in the backlog, in any front, is only cited by its ID: it is not asked about or written again.

With other problems, once the documents are committed, ask about them with your tool for questions with options, if you have one (AskUserQuestion in Claude Code); without that tool, one short numbered message. The tool may give back no answer from the user (empty, skipped or only accepted, as in a run with no screen): the question is still open, so write the question itself in your final answer (saying that you asked is not asking), choose nothing and end your turn. The options depend on where the problem is. The `Open delivery:` line of the output names the spec still being delivered (with `GIT=agent`, the current branch is its own; with `GIT=user`, es-verify was called with its ID). A problem is of that delivery when it is in what the spec asks or in what its work changed.

- Problems of the open delivery: fix them in this delivery (recommended), send them to the backlog, or leave them as they are. Do not offer a new spec.
- Any other problem: send it to the backlog, open a fix spec, or leave it as it is.

One question for all the problems of each case; the user may answer differently for some. Then follow es-code, es-backlog or es-spec for the chosen ones, giving it each problem as described (file, line, case, expected behavior), so that the user copies nothing.

To fix in this delivery, go on with es-code on that ID, on the same branch: create none. Start each fix with the test that fails, and update the proofs. Change the spec only if the problem shows that it was wrong or incomplete.

Problems sent to the backlog always go to the front `fixes`, never to the front being worked on: IDs from `FIX-001` on, the name the same in every language. Create the front if it does not exist; add to it if it does.
