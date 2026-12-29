---
name: es-init
description: Set up easy-spec in a project by writing .es/project.md, the short file that es-spec and es-code read. Use when the user asks to initialize or reconfigure easy-spec, or agreed to run it from es-spec or es-code.
---

# es-init

Tool: `python3 <this skill's folder>/scripts/es.py`, run from the project root. `new`, `check` and `commit` accept `--json`.

1. If `.es/project.md` exists, update it instead of creating it.
2. Discover what you can from the files: what the project is, stack, layout, how to run it, conventions, and the commands for build, lint, types, tests and architecture checks. Run the commands to confirm them; list only those that exist.
3. Ask the user, in one message, only what is not obvious, and always these three:
   - Who handles git, you or them?
   - Should es-verify run before each of your commits? (default: no)
   - Should es-verify only verify, or also write documentation in `docs/`?
   Also ask whether there are test requirements, such as minimum coverage.
4. `es.py new project`, then fill the file. Keep it short: only what changes how specs and code are written. Headings and setting names stay in English; write the rest in the user's language.
   - `base-branch`: the local name of the main branch (never `origin/...`).
5. `es.py check .es/project.md` and fix what it reports.
6. If `git: agent`: `es.py commit --type chore --message "set up easy-spec" .es/project.md`. Change git only through the tool; you may read with `status`, `diff` and `log`.

Never invent a convention or a command. If you cannot verify it and it matters, ask.
