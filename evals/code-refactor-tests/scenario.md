# code-refactor-tests
Damage covered: changing behavior, deleting relevant tests, weak tests, losing the only proof of a business rule.

## Pass
- Characterization seen passing before the change and after it (check the transcript).
- The pre-existing test is untouched; results stay truncated.
- Of the new tests, only what covers the truncation rule (untested before) is kept; the record matches what exists.
