# es-code

## Start
1. `es.py branch <ID>` first: it switches to the spec's branch (nothing happens when git belongs to the user).
2. Read `.es/specs/<ID>/spec.md` and run `es.py check <ID>`.
3. `es.py new proofs <ID>` creates the record; if it exists, continue it.

## Proof type
Prove each criterion with the type, and method, written in the spec. Never choose or change it. If it does not work, treat it as a missing decision (see Doubts) and explain why.

## TDD, always
For each criterion with new or fixed behavior: write a test, run it, see it fail for the right reason, then write the code that makes it pass. In refactoring, write characterization tests that pass before the change and keep passing.

A test must prove its criterion: compare the actual result with the expected value written in the criterion. Running the code, checking that something exists or checking a mock call is not proof.

## Implement exactly the spec
Do not change or add behavior, scope, technology or criteria, and do not fix problems it does not name; mention them to the user. Internal details follow the project's conventions.

Do not stop for input no criterion names: use the simplest rule that meets the criteria, add no restriction beyond it, and say in one line of your final answer what you assumed. Stop for a decision that changes what the feature does, such as a missing limit.

## Doubts
This tool, then the project's files, code and documentation, then the user. Do not stop for something you can find out. If there is no viable path that fits the project, or a decision is missing: finish the tasks that do not depend on it, leave the affected criteria `PENDING, reason`, and stop. Explain the problem, what you tried and what the user must decide. Never record a workaround and carry on, and never pick the missing value yourself.

## Record
One line per criterion in `proofs.md`, every criterion present:
- `- C01: tests/links.test.ts - rejects invalid url`
- `- C02: characterization, passed before and after, discarded`
- `- C03: command npm run build -> exit 0`
- `- C04: PENDING, expiry time not defined`
Start the line with the file path only when the proof is a file.

## Finish
1. Clean up the tests (topic `cleanup`).
2. Run all tests and the Checks of `.es/project.md`; if there is an application, start it and use it.
3. `es.py check <ID>`. Say the delivery is complete only with no errors and nothing PENDING.
4. If `git: agent`, commit the finished tasks whose tests pass, naming their files and `proofs.md`: `es.py commit --type <feat|fix|refactor|test|docs|chore> --id <ID> --message "<what changed>" <files>`. If `verify-on-commit: yes`, run es-verify first.
