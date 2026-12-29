---
name: es-init
description: Set up easy-spec in a project by writing .es/project.md, the short file that es-spec and es-code read. Use when the user asks to initialize or reconfigure easy-spec, or agreed to run it from es-spec or es-code.
---

# es-init

Tool: `python3 <this skill's folder>/scripts/es.py`, from the project root. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

1. Discover from the files, reading them all in one command: what the project is, stack, layout, how to run it, conventions, and the commands for build, lint, types, tests and architecture checks. Run them all in one command to confirm, keeping only the end of each output; list only those that exist.
2. Ask the user, in one message, only what is not obvious, and always these three:
   - Who handles git, you or them?
   - Should es-verify run before each of your commits? (default: no)
   - Should es-verify only verify, or also write documentation in `docs/`?
   Also ask about test requirements, such as minimum coverage.
3. Create the file (skip when it exists). The call prints the template: write the whole file over it in one command, without reading it first:
   `python3 <folder>/scripts/es.py new project`
   Keep it short: only what changes how specs and code are written. Headings and setting names stay in English, the rest in the user's language. `base-branch` is the local main branch, never `origin/...`.
4. Commit; it checks the file first:
   `python3 <folder>/scripts/es.py commit --type chore --message "set up easy-spec" .es/project.md`

With `git: agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free; `checkout` and `restore` change it too, so to undo something, edit the file). With `git: user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.

Never invent a convention or a command. If you cannot verify it and it matters, ask.
