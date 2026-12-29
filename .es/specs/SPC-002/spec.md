# SPC-002 — es-backlog skill

## Objective
A new skill, `es-backlog`, turns any readable source (a file, pasted text, something read through MCP) into one backlog file per front in `.es/backlog/`, so that each item can then be specified with `es-spec <ID>`.

## Context
User decisions:
- Same pattern as the other skills, reusing what the tool already does. One file per front.
- An ID from the source is kept; without one, the tool generates it.
- Each item is a delivery that makes sense on its own: what is wanted, why, rules, limits and dependencies, with no acceptance criteria and no tasks. Nothing is lost and nothing invented; what did not become an item is told to the user.
- Doubts follow the rule of the other skills, not a new one: what the user already said, the source and the project, the web, and only then the user, with the environment's tool for questions with options when there is one. Only what prevents writing the right item is asked: a contradiction between items, or whether two items are the same. An evident duplicate is merged and reported at the end. A vague item is not a question: it is written as it is, with what is missing noted in it, and es-spec settles it when its turn comes. The same doubt over several items is one question.
- In an existing front, add or update without touching the rest. Asking for the status only lists what the tool reports. End by naming `es-spec <ID>`.
- One criterion per behavior, one run covering several when possible. Validation in this session: no `evals/` or `benchmarks/`.

Viability: the tool needs no change. Tried in a temporary project with `skills/es-init/scripts/es.py`:
- `new backlog "Payments"` creates `.es/backlog/payments.md` (title and `## Items`) and refuses an existing front without changing it.
- `id "Payments"` gives `PAY-001`, then `PAY-002` once a `### PAY-001 — ...` heading is written: it counts the headings already in the files.
- Items are `### <ID> — <title>`, free text below; a source ID such as `#12` is accepted. `check <file>` validates the file; a `##` or `###` heading inside an item's text would be read as a section or another item.
- `commit --type docs --message "..." <files>` works without `--id` and commits on the current branch, as es-init's does; with `GIT=user` it touches nothing.
- `backlog [front]` lists front, ID, status and title; an unknown front is an error.

The skill is run in a session by following `skills/es-backlog/SKILL.md` of this repository, not an installed copy.

Files:
- `skills/es-backlog/SKILL.md`: new, the whole skill, like the other three folders.
- `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`, `skills/es-init/SKILL.md`: read for the pattern (tool location, missing es-init, git, `config.env`, `ARTIFACT_LANGUAGE`); unchanged.
- `skills/es-init/texts/spec/base.md`: read for the doubt rule; unchanged.
- `skills/es-init/scripts/es.py`, `templates/backlog.md`, `tests/test_es.py`: unchanged; 62 tests pass (`python3 -m unittest discover -s tests`).
- `.es/project.md`: the line that lists the skills without their own tool must name es-backlog.

Proofs of the `general` criteria: two runs in this session on one temporary project written in English (`ARTIFACT_LANGUAGE=en`), with sources in Portuguese, following only the new `SKILL.md`. The sources are fixed before the skill is run.
- R1: in a project already set up, reads a source file holding: items with IDs and without, an item with why, rules, limits, dependencies, acceptance criteria and tasks, two pieces that only deliver together, two groupings (two fronts), an evident duplicate, a vague item, a contradiction, a pair that may or may not be the same, one same doubt over several items, a conflict the project itself settles, a heading inside an item's text, and content that is not an item.
- R2: the same source with one new item and one changed, into a front that also has a line written by hand; it ends with a status request.

Also required of the skill, with no proof run: it accepts pasted text and sources read through MCP; a source with no grouping gives one front, with no question; without `.es/project.md` it asks before running es-init, as the other skills do; a source that cannot be read, or with no item, creates nothing and the user is told why.

## Acceptance criteria
- C01 [command] parse the frontmatter of `skills/es-backlog/SKILL.md`, then `python3 -m unittest discover -s tests` and `git diff --stat main -- skills/es-init skills/es-spec skills/es-code tests` -> `name: es-backlog`, a non-empty `description` saying it turns a readable source into backlog items or lists their status; the skill folder holds only `SKILL.md`; the tests pass; the diff is empty
- C02 [general] give a source with two groupings and items with and without ID (proof: R1) -> one `.es/backlog/<front>.md` per grouping, created by the tool; source IDs are written unchanged, the others get the tool's next ID of their front, and no ID is repeated in `backlog`
- C03 [general] compare each source statement with the files and the final message (proof: R1) -> each item states what is wanted, why, rules, limits and dependencies (by ID) as far as the source says, has no acceptance criteria or tasks, and makes sense on its own (pieces that only deliver together are one item); every statement is in an item or in the message's list of what was left out, each with the reason; what was written as a criterion or task keeps its requirement as rule or limit; no item states anything the source, the user or the project did not
- C04 [general] give an evident duplicate (proof: R1) -> one item, no question; it keeps both source IDs when there are two (one in the heading, one in the text) and the final message reports the merge
- C05 [general] give a vague item (proof: R1) -> written with what the source says and what is missing noted in it; no question
- C06 [general] give a contradiction, a possible same item, one doubt over several items and a conflict the project settles (proof: R1) -> asked before writing, all in one call of the question tool with options: the contradiction, the possible same item and the shared doubt once; nothing about the settled conflict; the items follow the answers
- C07 [general] give the source again with one new and one changed item, to an existing front (proof: R2) -> the new one is added and the changed one updated under the same ID; nothing is duplicated and no answered question is asked again; `git diff` shows no other line changed, the hand-written one included
- C08 [general] ask for the status (proof: R2) -> the answer lists what `backlog` (or `backlog <front>`) printed, with nothing added, and no file or commit changes
- C09 [general] finish a run that wrote items (proof: R1, R2) -> `check` passes on each file written, the items are in English though the source is not, only the backlog files written are committed, as `docs: ...` in English, and the final message names `es-spec <ID>` with an ID just written
- C10 [command] `grep -n "es-backlog" .es/project.md` and `check .es/project.md` -> the layout line names es-backlog; `Structure OK`

## Tasks
- T01 [no-code] (C01, C02, C03, C04, C05, C06, C07, C08, C09): write `skills/es-backlog/SKILL.md` and run R1 and R2
- T02 [no-code] (C10): name es-backlog in `.es/project.md`

## Waves
1. T01, T02
