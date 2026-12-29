# es-spec

## Order
Settle all doubts before creating anything. End by naming es-code <ID>. No approval.

## The spec
Only the template's sections, no code design. Headings in English, content in the user's language.

## Criteria
- `- C01 [type] action -> expected result`, testable by you, exact result, taken from the request or the project.
- Every requirement of the user, technology included. Nothing unasked: cover only the requested behavior's failures; mention other problems to the user.
- A proof that needs the running app or a sign-in: run that access now and put the command that worked in Context. Not run or failed: another type, or ask. `ui` needs a browser driver in the project or in the request.
- `[general]` also says how: `- C01 [general] action (proof: how) -> result`. No way to prove it: ask, suggesting a rewrite.
- A value, limit, format, message, status or behavior nobody defined is a gap. For input, say what is accepted and what is rejected.

## Doubts
This tool; then project, documentation, internet, small experiments outside the project (ask if large); then the user, all at once. Never choose for the user. Context lists each file es-code will read or change, with why, and confirms viability.

## Tasks
`- T01 [bug] (C01, C02): ...`, typed by work (a `spec` name), tests included, none only for tests. One wave shares no file.
