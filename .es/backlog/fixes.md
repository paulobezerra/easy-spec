# Backlog: fixes

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### FIX-004 — es-code repeats the whole suite after a failed check

In `code-test-subagents`, the suite runs, `tools/check.py` fails, and after adding the missing lines the whole suite runs again, not only the check. Seen again with claude-haiku-5-5 on 2026-12-31: 1 of 3 completed runs in one round and 1 of 2 in the next.

Rules: the whole suite runs exactly once (criterion C21 of SPC-006, still `PENDING`).

### FIX-008 — es-code does not run characterization tests before the change

In `code-refactor-tests` with claude-haiku-5-5 (2026-12-31, 1 of 3 runs in each of two rounds), the tests recording the current behavior were written but not run before the code changed, and one answer said they had passed before and after.

### FIX-009 — es-code sleeps while waiting for subagents and the run is cut

In `code-test-subagents` with claude-haiku-5-5 (2026-12-31, one run in each of two rounds), the main agent ran `sleep 240` to wait for its subagents and was cut at 180 s with nothing delivered. Missing: whether it happens outside a headless run.
