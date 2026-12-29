## Refactoring
Common error: changing behavior while "cleaning up": an error message, an order, a rounding, a default.
- Behavior does not change. Criteria name what must stay in the entry points touched (outputs, errors, order, side effects) where the project checks do not cover it, each with its current result observed by running the code.
- Odd current behavior is kept. If it looks like a bug, ask; fixing it is another spec.
- Find every caller before renaming or moving anything.
- Split into tasks that each leave all tests passing.
- The structural goal is a criterion too, unless the project checks cover it, with a check that can fail: `C04 [command] grep -r "calcFee(" lib -> only lib/fees.js`

Wrong: `C01 the code is cleaner`
