# es-code

Specs: EAS-001, SPC-003, SPC-004, SPC-005, SPC-006, BAS-003

## Purpose
For whoever has a spec: `es-code <ID>` implements it and records a proof for every acceptance criterion.

## Behavior

### Start
`start <ID>` works on the current branch: it checks the spec and creates `proofs.md` beside it, every criterion `PENDING`. It prints the spec, the record, any structure problem, the order of work of its task types and the rules of its proof types. `help subagents` is asked only when a wave has parallel tasks.

It neither searches other branches nor switches. With the spec not in the folder, it stops and says to go to its branch or update with `git pull`. `check` does the same.

It also names, with path and title, the documents in `docs/` whose `## Files` section covers a file the spec cites, directly or by a folder. Only existing files written by their path from the project root count, with or without backticks or a `:line` suffix. In its first read, together with the spec's files and before any code, the agent opens only those whose title names what the spec changes, or none, as a shortcut to understand and find the code, without checking them against it. This does not depend on `VERIFY_DOCS`.

### Implementation
- Tasks follow the waves. New features and improvements write tests then code; a bug sees its test fail first; a refactoring records current behavior first; `no-code` has only the criterion's proof.
- Nothing beyond the spec is added or changed. A value a criterion depends on and nobody defined (a limit, price, time) never becomes code, not even as a default or setting: that criterion stays `PENDING` and the value is asked for.
- A criterion's proof covers everything it states, with as many tests as that takes, each one failing without the change.
- While doing a task, only its own tests run. After the last change come the Checks that are not test runs and then all tests, last. After a failed test only what failed runs again, and a touch-up that changes no behavior repeats no slow test.
- A refactoring runs the tests of its current behavior on the old code, and sees them pass, before changing it.
- Parallel tasks go to subagents in the foreground; where there is no foreground, the agent waits with its tool for that, and only with neither does it end its turn to wait for them; never with `sleep`.
- A `prompt-eval` criterion runs for real, with the model and count the spec gives, without asking first.
- Tests created in the delivery that only drove the implementation are deleted, temporary characterization tests included; existing and failing tests never are.
- A criterion that cannot be proven as written stays `PENDING`, with what was observed. A test or command still running is not `PENDING`: it is waited for and its result recorded.
- With any criterion `PENDING`, the final answer names each one, why, and what is missing; when that is the user's decision, it ends with the question.
- A question tool that gives back no answer (empty, skipped or only accepted, as with no screen) leaves the question open: the agent chooses nothing for it, finishes every task that does not depend on it and writes the question in its final answer.

### Proof record
One line per criterion:

| Proof | Line |
|---|---|
| Test | `- C01: path/to/test - name` |
| Command | `- C03: command npm run build -> exit 0` |
| Not proven | `- C04: PENDING, reason` |

`check <ID>` validates spec and record and lists what is pending. It refuses every proof whose form `es-verify` refuses, such as a `command` criterion recorded with the test that runs the command, a test proof that does not start with a file of the project, or a `prompt-eval` proof that does not start with a file or folder of it; a `PENDING` one passes.

### Commit
One commit for the whole spec, `<type>(<ID>): <message>`, with a Conventional Commits type and optional footers, only of the files named.

- Nothing is committed when a file has structure problems, or when a record being committed cites a file or test that does not exist, or has a proof in a form `es-verify` refuses.
- Nothing is committed either when a named file does not exist and git does not track it, or when files outside `.es/` are delivered for a spec without its `proofs.md`.
- `PENDING` is reported, not refused.
- With `GIT=user` the checks run and nothing is committed.

After a commit that includes `proofs.md`, the next step printed is `es-code <ID>` while a criterion is `PENDING`, and then `es-verify <ID>`, which is optional (see `es-verify.md`). `commit --json` also gives that step in `next`, with `GIT=user` too; it is `null` when no step is named or the files were refused.

## Limits
- It does not change the proof type or method the spec chose.

## Files
- research/sources.md
- skills/es-code/SKILL.md
- skills/es-init/scripts/delivery.py
- skills/es-init/scripts/es.py
- skills/es-init/scripts/specs.py
- skills/es-init/templates/proofs.md
- skills/es-init/texts/code/api.md
- skills/es-init/texts/code/base.md
- skills/es-init/texts/code/command.md
- skills/es-init/texts/code/general.md
- skills/es-init/texts/code/integration.md
- skills/es-init/texts/code/migration.md
- skills/es-init/texts/code/prompt-eval.md
- skills/es-init/texts/code/ui.md
- skills/es-init/texts/code/unit.md
- skills/es-init/texts/documents/code.md
- skills/es-init/texts/help/cleanup.md
- skills/es-init/texts/help/subagents.md
- skills/es-init/texts/order/bug.md
- skills/es-init/texts/order/general.md
- skills/es-init/texts/order/new.md
- skills/es-init/texts/order/no-code.md
- skills/es-init/texts/order/refactor.md
- tests/test_es.py
