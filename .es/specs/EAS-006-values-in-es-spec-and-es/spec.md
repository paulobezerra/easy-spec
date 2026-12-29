# EAS-006 — Values in es-spec and es-verify

## Objective
es-spec and es-verify think with the easy-spec values, so that es-spec goes on without comparing solutions nobody needs to choose between and es-verify reports only problems someone would meet. The values are a measure, not a sieve.

## Context
The values, in this order. First, is it right? Efficient: does it solve the problem? Effective: does it match the initial need? Only then, what does it cost? Agile: is there a faster way? Economical: is it more than needed?

User decisions:
- The agent uses them to think, silently: it does not invent alternatives to compare, does not list discarded options and writes no value analysis anywhere.
- es-code gets no values: it decides nothing beyond the spec.
- In es-verify the "real use" filter is about behavior of the code only. Missing, `PENDING` or wrong proofs, cited tests that do not exist and structure errors are always reported.
- Proof is of the delivered text only. No agent is run and no scenario is added to `evals/`.

Without a proof run: the effect on the agent, that is, going on silently with the solution that stands out, warning about cost only when it can change the decision, asking only between two right solutions, and leaving unlived cases out of the report.

Files:
- `skills/es-init/texts/spec/base.md`: printed by `es.py spec <type>...`, the context of es-spec. Its `## Doubts` section already says "a preference written nowhere is a question"; the new rule on two right solutions must not contradict it.
- `skills/es-init/texts/verify/base.md`: printed by `es.py verify`, the context of es-verify. Its `## Report` section asks to find every problem and to include those the tool found, and `## Text of a document` calls an unhandled failure a defect; both must agree with the filter.
- `skills/es-init/texts/order/general.md`: printed to es-code for a `general` task. It already names the four values with another meaning, about the order of work, so C03 fails today. It keeps the same guidance on the order, without those names.
- `skills/es-init/texts/code/` and the other files of `texts/order/`: printed to es-code; none of them names the values.
- `skills/es-init/scripts/es.py`: only joins the texts (`context` and `verify`); no change needed.
- `tests/test_es.py`: 83 tests pass today.

Viability, run on 2026-12-29: `spec improvement`, `verify` and `code unit command cleanup` exit 0 and none prints any of the four value names.

## Acceptance criteria
- C01 [command] `python3 skills/es-init/scripts/es.py spec <type>` for each of new, improvement, bug, refactor, no-code and general -> each output holds, once, the four values with their questions, right before cost; says they are a measure and not a sieve, used silently, with no invented alternatives, no list of discarded options and no written value analysis; and says: when one solution stands out, go on without mentioning others (the normal case); when only one works, even slow or expensive, go on and warn of the cost only if it can change the user's decision; ask only when two right solutions give the user different results and neither the request nor the project says which is preferred
- C02 [command] `python3 skills/es-init/scripts/es.py verify` -> the output holds the four values with their questions, in the same order and with the same silent use, and says that a problem of behavior is reported only if someone would meet it in real use, a possible case nobody would live through being left out, while proof and structure problems are always reported
- C03 [command] `python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup` and `grep -rwE 'Efficient|Effective|Agile|Economical' skills/es-init/texts/code skills/es-init/texts/order` -> none of the four value names in either (`start` is left out: it also prints the spec, whose own text may name them)

## Tasks
- T01 [no-code] (C01, C03): add the values and the es-spec rules to the spec text
- T02 [no-code] (C02, C03): add the values and the real use filter to the verify text
- T03 [no-code] (C03): rewrite the general order text with the same guidance on the order, without the value names

## Waves
1. T01, T02, T03
