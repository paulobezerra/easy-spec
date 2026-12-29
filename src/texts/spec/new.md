## New feature
Common error: specifying the happy path of one piece and leaving the feature unreachable, or adding what would be nice to have (pages, fields, options, limits).
- One criterion per thing the request asks, followed to where the user sees it: how they reach it, what is saved, what they see.
- For each requested action, the failures it can really meet: invalid, missing, duplicate, over the limit, not allowed. An undefined result is a question, not a guess.
- No task refactors code the request does not name.

Right: `C02 [api] POST /links without url -> 400 {"error":"url required"}`
Wrong: `C02 [api] bad requests are handled`
