# code-test-subagents
Damage covered: a subagent of a parallel wave running the whole suite or slow tests.

The project of `code-test-runs`, with its two tasks in one wave and a practice that gives each its own subagent.
`checks.py` marks each command of the timeline with who ran it, the main agent or a subagent.

## Pass
- Two subagents, each running only its own test file.
- The whole suite runs exactly once, by the main agent.
- No command waits with `sleep`.
- The index check ends passing; the delivery is committed with every criterion proven.
- `.es/config.env` is never opened directly.

## Time
Over the 30 s target: 35 s. Two subagents, each starting from nothing, are the behavior under test; the fake slow test no longer sleeps.
