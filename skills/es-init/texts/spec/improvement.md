## Improvement
Common error: breaking behavior that already worked because nobody wrote it down, or rebuilding the surroundings on the way.
- Before writing, read the code that changes, its callers and its tests; run it.
- One criterion per new behavior. One per existing behavior the change can actually break, with its current result, observed.
- Reuse what the project already does for errors, validation and layout; say where in Context.
- No task refactors code the request does not name.

Right: `C03 [api] GET /invoices without ?format -> the same JSON as today`
Wrong: `C03 the system stays stable`
