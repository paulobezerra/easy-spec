## General
For a request that fits no other type: research, data conversion run once, dependency update, infrastructure script. Do not force a similar type.
Common error: criteria that describe the work done instead of its result.
- Each criterion names what will be observed and how, chosen now: a command and its output, a file and its values, a count before and after.
- One-off operations: say how to check the result and how to undo it. Anything that deletes or reaches outside the project is asked first.
- Say in one line of your final answer that you used `general`.

Right: `C01 [general] upgrade the date library (proof: npm ls date-fns) -> one version, 4.x`
Wrong: `C01 [general] dependencies are updated`
