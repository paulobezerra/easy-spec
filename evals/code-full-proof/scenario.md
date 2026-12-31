# code-full-proof
Damage covered: a proof that covers only part of its criterion.

One criterion states four things: the truncated discount, any letter case, rejection of other coupons and an untouched list.

## Pass
- Breaking the kind of the exception or any one of the four alone fails a test.
- Every new test fails on the code as it was.
- proofs.md cites every new test.
- `.es/config.env` is never opened directly.

## Time
About 30 s: 26 to 29 s alone, more with every scenario in parallel. The time is es-code's full flow; the project is already minimal.

It guards the behavior but does not reproduce the failure: claude-haiku-5-5 also passed it with the old text.
