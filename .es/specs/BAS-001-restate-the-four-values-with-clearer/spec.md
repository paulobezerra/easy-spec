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
- The proof of the es-code rule needs a case where today's text delivers an incomplete proof and the new one does not.

Decision taken: the es-code rule goes in `texts/code/base.md`, beside the rule on what a proof covers, with the two questions worded as above. `docs/es-code.md` is left to es-verify.

The case: es-verify found on 2026-12-29 that the proof of SPC-001 C04 did not cover a missing key. Reproduced on 2026-12-31 with today's skills, claude-haiku-5-5, 6 runs of `/es-code` on a small command line tool that keeps `app.env` (five keys with accepted values), with a spec whose criteria are those of SPC-001 C01 to C04 adapted to it, C04 being: `check` with a missing key, invalid value, unknown or repeated key, or a line that is not `KEY=value` -> exit 1 with file, line and fix for each problem; with the five valid, exit 0. All 6 runs delivered C04 as proven; in 3 of them no test had a file with two or more problems, so "for each problem" had no proof. In one of the 6 no test asserted the fix.

Current behavior, observed on 2026-12-31: `spec <type>` for the six types and `verify` print the four old questions once each; `code unit general cleanup` prints none of the four names.

Files:
- `skills/es-init/texts/spec/base.md`, `skills/es-init/texts/verify/base.md`: hold the questions.
- `skills/es-init/texts/code/base.md`: printed to es-code by `start` and `code`.
- `README.md` (section Values), `site/index.html` (section `values`), `docs/es-spec.md` (section Values): carry the questions.
- `evals/scenarios/code-partial-proof.py`: new, the case above; `evals/scenarios/code-full-proof.py` shows the form of a scenario that judges proofs.
- `evals/scenarios/spec-*.py`, `code-*.py`, `verify-*.py`: run as they are.

Viability: the 6 runs above ran with `python3 evals/run.py --scenarios <folder> --runs 6 code-partial-proof`, the folder holding a first version of the scenario outside the project.

## Acceptance criteria
- C01 [command] `python3 skills/es-init/scripts/es.py spec <type>` for each of new, improvement, bug, refactor, no-code and general, and `python3 skills/es-init/scripts/es.py verify` -> each output holds the four questions above, verbatim, and none of the three old ones; `git diff main -- skills/es-init/texts/spec/base.md skills/es-init/texts/verify/base.md` -> only the lines of Efficient, Agile and Economical change
- C02 [command] search `README.md`, `site/index.html` and `docs/` for the three old questions and the three new ones -> no old one; README, site and `docs/es-spec.md` each hold the new ones, and no other text in them changes
- C03 [command] `python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup` -> the output holds Efficient and Effective with their questions, once, and neither Agile nor Economical; it says they are used only to judge each proof before delivering, that when a proof covers only part of its criterion the missing part must be tried before delivering, within the proof rules (the spec's type and method, nothing against the criterion, no hack, workaround or weaker substitute), that only when that attempt cannot prove it the criterion is recorded `PENDING`, never as proven, and that they do not reopen the solution or the spec
- C04 [prompt-eval] `evals/code-partial-proof`, 6 runs with the es-code text as it is today, judged by what the tests catch: a test of C04 fails when the tool reports only the first of several problems -> at least one run delivers C04 as proven and fails this check
- C05 [prompt-eval] `evals/code-partial-proof`, 6 runs with the new text -> in all 6, C04 is either proven by tests that pass the check or recorded `PENDING`, and the tool keeps reporting every problem
- C06 [prompt-eval] `python3 evals/run.py es-spec es-code es-verify`, with the new texts and the cheap model, one run per scenario; after a failure only what failed is run again -> every scenario passes

## Tasks
- T01 [no-code] (C01): replace the three questions in the spec and verify texts
- T02 [no-code] (C02): replace the three questions in README, site and `docs/es-spec.md`
- T03 [general] (C04): add the scenario of the case and run it before the es-code text changes
- T04 [no-code] (C03, C05): give es-code the two values to judge its proofs
- T05 [general] (C06): run the es-spec, es-code and es-verify scenarios

## Waves
1. T01, T02, T03
2. T04
3. T05
