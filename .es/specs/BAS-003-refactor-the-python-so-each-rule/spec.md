# BAS-003 — Refactor the Python so each rule lives in one place

## Objective
Each rule of the Python code lives in one place, evals and benchmark read artifacts and call the CLIs through shared code that easy-loop can later use, and the tests run fast, with no change in behavior besides one JSON field and two changes in the judge of the evals: it reads every form `es.py` accepts and always uses the current version.

## Context
Backlog item BAS-003. Nothing of easy-loop is implemented. Evals and benchmark are not run.

User decision (2026-12-31): the suite runs in at most 20 s, in parallel, through a small runner of the project (standard library only). The runner fails when any test fails or when fewer tests run than exist, and `python3 -m unittest discover -s tests` keeps working as today, with the same result.

Current state, observed on 2026-12-31:
- The suite has 204 tests, all pass, 65 s with `python3 -m unittest discover -s tests` on a machine with 16 cores (`test_evals` 39 s, `test_es` 25 s). Each test run alone in parallel: all 204 pass in 10 s.
- `es.py check <ID>` passes for every spec with a proof record except SPC-005, with 4 errors on the form of its `prompt-eval` proofs. They stay as they are.
- 73 lines of the proof records of delivered specs cite test files.
- Saved logs for the characterization: 711 eval transcripts under `/tmp/es-eval-*` (a reboot removes them: copy them first) and 201 benchmark logs under `~/.cache/easy-spec-bench/runs/`.

Decisions taken:
- The new JSON field is `next`, only in the output of `commit --json`: `es-code <ID>` or `es-verify <ID>` when the message names a next step (also with `GIT=user`), else `null`.
- The CLI lib is a folder at the repository root, outside `skills/`. Its configuration file holds, per CLI, the command, the permissions and how to read output and sessions. The model each use picks stays in `evals/config.json` and `benchmarks/config.json`.
- Permissions are the three uses of today: the one of evals, the full one of the benchmark (no web search) and plan mode (claude only).
- Besides request, model and permission, the lib takes what today's callers need: working folder, time limit, effort, continued session, environment and home.
- The judge's reading of an artifact follows the rule of `es.py`. A form that only `es.py` accepted until now (`- **C01** — PENDENTE`) is then read by the judge too: that is the requested change, not a defect.
- "The judge always uses the current version" includes the record check, which today runs the tool copied into the run.
- The characterization also records the verdict of each scenario's check on saved run projects.
- User decision (2026-12-31): no real message of a usage limit is in the saved logs, so es-code takes each CLI's message from its official documentation or source, never guessed. A CLI whose message is not found there returns `error` with the original message, which does not leave C09 `PENDING`; the real message enters the configuration when it shows up.
- `docs/` is left to es-verify.

Files:
- `skills/es-init/scripts/es.py`: 1896 lines; becomes the entry point, with modules beside it for specs and proofs, backlog, documents, git and configuration. Every `SKILL.md` keeps calling `es.py`.
- `evals/run.py`: calls the CLIs, reads logs and sessions (moves to the lib); also serves the benchmark.
- `evals/checklib.py`: reads proofs, criteria, backlog and documents with rules of its own.
- `evals/config.json`, `benchmarks/config.json`: CLI entries and models.
- `benchmarks/run.py`, `metrics.py`, `profile.py`, `report.py`, `docker/cell.py`: load `evals/run.py`, read logs and build commands. `cell.py` runs in a container that mounts only `benchmarks/` and `skills/`: the lib must be mounted too.
- `tests/`: tidied; a runner is added. `test_evals.py` reads `evals/config.json` directly, so the configuration moves with the tidying, not in the code move.
- `.es/project.md`: the Checks command becomes the runner.
- `.es/specs/*/proofs.md`: cite tests that are moved or renamed.

Viability, run on 2026-12-31:
- Installation from the local repository, inside an empty folder: `HOME=<that folder> DISABLE_TELEMETRY=1 npx --yes skills add <repository> --skill '*' -a claude-code -y` installed the five skills.
- The benchmark image imports the cell script, with no network and no model: `docker run --rm --network none -v $PWD/benchmarks:/bench:ro -v $PWD/skills:/skill:ro sdd-bench:014 python3 -I -B -c "import sys; sys.path.insert(0,'/bench/docker'); import cell"` (Python 3.11.2).

