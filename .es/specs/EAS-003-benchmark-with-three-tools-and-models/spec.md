# EAS-003 — Benchmark with three tools and models

## Objective
Leave the benchmark ready to run only easy-spec with Claude Code, Codex and Antigravity (3 scenarios, 9 runs), under the conditions of the 2026-12-28 measurement, with a report that compares it with OpenSpec, Spec Kit and sdlc-lite using that measurement's numbers, without and with es-verify. Nothing is measured here: the run happens only when the user orders it, and no proof spends tokens.

## Context
Decided by the user:
- es-verify runs with `VERIFY_DOCS=yes`, outside the compared total and the 600 s limit, with its own cut at 300 s. The report shows each run twice, from the same 9 runs: without es-verify (comparable with the competitors) and with it.

The 2026-12-28 measurement is in `../sdlc-lite`, branch `feature/014-end-to-end-measurement`: `benchmarks/reports/2026-12-28.md`, `run.py`, `docker/cell.py`; its 27 raw runs are in `~/.cache/sdd-lite-bench/runs/<scenario>/clean/`. Models `claude-haiku-5-5`, `gpt-6-luna`, `gemini-4-hydrogen-medium`; image `sdd-bench:014` (id `ddd906910208`, unchanged: Claude Code 2.1.358, codex-cli 0.180.0, agy 1.6.4); 600 s per run; clean session per step; allow-list network; web search off. Scenarios, hidden tests, `judge.py`, `metrics.py`, `proxy.py`, `start-db.sh` and the dashboard overlay are byte-identical here (checked with `cmp`), so they are reused unchanged.

Same conditions, taken from that measurement:
- The fixed reply that `cell.py` sends up to twice to a step that delivered nothing is removed for easy-spec: the competitors had none. It stays for `plan-mode`.
- Cells run three at a time (one scenario, its three CLIs), scenarios one after another.
- Codex and Antigravity get the skills in `.agents/skills`, their logins from `~/.cache/sdd-lite-bench/{codex,agy}-login`, their commands and hosts as in that `cell.py` and `run.py`; Codex calls a skill with `$`, the others with `/`.
- Tokens, seconds, tests, cut and "Code committed" follow that `report.py`, with `.es/` as the tool's own folder. The pairs table is the same: mean of paired ratios by scenario and CLI, 95% interval, "all" and "both wrote code".

Flow per cell: es-init, es-spec, es-code, then es-verify `<ID>` when es-code ended normally. The workspace is copied after es-code, so the row without es-verify is judged and checked for commits on that state. The container cut (900 s today) must leave room for 600 + 300 s plus setup.

Files:
- `benchmarks/config.json` (new): the model of each CLI.
- `benchmarks/run.py`: three CLIs, cells `<scenario>:<flow>:<cli>`, default the 9 easy-spec cells; `plan-mode` stays selectable, Claude only.
- `benchmarks/docker/cell.py`: model from the configuration, CLI commands, es-verify stage, snapshot, es-init answer, cut line (line 103).
- `benchmarks/report.py` (new): prints the report of a label.
- `benchmarks/reference-2026-12-28.json` (new): the 27 runs and the conditions of that measurement, so the report does not depend on the other repository or the cache.
- `benchmarks/fake/` (new): fake `claude`, `codex` and `agy` for the dry runs, with each CLI's log format.
- `evals/run.py`: cut line (`read_transcript`, line 71). Reproduced: a transcript ending in `{"type":"res` raises `json.decoder.JSONDecodeError`. Cause: every line starting with `{` is parsed. `benchmarks/run.py` and `profile.py` import this module.
- `tests/test_benchmarks.py` (new), `benchmarks/README.md`, `.es/project.md` (its line on `benchmarks/` says "comparison with plan mode").
- `docs/` is left to es-verify.

Observed today: `evals/run.py` and `run.py` have no tests; the project checks pass (83 tests). A dry run works, without tokens or writing to the real cache: `S=$(mktemp -d); mkdir -p $S/.cache/sdd-lite-bench; ln -s ~/.cache/sdd-lite-bench/apps $S/.cache/sdd-lite-bench/apps; DOCKER_CONFIG=$HOME/.docker HOME=$S python3 -B benchmarks/run.py <label> --fake <dir>`. With a fake that delivers nothing, the easy-spec cell sends 9 messages (two fixed replies per step).

No proof run, because it needs tokens: that the saved Codex and Antigravity logins still work, that both CLIs load and follow the easy-spec skills, and that the fake logs match what the CLIs write today. A provider can change the model behind a name without any version changing; the report says so.

## Acceptance criteria
- C01 [integration] dry run of `run.py` with the fake CLIs and no cell named -> 9 easy-spec cells (3 scenarios, `claude`, `codex`, `agy`), each with its model from `benchmarks/config.json`, its command and skills folder, and stages init, spec, code, verify, one message each, three cells at a time
- C02 [integration] same dry run -> es-init is told `verify-docs: yes` and not `verify-on-commit`; in each `result.json` the seconds, tokens, tests and committed state without es-verify hold nothing of the verify stage, and those with es-verify include it
- C03 [integration] dry run where a step delivers nothing -> no fixed reply: the step has one message
- C04 [integration] dry run where es-verify does not end -> it is cut at 300 s, the cell is recorded and marked cut only in the row with es-verify
- C05 [integration] dry run where a fake CLI writes half a JSON line and is stopped by the time limit -> the cell is recorded in `result.json`
- C06 [unit] `read_transcript` on a transcript ending in `{"type":"res` -> returns the commands and the result of the complete lines
- C07 [integration] dry run where a CLI leaves no tokens in the first scenario -> the other scenarios are not started
- C08 [integration] dry run of `planted-defect:plan-mode:claude` -> the two stages plan and implement, on the model of the configuration
- C09 [command] rows of OpenSpec, Spec Kit and sdlc-lite printed by `report.py` compared with the table in `../sdlc-lite` `2026-12-28.md` -> the 27 rows have the same seconds, tests, tokens, new tokens, committed and cut
- C10 [unit] `report.py` on 9 recorded cells -> two tables of runs and two of pairs, without and with es-verify, with easy-spec over sdd-lite, speckit and openspec for all tokens, new tokens and seconds, computed as in that `report.py`
- C11 [unit] `report.py` on cells with one missing and one without a token total -> both are named as not measured, never shown as zero, and left out of the pairs, whose `n` says how many remain
- C12 [unit] `report.py` where a CLI version, model or image id differs from the reference -> the conditions section names the item with both values; with none different it says so; in both cases it says that a change of the model behind a name cannot be detected
- C13 [general] read `benchmarks/README.md` (proof: reading it against `run.py` and `report.py`) -> it says that a full measurement is 9 runs, spends tokens and runs only on the user's order, and gives the run and report commands

## Tasks
- T01 [bug] (C05, C06): ignore the incomplete line in `evals/run.py` and `benchmarks/docker/cell.py`, with the test of C06
- T02 [improvement] (C01, C02, C03, C04, C07, C08): models configuration, three CLIs, es-verify stage with snapshot and own cut, and the fake CLIs; dry runs of C01 to C05, C07 and C08
- T03 [improvement] (C09, C10, C11, C12): reference data, `report.py` and its tests
- T04 [no-code] (C13): `benchmarks/README.md` and the benchmarks line of `.es/project.md`

## Waves
1. T01
2. T02
3. T03, T04
