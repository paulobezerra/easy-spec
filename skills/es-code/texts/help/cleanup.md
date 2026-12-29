## cleanup
Only tests created in this delivery may be deleted.
- Delete those that only served to drive the TDD (intermediate steps, duplicates, internals).
- Characterization tests are deleted by default; keep one only if it covers a business rule that had no other test.
- Keep tests that protect logic and business rules, that prove criteria of new or fixed behavior, or that `.es/project.md` requires.
- Never delete a test that already existed, or a failing test.
Update each proof line that pointed to a deleted test, without its path.
