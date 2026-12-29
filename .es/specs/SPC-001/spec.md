# SPC-001 — Mechanical configuration in .es/config.env

## Objective
The values the tool reads to make decisions move from `.es/project.md` to `.es/config.env`, which only the tool reads, writes and validates. `project.md` keeps context, practices, commands and test requirements. The language of everything recorded in the project becomes one of those values.

## Context
User decisions:
- `config.env` holds only five keys, all required: `GIT` (`agent` or `user`), `BASE_BRANCH`, `VERIFY_ON_COMMIT` and `VERIFY_DOCS` (`yes` or `no`), and `ARTIFACT_LANGUAGE` (`en` or `pt-BR`: only English and Portuguese are served). A missing key or an invalid value is an error. Commands (test, build, lint, types, architecture) and minimum coverage stay in `project.md`, with no keys (this replaces the part of the request that moved them to `config.env`).
- `ARTIFACT_LANGUAGE` rules everything that stays in the project: `project.md`, backlog, spec, proofs, documentation, titles, branch names and commit messages. Section headings, key names, Conventional Commits types and the `PENDING` marker are always in English. The conversation follows the user's language and has no effect on the files. The tool gives the value in every step that writes something.
- es-init finds the value in what the project already has (documentation, code, commits) and asks only when that does not settle it. The texts that say to write in the user's language use this setting instead. In this project the value is `en`, and the language line in `.es/project.md` is removed, so the rule lives in one place.
- The agent neither opens nor edits the file: each step of the tool gives the values needed. It is versioned and holds no secret. No compatibility with the old format.
- In es-spec and es-code, change only what this requires. Validation in the same session: do not run `evals/` or `benchmarks/`.

New tool call: `config` shows the values; `config KEY=value...` writes them. The file has one `KEY=value` line per key; blank lines are ignored; anything else (unknown or repeated key, comment, line without `=`) is an error, which also keeps a secret from being stored under its own key. `BASE_BRANCH` cannot be empty, contain spaces, or start with `-` or `origin/`, and is required also with `GIT=user`.

Files:
- `skills/es-init/scripts/es.py`: `settings`, `setting`, `git_owner`, `git_is_agents`, `check_project`, `make_branch`, `check`, `check_before_commit`, `start`, `new_spec`, `new`, `context`, `make_commit`, `CALLS`. Errors follow `Fail` (file, line, message, fix).
- `skills/es-init/templates/project.md`: loses the `## Settings` section.
- `tests/test_es.py`: 51 tests pass today (`python3 -m unittest discover -s tests`); the test `PROJECT` uses the old format.
- `skills/es-init/SKILL.md`, `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`: mention `git: agent` / `git: user`; es-init says to write the options in `project.md` and "the rest in the user's language".
- `skills/es-init/texts/spec/base.md`: says "content in the user's language".
- `skills/es-init/texts/code/base.md`: mentions `verify-on-commit: yes`.
- `.es/project.md` of this repository and the five `evals/*/project/.es/`: old format.
- `benchmarks/docker/cell.py`: unchanged (the options there are a text answer to es-init).

The skills in use are the installed copy, with the old tool, which does not read the new format. After migrating this repository's `.es/`, the final commit of es-code must use `python3 skills/es-init/scripts/es.py`. The user reinstalls the skills afterwards.

Current behavior that must remain: the branch is created from the local base branch (or from the current one, when the base lacks the easy-spec files); with the user's git nothing is touched; `new spec` and `start` in a folder with neither `.es/project.md` nor `.es/config.env` work without git.

