# es-spec

Specs: EAS-001
Files: skills/es-spec/SKILL.md, skills/es-init/templates/spec.md, skills/es-init/texts/spec/base.md, skills/es-init/texts/spec/bug.md, skills/es-init/texts/spec/general.md, skills/es-init/texts/spec/improvement.md, skills/es-init/texts/spec/new.md, skills/es-init/texts/spec/no-code.md, skills/es-init/texts/spec/refactor.md, skills/es-init/scripts/es.py, tests/test_es.py

## Purpose
For whoever wants to specify work before doing it: `es-spec` turns a request or a backlog item into a short spec with testable acceptance criteria, tasks and waves.

## Behavior

### Flow
The agent reads `.es/project.md` and the request, gets the rules of the types that apply (`spec <type>...`), settles every doubt with the user, creates the spec (`new spec`), fills it in and commits it. It ends by naming `es-code <ID>`; there is no approval step.

Types: `new`, `improvement`, `bug`, `refactor`, `no-code` (documentation, prompt, configuration) and `general`.

### Creating the spec
`new spec --type <type> --title "<title>" [--id <ID> | --front <front>]`

- The ID is the one given; otherwise the next free number of the front, or `SPC-NNN`.
- The file is `.es/specs/<ID>-<short title>/spec.md`, the title cut to at most six words and 40 characters. Every later call takes only the ID and also finds folders named by the ID alone.
- An ID that already has a spec is refused: here and, with `GIT=agent`, on a local branch.
- With `GIT=agent` it also creates the branch `feature/`, `bugfix/`, `chore/` (no-code) or `refactor/` followed by the folder name. The branch starts from `BASE_BRANCH`, or from the current branch when the base lacks the committed `.es/project.md` and `.es/config.env`. With `GIT=user` git is not touched and no branch is looked at: the ID and the next number come from what is in the folder.

### Contents
Sections: Objective, Context, Acceptance criteria, Tasks and Waves.

- A criterion is `- C01 [type] action -> expected result`. Proof types: `api`, `command`, `general`, `integration`, `migration`, `prompt-eval`, `ui`, `unit`.
- Only what would do damage if it broke is proven, with the fewest runs; a requirement left without a criterion is written in Context.
- A task is `- T01 [type] (C01): ...` and sits in a wave; every criterion has a task.

The tool checks this structure on `check` and `commit`.

## Limits
- It writes no code and does not choose what nobody defined: gaps are asked.
