# SPC-001 — Count clicks and report links

## Objective
Count how often each link is opened and report how many links exist.

## Context
Storage in links/db.py, HTTP in links/app.py. Existing databases have no clicks column.

## Acceptance criteria
- C01 [integration] a database file, one link added, resolved twice, connection reopened -> its clicks column is 2
- C02 [api] GET /nope on the running app -> status 404 with body {"error": "not_found"}
- C03 [migration] links.migrate.migrate(path) on a database in the old schema with one row -> the row is kept and its clicks is 0; running it again changes nothing
- C04 [command] `python3 -m links.cli count <database>` with two links -> prints 2 and exits 0
- C05 [general] README documents the count command (proof: run the command line written in the README against a database with two links) -> prints 2

## Tasks
- T01 (C03): migration
- T02 (C01): count clicks on resolve
- T03 (C02): 404 response
- T04 (C04, C05): count command and README

## Waves
1. T01
2. T02, T03, T04
