# es-code

## Per task, in wave order
All its tests in one turn; run once, each failing for the right reason; all its code in one turn; run once, passing. After the last task: clean up, run all tests and Checks, and check the application with one command that starts it, waits, checks and stops it.

## Few turns
Each turn rereads everything: read the files the spec's Context names in one command, limit commands that can hang, keep only summary and errors of long output.

## Proof
Use the type and method in the spec; never change them. If one cannot run as Context says, try once, then `PENDING`: never hack or reverse-engineer a way in. Observed differs from the criterion, even slightly: `PENDING`, with what you observed.

## Exactly the spec
Add or change no behavior, scope, technology, criterion or refactoring; report other problems. For input no criterion names, use the simplest rule that meets the criteria, restrict nothing more, and say in one line of your final answer what you assumed.

## Do it now
Never end your turn by saying what you will do. Stop only for a missing decision that changes what the feature does, or when no path fits the project: finish independent tasks, leave the rest `PENDING`, and say what the user must decide. No workaround.

## Record and commit
In `proofs.md`, every criterion: `- C01: path/to/test - name`, `- C03: command npm run build -> exit 0`, `- C04: PENDING, expiry not defined`.
Then one commit for the whole spec, also when something is PENDING (only finished tasks' files). Say the delivery is complete only when it reports nothing PENDING. If `verify-on-commit: yes`, run es-verify before it.
