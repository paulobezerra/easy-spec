---
name: es-code
description: Implement an easy-spec spec with TDD and record a proof for every acceptance criterion. Use when the user asks to implement, code or finish a spec by its ID.
---

# es-code

Tool: `python3 <this skill's folder>/scripts/es.py`, from the project root. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

1. Start: it switches to the spec's branch, checks the spec, creates the proof record and prints both. Read the project file in the same command:
   `cat .es/project.md; python3 <folder>/scripts/es.py start SPC-001`
   If `.es/project.md` is missing, ask the user whether you may run es-init now. With a yes, run it and then continue this request. If es-init is not installed, show `npx skills add paulobezerra/easy-spec --skill es-init`. Suggest es-spec only if `start` says there is no spec.
2. Get the rules for the spec's proof types (`start` prints this line), and follow them:
   `python3 <folder>/scripts/es.py code unit api cleanup`
   Add `characterization` for refactoring and `subagents` when a wave has parallel tasks.
3. At the end, one commit with every file you created, changed or deleted, `proofs.md` included:
   `python3 <folder>/scripts/es.py commit --type fix --id SPC-001 --message "cap late fees per customer" lib/fees.js test/fees.test.js .es/specs/SPC-001/proofs.md`

With `git: agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free). With `git: user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`.
