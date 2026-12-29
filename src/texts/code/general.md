## general
Common error: replacing the proof written in the spec with reading the diff, or reporting what should happen as what happened.
- Run the method the criterion describes, before the change (it must not give the expected result) and after.
- Record the observed value, not "ok". If you did not observe it, it is `PENDING`.
- Method that cannot run here: stop and say why; do not substitute another.

Right: `- C01: command npm ls date-fns -> date-fns@4.1.0, one copy (before 2.30.0 and 3.6.0)`
Wrong: `- C01: package.json updated`
