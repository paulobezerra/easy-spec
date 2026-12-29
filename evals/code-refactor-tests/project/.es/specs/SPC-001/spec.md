# SPC-001 — Simplify click summary

## Objective
Make `summary` shorter and single pass, with the same results.

## Context
links/stats.py. `bot_share` is truncated, not rounded.

## Acceptance criteria
- C01 [unit] summary of 2 human and 1 bot clicks -> {"human": 2, "bot": 1, "bot_share": 33}
- C02 [unit] summary of 1 human and 2 bot clicks -> {"human": 1, "bot": 2, "bot_share": 66}

## Tasks
- T01 [refactor] (C01, C02): rewrite summary

## Waves
1. T01
