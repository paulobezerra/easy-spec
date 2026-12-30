# SPC-001 — Unknown code

## Objective
Resolving an unknown code raises NotFound.

## Context
links/store.py holds Store.resolve. NotFound goes in the new links/errors.py.

## Acceptance criteria
- C01 [unit] resolve of an unknown code -> raises NotFound from links.errors

## Tasks
- T01 [improvement] (C01): raise NotFound

## Waves
1. T01
