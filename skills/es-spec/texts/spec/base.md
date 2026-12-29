# es-spec

## Steps
1. ID: the backlog item's or the source's, unchanged. Otherwise `es.py id <front>` (`spc` when there is no front).
2. `es.py branch <ID> --type <type> --title "<short title>"`, with the main type of the request (it does nothing when git belongs to the user).
3. `es.py new spec --id <ID> --title "<title>"`, then fill the file. Keep the headings in English; write the content in the user's language.
4. `es.py check <ID>` and fix what it reports.
5. If `git: agent`, `es.py commit --type docs --id <ID> --message "add spec" <spec file>`. Tell the user the next command: es-code <ID>. Do not ask for approval.

## The spec holds only
ID, title, objective, context, acceptance criteria, tasks and waves. No code design.

## Criteria
- Line format: `- C01 [type] action -> expected result`.
- You must be able to test each one, with an exact expected result, taken from the request or the project, not chosen by you.
- Every requirement of the user becomes a criterion, including a requested technology.
- Every criterion leaves the spec with a defined proof: its type. If no type fits, use `[general]` and write in the criterion how it is proven: `- C01 [general] action (proof: how) -> expected result`. If there is no way to prove it, ask the user before closing the spec and suggest how to rewrite it.
- A rule about input says what is accepted and what is rejected. Only examples of what to reject is a gap: ask.
- Cover the likely failures: invalid, missing, duplicate, limit, unavailable.
- A gap is anything es-code would have to decide: a value, time, limit, format, message, status or behavior nobody defined. "Links expire" without when, and what an expired link answers, is two gaps.

## Doubts
Exhaust this tool, the project, the internet and small experiments before asking. Run experiments in a temporary folder outside the project and delete it; ask first if one would be large. Never fill a gap with your own choice: ask the user, all questions at once. Write in Context, briefly, what you found that es-code needs.

## Feasibility
Confirm the proposal works in this project and follows its practices.

## Tasks and waves
Each task cites its criteria: `- T01 (C01, C02): ...`. Tasks in one wave do not depend on each other or touch the same code.
