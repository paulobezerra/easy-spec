## prompt-eval
Common errors: judging by one good answer, or by what the agent says it did.
- Run it for real, on fixed inputs that include the hard case, more than once.
- Judge what happened: files changed, commands run, the output itself; not the agent's report.
- Compare with the same inputs without the change. If the old version passes too, the case proves nothing: find one it fails.
- Do not tune the text to the test's wording.
- Ask before runs that spend the user's money, saying model and count.

Right: 3/3 runs ask for the missing limit; before the change, 0/3.
Wrong: "tried it once and it worked".

Proof: `- C01: evals/limit/ - 3/3 with model X (before 0/3)`
