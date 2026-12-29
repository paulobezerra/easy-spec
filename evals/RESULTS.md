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
