# easy-spec

Spec-driven development skills for coding agents: a short spec with testable acceptance criteria, then code with a proof recorded for each one.

[Project page](https://paulobezerra.github.io/easy-spec/) · [MIT license](LICENSE)

## Install

Run in your project's folder. You need Node.js (for `npx`), Python 3 and Git.

Claude Code:

```sh
npx skills add paulobezerra/easy-spec --skill '*' --agent claude-code
```

Codex:

```sh
npx skills add paulobezerra/easy-spec --skill '*' --agent codex
```

Antigravity:

```sh
npx skills add paulobezerra/easy-spec --skill '*' --agent antigravity
```

Keep the whole set: the skills do not work one by one.

## Flow

Call a skill with `/` in Claude Code and Antigravity (`/es-spec`), and with `$` in Codex (`$es-spec`).

| Step | You call | You get |
|---|---|---|
| 1 | `es-init` | The project set up: `.es/project.md` and `.es/config.env` |
| 2 (optional) | `es-backlog <source>` | Backlog items in `.es/backlog/`, from a file, pasted text or something read through MCP |
| 3 | `es-spec <item ID or request>` | A spec with acceptance criteria and tasks in `.es/specs/`. Open doubts are asked first |
| 4 | `es-code <ID>` | The implementation and a `proofs.md`: each criterion has its proof or stays `PENDING` |
| 5 | `es-verify <ID>` | The problems found and, if you chose documentation in `es-init`, the current behavior in `docs/` |

## When to use what

- **Small delivery:** run `es-spec` and `es-code` in the same session.
- **Large delivery:** run them in separate sessions.

## Git

In `es-init` you choose who handles Git:

- **The agent:** it creates branches and commits. It never pushes or opens a pull request.
- **You:** nothing in Git is touched.

**Protected default branch?** Update it, create a new branch from it and run `es-verify all` there. With documentation turned on, the documents go in by pull request.

## Values

First, is it right? **Efficient:** does it solve the problem? **Effective:** does it match the initial need?

Only then, what does it cost? **Agile:** is there a faster way? **Economical:** is it more than needed?

## License

[MIT](LICENSE)
