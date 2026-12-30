# EAS-002 — es-verify skill with documentation

## Objective
A new skill, `es-verify`, statically verifies what was built against the documentation in `docs/` and the specs, reports the problems and, when documentation is on and a feature has none, documents its current behavior. On the base branch this covers the whole project, features that never had a spec included.

## Context
Backlog item `EAS-002` in `.es/backlog/easy-spec.md`; its rules and limits are requirements of this spec, except those about verifying before a commit, which the user dropped: there is no `VERIFY_ON_COMMIT` key, no hook and no key in its place, and es-code never calls es-verify.

The skill:
- Is static: reads and compares. It does not edit code, start the application or repeat tests, and gives no style opinion.
- `docs/` outranks the spec, and a spec whose ID a document lists is ignored: the documents are what is compared. Each document says what it covers, keys in English as every key name: on top, the line `Specs: EAS-001, SPC-002`, the IDs; at the end of the file, the section `## Files`, with the files and folders it covers, relative to the project root, one per list item and in alphabetical order. A document with no spec is valid. The tool creates the document, the line and the section, adds to them and validates them; the text is the agent's, in the model below. A documented spec may be deleted and the document that lists it stays valid: an ID with no spec is an error only when `doc` adds it, to catch a typo, and is no problem for `check` or `commit`.
- A listed file that no longer exists is a problem, with file and line, in `verify` and `check`, and the document is not committed. Running `doc` on the document takes such files out of its list.
- Former format, a `Files: a, b` line: the tool still reads it and, when `doc` touches the document, writes the section instead. `doc` with only the document converts it without changing the rest of the text, in a project with its own format too. es-verify, es-spec and es-code take the files from either format.
- For a spec without documentation: the code does what each criterion says, and the proof exists, is of the requested type and compares against the spec's value. A PENDING or missing proof is a problem.
- For what is documented: a difference explained by a new spec updates the document; an unexplained one is a problem and the document does not change. This holds for a document with no spec too.
- With `VERIFY_DOCS=no`: uses the specs in scope and writes nothing.
- Document model: `doc` creates a new `.md` or `.mdx` with `# <Feature>`, the `Specs:` line, the `## Files` section last and, between them, `## Purpose` (what it does and for whom, in a few lines), `## Behavior` (how it behaves today, under subheadings by subject; a list or table where it helps) and `## Limits` (what it does not do and what it refuses, only when that changes what someone would do; with nothing to say, the section does not exist). `check` and `commit` validate, in a document that has the line or the section, Purpose and Behavior: headings in English, in that order, filled in. The text is free, in the configured language.
- A project with its own format in `docs/` keeps it: only the line and the section are validated and `doc` creates only them. The tool takes `docs/` to have its own format when it holds documents and none has both `## Purpose` and `## Behavior`; it reads them as committed and, with none committed, the other ones on disk.
- Text of a document: only what someone needs to use or change the feature without reading the code, internal detail, lists of messages and rare cases staying in code and tests; everything from the code read now, never copied from the spec; a behavior in one document only, citing the document of another feature when it belongs there; an update changes only what the code contradicts, what no longer exists or what matters and is missing; a failure the code does not handle is a defect and goes in the problems; never a password, key or real personal data.
- Where specs with no document diverge, the newest wins, with `VERIFY_DOCS` `yes` or `no`: what a newer spec changed or removed is no problem in an older one, and older specs are not edited.
- Reports a problem only with file, line and the case where it goes wrong. It does not fix: it points to `es-code <ID>`. The result goes only in the answer.
- With `VERIFY_DOCS=yes`, writes one file per feature in `docs/`, with the current behavior checked in the code, in the format the project already uses, if there is one.
- On the base, without an ID and with `VERIFY_DOCS=yes`, it documents the whole project, including features that never had a spec, from the code. That code is not behavior nobody asked for: it is what already exists. The tool lists the versioned files that no document covers, and the agent groups them by feature and documents them; tests, configuration and generated files need no document of their own.
- A project too big for one run: the agent commits what it finished and says what is missing. Running again goes on from there, since the tool lists only what no document covers. No proof run of its own.

User decisions:
- An open problem blocks only the document of its own feature; features without problems are written or updated.
- Behavior nobody asked for is mentioned in the answer, apart from the problems; it blocks no document and is left out of it. It is looked for only inside features that have a spec or a document in scope. Code with neither is ignored on another branch and with an ID; on the base with `VERIFY_DOCS=yes` it is documented as existing behavior.
- `es-verify <ID>` verifies only that spec and the documents linked to it, whatever the branch, plus the possibly stale documents below. Without an ID: on another branch, only what changed relative to the base; on the base, the whole project.
- The behavior is proven by unit tests of the tool and by few runs of the skill in the implementation session on temporary projects, as es-backlog was. No `evals/` or `benchmarks/`.

