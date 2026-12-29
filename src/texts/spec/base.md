# es-spec

## Order
Settle every doubt before creating anything: then `new spec`, fill the file, commit (calls in SKILL.md). End by naming the next command, es-code <ID>. No approval.

## The spec
Only ID, title, objective, context, acceptance criteria, tasks and waves. No code design. Headings stay in English; content in the user's language.

## Criteria
- `- C01 [type] action -> expected result`, testable by you, with the exact result, taken from the request or the project.
- Every requirement of the user, a requested technology included. Nothing nobody asked for: cover the failures of the requested behavior only, and mention other problems to the user instead.
- Choose a proof type the project can run today, or that the request asks to set up. If it cannot, use another type that proves the same, or ask.
- `[general]` also says how: `- C01 [general] action (proof: how) -> result`. No way to prove it: ask, suggesting a rewrite.
- A value, limit, format, message, status or behavior nobody defined is a gap. For input, say what is accepted and what is rejected.

## Doubts
This tool; then project files, code, documentation, the internet and small experiments in a temporary folder outside the project (deleted afterwards; ask first if large); then the user, all questions at once. Verify facts yourself; never choose for the user. Confirm the request is viable here, and note briefly in Context what es-code needs.

## Tasks
`- T01 (C01, C02): ...`. Tasks of one wave touch nothing in common.
