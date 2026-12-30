# SPC-004 — Accept a remote base branch

## Objective
Let `BASE_BRANCH` be a remote-tracking branch such as `origin/main`, fetch before a delivery branch is created, and ask where the branch starts when the current one is neither the base nor another delivery's.

## Context
- `skills/es-init/scripts/es.py`: change. `valid()` and `accepted()` refuse `origin/`; `make_branch()` chooses the start; `new_spec()` allocates the ID and checks for an existing spec before it, so the fetch comes first; `find_branch()`, `used_ids()`, `specs_in()` and `changed_from()` read the base as a local branch (`refs/heads/`); `verify()` compares the current branch with the base by name; `CALLS` and `run()` gain `--from`; the module docstring says the tool never uses the network.
- `skills/es-init/SKILL.md`: change. Step 2 says "the local main branch (never `origin/...`)".
- `.es/project.md`: change. Its first practice says the tool never uses the network; the fetch is the only exception.
- `tests/test_es.py`: change. `Config` expects `BASE_BRANCH=origin/main` to be refused, and `test_branch_starts_from_local_base_not_origin` deletes its remote before `new spec`, which the fetch would now stop on.
- A base is remote when no local branch has its name and it starts with the name of a remote. Its local counterpart (`main` for `origin/main`) counts as the base branch for the question, for `find_branch()` and for `verify`.
- A delivery branch is one named after a spec, as `named_branches()` matches it. A detached HEAD is not asked about: it starts from the base.
- The fetch runs only when `new spec` creates a branch (`GIT=agent`) and the project has a remote: of the base's remote when the base is remote, else git's default. By the user's decision, a failed fetch stops the call with nothing created.
- The question is asked only when both branches have `.es/project.md` and `.es/config.env` committed; otherwise the one that has them is used, as today.
- Errors keep the project's way: `Fail(message, fix)`, with git's text through `refused()`; the message of the question itself tells the agent to ask the user and rerun with `--from`, so `es-spec/SKILL.md` does not change.
- A spec that only a remote base has is started from the base as last fetched (`start` does not fetch), on a branch named after its folder, with the prefix of its first task type.
- While a remote base does not have the `.es` files (the setup commit not pushed) and its local counterpart does, the counterpart is the base for `new spec`.
- `es-verify` keeps comparing with `BASE_BRANCH`, by the user's decision: on a branch born from `release/1.2`, what is only in the release also counts as changed.
- The remote's default branch is read with `git symbolic-ref --short refs/remotes/origin/HEAD` (run here: `origin/main`).
- No proof run for what the agent does in `es-init` (no eval): C09 proves only the text that asks for it.
- Observed today: `config BASE_BRANCH=origin/main` exits 1 and writes nothing; `new spec` on `release/1.2` creates the branch from `main` without asking; with an unreachable remote it creates the branch anyway. The 126 tests pass.

## Acceptance criteria
- C01 [integration] `config BASE_BRANCH=origin/main` -> exit 0 and the value written; `-x`, a value with spaces and an empty one are still refused
- C02 [integration] base `origin/main`, the remote one commit ahead of what was fetched and local `main` with a commit not pushed; `new spec` on local `main` -> no question, the branch starts at the remote's newest commit, has no upstream, and local `main` does not move
- C03 [integration] `GIT=agent` with an unreachable remote, base `main` or `origin/main`; `new spec` -> exit 1 with git's error, no branch and no spec file; with `GIT=user` the spec is created and git is not touched
- C04 [integration] base `origin/main` and a spec that only the remote has; `new spec --id <its ID>` -> refused as already having a spec; `new spec` without `--id`, when that spec is `SPC-001` -> `SPC-002`
- C05 [integration] `new spec` on `release/1.2`, which has the `.es` files as the base does -> exit 1, the message says to ask the user whether the branch starts from `main` or `release/1.2` and to rerun with `--from`; no branch and no spec file
- C06 [integration] the call of C05 with `--from release/1.2` or `--from main` -> the branch starts at that branch; `--from` any third branch -> exit 1 naming the two accepted, nothing created
- C07 [integration] `new spec` on the branch of another delivery -> no question, the branch starts from the base, as today
- C08 [integration] base `origin/main` with local `main` behind it: `verify` on a delivery branch -> scope relative to `origin/main` listing only what the branch changed; on local `main` -> the whole project; `start <ID>` of a spec that is on local `main` and other branches, none named after it -> resolves to `main`, as today
- C09 [general] read `skills/es-init/SKILL.md` (proof: reading of step 2) -> it asks who handles git first; with `agent`, it takes the remote's default branch (`origin/<name>`) when it can detect it, without asking, and asks for the base only when it cannot; with `user`, it never asks for the base; nothing forbids `origin/...`
- C10 [integration] base `origin/main`, a `[bug]` spec that only the remote has, already fetched, and local `main` behind it; `start <ID>` on `main` -> the branch `bugfix/<folder>` is created from `origin/main`, with no upstream, and local `main` does not move
- C11 [integration] base `origin/main` without the `.es` files and local `main` with them committed and not pushed; `new spec` on the branch of another delivery -> the branch starts from `main`, not from the current branch, and the message says `origin/main` does not have them

## Tasks
- T01 [improvement] (C01, C02, C04, C08): accept and resolve a remote base everywhere the base is read, with tests
- T02 [improvement] (C02, C03): fetch before the branch is created, stop when it fails, and update the network statements in the tool and in `.es/project.md`, with tests
- T03 [improvement] (C05, C06, C07): stop to ask on a branch that is neither the base nor a delivery's, and add `--from`, with tests
- T04 [no-code] (C09): rewrite how `es-init` settles git and the base branch
- T05 [bug] (C10): `start` finds a spec that only the remote base has, with a test
- T06 [bug] (C11): start from the local counterpart while the remote base lacks the `.es` files, with a test

## Waves
1. T01, T04
2. T02
3. T03
4. T05
5. T06
