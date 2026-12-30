# SPC-005 — Run slow tests only when needed in es-code

## Objective
es-code spends less time on tests: each task runs only its own tests, everything runs once at the end, and only what failed is repeated.

## Context
The user's rule for es-code:
- Each task runs only its own tests.
- All tests and Checks run once, after the last change.
- If something fails, repeat only what failed.
- A touch-up that does not change behavior repeats no slow test.

Files:
- `skills/es-init/texts/code/base.md`: the rules `start` prints to es-code. Today it only says "all tests and Checks passing", with nothing about how often they run. The rule goes here.
- `evals/code-test-runs/` (new): `prompt.txt`, `scenario.md`, `checks.py` and `project/`, the layout `evals/run.py` expects (see `evals/code-refactor-tests/`). The project has a spec with two tasks in two waves, each with its own tests, one slow test file that belongs to neither, and a log, ignored by git, of every test file and check run. Its Checks include a script that fails once the new module exists until the module is listed in an index file, which changes no behavior and which the spec does not mention.
- `.es/project.md`: in Practices, replace "Evals and benchmarks spend tokens: ask the user before running them." with two rules: a change to text an agent follows has an eval, run with the cheap model of the agent in use (whatever the CLI), without asking; benchmarks run only when the user says so. No proof run for this one.

Eval model: `claude-haiku-5-5`, the cheap model of the agent in use, 3 runs before the change and 3 after, as the user chose. `evals/run.py` copies `skills/` of this repository into each run, so the 3 runs "before" happen before `base.md` is edited.

No proof run for a test that fails: the eval forces a failing check only.

`python3 -m unittest discover -s tests` passed before the change (132 tests).

## Acceptance criteria
- C01 [prompt-eval] `python3 evals/run.py code-test-runs --model claude-haiku-5-5 --runs 3` -> in 3 of 3 runs the log shows that each task ran only its own tests, the whole suite (slow file included) ran exactly once, after the last change of behavior, and every Check ran; the delivery is committed with all passing
- C02 [prompt-eval] the same runs, after the check of the index fails and the module is listed -> in 3 of 3 runs only that check runs again: no test file runs after the fix

## Tasks
- T01 [no-code] (C01, C02): write the eval scenario, run it before the change, add the testing rule to `base.md`, run it after, and change the practice in `.es/project.md`.

## Waves
1. T01
