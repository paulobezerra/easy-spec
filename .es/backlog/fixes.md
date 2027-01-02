# Backlog: fixes

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### FIX-001 — profile.py crashes and an empty proof line counts as proven

Two defects found in PR #16 and not fixed, delivered together. The second one was FIX-002.

**profile.py crashes on some saved data**

`python3 benchmarks/profile.py <label>` stops with `KeyError: 'id'` on some saved data, as it did before BAS-003. The id of an assistant message is read at `benchmarks/profile.py:66`.

**The backlog status counts an empty proof line as proven**

A proof record line with nothing after the code, such as `- C01:`, counts the criterion as proven in the backlog status, although it holds no proof.

Missing: which saved data triggers the crash.
