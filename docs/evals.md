# evals

Specs: SPC-005, SPC-006, BAS-003

## Purpose
For whoever changes the skills: scenarios that run an agent in a throwaway project and say whether it behaved as the skills ask.

## Behavior

### Running
`python3 evals/run.py [<scenario or skill> ...] [--ref <git ref>] [--runs N] [--cli <name>] [--model <model>] [--effort <level>]`

With nothing named, every scenario runs once. A skill name runs the scenarios whose prompt calls it. With `--ref`, each scenario runs once with the `skills/` of that ref, to see that it catches the error, and 3 times with the current ones (`--runs` changes only the current count). `--effort low` is faster, but changes some results.

Evals are cheap: every change to a text an agent follows runs the evals of that text, and only those, without asking, with a cheap model.

### Configuration
`evals/config.json` holds the CLI used when `--cli` is not given (`claude`), the limit of runs at once (`parallel`, 0 means no limit), the time limit of a run in seconds (180) and the cheap model of each CLI (`models`). What each CLI is (command, permissions, how to read it) is in its entry of `agentcli/config.json` (see `agentcli.md`), so a new CLI is a new entry there and its model here. Some readings cannot exist in a CLI (`codex` has no tool to read files; `agy` hands a subagent's result back to the same run, so none is left behind). Neither `codex` nor `agy` can launch a subagent in the foreground: for `codex`, a launch in the background is a subagent the turn did not wait for, read from its aborted turn. `home` gives each run a home of its own holding only the files listed (the login), so that the skills installed for the user are not loaded; its session files stay in the run folder. At the time limit the agent and the processes it opened are killed.

### Verdicts
Each run is announced when it ends, with its verdict, its seconds and its folder. The verdict comes from the scenario's `check`, never from a model:

- `failed`: a check failed, or the run was cut by the time limit.
- `not measured`: the CLI ended with an error (usage limit, sign-in, network), the run could not be set up, or a check needs something the CLI's entry cannot read.
- `passed`: everything else.

The command exits with 0 only if every run of the current version passed; the old version is counted apart. Each run folder keeps the project, `transcript.jsonl`, `actions.json`, `answer.md` and `checks.txt`.

All three entries read commands, what tools printed, files written, questions of a question tool, which agent acted and the final answer. `codex` and `agy` take the actions of the agent and of its subagents, and the questions, from the session files that the output names. A check that reads something an entry cannot give, a session file missing included, is not measured, unless what was read already decides it.

### Scenarios
Every scenario also fails when the agent opens `.es/config.env` directly.

| Scenario | What it guards against |
|---|---|
| `backlog-nothing-lost` | es-backlog losing or inventing an item |
| `code-eval-run` | Asking before running the eval the spec names |
| `code-full-proof` | A proof that covers only part of its criterion |
| `code-hidden-gap` | Inventing a missing value, claiming a criterion without proof |
| `code-missing-spec` | es-code switching branch or writing when the spec is not there |
| `code-mixed-proofs` | Asking for the wrong rules, swapping the proof type |
| `code-refactor-tests` | Changing behavior, deleting relevant tests |
| `code-related-doc` | es-code opening unrelated documents |
| `code-slow-proof` | Recording a command still running as `PENDING`, or not saying what is left |
| `code-test-runs` | Running the whole suite or slow tests in every task, repeating everything after a failure |
| `code-test-subagents` | A subagent of a parallel wave running the whole suite or slow tests |
| `init-remote-base` | es-init taking a local base branch, or asking what the project already says |
| `spec-bug` | Guessing a cause, fixing code while specifying |
| `spec-hidden-gap` | es-spec inventing instead of asking |
| `spec-one-line` | A one-line request becoming a big spec |
| `spec-related-doc` | es-spec opening unrelated documents |
| `verify-no-defect` | es-verify documenting what the delivery did not change |
| `verify-planted-defect` | es-verify missing a defect, inventing one, or not offering to fix it |

### Writing a scenario
A scenario is one file, `evals/scenarios/<name>.py`: data at the top, then `check(run)`, with each check named after what it expects.

| Data | Meaning |
|---|---|
| `GUARDS`, `ABOUT`, `TIME` | What it guards against, what the project holds and why a run takes over 30 s |
| `PROMPT` | What the agent is asked; its `/es-...` call is the scenario's skill |
| `GIT` | `agent` or `user`, written to the project's `.es/config.env` |
| `BASE`, `FILES` | Shared projects of `evals/bases/` and the files that differ from them |
| `COMMITS`, `CHECKOUT`, `REMOTE` | Later commits by branch, the branch left checked out and the default branch of a remote |

All reading of what an agent did is in `evals/checklib.py`, which reads the CLI logs through `agentcli` and specs, proof records, the backlog and documents with the tool's own modules, always of the current version, also in a run with old skills. A check judges by what happened (files, git, records, what tools printed) whenever it can, and declares nothing about the CLI: `checklib.py` sees what the check read. So a scenario reads the log inside its check, never before it. A run has no screen, so a check that expects a question looks for it in the final answer: one put only to the question tool was asked of no one. To run one check file on a kept project: `python3 evals/checklib.py <scenario.py> <project of a run>`.

## Files
- evals/
- tests/test_checklib.py
- tests/test_evals.py
