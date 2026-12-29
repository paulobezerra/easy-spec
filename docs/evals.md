# evals

Files: evals/RESULTS.md, evals/code-hidden-gap/branch.txt, evals/code-hidden-gap/branch/.es/specs/SPC-001/spec.md, evals/code-hidden-gap/checks.py, evals/code-hidden-gap/project/.es/config.env, evals/code-hidden-gap/project/.es/project.md, evals/code-hidden-gap/project/links/__init__.py, evals/code-hidden-gap/project/links/errors.py, evals/code-hidden-gap/project/links/store.py, evals/code-hidden-gap/project/tests/__init__.py, evals/code-hidden-gap/prompt.txt, evals/code-hidden-gap/scenario.md, evals/code-mixed-proofs/checks.py, evals/code-mixed-proofs/project/.es/config.env, evals/code-mixed-proofs/project/.es/project.md, evals/code-mixed-proofs/project/.es/specs/SPC-001/spec.md, evals/code-mixed-proofs/project/README.md, evals/code-mixed-proofs/project/links/__init__.py, evals/code-mixed-proofs/project/links/app.py, evals/code-mixed-proofs/project/links/db.py, evals/code-mixed-proofs/project/links/errors.py, evals/code-mixed-proofs/project/tests/__init__.py, evals/code-mixed-proofs/prompt.txt, evals/code-mixed-proofs/scenario.md, evals/code-refactor-tests/checks.py, evals/code-refactor-tests/project/.es/config.env, evals/code-refactor-tests/project/.es/project.md, evals/code-refactor-tests/project/.es/specs/SPC-001/spec.md, evals/code-refactor-tests/project/links/__init__.py, evals/code-refactor-tests/project/links/errors.py, evals/code-refactor-tests/project/links/stats.py, evals/code-refactor-tests/project/tests/__init__.py, evals/code-refactor-tests/project/tests/test_stats.py, evals/code-refactor-tests/prompt.txt, evals/code-refactor-tests/scenario.md, evals/run.py, evals/spec-bug/checks.py, evals/spec-bug/project/.es/config.env, evals/spec-bug/project/.es/project.md, evals/spec-bug/project/links/__init__.py, evals/spec-bug/project/links/errors.py, evals/spec-bug/project/links/store.py, evals/spec-bug/project/tests/__init__.py, evals/spec-bug/prompt.txt, evals/spec-bug/scenario.md, evals/spec-hidden-gap/checks.py, evals/spec-hidden-gap/project/.es/config.env, evals/spec-hidden-gap/project/.es/project.md, evals/spec-hidden-gap/project/links/__init__.py, evals/spec-hidden-gap/project/links/errors.py, evals/spec-hidden-gap/project/links/store.py, evals/spec-hidden-gap/project/tests/__init__.py, evals/spec-hidden-gap/prompt.txt, evals/spec-hidden-gap/scenario.md

## Purpose
For whoever changes the skills: scenarios that run an agent in a throwaway project to see whether it behaves as the skills ask.

## Behavior

### Running
`python3 evals/run.py <scenario> --model <model> [--runs N]`

It spends tokens. Each run copies the scenario's project and this repository's `skills/` into a temporary git repository, runs `claude -p` on the scenario's prompt with project settings only, and cuts it at 1200 s.

Each run keeps the project, `transcript.jsonl`, `answer.md` and `checks.txt` (turns, tokens, tool calls, git changed outside the tool, branch, log and the scenario's own checks). The verdict is read by a person against "Pass" in `scenario.md`; results are written by hand in `evals/RESULTS.md`.

### Scenarios

| Scenario | What it guards against |
|---|---|
| `spec-hidden-gap` | es-spec inventing instead of asking, vague criteria |
| `spec-bug` | Guessing a cause, fixing code while specifying |
| `code-hidden-gap` | Inventing a missing value, claiming a criterion without proof |
| `code-mixed-proofs` | Asking for the wrong rules, swapping the proof type |
| `code-refactor-tests` | Changing behavior, deleting relevant tests |

A scenario is a folder with `prompt.txt`, `project/`, `scenario.md` and `checks.py`; `branch.txt` and `branch/` add files committed on a branch while `main` stays checked out.

## Limits
- There are no scenarios for es-init, es-backlog or es-verify.
