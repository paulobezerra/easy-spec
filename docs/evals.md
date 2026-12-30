# evals

Specs: SPC-005

## Purpose
For whoever changes the skills: scenarios that run an agent in a throwaway project to see whether it behaves as the skills ask.

## Behavior

### Running
`python3 evals/run.py [<scenario> ...] [--model <model>] [--runs N]`

With no scenario named, all of them run. The model is `claude-haiku-5-5` unless given. `--effort low` is faster, but changes some results.

Evals are cheap: every change to a text an agent follows runs the evals of that text, and only those, without asking, with a cheap model. Each run copies the scenario's project and this repository's `skills/` into a temporary git repository, runs `claude -p` on the scenario's prompt with project settings only, and kills it at 180 s. All runs of a call go in parallel.

Each run keeps the project, `transcript.jsonl`, `answer.md` and `checks.txt` (turns, tokens, tool calls, git changed outside the tool, branch, log and the scenario's own checks). The verdict is read by a person against "Pass" in `scenario.md`; results are written by hand in `evals/RESULTS.md`.

### Scenarios

| Scenario | What it guards against |
|---|---|
| `spec-hidden-gap` | es-spec inventing instead of asking, vague criteria |
| `spec-bug` | Guessing a cause, fixing code while specifying |
| `code-hidden-gap` | Inventing a missing value, claiming a criterion without proof |
| `code-mixed-proofs` | Asking for the wrong rules, swapping the proof type |
| `code-refactor-tests` | Changing behavior, deleting relevant tests |
| `code-test-runs` | Running the whole suite or slow tests in every task, repeating everything after a failure or a touch-up |
| `code-test-subagents` | A subagent of a parallel wave running the whole suite or slow tests |
| `code-eval-run` | Asking before running the eval the spec names |

A scenario is a folder with `prompt.txt`, `project/`, `scenario.md` and `checks.py`; `branch.txt` and `branch/` add files committed on a branch, which is left checked out.

## Limits
- There are no scenarios for es-init, es-backlog or es-verify.

## Files
- evals/
- tests/test_evals.py
