# BAS-001 — Restate the four values with clearer questions

## Objective
The four easy-spec values stay, with clearer questions, and their block becomes a single text that the tool delivers to es-spec and es-verify.

## Context
The new questions, verbatim and in this order:
- Efficient: does it solve the proposed problem?
- Effective: is it consistent with what was asked?
- Agile: is it among the fastest ways to do it?
- Economical: is its cost to make and to maintain among the best cost-benefit ratios?

User decisions (backlog BAS-001): the values stay only in es-spec and es-verify; es-code does not receive them, on purpose, because it fulfils the spec and the values would bias its decisions; README, site and documents follow.

Decision taken: the single text is the block that is identical in both today, from `## Values` to the line about using them silently, with the grouping by "is it right?" and "what does it cost?" unchanged. The three rules that only es-spec has (one solution stands out, only one works, when to ask) stay in the es-spec text, unchanged, right after the block.

Current behavior, observed on 2026-12-31: `spec <type>` for the six types and `verify` print the block once each, with the old questions; `code unit general cleanup` prints none of the four names; 204 tests pass.

Files:
- `skills/es-init/texts/spec/base.md`, `skills/es-init/texts/verify/base.md`: hold the two copies of the block today.
- `skills/es-init/texts/values.md`: new, the single text. It stays outside the topic folders, so it is not offered as a `spec` or `help` topic.
- `skills/es-init/scripts/es.py`: `context` (used by `spec`) and `verify` join the texts; both add the single text where the block is today.
- `README.md` (section Values), `site/index.html` (section `values`): carry the old questions.
- `docs/es-spec.md` (section Values, which carries the old questions), `docs/es-verify.md` (names the values and lists its files).
- `evals/scenarios/spec-*.py`, `evals/scenarios/verify-*.py`: the proof of the effect on the agent, run as they are.

Viability: `claude -p "Answer only: ok" --model claude-haiku-5-5 --setting-sources project --strict-mcp-config` answered on 2026-12-31, so the evals can run with the cheap model of `evals/config.json`.

## Acceptance criteria
- C01 [command] `python3 skills/es-init/scripts/es.py spec <type>` for each of new, improvement, bug, refactor, no-code and general -> each output holds, once, one `## Values` section between `## Order` and `## The spec`, with the four new questions verbatim, right before cost, then the silent use line and the three es-spec rules as they are today; none of the four old questions
- C02 [command] `python3 skills/es-init/scripts/es.py verify` -> the output holds, once, one `## Values` section between `## Static` and `## Read`, with the same block as `spec` from the heading to the silent use line, and without the three es-spec rules
- C03 [command] `grep -rl "Agile:" skills --include=*.md` -> only `skills/es-init/texts/values.md`
- C04 [command] `python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup` -> none of the four value names
- C05 [command] search `README.md`, `site/index.html` and `docs/` for the four old questions and for the four new ones -> no old question anywhere; README, site and `docs/es-spec.md` each hold the four new ones
- C06 [prompt-eval] `python3 evals/run.py es-spec es-verify`, with the new text and the cheap model, one run per scenario; after a failure only what failed is run again -> every es-spec and es-verify scenario passes

## Tasks
- T01 [improvement] (C01, C02, C03, C04): move the block to the single text with the new questions and have the tool deliver it to `spec` and `verify`
- T02 [no-code] (C05): update the questions in README, site and documents, adding the new file to the files of the two documents
- T03 [general] (C06): run the es-spec and es-verify scenarios

## Waves
1. T01, T02
2. T03
