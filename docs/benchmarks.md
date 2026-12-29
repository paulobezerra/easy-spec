# benchmarks

Files: benchmarks/.gitignore, benchmarks/README.md, benchmarks/dashboard/overlay/app/dashboard/statements/page.tsx, benchmarks/dashboard/overlay/app/lib/statements-data.ts, benchmarks/dashboard/overlay/app/lib/statements.test.mjs, benchmarks/dashboard/overlay/app/lib/statements.ts, benchmarks/dashboard/overlay/scripts/seed.mjs, benchmarks/dashboard/prepare.py, benchmarks/docker/cell.py, benchmarks/docker/judge.py, benchmarks/docker/proxy.py, benchmarks/docker/start-db.sh, benchmarks/metrics.py, benchmarks/profile.py, benchmarks/reports/2026-12-29-profile.md, benchmarks/reports/2026-12-29-v2.md, benchmarks/reports/2026-12-29-v3.md, benchmarks/reports/2026-12-29-v4.md, benchmarks/reports/2026-12-29-v5.md, benchmarks/reports/2026-12-29-v6.md, benchmarks/reports/2026-12-29.md, benchmarks/run.py, benchmarks/scenarios.py, benchmarks/scenarios/improvement/hidden.cjs, benchmarks/scenarios/improvement/request.md, benchmarks/scenarios/lib/dashboard.cjs, benchmarks/scenarios/lib/judge.cjs, benchmarks/scenarios/new-application/hidden.cjs, benchmarks/scenarios/new-application/request.md, benchmarks/scenarios/new-application/skeleton/.gitignore, benchmarks/scenarios/new-application/skeleton/package.json, benchmarks/scenarios/planted-defect/defect.json, benchmarks/scenarios/planted-defect/hidden.cjs, benchmarks/scenarios/planted-defect/request.md

## Purpose
For whoever maintains easy-spec: compares it with Claude Code's plan mode on the same requests, hidden tests, model and limits.

## Behavior

### Running
`python3 benchmarks/run.py <label> [<scenario>:<flow> ...]`

It spends tokens. With no cell named it runs the six: scenarios `new-application`, `planted-defect` and `improvement`, flows `easy-spec` (es-init, es-spec, es-code, a clean session each) and `plan-mode`.

It needs Docker, the `sdd-bench:014` image built in the sdlc-lite repository and a Claude login in `~/.cache/sdd-lite-bench/claude-login/`. The dashboard application is cloned once from a public repository at a fixed commit. `--fake <dir>` uses a `claude` executable from that folder with no network and no model.

### A cell
- One container, whose only way out is a proxy that reaches the model's service. The first cell runs alone; if it used no tokens, the others are not started.
- A step that does not deliver gets one fixed reply, at most twice. The cell is cut at 600 s.
- The delivery is judged by hidden tests in a clean copy with no network.

### Results
Each cell goes to `~/.cache/easy-spec-bench/runs/<label>/<scenario>-<flow>/`, with `result.json` and the logs; an existing cell is never overwritten. A line per cell shows tokens, seconds, messages, tests passed and whether all was committed.

`python3 benchmarks/profile.py <label> [<cell> ...]` shows where turns and tokens went, using only the saved logs. Rounds are written up in `benchmarks/reports/`.
