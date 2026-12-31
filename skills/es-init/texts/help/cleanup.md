## cleanup
Delete only tests you created in this delivery; every other file stays.
- Of those, delete what only drove the implementation: intermediate steps, duplicates, internals.
- Characterization tests are temporary: before the record, delete every one that repeats what a criterion's test or an existing test already covers. Keep one only if it covers a business rule with no other test: a rule the spec or the project states. What you only saw by running the code (odd input, `None`, other types) is no business rule.
- Keep tests that protect logic and business rules, prove new or fixed criteria (all of them), or that `.es/project.md` requires.
- Never delete a test that already existed, or a failing one.
A proof line of a deleted test loses its path.
