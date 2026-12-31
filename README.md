# easy-spec

Spec-driven development skills for coding agents: a short spec with testable acceptance criteria, then code with a proof recorded for each one.

They work in any coding agent that reads skills (`SKILL.md`) and runs commands in a terminal.

[Project page](https://paulobezerra.github.io/easy-spec/) · [MIT license](LICENSE)

## Install

Run in your project's folder, in a terminal. You need Node.js (for `npx`), Python 3 and Git.

```sh
npx skills add paulobezerra/easy-spec --skill '*'
```

The installer asks which agents, project or global, symlink or copy, and for a final confirmation, whose default can be No.

To choose the agent directly, add `--agent <name>`, with a name from the [installer's list of agents](https://github.com/vercel-labs/skills/blob/main/docs/agents.md#supported-agents).

Keep the whole set: the skills do not work one by one.

## Flow

How you call a skill depends on the agent: in general `/es-spec`; in some, such as Codex, `$es-spec`.

| Step | You call | You get |
|---|---|---|
| 1 | `es-init` | The project set up: `.es/project.md` and `.es/config.env` |
| 2 (optional) | `es-backlog <source>` | Backlog items in `.es/backlog/`, from a file, pasted text or something read through MCP |
| 3 | `es-spec <item ID or request>` | A spec with acceptance criteria and tasks in `.es/specs/`. Open doubts are asked first |
| 4 | `es-code <ID>` | The implementation and a `proofs.md`: each criterion has its proof or stays `PENDING` |
| 5 (optional) | `es-verify <ID>` | The problems found and, if you chose documentation in `es-init`, the current behavior in `docs/` |

## When to use what

- **Small delivery:** run `es-spec` and `es-code` in the same session.
- **Large delivery:** run them in separate sessions.

## Git

In `es-init` you choose who handles Git:

- **The agent:** it creates branches and commits. It never pushes or opens a pull request.
- **You:** nothing in Git is touched.

**Protected default branch?** Update it, create a new branch from it and run `es-verify all` there. With documentation turned on, the documents go in by pull request.

## Values

First, is it right? **Efficient:** does it solve the proposed problem? **Effective:** does it match the initial need?

Only then, what does it cost? **Agile:** is it among the fastest ways to do it? **Economical:** is its cost to make and to maintain among the best cost-benefit ratios?

## Benchmark

Sum of 3 scenarios, each run with 3 agent CLIs: 9 runs per flow.

| Flow | Tests passed | Tokens (M) | New tokens (k) | Time | Runs that committed the code |
|---|---|---|---|---|---|
| easy-spec | 82/87 | 8.1 | 816 | 32 min 24 s | 9 of 9 |
| easy-spec with es-verify | 82/87 | 9.7 | 1,077 | 37 min 3 s | 9 of 9 |
| OpenSpec | 82/87 | 11.4 | 1,149 | 35 min 55 s | 2 of 9 |
| Spec Kit | 87/87 | 13.7 | 1,808 | 51 min 56 s | 0 of 9 |

easy-spec used fewer tokens and less time than Spec Kit, with or without es-verify. Against OpenSpec, without es-verify it took about the same time with fewer new tokens; with es-verify the two are a tie.

**Spec Kit passed every test. easy-spec failed 5, all in the new application built with Codex.**

<sub>One run per cell (one scenario with one CLI). OpenSpec and Spec Kit were measured on 2026-12-28; easy-spec on 2026-12-29. easy-spec was tuned on these same scenarios; the others were not. Models: claude-haiku-5-5 (Claude Code), gpt-6-luna (Codex) and gemini-4-hydrogen-medium (Antigravity). New tokens leave out what was read from cache. [Full report](benchmarks/reports/2026-12-29-final-1.md).</sub>

## License

[MIT](LICENSE)