What is mechanical stays in the tool and the agent only judges. The tool does not interpret specs, code or documents (no proof run of its own): it only crosses IDs, paths, names and dates, and does not tell a test, configuration or generated file from the others. For each spec in scope, `verify` gives:
- Each criterion beside its proof, with the file and line of the cited test. A cited test name that is not in the file is a problem. A name counts as found when it is in the file as written or, for `Class.test` and `file::test` forms, by its last part; several names separated by commas are each looked for.
- A proof whose form does not match the criterion's type, as a problem: `unit`, `integration`, `api`, `ui` and `migration` start with a file of the project; `prompt-eval` with a file or folder; `command` with the word `command`; `general` takes any form. These are the forms of the examples in `texts/code/` and of the existing `proofs.md`.
- The files the spec changed: those of the commits whose subject carries its whole ID, plus the uncommitted and untracked changes when the current branch is the spec's, so work not committed yet is verified too. With neither, the tool says so and the agent searches.
- Problems found by the tool follow `check`: listed with file and line, exit 1, the rest of the output complete.

It also says which specs are documented and which are not, from the newest to the oldest (date of the commit that added `spec.md`; not committed yet is the newest).

Possibly stale documents: a changed file and a document that lists it, or its folder. The changed files are what the branch changed or, with `<ID>`, the files of the spec. They enter the scope of the branch and of `<ID>`, even if that spec's folder did not change. The tool lists them by path and title (the first heading) only, and the agent opens only those about behavior the change altered: a file many documents list must not make the agent read them all. Files under `.es/` and `docs/` are easy-spec's own records: they are not crossed and are never listed as uncovered.

Uncovered files, only on the base, without an ID and with `VERIFY_DOCS=yes`: the files git tracks that no document lists. Without git there is no list and the tool says so.

es-verify is run only by the user, and commits only the documents it wrote, as `docs: ...`, as the other skills commit their files. es-code implements, proves and commits, and the tool ends that commit with `Next step: es-verify <ID>`; `SKILL.md` and `texts/code/` of es-code stay as on the base branch, without the sentence on the dropped key.

The mechanical check happens only in the tool's `commit`. For the `proofs.md` files among the files being committed, it also refuses a cited test whose name is not in the file, as `verify` does; the records of other specs stop nothing.

`.es/config.env` holds four keys, all required: `GIT`, `BASE_BRANCH`, `VERIFY_DOCS` and `ARTIFACT_LANGUAGE`. This replaces the five keys of `SPC-001`. There is no compatibility: a file with another key is refused, and a `config` call rewrites it.


Viability: the tool decides the scope with read-only git (`merge-base`, `diff`, `ls-files --others`, `log`), allowed with either `GIT` value, and the changes include what is committed, uncommitted and untracked. The folder holds uncommitted work that implements the previous version of this spec (`es.py`, `tests/test_es.py`, `texts/verify/base.md`, `proofs.md` all PENDING): es-code changes it, not starts over. It has no `Files:` line or uncovered list, and finds stale documents through the commits of specs. `python3 -m unittest discover -s tests`: 74 tests pass today, with that work.

Files:
- `skills/es-init/scripts/es.py`: new call `verify [ID]`, which gives the scope, the config values, what is listed above and the rules of the verification; new call `doc <file under docs/> [ID or file]...`, which creates the document or adds to its lines (an argument that is a file of the project goes to `Files:`, any other is an ID) and takes out the files that no longer exist; `check` and `commit` validate both lines; `make_commit` points to the next step after a code commit. Reuse `CALLS`, `Fail`, `scan`, `specs_in`, `spec_dir`, `parse_spec`, `parse_proofs`, `cited_file`, `named_branches`, and `make_branch` to reach a spec on another branch with `GIT=agent`, as `start` does.
- `skills/es-init/texts/verify/base.md`: new, the rules of the verification, joined by the tool as the other texts.
- `skills/es-verify/SKILL.md`: new, only calls the tool, following the pattern of the other skills.
- `skills/es-code/SKILL.md`, `skills/es-init/texts/code/base.md`: back to the base branch, without the sentence on the dropped key.
- `skills/es-init/SKILL.md`: four keys, no question about verifying before commits.
- `tests/test_es.py`: tool tests.
- `.es/project.md`: the line that lists the skills without their own tool must name es-verify.
- `.es/config.env` here and in `evals/*/project`: written only by `config`.
- `README.md` (left to EAS-004) and `benchmarks/` (left to EAS-003): unchanged.

