# agentcli

Specs: BAS-003

## Purpose
For whoever runs coding agents from Python in this repository (evals and benchmark): one library that calls Claude Code, Codex and Antigravity and reads what they did. It uses only the standard library and nothing else of the repository, so the folder can be copied and used on its own.

## Behavior

### A call
`agentcli.call(cli, prompt, model, permission, ...)` runs one request and returns `status`, `answer`, `questions`, `actions` and `error`. Optional arguments give the working folder, the time limit (180 s), the effort, whether to continue the last session of the folder (Claude Code only; the others start a new session), the environment and a home folder of its own.

| Status | Meaning |
|---|---|
| `finished` | The CLI ended normally, also when its answer is a question |
| `usage limit` | It failed with a usage limit message listed in its entry |
| `error` | It failed in any other way, or could not be started; `error` holds the original message |
| `cut off` | It passed the time limit; it and the processes it opened were killed |

Antigravity has no documented limit message, so its limit comes back as `error`.

The evals and the benchmark do not use `call`: they build the command, run it and read the log with the library's separate functions (see `evals.md` and `benchmarks.md`).

### Configuration
`agentcli/config.json` has one entry per CLI (`claude`, `codex`, `agy`): the command, its permissions, the usage limit messages, the folder where it looks for skills, the character that calls a skill, how to read its output and, when they hold what the output does not, its session files. Under `absent` are the readings that cannot exist there. A new CLI is a new entry. The model is not in the entry: whoever calls gives it.

| Permission | Used by | Claude | Codex | Antigravity |
|---|---|---|---|---|
| `eval` | evals | yes | yes | yes |
| `full` | benchmark, without web search on Claude and Codex | yes | yes | yes |
| `plan` | benchmark's plan mode | yes | no | no |

## Files
- agentcli/
- tests/test_agentcli.py
