# BAS-001 — Restate the four values with clearer questions

## Objective
Three of the four easy-spec values get clearer questions, and es-code receives Efficient and Effective to judge its proofs, so that a proof that covers only part of its criterion is not delivered as done.

## Context
The questions, verbatim and in this order (the second is today's):
- Efficient: does it solve the proposed problem?
- Effective: does it match the initial need?
- Agile: is it among the fastest ways to do it?
- Economical: is its cost to make and to maintain among the best cost-benefit ratios?

User decisions (backlog BAS-001, changed on 2026-12-31):
- es-spec and es-verify: minimal change, only the questions, where they are today. No single text, new file or change in the tool.
- README, site and documents follow, also only in these questions.
- es-code receives Efficient and Effective only, and only to judge its proofs before delivering: when a proof covers only part of its criterion, it must try to prove the missing part before delivering, within the proof rules es-code already has: the type and method of the spec, nothing that contradicts the criterion, no hack, workaround or weaker substitute. Only when that attempt cannot prove it, it records the criterion as `PENDING`, never as proven. They do not reopen the solution or the spec. Agile and Economical stay out, so that no bias takes it away from the spec. This replaces the part of EAS-006 (and its C03) that kept every value name out of the es-code texts.
- The existing evals, as they are, confirm that nothing broke. No scenario is added.

Decision taken: the es-code rule goes in `texts/code/base.md`, beside the rule on what a proof covers, with the two questions worded as above. `docs/es-code.md` is left to es-verify.

Without a proof run: the effect of the es-code rule on the agent, that is, completing a proof that covers only part of its criterion. Only the delivered text is proven.

Current behavior, observed on 2026-12-31: `spec <type>` for the six types and `verify` print the four old questions once each; `code unit general cleanup` prints none of the four names.

Files:
- `skills/es-init/texts/spec/base.md`, `skills/es-init/texts/verify/base.md`: hold the questions.
- `skills/es-init/texts/code/base.md`: printed to es-code by `start` and `code`.
- `README.md` (section Values), `site/index.html` (section `values`), `docs/es-spec.md` (section Values): carry the questions.
- `evals/scenarios/spec-*.py`, `code-*.py`, `verify-*.py`: run as they are.

Viability: `claude -p "Answer only: ok" --model claude-haiku-5-5 --setting-sources project --strict-mcp-config` answered on 2026-12-31, so the evals can run with the cheap model of `evals/config.json`.

## Acceptance criteria
- C01 [command] `python3 skills/es-init/scripts/es.py spec <type>` for each of new, improvement, bug, refactor, no-code and general, and `python3 skills/es-init/scripts/es.py verify` -> each output holds the four questions above, verbatim, and none of the three old ones; `git diff main -- skills/es-init/texts/spec/base.md skills/es-init/texts/verify/base.md` -> only the lines of Efficient, Agile and Economical change
- C02 [command] search `README.md`, `site/index.html` and `docs/` for the three old questions and the three new ones -> no old one; README, site and `docs/es-spec.md` each hold the new ones, and no other text in them changes
- C03 [command] `python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup` -> the output holds Efficient and Effective with their questions, once, and neither Agile nor Economical; it says they are used only to judge each proof before delivering, that when a proof covers only part of its criterion the missing part must be tried before delivering, within the proof rules (the spec's type and method, nothing against the criterion, no hack, workaround or weaker substitute), that only when that attempt cannot prove it the criterion is recorded `PENDING`, never as proven, and that they do not reopen the solution or the spec
- C04 [prompt-eval] `python3 evals/run.py es-spec es-code es-verify`, with the new texts and the cheap model, one run per scenario; after a failure only what failed is run again -> every scenario passes

## Tasks
- T01 [no-code] (C01): replace the three questions in the spec and verify texts
- T02 [no-code] (C02): replace the three questions in README, site and `docs/es-spec.md`
- T03 [no-code] (C03): give es-code the two values to judge its proofs
- T04 [general] (C04): run the es-spec, es-code and es-verify scenarios

## Waves
1. T01, T02, T03
2. T04
