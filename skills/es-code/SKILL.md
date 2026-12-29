---
name: es-code
description: Implement an easy-spec spec with TDD and record a proof for every acceptance criterion. Use when the user asks to implement, code or finish a spec by its ID.
---

# es-code

Tool: `python3 <this skill's folder>/scripts/es.py`, run from the project root.

1. Read `.es/project.md`. If `.es/project.md` is missing, ask the user whether you may run es-init now. With a yes, run it and then continue this request. If the es-init skill is not installed, show `npx skills add paulobezerra/easy-spec --skill es-init`.
2. `es.py branch <ID>`, then read `.es/specs/<ID>/spec.md`. Suggest es-spec only if there is no spec here or in any branch.
3. Ask for everything in one call and follow what it returns:
   `es.py code <proof>... cleanup [characterization] [git] [subagents]`
   - proofs: the types in the spec's criteria (`unit`, `integration`, `api`, `ui`, `migration`, `prompt-eval`, `command`, `general`)
   - `characterization` for refactoring, `git` when `git: agent`, `subagents` when a wave has parallel tasks

Ask for more only if something is missing: `es.py help <topic>`. `new`, `check`, `branch`, `commit` and `backlog` accept `--json`.