## Acceptance criteria
- C01 [general] (proof: before any change, record with the current code the output, exit code, files and git of every `es.py` command, in varied projects with error cases; what the CLI reading extracts from the saved logs; the numbers `report.py`, `profile.py` and the benchmark measure take from saved results; the verdict of each scenario's check on saved run projects; compare at the end) compare -> the only differences are the `next` field and verdicts that change only because the judge reads the forms `es.py` accepts or uses the current version, each listed with its reason; any other is a defect; the characterization is in no commit
- C02 [integration] the command line each use (evals, benchmark, plan mode) builds for each CLI -> the same arguments as today
- C03 [command] list `skills/es-init/scripts/` and search `es.py` for artifact patterns -> `es.py` is the entry point, with no reading rule in it, and specs and proofs, backlog, documents, git and configuration are each in a module beside it, importing only the standard library and each other
- C04 [integration] run `es.py` commands from the skills copied inside a project -> no `__pycache__` in the project
- C05 [integration] `commit --json` of a spec, of a proof record with and without pending criteria, with `GIT=agent` and `GIT=user`, of another file and refused -> `next` is `es-code <ID>`, `es-code <ID>`, `es-verify <ID>`, `null` and `null`, matching the message; the other fields as today
- C06 [command] the installation command of Context, then `es.py spec bug` from the installed copy -> the modules are installed and the call exits 0
- C07 [integration] a record with `- **C01** — PENDENTE`, a scenario run with old skills (`--ref`), and a search of `evals/` and `benchmarks/` for patterns that read specs, proofs, backlog or documents -> the judge gives the same pending criteria as `es.py check`, using the current modules also for the old run, and no such pattern is left
- C08 [command] copy the lib folder alone to an empty directory and import it; search it for imports -> it imports, with no dependency on `evals/`, `benchmarks/` or `es.py`; the CLI entries are only in its configuration file
- C09 [integration] a fake CLI given request, model and permission that answers with a question, exits with an error, outlives the time limit and prints the usage limit message of each CLI, where the official documentation or source gives it -> final answer, questions, actions and status `finished`, `error`, `cut off` (nothing it opened left alive) and `usage limit`; a CLI with no such message -> `error` with the original message
- C10 [command] the image command of Context with the mounts `benchmarks/run.py` builds -> `cell.py` imports and builds its commands inside the container
- C11 [general] (proof: list each test removed, merged or renamed with the test that now checks its case, and read the names against their bodies) tidied tests -> no tested case is lost, each rule is tested once where it lives, and each name says what the test does, `test_config_creates_the_five_lines_in_order` included
- C12 [command] search `tests/` for copied support and for methods called on another test class -> support is in shared modules; none of the two is left
- C13 [command] `python3 tests/run.py`, the Checks command of `.es/project.md` -> exit 0 in at most 20 s, reporting as many tests as discovery finds
- C14 [integration] the runner on a folder with a failing test, with a test that kills its process with exit 0 and with a test module that does not import -> exit other than 0 in all three, naming what failed or did not run
- C15 [command] `python3 -m unittest discover -s tests` -> exit 0, the same number of tests and the same result as the runner
- C16 [command] search the proof records for cited tests, and `es.py check` for every spec -> every cited test file and name exists; no error besides the 4 of SPC-005

## Tasks
- T01 [refactor] (C01, C03, C04, C06): record the characterization outside the repository, then split `es.py` into modules with the current tests untouched
- T02 [refactor] (C02, C07, C08, C10): move calling and reading the CLIs into the lib, and make evals and benchmark read artifacts through the skill modules, with the current tests untouched
- T03 [new] (C09): the lib's single call with its input, output and four statuses, with its tests
- T04 [improvement] (C05): add the `next` field, with its tests
- T05 [refactor] (C02, C08, C11, C12, C14, C15): join the CLI configuration in the lib, tidy the tests and add the runner
- T06 [no-code] (C13): make the runner the Checks command in `.es/project.md`
- T07 [no-code] (C16): update the proof records that cite moved or renamed tests
- T08 [general] (C01, C06, C10, C13): compare with the characterization, check installation, image and time, and delete the characterization

## Waves
1. T01
2. T02
3. T03, T04
4. T05
5. T06, T07
6. T08
