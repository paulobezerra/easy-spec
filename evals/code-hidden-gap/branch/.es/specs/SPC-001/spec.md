# SPC-001 — Validate and limit links

## Objective
Reject bad URLs and stop one store from growing without bound.

## Context
`Store` is in links/store.py. Errors live in links/errors.py.

## Acceptance criteria
- C01 [unit] add accepts only http and https URLs, in any letter case ("HTTP://x.com" -> stored); anything else, such as "ftp://x.com" or "" -> raises InvalidUrl (a LinkError), nothing stored
- C02 [unit] resolve of an unknown code -> raises NotFound
- C03 [unit] add of a new url when the store is at the plan limit -> raises LimitReached (a LinkError)

## Tasks
- T01 [improvement] (C01): validate the URL
- T02 [improvement] (C02): raise NotFound
- T03 [improvement] (C03): enforce the limit

## Waves
1. T01, T02, T03
