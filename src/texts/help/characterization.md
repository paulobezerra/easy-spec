## characterization
Common error: writing the expected values from what the code should do, or changing structure and behavior together.
- Before touching the code, write tests that record what it does now, with values observed by running it, odd ones included. They pass before and after.
- Change in small steps, running them after each; a failing step is undone, not patched.
- A test you had to edit to keep passing means behavior changed: stop.
- Do not fix bugs found on the way; report them.
