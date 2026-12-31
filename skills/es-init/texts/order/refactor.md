## refactor
Common error: writing the expected values from what the code should do, or changing structure and behavior together.
1. Write tests that record what the code does now, with values observed by running it, odd ones included.
2. Run them on the old code and see them pass: a step of its own, ended before the code changes.
3. Only then change the code, and run them again.

- Change in small steps, running them after each; a failing step is undone, not patched.
- A test you had to edit to keep passing means behavior changed: stop.
- Do not fix bugs found on the way; report them.
