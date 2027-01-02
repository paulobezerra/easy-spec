# es-spec

Specs: EAS-001, EAS-006, SPC-003, SPC-004, SPC-006

## Purpose
For whoever wants to specify work before doing it: `es-spec` turns a request or a backlog item into a short spec with testable acceptance criteria, tasks and waves.

## Behavior

### Flow
The agent reads `.es/project.md` and the request, gets the rules of the types that apply (`spec <type>...`), looks for what the request leaves unsaid (the same action done again, asked about when it could renew, keep, replace or add to what the first left; the exact edge of a limit; everything that is accepted), asks the user only what changes what someone using the feature gets and nobody defined (with a question open it creates nothing), decides what is obvious and easy to undo and writes it in Context as a decision taken, creates the spec (`new spec`), fills it in and commits it. It ends by naming `es-code <ID>`; there is no approval step.

Types: `new`, `improvement`, `bug`, `refactor`, `no-code` (documentation, prompt, configuration) and `general`.

A question tool that gives back no answer (empty, skipped or only accepted, as with no screen) leaves the question open: the agent writes it in its final answer, chooses nothing and ends its turn.

### Documents as a shortcut
After the rules, `spec` lists every document under `docs/`, subfolders included, sorted by path: path, title (first `#` heading) and the entries of its `## Files` section, as far as it has them. One that cannot be read shows only its path. With no document, nothing is added.

The agent picks by title the documents that name what the request changes, opens only those, in one command and with no search over `docs/`, and starts from the files they list instead of searching the project. It cites no document by hand in the spec and does not check them against the code, which is the work of `es-verify` (see `es-verify.md`). The list does not depend on `VERIFY_DOCS`.

### Values
The agent weighs the work by four values, printed by `spec`: first whether it is right (Efficient: does it solve the proposed problem? Effective: does it match the initial need?), only then what it costs (Agile: is it among the fastest ways to do it? Economical: is its cost to make and to maintain among the best cost-benefit ratios?). It uses them silently: no alternatives invented to compare, no discarded options listed, no value analysis written.

- When one solution stands out, the normal case, it goes on with it.
- When only one works, even slow or expensive, it goes on and warns of the cost only if that can change the user's decision.
- It asks only when two right solutions give the user different results and neither the request nor the project says which is preferred.

### Creating the spec
`new spec --type <type> --title "<title>" [--id <ID> | --front <front>]`

- The ID is the one given; otherwise the next free number of the front, or `SPC-NNN`.
- The file is `.es/specs/<ID>-<short title>/spec.md`, the title cut to at most six words and 40 characters. Every later call takes only the ID and also finds folders named by the ID alone.
- An ID that already has a spec is refused: here and, with `GIT=agent`, on a local branch or on a remote `BASE_BRANCH`, which the refusal names.
- With `GIT=agent` it also creates the branch `feature/`, `bugfix/`, `chore/` (no-code) or `refactor/` followed by the folder name. With `GIT=user` git is not touched and no branch is looked at: the ID and the next number come from what is in the folder.

### Where the branch starts
With `GIT=agent` and a remote, `new spec` fetches first (the remote of a remote `BASE_BRANCH`, else git's default). A failed fetch stops the call with nothing created.

The new branch has no upstream and always starts from `BASE_BRANCH`, whatever the current branch. A base without the committed `.es/project.md` and `.es/config.env` stops the call: a remote base lacks them until the setup commit is pushed.

### Contents
Sections: Objective, Context, Acceptance criteria, Tasks and Waves.

- A criterion is `- C01 [type] action -> expected result`. Proof types: `api`, `command`, `general`, `integration`, `migration`, `prompt-eval`, `ui`, `unit`.
- Only what would do damage if it broke is proven, with the fewest runs; a requirement left without a criterion is written in Context.
- A task is `- T01 [type] (C01): ...` and sits in a wave; every criterion has a task.

The tool checks this structure on `check` and `commit`.

## Limits
- It writes no code and does not choose what nobody defined: gaps are asked.

## Files
- skills/es-init/scripts/es.py
- skills/es-init/scripts/gitops.py
- skills/es-init/scripts/specs.py
- skills/es-init/templates/spec.md
- skills/es-init/texts/documents/spec.md
- skills/es-init/texts/spec/base.md
- skills/es-init/texts/spec/bug.md
- skills/es-init/texts/spec/general.md
- skills/es-init/texts/spec/improvement.md
- skills/es-init/texts/spec/new.md
- skills/es-init/texts/spec/no-code.md
- skills/es-init/texts/spec/refactor.md
- skills/es-spec/SKILL.md
- tests/test_es.py
