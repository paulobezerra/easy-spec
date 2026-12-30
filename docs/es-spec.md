# es-spec

Specs: EAS-001, EAS-006, SPC-003

## Purpose
For whoever wants to specify work before doing it: `es-spec` turns a request or a backlog item into a short spec with testable acceptance criteria, tasks and waves.

## Behavior

### Flow
The agent reads `.es/project.md` and the request, gets the rules of the types that apply (`spec <type>...`), settles every doubt with the user, creates the spec (`new spec`), fills it in and commits it. It ends by naming `es-code <ID>`; there is no approval step.

Types: `new`, `improvement`, `bug`, `refactor`, `no-code` (documentation, prompt, configuration) and `general`.

### Documents as a shortcut
After the rules, `spec` lists every document under `docs/`, subfolders included, sorted by path: path, title (first `#` heading) and the entries of its `Files:` line, as far as it has them. One that cannot be read shows only its path. With no document, nothing is added.

The agent picks by title the documents related to the request, opens only those, in one command, and starts from the files they list instead of searching the project. It cites no document by hand in the spec and does not check them against the code, which is the work of `es-verify` (see `es-verify.md`). The list does not depend on `VERIFY_DOCS`.

### Values
The agent weighs the work by four values, printed by `spec`: first whether it is right (Efficient: does it solve the problem? Effective: does it match the initial need?), only then what it costs (Agile: is there a faster way? Economical: is it more than needed?). It uses them silently: no alternatives invented to compare, no discarded options listed, no value analysis written.

- When one solution stands out, the normal case, it goes on with it.
- When only one works, even slow or expensive, it goes on and warns of the cost only if that can change the user's decision.
- It asks only when two right solutions give the user different results and neither the request nor the project says which is preferred.

### Creating the spec
`new spec --type <type> --title "<title>" [--id <ID> | --front <front>]`

- The ID is the one given; otherwise the next free number of the front, or `SPC-NNN`.
- The file is `.es/specs/<ID>-<short title>/spec.md`, the title cut to at most six words and 40 characters. Every later call takes only the ID and also finds folders named by the ID alone.
- An ID that already has a spec is refused: here and, with `GIT=agent`, on a local branch or on a remote `BASE_BRANCH`.
- With `GIT=agent` it also creates the branch `feature/`, `bugfix/`, `chore/` (no-code) or `refactor/` followed by the folder name. With `GIT=user` git is not touched and no branch is looked at: the ID and the next number come from what is in the folder.

### Where the branch starts
With `GIT=agent` and a remote, `new spec` fetches first (the remote of a remote `BASE_BRANCH`, else git's default). A failed fetch stops the call with nothing created.

The new branch has no upstream and starts from `BASE_BRANCH`, with these exceptions:

- On a branch that is neither the base (for `origin/main`, local `main` too) nor named after a spec, and that has the committed `.es/project.md` and `.es/config.env`, the call stops: the agent asks the user and runs it again with `--from <base or current branch>`. No other branch is accepted.
- A remote base lacks those two committed files until the setup commit is pushed. While its local branch has them, that branch counts as the base, and the call says so.
- When the base still lacks them, it starts from the current branch and says so, without asking.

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
