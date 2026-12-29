# EAS-003 — Benchmark with three tools and models

## Objective
Leave the benchmark ready to run only easy-spec with Claude Code, Codex and Antigravity (3 scenarios, 9 runs), under the conditions of the 2026-12-28 measurement, with a report that compares it with OpenSpec, Spec Kit and sdlc-lite using that measurement's numbers, without and with es-verify. Nothing is measured here: the run happens only when the user orders it, and no proof spends tokens.

## Context
Decided by the user:
- es-verify runs with `VERIFY_DOCS=yes`, outside the compared total and the 600 s limit, with its own cut at 300 s. The report shows each run twice, from the same 9 runs: without es-verify (comparable with the competitors) and with it.

The 2026-12-28 measurement is in `../sdlc-lite`, branch `feature/014-end-to-end-measurement`: `benchmarks/reports/2026-12-28.md`, `run.py`, `docker/cell.py`; its 27 raw runs are in `~/.cache/sdd-lite-bench/runs/<scenario>/clean/`. Models `claude-haiku-5-5`, `gpt-6-luna`, `gemini-4-hydrogen-medium`; image `sdd-bench:014` (id `ddd906910208`, unchanged: Claude Code 2.1.358, codex-cli 0.180.0, agy 1.6.4); 600 s per run; clean session per step; allow-list network; web search off. Scenarios, hidden tests, `judge.py`, `metrics.py`, `proxy.py`, `start-db.sh` and the dashboard overlay are byte-identical here (checked with `cmp`), so they are reused unchanged.

Same conditions, taken from that measurement:
- The fixed reply that `cell.py` sends up to twice to a step that delivered nothing is removed for easy-spec: the competitors had none. It stays for `plan-mode`.
- Cells run three at a time (one scenario, its three CLIs), scenarios one after another, from the cheapest to the most expensive: `planted-defect`, `improvement`, `new-application`, so a failing login or skill shows before the large ones are paid for.
- Codex and Antigravity get the skills in `.agents/skills`, their logins from `~/.cache/sdd-lite-bench/{codex,agy}-login`, their commands and hosts as in that `cell.py` and `run.py`; Codex calls a skill with `$`, the others with `/`.
- Tokens, seconds, tests, cut and "Code committed" follow that `report.py`, with `.es/` as the tool's own folder. The pairs table is the same: mean of paired ratios by scenario and CLI, 95% interval, "all" and "both wrote code".

One difference, decided by the user and declared in the report: the last sentence of the instruction sent with each step, "Run only this step and stop when it ends", made es-code stop at step 1 of its skill in two rounds, which without the fixed reply loses the whole run. For easy-spec it names the command of the step ("Run only es-code and stop when it ends", and the same for es-init, es-spec and es-verify), with the same meaning as the competitors'. `plan-mode` keeps the original sentence.

The 600 and 300 s limits can be lowered only in a simulated run (`--fake`), so the proofs do not wait 15 minutes; a real run always uses 600 and 300 s.

`benchmarks/README.md` is delivered with no proof run: a full measurement is 9 runs, spends tokens and runs only on the user's order, with the run and report commands.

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
- C01 [integration] dry run of `run.py` with the fake CLIs and no cell named -> 9 easy-spec cells (3 scenarios, `claude`, `codex`, `agy`), each with its model from `benchmarks/config.json`, its command and skills folder, and stages init, spec, code, verify, one message each, each ending with the sentence that names its command, three cells at a time, in the order `planted-defect`, `improvement`, `new-application`
- C02 [integration] same dry run -> es-init is told `verify-docs: yes` and not `verify-on-commit`; in each `result.json` the seconds, tokens, tests and committed state without es-verify hold nothing of the verify stage, and those with es-verify include it
- C03 [integration] dry run where a step delivers nothing -> no fixed reply: the step has one message
- C04 [integration] dry run with lowered limits where es-verify does not end -> it is cut at its own limit (300 s in a real run), the cell is recorded and marked cut only in the row with es-verify
- C05 [integration] dry run where a fake CLI writes half a JSON line and is stopped by the time limit -> the cell is recorded in `result.json`
- C06 [unit] `read_transcript` on a transcript ending in `{"type":"res` -> returns the commands and the result of the complete lines
- C07 [integration] dry run where a CLI leaves no tokens in `planted-defect` -> `improvement` and `new-application` are not started
- C08 [integration] dry run of `planted-defect:plan-mode:claude` -> the two stages plan and implement, on the model of the configuration
- C09 [command] rows of OpenSpec, Spec Kit and sdlc-lite printed by `report.py` compared with the table in `../sdlc-lite` `2026-12-28.md` -> the 27 rows have the same seconds, tests, tokens, new tokens, committed and cut
- C10 [unit] `report.py` on 9 recorded cells -> two tables of runs and two of pairs, without and with es-verify, with easy-spec over sdd-lite, speckit and openspec for all tokens, new tokens and seconds, computed as in that `report.py`
- C11 [unit] `report.py` on cells with one missing and one without a token total -> both are named as not measured, never shown as zero, and left out of the pairs, whose `n` says how many remain
- C12 [unit] `report.py` where a CLI version, model or image id differs from the reference -> the conditions section names the item with both values; with none different it says so; in both cases it declares the sentence that names the command as a difference and says that a change of the model behind a name cannot be detected
- C13 [unit] `profile.py` on a Claude cell whose log ends in half a line -> exit 0, the step's row comes from the complete lines
- C14 [unit] `profile.py` on a label with Codex and Antigravity cells -> under each of them only the notice that it reads only Claude Code logs, no table and no zeros; the Claude cell keeps its table
- C15 [unit] `report.py` on cells where a step that ran has no token total, others having one -> in the table without and with es-verify that the step belongs to, the run's tokens are shown marked as partial and the run is left out of the all-tokens and new-tokens pairs; its seconds and tests still count

## Tasks
- T01 [bug] (C05, C06): ignore the incomplete line in `evals/run.py` and `benchmarks/docker/cell.py`, with the test of C06
- T02 [improvement] (C01, C02, C03, C04, C07, C08): models configuration, three CLIs, es-verify stage with snapshot and own cut, and the fake CLIs; dry runs of C01 to C05, C07 and C08
- T03 [improvement] (C09, C10, C11, C12): reference data, `report.py` and its tests
- T04 [no-code]: `benchmarks/README.md` and the benchmarks line of `.es/project.md`
- T05 [bug] (C02, C13, C14): after es-verify, the C02 test fails when es-verify's seconds reach the row without it, and `benchmarks/profile.py` handles cut and non-Claude cells
- T06 [bug] (C15): mark a partial token total in `benchmarks/report.py` and leave it out of the token pairs

## Waves
1. T01
2. T02
3. T03, T04
4. T05
5. T06
