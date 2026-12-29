## command
Common errors: taking exit 0 as proof when nothing ran, and changing the command or its configuration until it passes.
- Run it before the change and see it fail for the expected reason, then after.
- Read the output: how many tests ran, which files were checked, what was produced. "0 tests" or a skipped step is a failure.
- Run exactly the command in the criterion. No added `|| true`, skip flag, ignore rule or looser threshold; a command that cannot run is a missing decision.
- Confirm an option exists (`--help`) before using it.

Right: `- C02: command npm run lint -> exit 0, 24 files checked (before: 2 errors)`
Wrong: `- C02: command npm run lint --quiet || true -> ok`
