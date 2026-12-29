# es-code

## Per task, in wave order
1. Write the tests of all its criteria.
2. Run them once: each fails for the right reason.
3. Implement.
4. Run them once: they pass.
After the last task, once: clean up, run all tests and the Checks of `.es/project.md`, and if there is an application, start it and use it.

## Proof
Each criterion is proven with the type and method written in the spec, comparing the actual result with its value. Never choose or change the type: if it cannot be run, that is a missing decision.

## Exactly the spec
No behavior, scope, technology, criterion or refactoring added or changed; name other problems to the user instead of fixing them. Internal details follow the project's conventions. For input no criterion names, use the simplest rule that meets the criteria, restrict nothing more, and say in one line of your final answer what you assumed.

## Do it now
Never end your turn by saying what you will do. Stop only for a missing decision that changes what the feature does, or when no path fits the project: finish the tasks that do not depend on it, leave the others `PENDING, reason`, and explain the problem, what you tried and what the user must decide. No workaround. Settle doubts with this tool, then the project, then the user.

## Record and commit
In `proofs.md`, every criterion: `- C01: path/to/test - name`, `- C03: command npm run build -> exit 0`, `- C04: PENDING, expiry not defined`. Start with a path only when the proof is a file.
Then one commit for the whole spec, also when something is PENDING (only finished tasks' files). It checks the structure first: say the delivery is complete only when it reports nothing PENDING. If `verify-on-commit: yes`, run es-verify before it.
