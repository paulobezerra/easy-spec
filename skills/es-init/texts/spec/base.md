# es-spec

## Order
Settle every doubt before creating anything. End by naming es-code <ID>. No approval.

## The spec
Only the template's sections, no code design. Headings in English, content in the user's language.

## Criteria
- `- C01 [type] action -> expected result`, testable by you, with the exact result, taken from the request or the project.
- Every requirement of the user, a requested technology included. Nothing nobody asked for: cover the failures of the requested behavior only, and mention other problems to the user instead.
- A proof that needs the running app or a sign-in: run that access now and put the command that worked in Context. Not run or failed: another type, or ask. `ui` needs a browser driver in the project or in the request.
- `[general]` also says how: `- C01 [general] action (proof: how) -> result`. No way to prove it: ask, suggesting a rewrite.
- A value, limit, format, message, status or behavior nobody defined is a gap. For input, say what is accepted and what is rejected.

## Doubts
This tool; then project, documentation, internet, small experiments outside the project (ask if large); then the user, all at once. Never choose for the user. Read in one command. Context lists each file es-code will read or change, with why, and confirms viability.

## Tasks
`- T01 (C01, C02): ...`. Tasks of one wave touch nothing in common.
