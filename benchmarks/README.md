# Benchmark

easy-spec with Claude Code, Codex and Antigravity, compared with SDD Lite, Spec Kit and OpenSpec,
with the scenarios, hidden tests, models and limits of the 2026-12-28 measurement in
[sdlc-lite](https://github.com/paulobezerra/sdlc-lite) (branch `feature/014-end-to-end-measurement`).
Only easy-spec runs here; the other three flows' numbers are in `reference-2026-12-28.json`.

## Run

A full measurement is 9 runs (3 scenarios, 3 CLIs) and spends tokens: run it only when you mean to.

```sh
python3 benchmarks/run.py <label>       # measures; results in ~/.cache/easy-spec-bench/runs/<label>/
python3 benchmarks/report.py <label>    # prints the report; uses no model
```

It needs:
- the `sdd-bench:014` image, built in sdlc-lite;
- the logins in `~/.cache/sdd-lite-bench/{claude,codex,agy}-login/`.

One cell is `<scenario>:<flow>:<cli>`, for example `run.py <label> planted-defect:easy-spec:codex`.
A label never overwrites an earlier run of the same cell.

The model of each CLI is in `config.json`.

## Flows

A clean session per step:
- `easy-spec`: es-init (with the settings in the request), es-spec, es-code, then es-verify when
  es-code ended normally.
- `plan-mode` (Claude only, run it by naming the cell): the request in plan mode, then the approval
  of the plan in the same session.

es-init, es-spec and es-code share 600 s. es-verify has its own 300 s. In `plan-mode`, a step that
ends without what it is for gets one fixed reply, at most twice; easy-spec gets none, as the flows
it is compared with got none.

The cells of one scenario run together, the scenarios one after another, from the cheapest. If a CLI
uses no tokens in the first scenario, the others are not started.

## With and without es-verify

The same 9 runs give two rows each. Without es-verify (comparable with the other flows), the
workspace is judged as es-code left it. With es-verify, its time, tokens and changes are added.
Each `result.json` holds the first at the top level and the second under `with_verify`.
