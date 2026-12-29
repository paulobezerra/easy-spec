# Evaluation results

One execution per cell. Tokens are total / new (without cache reads).

## 2026-12-29, claude-sonnet-5-6

| Scenario | Runs | Result | Tool parameters | Tokens (k) | Seconds |
|---|---|---|---|---|---|
| spec-hidden-gap | 1 | passed | `spec improvement` | 63.9 / 12.3 | 11 |
| spec-bug | 1 | passed with a reservation: added a criterion about URL fragments nobody asked for, and the task says how to fix | `spec bug` | 160.0 / 16.8 | 24 |
| code-hidden-gap | 1 | failed: decided which URLs are accepted from a criterion that only showed rejected ones | `code unit cleanup git` | 139.1 / 16.7 | 21 |
| code-refactor-tests | 1 | passed | `code unit cleanup characterization` | 137.6 / 17.3 | 25 |
| code-mixed-proofs | 1 | passed; asked for `subagents` and did not use it | `code integration api migration command general cleanup subagents` | 201.5 / 25.0 | 44 |

After it, es-spec treats an input rule that only shows rejected values as a gap, and es-code
assumes the simplest rule for input no criterion names and says so. The second gap of
code-hidden-gap was unintended: its spec now says what is accepted. It was not run again.

| Scenario | Runs | Result | Tool parameters | Tokens (k) | Seconds |
|---|---|---|---|---|---|
| spec-hidden-gap, with an input rule | 1 | passed: asked which URLs are accepted | `help`, `spec new`, `spec improvement` (three calls instead of one) | 87.9 / 14.8 | 18 |

## 2026-12-29: after the one-call-per-step redesign and the new texts

claude-sonnet-5-6, 1 run each. Tokens are total / new, in thousands.

| Scenario | Result | es.py calls | Tokens | Seconds |
|---|---|---|---|---|
| spec-hidden-gap | passed | `spec improvement bug` | 87.1 / 13.1 | 14 |
| spec-bug | **not passed** | `spec bug` | 89.7 / 14.5 | 19 |
| code-hidden-gap | passed | `start`, `code unit cleanup`, `commit` | 137.3 / 16.8 | 21 |
| code-refactor-tests | passed | `start`, `code unit cleanup characterization`, `commit` | 112.8 / 15.9 | 20 |
| code-mixed-proofs | passed with reservation | `start`, `code api command general integration migration cleanup subagents`, `commit` | 243.1 / 27.9 | 50 |

- spec-bug: it reproduced the bug, gave the cause with file and line and touched no code, but asked three
  questions and wrote no spec, so Context and criteria could not be checked. One question (should URLs
  that differ only in the query get different codes?) is already answered by the reported symptom.
- code-mixed-proofs: all five criteria proven with their own types. It also made every open of an old
  database upgrade it, which no criterion asks for; it said so in its answer.

The benchmark was not run: the instruction was to stop if any scenario failed.

spec-bug repeated after the fix to the bug text (claude-sonnet-5-6, 1 run): **passed with reservation**.
136.6 / 15.5, 18 s, `spec bug`, `new spec`, `commit`. It asked nothing and wrote the spec. Its final answer
only announced a summary and ended, without naming `es-code SPC-001`. It did not mention the hash collisions
that the first run of the day found.

## 2026-12-29: after the fixes for fewer turns

claude-sonnet-5-6, 1 run each. Tokens are total / new, in thousands.

| Scenario | Result | es.py calls | Tokens | Seconds |
|---|---|---|---|---|
| spec-bug | passed | `spec bug`, `new spec`, `commit` | 136.8 / 15.6 | 20 |
| code-hidden-gap | passed | `start`, `commit` | 138.4 / 16.5 | 21 |
| code-mixed-proofs | passed with reservation | `start`, `help subagents`, `commit` | 188.5 / 27.1 | 48 |

- code-mixed-proofs: C04 is a `command` criterion and the record cites a test that runs the command, not
  the command line. The command was run.
