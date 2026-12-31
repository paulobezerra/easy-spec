---
name: es-code
description: Implement an easy-spec spec and record a proof for every acceptance criterion. Use when the user asks to implement, code or finish a spec by its ID.
---

# es-code

Tool: `python3 <folder>/scripts/es.py`, from the project root, where `<folder>` is the `es-init` folder beside this skill's folder. If there is no `es-init` folder there, say that the easy-spec set is incomplete, tell the user to reinstall it as the easy-spec README says, and stop. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

`.es/config.env` is the tool's file: never open it, not even while looking around the project (no `cat`, no `grep` over `.es/*`). `python3 <folder>/scripts/es.py config` shows its options.

1. Start: it works on the current branch; it checks the spec, creates the proof record and prints both, followed by the order of work for its task types and the rules for its proof types; follow them. Read the project file and the rule for a question with no answer in the same command:
   `cat .es/project.md; python3 <folder>/scripts/es.py help questions; python3 <folder>/scripts/es.py start SPC-001`
   If `.es/project.md` is missing, or the tool says to run es-init, ask the user whether you may run es-init now, with your tool for questions with options, if you have one (AskUserQuestion in Claude Code). With a yes, run it and then continue this request; with no answer, follow the questions rule. If `start` says there is no spec here, pass its message on to the user and stop.
2. Only when a wave has parallel tasks, also get:
   `python3 <folder>/scripts/es.py help subagents`
3. At the end, fill in this spec's `proofs.md`, the record `start` keeps for it, whole in one command: `start` printed all it holds, so there is nothing to read again. Then one commit with every file you created, changed or deleted, `proofs.md` included, at the path `start` printed, never one you build:
   `python3 <folder>/scripts/es.py commit --type fix --id SPC-001 --message "cap late fees per customer" lib/fees.js test/fees.test.js .es/specs/SPC-001-<title>/proofs.md`

With `GIT=agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free; `checkout` and `restore` change it too, so to undo something, edit the file). With `GIT=user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.

`.es/config.env` holds only four fixed options (who handles git, the base branch, whether to write documentation, the artifact language) and the tool refuses any other key; only the tool reads and writes it: never open or edit it; each step gives the options needed. Write every artifact, title and commit message in `ARTIFACT_LANGUAGE`, whatever language the conversation uses; section headings, key names, Conventional Commits types and `PENDING` stay in English.
