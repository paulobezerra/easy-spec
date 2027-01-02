# es-init

Specs: SPC-001, SPC-004, SPC-006

## Purpose
For whoever sets up easy-spec in a project: `es-init` writes `.es/project.md`, which the agents read, and `.es/config.env`, the values the tool decides by.

## Behavior

### Installation
`npx skills add paulobezerra/easy-spec --skill '*'`, in a terminal, in any coding agent that reads skills (`SKILL.md`) and runs commands in a terminal. The whole set is needed: the only copy of the tool is in `es-init`. The installer asks which agents, project or global, symlink or copy, and for a final confirmation; `--agent <name>` picks the agent directly, with a name from the [installer's list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md#supported-agents). It needs Node.js (for `npx`), Python 3 and Git.

### Setup
The agent finds in the project what it is and which commands it has, asks only what the project does not settle, writes both files, commits them and says where each item came from. It settles who handles git before the base branch: with `GIT=agent` it takes the remote's default branch (`origin/<name>`) and asks only when it cannot detect it; with `GIT=user` it never asks. The other skills offer to run it when the project is not set up. A question tool that gives back no answer (empty, skipped or only accepted, as with no screen) leaves the question open: the agent writes it in its final answer, chooses nothing and ends its turn.

### Configuration
`.es/config.env` is versioned, holds no secret and has one `KEY=value` line per key. Blank lines are ignored.

| Key | Values | Decides |
|---|---|---|
| `GIT` | `agent`, `user` | Whether the tool creates branches and commits |
| `BASE_BRANCH` | A local or remote branch name (`main`, `origin/main`), without spaces, not starting with `-` | Where branches start and what `es-verify` compares with, only with `GIT=agent` |
| `VERIFY_DOCS` | `yes`, `no` | Whether `es-verify` writes documents (see `es-verify.md`) |
| `ARTIFACT_LANGUAGE` | `en`, `pt-BR` | Language of everything recorded in the project |

- All four keys are required. A missing or unknown key, a repeated one, an invalid value or any other line is an error that stops the steps that use the values.
- `config` shows the values; `config KEY=value...` writes them, and writes nothing unless all four end up valid. Writing over a broken file rewrites it with the four keys only.
- `check .es/config.env` reports each problem with its line and fix.
- Agents never open or edit the file: the steps of the tool give the values.

Section headings, key names, Conventional Commits types and `PENDING` are in English whatever the language.

### Project file
`new project` creates `.es/project.md` from a template, only with a valid `config.env`, and never over an existing file. Its sections, all required, are Context, Practices, Checks and Test requirements.

## Files
- README.md
- skills/es-init/scripts/common.py
- skills/es-init/scripts/configuration.py
- skills/es-init/scripts/es.py
- skills/es-init/scripts/markdown.py
- skills/es-init/SKILL.md
- skills/es-init/templates/project.md
- skills/es-init/texts/help/questions.md
- tests/test_es.py