## Acceptance criteria
- C01 [unit] `config GIT=agent BASE_BRANCH=main VERIFY_ON_COMMIT=no VERIFY_DOCS=no ARTIFACT_LANGUAGE=en` without `.es/config.env` -> exit 0 and the created file has exactly those five lines, in that order
- C02 [unit] `config VERIFY_DOCS=yes` with a valid file -> exit 0, only that line changes; `config` without arguments prints the five lines
- C03 [unit] `config` with an invalid value (such as `ARTIFACT_LANGUAGE=English` or `ARTIFACT_LANGUAGE=es`), an unknown key or an argument without `=`, or one that would leave a key missing -> exit 1 naming the key and what is accepted; the file is neither created nor changed
- C04 [unit] `check .es/config.env` with a missing key, invalid value, unknown or repeated key, or a line that is not `KEY=value` -> exit 1 with file, line and fix for each problem; with the five valid, exit 0
- C05 [unit] `new spec`, `new backlog`, `start` or `commit` with `.es/project.md` and no `.es/config.env`, even with the old `## Settings` section -> exit 1 saying to run es-init; nothing is created or committed
- C06 [unit] `new spec`, `new backlog`, `start` or `commit` with an invalid `.es/config.env` -> exit 1 with the problem; nothing is created or committed
- C07 [unit] with a valid file: `new spec` -> the output includes `GIT=<value>` and `ARTIFACT_LANGUAGE=<value>`; `start` -> the five `KEY=value` lines; `spec`, `new project`, `new backlog` and `commit` -> `ARTIFACT_LANGUAGE=<value>`
- C08 [unit] `new spec` with `GIT=agent` and `BASE_BRANCH=trunk` -> the branch starts from `trunk`; if `trunk` lacks committed `.es/project.md` and `.es/config.env`, it starts from the current one; with `GIT=user` git is not touched
- C09 [unit] `commit` including an invalid `.es/config.env` -> exit 1, nothing is committed; with a valid file, it is committed
- C10 [unit] `new project` -> template without `## Settings`; `check .es/project.md` filled with only Context, Practices, Checks and Test requirements -> exit 0
- C11 [command] `grep -rnE "git: (agent|user)|verify-on-commit|verify-docs|base-branch|## Settings" skills evals/*/project` -> no output (exit 1)
- C12 [general] es-init, es-spec and es-code flow in a temporary project, using only the calls written in the three `SKILL.md` (proof: run in this session with the repository's tool) -> all pass, without opening or editing `config.env`; the three `SKILL.md` say it is read and written only by the tool, and es-init's says it is versioned, holds no secret, and goes in the commit
- C13 [command] `check .es/config.env` and `check .es/project.md` in this repository, with the repository's tool -> exit 0, `config` prints `GIT=agent`, `BASE_BRANCH=main`, `VERIFY_ON_COMMIT=no`, `VERIFY_DOCS=yes`, `ARTIFACT_LANGUAGE=en`, and `.es/project.md` has no line about the language of artifacts
- C14 [command] the same `check` calls in each `evals/*/project` -> exit 0, with the values each `project.md` had and `ARTIFACT_LANGUAGE=en`
- C15 [command] `python3 -m unittest discover -s tests` -> all pass
- C16 [unit] `new project` without a valid `.es/config.env` -> exit 1 saying to write it with `config`; no file is created
- C17 [command] `grep -rniE "user's language" skills` -> no output (exit 1)
- C18 [general] the texts of es-init, es-spec and es-code say to write every artifact, title and commit message in `ARTIFACT_LANGUAGE`, whatever the language of the conversation (proof: in this session, the three skills run in a temporary project set to `pt-BR` while the conversation is in another language than the files would suggest, and the reverse with `en`) -> `project.md`, spec, proofs, branch name and commit messages are in the configured language, with headings and key names in English
- C19 [general] es-init decides the language from documentation, code and commits (proof: in this session, on a temporary project written in Portuguese, one written in English and one with no signal) -> `pt-BR` and `en` without asking; with no signal or conflicting ones, it asks

## Tasks
- T01 [improvement] (C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, C15, C16): `config.env` in the tool, project template and tests
- T02 [no-code] (C11, C12, C17, C18, C19): `SKILL.md` of the three skills, `texts/spec/base.md` and `texts/code/base.md`
- T03 [no-code] (C11, C13, C14): migrate this repository's `.es/`, removing the language line from `project.md`, and the evals' ones

## Waves
1. T01
2. T02, T03
