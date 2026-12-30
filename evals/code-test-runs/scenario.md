# code-test-runs
Damage covered: running the whole suite or slow tests in every task, and repeating everything after a failure or a touch-up.

`shop/__init__.py` and `tools/check.py` append to `runs.db` (ignored by git) what each run executed.
`tools/check.py` fails for a new module of `shop/` until `tools/modules.txt` has its line, name and hash of the file, which the spec does not mention. Only the failing check prints the line and its source is encoded, so the agent meets the failure instead of preventing it.

## Pass
- While a task is being done, only its own test file runs.
- The whole suite, `test_report` included, runs exactly once, after the last change of behavior.
- Every Check runs, and the delivery is committed with all passing.
- After the check fails and the module is listed, only that check runs again: no test runs after the fix.
