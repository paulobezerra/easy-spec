# Backlog: easy-spec

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### EAS-006 — easy-spec values in the context of es-spec and es-verify

es-spec and es-verify carry the easy-spec values in their context. They are a measure, not a sieve.

First, is it right?
- Efficient: does it solve the problem?
- Effective: does it match the initial need?

Only then, what does it cost?
- Agile: is there a faster way?
- Economical: is it more than needed?

The agent uses them to think, silently. It does not invent alternatives to compare, does not list discarded options and does not write a value analysis anywhere.

Rules:
- In es-spec, when one solution stands out, it goes on with it, without mentioning the others. This is the normal case.
- In es-spec, when only one solution works, even if slow or expensive, it goes on with it. It warns about the cost only if the cost can change the user's decision.
- In es-spec, it asks only when two right solutions lead to different results for the user and nothing in the request or the project says which one the user prefers.
- es-verify reports only a problem that someone would meet in real use. A case that is possible but that nobody would live through is not reported.

Limits: The values stay out of es-code, which decides nothing beyond the spec.

### EAS-003 — Benchmark with three tools and models

Today the benchmark runs only with Claude Haiku. It compares Codex and Antigravity again as well, as in the measurement of 28/12, which is in sdlc-lite, on the branch `feature/014-end-to-end-measurement`, with the models `claude-haiku-5-5`, `gpt-6-luna` and `gemini-4-hydrogen-medium`.

Rules:
- The models live in a benchmark configuration, not written in the code or in a project rule.
- It measures the complete flow, es-verify included.
- The delivery is to leave it ready and say how many runs it takes.
- A run cut by time does not crash the eval and benchmark runners. When the time limit stops a run in the middle of a JSON line of the transcript, reading it raises an exception (`evals/run.py:71`, `benchmarks/docker/cell.py:103`): in an eval, `answer.md` and `checks.txt` are not written; in the benchmark, the cell is not recorded. The incomplete line must be ignored.
- `benchmarks/docker/cell.py` still answers es-init with `verify-on-commit`, an option that no longer exists.
Limits: It runs only when the user orders it.

### EAS-004 — README, site and license

A README, a public page and a license for the project.

Rules: The README says what the project is, how to install the set, the flow from backlog to verify and the benchmark numbers. The public page is `site/index.html`, following the example of the sdlc-lite one, published by GitHub Actions.
Limits: `docs/` is left to es-verify.
Depends on: EAS-003
Missing: Which license; not chosen yet.

### EAS-005 — Proof of concept: texts joined by the tool or opened by the agent

A proof of concept that compares two ways of delivering the texts to the agent:

- Current: the tool picks the texts by the spec's types and joins them.
- Alternative: the same texts in separate files in the skill, and the agent opens the ones `SKILL.md` indicates for each type.

It measures, in this order: whether the agent opened the right files; whether it followed the rules; hidden tests and criteria without proof; and last, turns, tokens and time.

Rules: Only the delivery of the texts differs: ID, branch, commit and check stay in the tool in both. One model only, starting with one run per scenario and version. If the two tie, the tool loses the mechanism that picks and joins the texts.
Limits: The alternative exists only in the benchmark, in Docker, outside the published skills. It runs only when the user orders it.
Depends on: EAS-003
Missing: Which model; not chosen yet.
