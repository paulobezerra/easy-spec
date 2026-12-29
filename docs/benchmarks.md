# benchmarks

Specs: EAS-003
Files: benchmarks/, tests/test_benchmarks.py

## Purpose
For whoever maintains easy-spec: measures it with Claude Code, Codex and Antigravity and compares it with SDD Lite, Spec Kit and OpenSpec, on the scenarios, hidden tests, models and limits of the 2026-12-28 measurement made in sdlc-lite.

## Behavior

### Running
`python3 benchmarks/run.py <label> [<scenario>:<flow>:<cli> ...]`

It spends tokens. With no cell named it runs nine: scenarios `planted-defect`, `improvement` and `new-application`, each with `claude`, `codex` and `agy`, flow `easy-spec`. The flow `plan-mode` (Claude only) runs when the cell is named. The model of each CLI is in `benchmarks/config.json`.

It needs Docker, the `sdd-bench:014` image built in the sdlc-lite repository and the logins in `~/.cache/sdd-lite-bench/{claude,codex,agy}-login/`. The dashboard application is cloned once from a public repository at a fixed commit.

The cells of one scenario run together, the scenarios one after another, from the cheapest. If a CLI uses no tokens in the first scenario, the others are not started.

### A cell
- One container, whose only way out is a proxy that reaches the CLI's service.
- A clean session per step. `easy-spec`: es-init, es-spec, es-code, then es-verify when es-code ended normally. `plan-mode`: the plan, then its approval in the same session.
- The steps before es-verify share 600 s; es-verify has its own 300 s.
- In `plan-mode`, a step that ends without its result gets one fixed reply, at most twice; `easy-spec` gets none.
- The delivery is judged by hidden tests in a clean copy with no network.

### Results
Each cell goes to `~/.cache/easy-spec-bench/runs/<label>/<scenario>-<flow>-<cli>/`, with `result.json` and the logs; an existing cell is never overwritten. `result.json` holds the state without es-verify (as es-code left the workspace) and, under `with_verify`, the state with it. A line per cell shows both.

`python3 benchmarks/report.py <label>` prints, without any model, the `easy-spec` cells of the label beside the 2026-12-28 runs of the other three flows (kept in `reference-2026-12-28.json`): the conditions that differ, what was not measured, and the tables of runs and of paired ratios, without and with es-verify. When a step that ran logged no token total (a Codex step cut at a limit), the run's tokens are marked `(partial)` and left out of the token pairs; its seconds and tests still count.

`python3 benchmarks/profile.py <label> [<cell> ...]` shows where turns and tokens went, using only the saved logs. It reads Claude Code logs only: a Codex or Antigravity cell is named as not read. Rounds are written up in `benchmarks/reports/`.

### Simulated run
`--fake benchmarks/fake` replaces the three CLIs, with no network, model or tokens; only then can the limits be lowered, with `--limit` and `--verify-limit`. `BENCH_DRY=1 python3 -m unittest tests.test_benchmarks` runs these (Docker, minutes); the project checks skip them.

## Limits
- A simulated run does not show that the saved logins still work, that each CLI follows the skills, or that the CLIs still write the log formats the fakes imitate.
