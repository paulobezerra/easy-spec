# EAS-002 — es-verify skill with documentation

## Objective
A new skill, `es-verify`, statically verifies what was built against the documentation in `docs/` and the specs, reports the problems and, when documentation is on and a feature has none, documents its current behavior.

## Context
Backlog item `EAS-002` in `.es/backlog/easy-spec.md`; its rules and limits are requirements of this spec.

The skill:
- Is static: reads and compares. It does not edit code, start the application or repeat tests, and gives no style opinion.
- `docs/` outranks the spec, and a spec whose ID a document lists is ignored: the documents are what is compared. Each document lists in one line the IDs it covers: `Specs: EAS-001, SPC-002` (key in English, as every key name).
- For a spec without documentation: the code does what each criterion says, and the proof exists, is of the requested type and compares against the spec's value. A PENDING or missing proof is a problem.
- For what is documented: a difference explained by a new spec updates the document; an unexplained one is a problem and the document does not change.
- With `VERIFY_DOCS=no`: uses the specs in scope, writes nothing; where they diverge, the newest wins.
- Reports a problem only with file, line and the case where it goes wrong. It does not fix: it points to `es-code <ID>`. The result goes only in the answer.
- With `VERIFY_DOCS=yes`, writes one file per feature in `docs/`, with the current behavior checked in the code, in the format the project already uses, if there is one.

User decisions:
- An open problem blocks only the document of its own feature; features without problems are written or updated.
- Behavior nobody asked for is mentioned in the answer, apart from the problems; it blocks no document and is left out of it.
- `es-verify <ID>` verifies only that spec and the documents linked to it, whatever the branch. Without an ID: on another branch, only what changed relative to the base; on the base, the whole project.
- The behavior is proven by unit tests of the tool and by few runs of the skill in the implementation session on temporary projects, as es-backlog was. No `evals/` or `benchmarks/`.

With `VERIFY_ON_COMMIT=yes`, es-code calls es-verify before its commit, fixes what the spec defines, repeats only the affected proofs and commits code and documentation together, without verifying everything again; what the spec does not define stays open and is reported. With `no`, the tool points to `es-verify <ID>` after the code commit. Run on its own, es-verify commits only the documents it wrote, as `docs: ...`, as the other skills commit their files.

At the end of this item this project goes back to `VERIFY_ON_COMMIT=yes`; it applies from then on, and this delivery needs no es-verify of its own.

Viability: the tool decides the scope with read-only git (`merge-base`, `diff`, `ls-files --others`), allowed with either `GIT` value, and the changes include what is committed, uncommitted and untracked, since es-code verifies before its commit. `python3 -m unittest discover -s tests`: 67 tests pass today.

Files:
- `skills/es-init/scripts/es.py`: new call `verify [ID]`, which gives the scope, the config values, the specs (documented ones marked, ordered by age), the documents with their IDs and the rules of the verification; `make_commit` points to the next step after a code commit. Reuse `CALLS`, `Fail`, `specs_in`, `spec_dir`, `require_spec`, and `make_branch` to reach a spec on another branch with `GIT=agent`, as `start` does.
- `skills/es-init/texts/verify/base.md`: new, the rules of the verification, joined by the tool as the other texts.
- `skills/es-verify/SKILL.md`: new, only calls the tool, following the pattern of the other skills.
- `skills/es-code/SKILL.md`, `skills/es-init/texts/code/base.md`: the latter already says to run es-verify before the commit when `VERIFY_ON_COMMIT=yes`; both must say what to do with its result.
- `tests/test_es.py`: tool tests.
- `.es/project.md`: the line that lists the skills without their own tool must name es-verify.
- `.es/config.env`: written only by `config`.
- `README.md` (left to EAS-004) and `benchmarks/` (left to EAS-003): unchanged.

Runs of the `general` criteria, on temporary projects, following the `SKILL.md` of this repository, not an installed copy:
- R1: `VERIFY_DOCS=yes`, on a feature branch, `es-verify` without ID. The project holds a spec with a criterion met, one the code does not meet, a proof missing, one of another type, one comparing another value and behavior nobody asked for; a second spec with no problem; and two documented features changed by the branch, one difference explained by a new spec and one unexplained.
- R2: `VERIFY_DOCS=no`, two specs that diverge, the code following the newest.
- R3: `VERIFY_ON_COMMIT=yes`, es-code on a spec whose first implementation es-verify finds a gap in (a defect placed before es-code finishes).

## Acceptance criteria
- C01 [unit] `verify` with `GIT=agent` and `GIT=user`, on a branch with committed, uncommitted and untracked changes, then on `BASE_BRANCH` -> on the branch it lists exactly those files and only the specs whose folder is among them; on the base it says the whole project and lists every spec; nothing is changed or committed
- C02 [unit] `verify` with `docs/links.md` holding `Specs: SPC-001` -> with `VERIFY_DOCS=yes` the document is listed with its ID and SPC-001 is marked as documented; with `no`, no document is listed and the specs come from oldest to newest
- C03 [unit] `verify <ID>` on the base and on a branch, and with the spec only on another branch; then an ID with no spec -> only that spec and the documents listing it; the other branch is used as `start` does; the unknown ID exits 1
- C04 [unit] `commit` including a `proofs.md`, then the commit of a new spec -> with `VERIFY_ON_COMMIT=no` the first ends with `Next step: es-verify <ID>` and with `yes` with no next step; the second still ends with `Next step: es-code <ID>`
- C05 [general] verify the project with problems (proof: R1) -> each of the unmet criterion, the three bad proofs and the unexplained difference is reported with file, line and failing case, pointing to `es-code <ID>`; the met criterion is not reported and there is no style remark; the unasked behavior is mentioned apart; no code or test file changes and nothing of the project is run
- C06 [general] documentation after that run (proof: R1) -> the spec with no problem gets one document with its `Specs:` line and the behavior found in the code; the explained difference updates its document and adds the new ID; the feature with problems gets none and the document with the unexplained difference is unchanged; only those documents are committed, as `docs: ...`
- C07 [general] verify with documentation off (proof: R2) -> the newest spec wins, so the code is not reported; `docs/` and git are unchanged
- C08 [general] es-code with verify on commit (proof: R3) -> es-verify runs before the commit; the gap is fixed, only the affected proofs run again, es-verify does not run again, and one commit holds code, `proofs.md` and the document
- C09 [command] parse the frontmatter of `skills/es-verify/SKILL.md`, list its folder and run `grep -n "es-verify" .es/project.md` -> `name: es-verify`, a non-empty `description` saying it verifies what was built and documents it; only `SKILL.md`; the layout line names es-verify
- C10 [command] `python3 skills/es-init/scripts/es.py config` in this repository -> `VERIFY_ON_COMMIT=yes`

## Tasks
- T01 [new] (C01, C02, C03, C04): `verify` and the next step of `commit` in the tool, with the verification text and tests
- T02 [no-code] (C05, C06, C07, C08, C09): `es-verify` skill, what es-code does with its result, the layout line of `.es/project.md`, and the runs R1, R2 and R3
- T03 [no-code] (C10): set `VERIFY_ON_COMMIT=yes` in this project

## Waves
1. T01
2. T02
3. T03
