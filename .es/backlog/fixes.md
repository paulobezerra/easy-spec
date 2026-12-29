# Backlog: fixes

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### FIX-001 — new spec sees the specs on other branches when git belongs to the user

With `GIT=user`, `skills/es-init/scripts/es.py:1509` (`new_spec`) does not look at other local branches, so `new spec --id <ID>` creates a second spec for an ID whose spec is only on another branch. The automatic numbering (`es.py:827`, `used_ids`) ignores those branches too and can repeat a number. `docs/es-spec.md` says such an ID is refused. The branches must be read, which changes nothing in git.

### FIX-002 — Backlog status does not count an empty proof as proven

In `skills/es-init/scripts/es.py:880` (`item_status`), a line `- C01:` with nothing after it in `proofs.md` is read as a proof, because the expression takes the colon itself as the proof. `check` reports "C01 has no proof", but `backlog` shows the criterion as proven. The status must be `pending`.

### FIX-003 — A run cut by time does not crash the eval and benchmark runners

When the time limit stops a run in the middle of a JSON line of the transcript, reading it raises an exception (`evals/run.py:71`, `benchmarks/docker/cell.py:103`). In an eval, `answer.md` and `checks.txt` are not written; in the benchmark, the cell is not recorded. The incomplete line must be ignored.

### FIX-004 — check validates a document in docs/ as a document whatever its name

`skills/es-init/scripts/es.py:1577-1586` (`check`) routes by name before looking at whether the file is in `docs/`: `check docs/project.md` validates `.es/project.md` instead, and `docs/spec.md` or a file in `docs/backlog/` is checked as a spec or a backlog front. Each of them must be validated as a document.
