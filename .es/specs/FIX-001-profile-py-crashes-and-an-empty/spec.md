# FIX-001 — profile.py crashes and an empty proof line counts as proven

## Objective
`benchmarks/profile.py` reads the saved data it stops on today, and the backlog status no longer counts a proof line with no proof as proven.

## Context

**profile.py**
- Reproduced with `python3 benchmarks/profile.py <label>` on every label under `~/.cache/easy-spec-bench/runs/`: `dry1`, `dry2` and `dry3` stop with `KeyError: 'id'`. Their logs come from a fake CLI (`"cli_version": "fake"` in `result.json`): a `tool_use` block has no `id`.
- Root cause: `benchmarks/profile.py:89` reads `b['id']` of the block. The backlog named line 66, the message id, which these logs have.
- Behind it, on the same data: every message has `"usage": {}` while the result has totals, so `benchmarks/profile.py:91` divides by zero. With both lines changed in a scratch copy, every label runs except `final-1` (next item).
- Added after es-verify, at the user's request: `final-1` stops with `AttributeError: 'str' object has no attribute 'get'`. A `system` event of subtype `permission_denied` has a text as `message`, and `benchmarks/profile.py:63` reads it as an object. Such an event holds no turn or tool result, so it is ignored.
- `stage` is used only by `profile.py` itself.
- Decision taken: a call with no block id is listed and counted as not failed, since no result can be matched to it. When no message has usage, the token figure of each kind is 0 and Total (M) still shows the result's total.

**Backlog status**
- Reproduced with `item_status` on a temporary project whose record is `- C01:`: it returns `proven` with nothing pending.
- Root cause: `skills/es-init/scripts/specs.py:194` counts a line when anything follows the code (`rest`), and the `:` alone does. `proof_lines` (line 165) already gives `''` as the proof of such a line, which `check` refuses as "has no proof".
- `proven_codes` is used only by `item_status`, `skills/es-init/scripts/backlog.py:85`. An empty proof means the same as in `check`.

**Files**
- `benchmarks/profile.py`, `tests/test_benchmarks.py` (class `Profile` runs the script on saved logs in a temporary HOME): first fix and its test.
- `skills/es-init/scripts/specs.py`, `tests/test_es.py` (`test_status_of_each_item` already covers the statuses with a proof and with `PENDING`): second fix and its test.

## Acceptance criteria
- C01 [integration] `profile.py` on a saved log whose `tool_use` block has no `id`, whose messages have `"usage": {}` and whose result has token totals -> exit 0, the step's row shows 1 turn, the result's total and 0 tokens for each kind, and an `es.py` call of that block is listed without `[error]`
- C02 [integration] `backlog` on an item whose proof record has a criterion line with no proof (`- C01:`, and `- C02:` followed by an empty code span) -> the item is `pending (C01, C02)`
- C03 [integration] `profile.py` on a saved log with an event whose `message` is a text -> exit 0, and the step's row counts only the model's turns

## Tasks
- T01 [bug] (C01): test and fix in `benchmarks/profile.py` and `tests/test_benchmarks.py`
- T02 [bug] (C02): test and fix in `skills/es-init/scripts/specs.py` and `tests/test_es.py`
- T03 [bug] (C03): test and fix in `benchmarks/profile.py` and `tests/test_benchmarks.py`

## Waves
1. T01, T02
2. T03
