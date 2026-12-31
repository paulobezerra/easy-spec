---
name: es-spec
description: Write a short spec with testable acceptance criteria, tasks and waves, from a backlog item or a request. Use when the user asks to specify a feature, improvement, bug, refactoring, or a documentation, prompt or configuration change.
---

# es-spec

Tool: `python3 <folder>/scripts/es.py`, from the project root, where `<folder>` is the `es-init` folder beside this skill's folder. If there is no `es-init` folder there, say that the easy-spec set is incomplete, tell the user to reinstall it as the easy-spec README says, and stop. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

`.es/config.env` is the tool's file: never open it, not even while looking around the project (no `cat`, no `grep` over `.es/*`). `python3 <folder>/scripts/es.py config` shows its options.

1. Read the request (a backlog item is in `.es/backlog/`) and, in one command with it, the project file and the rule for a question with no answer:
   `cat .es/project.md; python3 <folder>/scripts/es.py help questions`
   If `.es/project.md` is missing, or the tool says to run es-init, ask the user whether you may run es-init now, with your tool for questions with options, if you have one (AskUserQuestion in Claude Code). With a yes, run it and then continue this request; with no answer, follow the questions rule.
2. Get the rules, naming every type that applies (`new`, `improvement`, `bug`, `refactor`, `no-code`, or `general` when none fits), and follow them:
   `python3 <folder>/scripts/es.py spec bug`
3. Only after the user answered your questions, create the spec (ID, file and, with `GIT=agent`, branch at once). `--id` for an ID from the source, `--front` for a backlog front, neither otherwise:
   `python3 <folder>/scripts/es.py new spec --type bug --title "Cap late fees per customer"`
4. That call just made a new file holding only the template it printed, so there is nothing to read again: fill in that new file whole, in one command (`cat > <file> <<'EOF'`).
5. Commit, with the ID and file it printed (use that path, never one you build):
   `python3 <folder>/scripts/es.py commit --type docs --id SPC-001 --message "add spec" .es/specs/SPC-001-<title>/spec.md`

With `GIT=agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free; `checkout` and `restore` change it too, so to undo something, edit the file). With `GIT=user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.

`.es/config.env` holds only four fixed options (who handles git, the base branch, whether to write documentation, the artifact language) and the tool refuses any other key; only the tool reads and writes it: never open or edit it; each step gives the options needed. Write every artifact, title and commit message in `ARTIFACT_LANGUAGE`, whatever language the conversation uses; section headings, key names, Conventional Commits types and `PENDING` stay in English.
