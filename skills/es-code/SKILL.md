---
name: es-code
description: Implement an easy-spec spec and record a proof for every acceptance criterion. Use when the user asks to implement, code or finish a spec by its ID.
---

# es-code

Tool: `python3 <folder>/scripts/es.py`, from the project root, where `<folder>` is the `es-init` folder beside this skill's folder. If there is no `es-init` folder there, say that the easy-spec set is incomplete, tell the user to reinstall it as the easy-spec README says, and stop. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

1. Start: it switches to the spec's branch, checks the spec, creates the proof record and prints both, followed by the order of work for its task types and the rules for its proof types; follow them. Read the project file in the same command:
   `cat .es/project.md; python3 <folder>/scripts/es.py start SPC-001`
   If `.es/project.md` is missing, or the tool says to run es-init, ask the user whether you may run es-init now, with your tool for questions with options, if you have one (AskUserQuestion in Claude Code). With a yes, run it and then continue this request. Suggest es-spec only if `start` says there is no spec.
2. Only when a wave has parallel tasks, also get:
   `python3 <folder>/scripts/es.py help subagents`
3. Only with `VERIFY_ON_COMMIT=yes`, once every task is done and `proofs.md` filled in, run the es-verify skill, beside this one, on this spec, without its commit. Fix what it reports that the spec defines, repeat only the affected proofs and do not run it again; what the spec does not define stays open and goes in your answer. Then write the documents a fixed problem had blocked, as es-verify says; they all go in the commit below.
4. At the end, fill in this spec's `proofs.md`, the record `start` keeps for it, whole in one command: `start` printed all it holds, so there is nothing to read again. Then one commit with every file you created, changed or deleted, `proofs.md` included, at the path `start` printed, never one you build:
   `python3 <folder>/scripts/es.py commit --type fix --id SPC-001 --message "cap late fees per customer" lib/fees.js test/fees.test.js .es/specs/SPC-001-<title>/proofs.md`

With `GIT=agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free; `checkout` and `restore` change it too, so to undo something, edit the file). With `GIT=user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.

`.es/config.env` is read and written only by the tool: never open or edit it; each step gives the values needed. Write every artifact, title and commit message in `ARTIFACT_LANGUAGE`, whatever language the conversation uses; section headings, key names, Conventional Commits types and `PENDING` stay in English.
