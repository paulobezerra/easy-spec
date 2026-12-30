# SPC-004 — Accept a remote base branch

## Objective
Let `BASE_BRANCH` be a remote-tracking branch such as `origin/main`, fetch before a delivery branch is created, always start it from the base, and work only on the current branch.

## Context
- `skills/es-init/scripts/es.py`: change. `valid()` and `accepted()` refuse `origin/`; `make_branch()` chooses the start; `new_spec()` allocates the ID and checks for an existing spec before it, so the fetch comes first; `used_ids()`, `specs_in()` and `changed_from()` read the base as a local branch (`refs/heads/`); `verify()` compares the current branch with the base by name; `start`, `verify`, `check` and `backlog` search other branches and `start` and `verify` switch to them; the module docstring says the tool never uses the network.
- `skills/es-init/SKILL.md`: change. Step 2 says "the local main branch (never `origin/...`)".
- `skills/es-code/SKILL.md`, `evals/run.py`, `evals/code-hidden-gap/scenario.md`: change. They expect `start` to switch to the spec's branch.
- `.es/project.md`: change. Its first practice says the tool never uses the network; the fetch is the only exception.
- `tests/test_es.py`: change. `Config` expects `BASE_BRANCH=origin/main` to be refused, and `test_branch_starts_from_local_base_not_origin` deletes its remote before `new spec`, which the fetch would now stop on.
- A base is remote when no local branch has its name and it starts with the name of a remote. Its local counterpart (`main` for `origin/main`) counts as the base branch for `verify`.
- By the user's decision, `new spec` starts the branch from `BASE_BRANCH` and nothing else: no question, no other source, and a base without the committed `.es/project.md` and `.es/config.env` stops the call.
- The fetch runs only when `new spec` creates a branch (`GIT=agent`) and the project has a remote: of the base's remote when the base is remote, else git's default. By the user's decision, a failed fetch stops the call with nothing created.
- By the user's decision, `start`, `verify` and `check` work on the current branch: with the spec not in the folder they tell the user to go to its branch or update with `git pull`, and stop. `backlog` reads only the folder.
- Other branches are read only so an ID is not repeated; a spec found on one is refused naming that branch.
- Errors keep the project's way: `Fail(message, fix)`, with git's text through `refused()`.
- `es-verify` keeps comparing with `BASE_BRANCH`, by the user's decision: on a branch born from another one, what is only there also counts as changed.
- The remote's default branch is read with `git symbolic-ref --short refs/remotes/origin/HEAD` (run here: `origin/main`).
- No proof run for what the agent does in `es-init` (no eval): C09 proves only the text that asks for it.
- Observed today: `config BASE_BRANCH=origin/main` exits 1 and writes nothing; `new spec` on `release/1.2` creates the branch from `main` without asking; with an unreachable remote it creates the branch anyway. The 126 tests pass.

## Acceptance criteria
- C01 [integration] `config BASE_BRANCH=origin/main` -> exit 0 and the value written; `-x`, a value with spaces and an empty one are still refused
- C02 [integration] base `origin/main`, the remote one commit ahead of what was fetched and local `main` with a commit not pushed; `new spec` on local `main` -> no question, the branch starts at the remote's newest commit, has no upstream, and local `main` does not move
- C03 [integration] `GIT=agent` with an unreachable remote, base `main` or `origin/main`; `new spec` -> exit 1 with git's error, no branch and no spec file; with `GIT=user` the spec is created and git is not touched
- C04 [integration] base `origin/main` and a spec that only the remote has; `new spec --id <its ID>` -> refused as already having a spec; `new spec` without `--id`, when that spec is `SPC-001` -> `SPC-002`
- C07 [integration] `new spec` on the branch of another delivery or on `release/1.2` -> no question, the branch starts from the base
- C08 [integration] base `origin/main` with local `main` behind it: `verify` on a delivery branch -> scope relative to `origin/main` listing only what the branch changed; on local `main` -> the whole project
- C09 [general] read `skills/es-init/SKILL.md` (proof: reading of step 2) -> it asks who handles git first; with `agent`, it takes the remote's default branch (`origin/<name>`) when it can detect it, without asking, and asks for the base only when it cannot; with `user`, it never asks for the base; nothing forbids `origin/...`
- C10 [integration] base `origin/main` and a spec that only the remote has, already fetched; `start <ID>` on `main` -> exit 1 saying to go to its branch or update with `git pull`, no branch created or switched

## Tasks
- T01 [improvement] (C01, C02, C04, C08): accept and resolve a remote base everywhere the base is read, with tests
- T02 [improvement] (C02, C03): fetch before the branch is created, stop when it fails, and update the network statements in the tool and in `.es/project.md`, with tests
- T03 [improvement] (C07): remove the question, `--from` and the start from the current branch, with tests
- T04 [no-code] (C09): rewrite how `es-init` settles git and the base branch
- T05 [improvement] (C10): `start`, `verify`, `check` and `backlog` stop searching and switching branches, with tests

## Waves
1. T01, T04
2. T02
3. T03
4. T05
