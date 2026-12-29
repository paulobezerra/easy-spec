---
name: es-spec
description: Write a short spec with testable acceptance criteria, tasks and waves, from a backlog item or a request. Use when the user asks to specify a feature, improvement, bug, refactoring, or a documentation, prompt or configuration change.
---

# es-spec

Tool: `python3 <this skill's folder>/scripts/es.py`, run from the project root.

1. Read `.es/project.md`. If `.es/project.md` is missing, ask the user whether you may run es-init now. With a yes, run it and then continue this request. If the es-init skill is not installed, show `npx skills add paulobezerra/easy-spec --skill es-init`.
2. Read the request (a backlog item is in `.es/backlog/`) and decide its types: `new`, `improvement`, `bug`, `refactor`, `no-code`, or `general` when none fits.
3. Ask for everything in one call, adding `git` when `git: agent`, and follow what it returns:
   `es.py spec <type>... [git]`

Ask for more only if something is missing: `es.py help <topic>`. `new`, `id`, `check`, `branch`, `commit` and `backlog` accept `--json`.
