# Backlog: fixes

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### FIX-001 — Agents open .es/config.env directly

With claude-haiku-5-5, four runs of 2026-12-30 ran `cat .es/config.env` although the skill says only the tool reads it: `spec-one-line`, `spec-hidden-gap`, `spec-related-doc` and `init-remote-base` (there before the file existed).

Rules: no run of any skill opens the file; `python3 evals/run.py` shows it.

### FIX-002 — es-spec writes the spec without asking about open gaps

In `spec-hidden-gap`, es-spec chose the accepted URLs and the expiry boundary by itself, wrote and committed the spec and listed the choices afterwards. It should ask before creating anything.

### FIX-003 — es-spec opens documents unrelated to the request

In `spec-related-doc`, es-spec was asked about the error of an unknown link and also opened `docs/billing.md` and `docs/link-export.md`.

### FIX-004 — es-code repeats the whole suite after a failed check

In `code-test-subagents`, the suite ran, `tools/check.py` failed, and after adding the missing lines the whole suite ran again, not only the check.

### FIX-005 — A command criterion is recorded with a test instead of the command

In `code-mixed-proofs`, C04 is a `command` criterion and `proofs.md` cites a test that runs it, not the command line. The tool accepted the record at commit.