Runs of the `general` criteria, on temporary projects, following the `SKILL.md` of this repository, not an installed copy:
- R1: `VERIFY_DOCS=yes`, on a feature branch, `es-verify` without ID. The project holds a spec with a criterion met, one the code does not meet, a proof missing, one of another type, one comparing another value and behavior nobody asked for; a second spec with no problem; two documented features changed by the branch, one difference explained by a new spec and one unexplained; a document of another behavior that lists one of the changed files; and code with no spec or document that does something nobody asked for.
- R2: on the base, `es-verify` without ID, twice on the same project: two specs that diverge, the code following the newest, and a feature that never had a spec, with its test and a configuration file. First with `VERIFY_DOCS=no`, then with `yes`.

## Acceptance criteria
- C01 [unit] `verify` with `GIT=agent` and `GIT=user`, on a branch with committed, uncommitted and untracked changes, one of them listed by a document of an older spec and another by a document with no spec, then on `BASE_BRANCH` with `VERIFY_DOCS=yes`, before and after `doc` adds a file, and with `no` -> on the branch it lists exactly those changes, only the specs whose folder is among them, those two documents by path and title only, and no uncovered file; on the base it says the whole project, lists every spec and, with `yes`, the tracked files no document covers, none under `.es/` or `docs/` and no untracked one; the file added by `doc` leaves that list; with `no` there is no list; nothing is changed or committed
- C02 [unit] `verify` with documented and undocumented specs and `VERIFY_DOCS=yes`, then `no`; `doc docs/links.md SPC-001` where `docs/` has its own format, again with `SPC-002` and a file, on a document that has neither line, and with only a file on a new one; `check` and `commit` of a bad `Specs:` line or `## Files` section (empty, repeated, the same entry twice), of a listed file that was removed, then `doc` on that document; `check` of a line with the ID of a deleted spec; `doc` outside `docs/` or with an argument that is neither a file nor an ID with a spec -> specs come from newest to oldest, marked documented or not, and with `no` no document is listed; the file is created with `Specs: SPC-001`, then holds `Specs: SPC-001, SPC-002` and the `## Files` section, and no other line of an existing document changes; the new one holds only `## Files` and passes `check`; for a bad line or a removed file `check` exits 1 with file, line and fix and `commit` commits nothing; `doc` takes the removed file out and both pass; with the deleted spec's ID both pass; the refused `doc` calls exit 1 and write nothing
- C03 [unit] `verify <ID>` on the base and on a branch, with the spec only on another branch, and with an ID with no spec; its proofs cite a test that exists, one that does not and a form that does not match the type; its changes are committed with its ID, uncommitted on its own branch, or absent, beside commits of a longer ID (`FUN-1`, `FUN-10`) -> only that spec and the documents listing it, plus the documents that list one of its files, by path and title; each criterion beside its proof with the test's file and line; the missing test and the wrong form are problems with file and line; the files are those of its ID only, plus the uncommitted ones only on its branch, and with neither it says so; the other branch is used as `start` does; the unknown ID exits 1
- C04 [unit] `commit` including a `proofs.md`, then the commit of a new spec -> the first ends with `Next step: es-verify <ID>`; the second ends with `Next step: es-code <ID>`
- C05 [general] verify the project with problems (proof: R1) -> each of the unmet criterion, the three bad proofs and the unexplained difference is reported with file, line and failing case, pointing to `es-code <ID>`; the met criterion is not reported and there is no style remark; the unasked behavior of a feature in scope is mentioned apart and that of the code with no spec or document is not; no code or test file changes and nothing of the project is run
- C06 [general] documentation after that run (proof: R1) -> the spec with no problem gets one document, created by `doc`, with the behavior found in the code; the explained difference updates its document and adds the new ID; the feature with problems gets none; the document with the unexplained difference is unchanged; the stale candidate about other behavior is not opened; only the documents written are committed, as `docs: ...`
- C07 [general] verify on the base with documentation off, then on (proof: R2) -> off: the newest spec wins, so the code is not reported, and `docs/` and git are unchanged; on: the feature with no spec gets a document, created by `doc` with its `## Files` section and no `Specs:` line, its code is not reported as unasked, its test and configuration get no document of their own, and only documents are committed, as `docs: ...`
- C09 [command] parse the frontmatter of `skills/es-verify/SKILL.md`, list its folder and run `grep -n "es-verify" .es/project.md` -> `name: es-verify`, a non-empty `description` saying it verifies what was built and documents it; only `SKILL.md`; the layout line names es-verify
- C11 [unit] `commit` including a `proofs.md` that cites a test whose name is not in the file, with and without `--id`; then, with that record fixed, a commit beside another spec's record that cites a missing name, also with that spec's `--id` -> the first exits 1 with file, line and fix and commits nothing; the others commit
- C12 [unit] `config` with `GIT`, `BASE_BRANCH`, `VERIFY_DOCS` and `ARTIFACT_LANGUAGE` -> the file has exactly those four lines and every step accepts it
- C13 [command] `grep -rnE "VERIFY_ON_COMMIT|CHECK_HOOK" skills tests .es/config.env .es/project.md evals/*/project` -> no output
- C14 [command] `git diff main -- skills/es-code skills/es-init/texts/code` -> only the removal of the sentence on the dropped key
- C15 [command] `grep -n "newest wins" skills/es-init/texts/verify/base.md` -> one rule, for specs with no document, with `VERIFY_DOCS` `yes` or `no`
- C16 [unit] `doc` on a new `.md` with no other document, on a new `.txt`, and on a new `.md` where the documents of `docs/`, committed or only on disk, have neither Purpose nor Behavior -> the first holds `# <Feature>`, `Specs:`, `## Purpose`, `## Behavior`, `## Limits` and `## Files`, in that order; the others hold only what they cover, and the last passes `check` and is committed
- C17 [unit] `check` and `commit` of a document with a `## Files` section, with Purpose or Behavior missing, in another language, empty, in the wrong order or with an unfilled field; then without Limits; of a document with neither line -> the bad ones exit 1 with file, line and fix and commit nothing; the one without Limits and the one with no line pass; once a document of the model is committed, another without the sections fails
- C18 [command] `python3 skills/es-init/scripts/es.py check docs/es-verify.md; grep -c "^## Configuration" docs/es-verify.md; wc -w docs/es-verify.md` -> `Structure OK`, 0, and no more words than before the change
- C19 [general] read `texts/verify/base.md` (proof: each rule of the text of a document in Context beside its line) -> all six are there, with the model and the exception for a format of the project
- C20 [unit] `doc` with only the document on one with the former `Files:` line, out of alphabetical order, in a `docs/` with its own format; again; with a new file on one whose `## Files` is not last; `check` of a section with a removed file, a repeated one, a line that is no list item and no line; `doc` on a document with an unclosed code block -> `Specs:` stays where it was, the line becomes `## Files` at the end, one entry per list item in alphabetical order, and the rest of the text is unchanged; the second run writes nothing; the section moves to the end; each bad section exits 1 with file and line; the unclosed block is refused and nothing is written
- C21 [unit] `spec` and `start` where a document lists its files in `## Files` -> `spec` shows the document with those files and `start` relates it to the file the spec cites, as with the former line
- C22 [command] `grep -c "^Files:" docs/*.md; grep -c "^## Files$" docs/*.md` -> 0 and 1 for every document, converted by `doc`, with no other text changed

## Tasks
- T01 [new] (C01, C02, C03, C04): `verify`, `doc`, the check of the `Specs:` and `Files:` lines and the next step of `commit` in the tool, with the verification text and tests
- T02 [no-code] (C05, C06, C07, C09): `es-verify` skill, the layout line of `.es/project.md`, and the runs R1 and R2
- T03 [improvement] (C04, C11, C12): drop the `VERIFY_ON_COMMIT` key, always point to es-verify after a proof commit and check the cited test names of the committed records
- T04 [no-code] (C13, C14, C15): es-code back to the base branch, es-init, es-verify and the verification text without verification before commits, and the `config.env` files
- T05 [new] (C16, C17): the document model: `templates/document.md`, `doc` creating it, `check` and `commit` validating it, with tests
- T06 [no-code] (C18, C19): the rules of the text in the verification text, the step of `SKILL.md` and `docs/es-verify.md` in the model
- T07 [improvement] (C20, C21, C22): the `## Files` section in place of the `Files:` line, the verification text, `docs/es-verify.md` and the conversion of the documents

## Waves
1. T01
2. T02
3. T03
4. T04
5. T05
6. T06
7. T07
