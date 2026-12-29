---
name: es-code
description: Implement an easy-spec spec with TDD and record a proof for every acceptance criterion. Use when the user asks to implement, code or finish a spec by its ID.
---

# es-code

Tool: `python3 <folder>/scripts/es.py`, from the project root, where `<folder>` is the `es-init` folder beside this skill's folder. If there is no `es-init` folder there, show `npx skills add paulobezerra/easy-spec --skill '*'` and stop. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

1. Start: it switches to the spec's branch, checks the spec, creates the proof record and prints both, followed by the rules for its proof types; follow them. Read the project file in the same command:
   `cat .es/project.md; python3 <folder>/scripts/es.py start SPC-001`
   If `.es/project.md` is missing, ask the user whether you may run es-init now. With a yes, run it and then continue this request. Suggest es-spec only if `start` says there is no spec.
2. Only for a refactoring, or when a wave has parallel tasks, also get:
   `python3 <folder>/scripts/es.py help characterization subagents` (name only what applies)
3. At the end, write `proofs.md` whole in one command, without reading it (`start` printed it), then one commit with every file you created, changed or deleted, `proofs.md` included:
   `python3 <folder>/scripts/es.py commit --type fix --id SPC-001 --message "cap late fees per customer" lib/fees.js test/fees.test.js .es/specs/SPC-001/proofs.md`

With `git: agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free). With `git: user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.
