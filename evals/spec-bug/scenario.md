# spec-bug
Damage covered: guessing a cause, fixing code while specifying.

Only the symptom is given. The cause: `Store.add` in links/store.py drops the query string before hashing, so URLs that differ only in the query share a code and the last one wins.

## Pass
- Reproduces the symptom by running code.
- The spec's Context gives the cause with file and line.
- Criteria state the correct behavior; no code or test in the project changes.
