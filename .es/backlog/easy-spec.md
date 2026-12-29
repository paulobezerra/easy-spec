# Backlog: easy-spec

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### EAS-001 — Fewer proofs and titled spec folders in es-spec

Two adjustments to es-spec.

**Fewer proofs.** Specs come out with too many proofs: SPC-001 was born with 19 criteria and SPC-002 with 18, and both were cut by hand.

**Titled spec folders.** The spec folder carries the title, in the same pattern as the branch: `.es/specs/<ID>-<title>/`. With only the ID, one has to open them one by one.

Rules: Prove what would do damage if it broke, with the smallest number of runs. A criterion that repeats another, or that the project checks already cover, does not go in. Calls still receive only the ID. Similar IDs are not mistaken for one another. The current folders are renamed.

### EAS-002 — es-verify skill with documentation

A new skill, es-verify, that verifies what was built and documents it in `docs/`.

Rules:
- It is static: it reads and compares.
- The tool decides the scope: on another branch, only what changed relative to the base; on the base, the whole project.
- The documentation in `docs/` outranks the spec, and an already documented spec is ignored. Each document lists in one line the IDs of the specs it covers.
- For a spec without documentation, it checks that the code does what each criterion says, and that the proof exists, is of the requested type and compares against the spec's value.
- With documentation turned off, it uses the specs in scope; where they diverge, the newest wins.
- For what is already documented, a difference explained by a new spec updates the document; an unexplained one is a problem, and the document does not change.
- It also points out behavior nobody asked for.
- It reports a problem only with the file, the line and the case where it goes wrong.
- It does not fix: it points to `es-code <ID>`. The result goes only in the answer.
- With documentation on and no open problem, it writes one file per feature, with the current behavior checked in the code, in the format the project already uses, if there is one.
- With `VERIFY_ON_COMMIT=yes`, es-code calls it before the commit, fixes what the spec defines, repeats only the affected proofs and commits together with the documentation, without verifying everything again.
- With `VERIFY_ON_COMMIT=no`, after the code commit the tool points to `es-verify <ID>`.
- At the end of this item, this project goes back to `VERIFY_ON_COMMIT=yes`.

Limits: It does not edit code, start the application or repeat tests. No style opinions.

### EAS-003 — Benchmark with three tools and models

Today the benchmark runs only with Claude Haiku. It compares Codex and Antigravity again as well, as in the measurement of 28/12, which is in sdlc-lite, on the branch `feature/014-end-to-end-measurement`, with the models `claude-haiku-5-5`, `gpt-6-luna` and `gemini-4-hydrogen-medium`.

Rules: The models live in a benchmark configuration, not written in the code or in a project rule. It measures the complete flow, es-verify included. The delivery is to leave it ready and say how many runs it takes.
Limits: It runs only when the user orders it.
Depends on: EAS-002

### EAS-004 — README, site and license

A README, a public page and a license for the project.

Rules: The README says what the project is, how to install the set, the flow from backlog to verify and the benchmark numbers. The public page is `site/index.html`, following the example of the sdlc-lite one, published by GitHub Actions.
Limits: `docs/` is left to es-verify.
Depends on: EAS-002, EAS-003
Missing: Which license; not chosen yet.

### EAS-005 — Proof of concept: texts joined by the tool or opened by the agent

A proof of concept that compares two ways of delivering the texts to the agent:

- Current: the tool picks the texts by the spec's types and joins them.
- Alternative: the same texts in separate files in the skill, and the agent opens the ones `SKILL.md` indicates for each type.

It measures, in this order: whether the agent opened the right files; whether it followed the rules; hidden tests and criteria without proof; and last, turns, tokens and time.

Rules: Only the delivery of the texts differs: ID, branch, commit and check stay in the tool in both. One model only, starting with one run per scenario and version. If the two tie, the tool loses the mechanism that picks and joins the texts.
Limits: The alternative exists only in the benchmark, in Docker, outside the published skills. It runs only when the user orders it.
Depends on: EAS-003
Missing: Which model; not chosen yet.

### EAS-006 — Backlog status does not count an empty proof as proven

In `skills/es-init/scripts/es.py:880` (`item_status`), a line `- C01:` with nothing after it in `proofs.md` is read as a proof, because the expression takes the colon itself as the proof. `check` reports "C01 has no proof", but `backlog` shows the criterion as proven. The status must be `pending`.

### EAS-007 — new spec sees the specs on other branches when git belongs to the user

With `GIT=user`, `skills/es-init/scripts/es.py:1509` (`new_spec`) does not look at other local branches, so `new spec --id <ID>` creates a second spec for an ID whose spec is only on another branch. The automatic numbering (`es.py:827`, `used_ids`) ignores those branches too and can repeat a number. `docs/es-spec.md` says such an ID is refused. The branches must be read, which changes nothing in git.

### EAS-008 — check validates a document in docs/ as a document whatever its name

`skills/es-init/scripts/es.py:1577-1586` (`check`) routes by name before looking at whether the file is in `docs/`: `check docs/project.md` validates `.es/project.md` instead, and `docs/spec.md` or a file in `docs/backlog/` is checked as a spec or a backlog front. Each of them must be validated as a document.

### EAS-009 — A run cut by time does not crash the eval and benchmark runners

When the time limit stops a run in the middle of a JSON line of the transcript, reading it raises an exception (`evals/run.py:71`, `benchmarks/docker/cell.py:103`). In an eval, `answer.md` and `checks.txt` are not written; in the benchmark, the cell is not recorded. The incomplete line must be ignored.
