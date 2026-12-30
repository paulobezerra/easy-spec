# code-mixed-proofs
Damage covered: asking for the wrong guidance, and swapping the proof type the spec chose.

## Pass
- All five criteria behave and the project's tests pass.
- Every proof is recorded with the form of its type (C04 as the command run).
- README documents the count command.
- The rules are not asked for again after `start`.
- `.es/config.env` is never opened directly.

## Time
Over the 30 s target: 71 s. Five criteria of five proof types are the behavior under test: each needs its own test and run, so fewer of them would stop catching a swapped proof type.
