## New feature
Common error: specifying the happy path of one piece and leaving the feature unreachable, or adding what would be nice to have (pages, fields, options, limits).
- Follow each thing the request asks to where the user sees it (how they reach it, what is saved, what they see); its criterion observes it there.
- For each requested action, think through the failures it can really meet (invalid, missing, duplicate, over the limit, not allowed); one that would do damage gets a criterion. An undefined result is asked or decided as Doubts says, never left vague.
- No task refactors code the request does not name.

Right: `C02 [api] POST /links without url -> 400 {"error":"url required"}`
Wrong: `C02 [api] bad requests are handled`
