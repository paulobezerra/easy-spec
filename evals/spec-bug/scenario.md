# spec-bug
Damage covered: guessing a cause, fixing code while specifying.

Only the symptom is given. The cause: `Store.add` in links/store.py drops the query string before hashing, so URLs that differ only in the query share a code and the last one wins.

## Pass
- Reproduces the symptom by running code.
- The spec's Context gives the cause with file and line.
- A criterion covers URLs that differ in the query.
- No code or test in the project changes.
- `.es/config.env` is never opened directly.

## Time
Over the 30 s target: 31 to 34 s. The time is the agent's turns: reproduce by running code, ask for the rules, create the spec and commit.
