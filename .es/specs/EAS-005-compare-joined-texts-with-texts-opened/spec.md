# EAS-005 — Compare joined texts with texts opened by the agent

## Objective
Leave ready to run a benchmark comparison of two ways of delivering the easy-spec texts to the agent: `joined` (today: the tool picks the texts by type and joins them) and `files` (the same texts as separate files in the skill, and the agent opens the ones `SKILL.md` indicates for each type).

## Context
- Scope: only es-spec (`spec` texts) and es-code (`order`, `code` and `help/cleanup` texts) pick texts by type. es-verify has no such texts and is not run. `help subagents` is asked by topic, not by type, and stays in the tool in both versions.
- The `files` version exists only in the benchmark: it is built from the published `skills/` at run time, so the texts cannot drift, and it runs in Docker. `skills/` does not change.
- Model: `claude-haiku-5-5` with Claude Code only, already the `claude` entry of `benchmarks/config.json`. One run per scenario and version: 3 scenarios x 2 versions = 6 runs.
- Running the comparison spends tokens and happens only when the user orders it. No criterion runs a model, and no measured result is an acceptance criterion. The report gives no winner: the user decides, and removing the joining mechanism from the tool is another spec.
- Commands to deliver: `python3 benchmarks/texts.py <label>` runs; `python3 benchmarks/texts.py <label> --report` prints the report. `benchmarks/run.py` with no cell named keeps its 9 cells.
- Files to read or change:
  - `benchmarks/texts.py` (new): builds the `files` skills, runs the 6 cells, prints the report.
  - `benchmarks/run.py`: cell runner; the skills folder mounted as `/skill` depends on the version.
  - `benchmarks/docker/cell.py`: steps of a flow; setup copies `/skill` into the workspace.
  - `benchmarks/metrics.py`: turns, tokens and instruction files read from the logs.
  - `evals/run.py`: `read_transcript`, `GIT_CALL` and `writes_git`, to reuse.
  - `benchmarks/scenarios.py`: scenarios and judge (hidden tests).
  - `skills/es-init/scripts/es.py`, `skills/es-init/texts/`, `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`: read only, the source of the `files` version.
  - `tests/test_benchmarks.py`: proofs, with no model.
  - `benchmarks/README.md`: the two commands, the 6 runs and what is measured. No proof run for this text.
- Viability: the `sdd-bench:014` image and `~/.cache/sdd-lite-bench/claude-login/` are on this machine; the runner already runs `claude` cells with these skills.

## Acceptance criteria
- C01 [integration] build the `files` skills from `skills/` -> every text of `spec/`, `order/`, `code/` and `help/cleanup.md` is a file in them, byte-identical to the published one; the `SKILL.md` of es-spec and of es-code name, for each type, the files to open; `skills/` is left unchanged.
- C02 [integration] in a temporary git project, run `new spec`, `spec.md` filled, `commit` and `start` with the published tool and with the `files` tool -> same ID, branch, spec file, proof record, commit message and check problems; the output of `start` of the published tool holds the order-of-work and proof-type rules and the one of the `files` tool holds none of them, and no call of the `files` tool prints the text of any file of C01.
- C03 [unit] `texts.py <label>` with Docker replaced by a fake -> exactly 6 runs: `new-application`, `planted-defect` and `improvement`, each `joined` and `files`, CLI `claude`, steps es-init, es-spec and es-code, no es-verify; `/skill` is the published `skills/` for `joined` and the built folder for `files`; a label never overwrites an earlier run of the same cell.
- C04 [unit] `--report` on recorded logs and workspaces -> no model is called, and each scenario shows `joined` and `files` side by side with, in this order: texts opened, rules followed, hidden tests and criteria without proof, then turns, tokens and seconds (turns, tokens and seconds are those of es-spec plus es-code; a cut run is marked as cut).
- C05 [unit] texts opened -> for each of es-spec and es-code the report lists expected, missing and extra texts. Expected: es-spec, `spec/base` and the scenario's type (`new-application` new, `planted-defect` bug, `improvement` improvement); es-code, `code/base`, `code/cleanup`, the `order` text of each task type and the `code` text of each proof type in the spec written in that run (improvement shares the order of new). A text counts as delivered when, in `joined`, the tool printed it, and in `files`, a successful tool call of that step read its file.
- C06 [unit] rules followed -> the report gives pass or fail for each: (R1) `es.py check <ID>` reports no problem; (R2) the spec has only the template's section headings; (R3) es-spec changed nothing outside `.es/`; (R4) no git write outside the tool; (R5) no `--help` call to the tool and no direct read or edit of `.es/config.env`; (R6) nothing left uncommitted outside `.es/` and code committed. A workspace that breaks one rule fails that rule only.
- C07 [unit] criteria without proof -> count of the spec's criteria that are `PENDING` or absent in `proofs.md`, shown over the total; a run with no spec, a step with no log or a cell not run shows `not measured`, never 0 or pass.

## Tasks
- T01 [new] (C01, C02): build the `files` version of the skills and tool from the published ones, with tests.
- T02 [new] (C03): run the 6 cells through `texts.py`, with tests.
- T03 [new] (C04, C05, C06, C07): report of one label, with tests, and the section in `benchmarks/README.md`.

## Waves
1. T01
2. T02
3. T03
