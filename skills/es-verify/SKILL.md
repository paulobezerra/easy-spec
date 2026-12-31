---
name: es-verify
description: Verify what was built against the documentation in docs/ and the easy-spec specs, report the problems and document the current behavior of what has no document. Use when the user asks to verify, review or document what was built, one spec by its ID, everything that changed or, with all, the whole project on any branch.
---

# es-verify

Tool: `python3 <folder>/scripts/es.py`, from the project root, where `<folder>` is the `es-init` folder beside this skill's folder. If there is no `es-init` folder there, say that the easy-spec set is incomplete, tell the user to reinstall it as the easy-spec README says, and stop. Below are all the calls, in order: copy them, do not explore with `--help`. A wrong call prints the right one.

`.es/config.env` is the tool's file: never open it, not even while looking around the project (no `cat`, no `grep` over `.es/*`). `python3 <folder>/scripts/es.py config` shows its options.

1. Start: it decides the scope and prints it with the four options, the criteria beside their proofs, the documents, the files, the problems it found and the rules of the verification; follow them. With an ID it verifies only that spec; with `all`, the whole project, whatever the branch; without either, with `GIT=agent` what the branch changed or, on the base branch, the whole project; with `GIT=user`, always the whole project. Read the project file and the rule for a question with no answer in the same command:
   `cat .es/project.md; python3 <folder>/scripts/es.py help questions; python3 <folder>/scripts/es.py verify SPC-001`
   If `.es/project.md` is missing, or the tool says to run es-init, ask the user whether you may run es-init now, with your tool for questions with options, if you have one (AskUserQuestion in Claude Code). With a yes, run it and then continue this request; with no answer, follow the questions rule. Exit 1 with a full output means the tool found problems: they are part of the result.
2. Only with `VERIFY_DOCS=yes`, before writing the text of a document, its lines (a new one is created with the model to fill in). A folder ends in `/`; a spec with an open problem is left out:
   `python3 <folder>/scripts/es.py doc docs/late-fees.md SPC-001 lib/fees.js test/fees.test.js`
3. After writing it:
   `python3 <folder>/scripts/es.py check docs/late-fees.md`
4. Only if you wrote documents:
   `python3 <folder>/scripts/es.py commit --type docs --message "document late fees" docs/late-fees.md`
5. Only with problems not yet in the backlog, after the commit: ask about them and follow es-code, es-backlog (front `fixes`) or es-spec with the answer, as the rules say: the options depend on whether the delivery is still open.

With `GIT=agent`, git changes only through these calls (reading with `status`, `diff`, `log` is free; `checkout` and `restore` change it too, so to undo something, edit the file). With `GIT=user`, the same calls work and touch nothing in git. If your environment asks for a commit signature, pass it as `--footer "Co-Authored-By: ..."`, never inside `--message`. A commit is final: never amend, reset or rebase it, even to add a missing signature.

`.es/config.env` holds only four fixed options (who handles git, the base branch, whether to write documentation, the artifact language) and the tool refuses any other key; only the tool reads and writes it: never open or edit it; each step gives the options needed. Write every document and commit message in `ARTIFACT_LANGUAGE`, whatever language the conversation uses; section headings, key names, Conventional Commits types and `PENDING` stay in English.
