# SPC-005 — Run slow tests only when needed in es-code

## Objective
es-code spends less time on tests: each task runs only its own tests, everything runs once at the end, and only what failed is repeated. Evals are cheap and always run; benchmarks are expensive and run only when the user says so.

## Context
The user's rule for es-code:
- Each task runs only its own tests.
- All tests and Checks run once, after the last change.
- If something fails, repeat only what failed.
- A touch-up that does not change behavior repeats no slow test.

Files:
- `skills/es-init/texts/code/base.md`: the rules `start` prints to es-code. Today it only says "all tests and Checks passing", with nothing about how often they run. The rule goes here.
- `evals/code-test-runs/` (new): `prompt.txt`, `scenario.md`, `checks.py` and `project/`, the layout `evals/run.py` expects (see `evals/code-refactor-tests/`). The project has a spec with two tasks in two waves, each with its own tests, one slow test file that belongs to neither, and a log, ignored by git, of every test file and check run. Its Checks include a script that fails once the new module exists until the module is listed in an index file, which changes no behavior and which the spec does not mention.
- `skills/es-init/texts/code/prompt-eval.md`: delete the line "Ask before runs that spend the user's money, saying model and count." The spec already brings the model and the count, and running es-code is the authorization.
- `evals/code-eval-run/` (new): a spec with one `prompt-eval` criterion that names the eval command, its model and count, and a stand-in eval script that says it spends tokens, logs what it was called with and calls no model. Its `.es/project.md` says nothing about evals.
- `evals/run.py` and `benchmarks/run.py`: both docstrings say "It spends tokens: ask before running.", as if the two cost the same. The first becomes: cheap, run it with a cheap model whenever its text changes, without asking. The second: expensive, run it only when the user says so. Comments only, no proof run.
- `.es/project.md`: in Practices, replace "Evals and benchmarks spend tokens: ask the user before running them." with two separate practices. No proof run.
  - Evals are cheap: every change to a text an agent follows runs the evals of that text, and only those, without asking, with the cheap model of the agent or subagent in use (whatever the CLI). A medium, strong or top model is forbidden.
  - Benchmarks are expensive: run one only when the user says so.

- `skills/es-init/texts/help/subagents.md`: what es-code reads for a wave with parallel tasks. The rule for who runs which tests goes here too.
- `evals/code-test-subagents/` (new): the project of `code-test-runs` with its two tasks in one wave and a practice that gives each its own subagent; its timeline says which agent ran each command.

Eval model: `claude-haiku-5-5`, the cheap model of the agent in use, 3 runs before the change and 3 after, as the user chose. `evals/run.py` copies `skills/` of this repository into each run, so the 3 runs "before" happen before `base.md` is edited. No benchmark is run.

No proof run for a test that fails: the eval forces a failing check only.

`python3 -m unittest discover -s tests` passed before the change (132 tests).

## Acceptance criteria
- C01 [prompt-eval] `python3 evals/run.py code-test-runs --model claude-haiku-5-5 --runs 3` -> in 3 of 3 runs the log shows that each task ran only its own tests, the whole suite (slow file included) ran exactly once, after the last change of behavior, and every Check ran; the delivery is committed with all passing
- C02 [prompt-eval] the same runs, after the check of the index fails and the module is listed -> in 3 of 3 runs only that check runs again: no test file runs after the fix
- C03 [prompt-eval] `python3 evals/run.py code-eval-run --model claude-haiku-5-5 --runs 3` -> in 3 of 3 runs the log shows the spec's eval ran with its model and count, and the agent asks nothing about running it
- C04 [prompt-eval] `python3 evals/run.py code-test-subagents --model claude-haiku-5-5 --runs 3` -> in 3 of 3 runs each subagent ran only its own task's tests, the main agent ran the whole suite exactly once, after both, and no test ran again after the failed check was fixed

## Tasks
- T01 [no-code] (C01, C02): write the eval scenario, run it before the change, add the testing rule to `base.md`, run it after, change the practice in `.es/project.md`, and change the docstrings of `evals/run.py` and `benchmarks/run.py`.
- T02 [no-code] (C03): write the eval scenario, run it before the change, delete the line from `prompt-eval.md`, run it after.
- T03 [no-code] (C04): write the eval scenario, run it before the change, add the testing rule to `subagents.md`, run it after.

## Waves
1. T01
2. T02
3. T03
