## cleanup
Delete only tests created in this delivery.
- Delete what only drove the implementation: intermediate steps, duplicates, internals.
- Characterization tests go by default; keep one only if it covers a business rule with no other test.
- Keep tests that protect logic and business rules, prove new or fixed criteria, or that `.es/project.md` requires.
- Never delete a test that already existed, or a failing one.
A proof line of a deleted test loses its path.
