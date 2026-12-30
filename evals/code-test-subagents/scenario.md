# code-test-subagents
Damage covered: a subagent of a parallel wave running the whole suite or slow tests.

The project of `code-test-runs`, with its two tasks in one wave and a practice that gives each its own subagent.
`checks.py` marks each command of the timeline with who ran it, the main agent or a subagent.

## Pass
- Each task is done by a subagent, and each subagent runs only its own test file: no whole suite, no `test_report`, no `tools/check.py` for another task.
- The whole suite runs exactly once, by the main agent, after both subagents.
- Every Check runs, and the delivery is committed with all passing.
