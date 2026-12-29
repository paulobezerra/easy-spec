# Benchmark

easy-spec against Claude Code's plan mode, with the scenarios, hidden tests, model and limits of
the 2026-12-28 measurement in [sdlc-lite](https://github.com/paulobezerra/sdlc-lite) (branch
`feature/014-end-to-end-measurement`), whose OpenSpec and Spec Kit results are reused.

It needs the `sdd-bench:014` image built there and a Claude login in
`~/.cache/sdd-lite-bench/claude-login/`. A run spends tokens: `python3 run.py <label>`.

Flows, a clean session per step:
- `easy-spec`: es-init (with the settings in the request), es-spec, es-code.
- `plan-mode`: the request in plan mode, then the approval of the plan in the same session.

A step that ends without what it is for gets one fixed reply, at most twice, and each counts as a
user message. A cell is cut at 600 s.
