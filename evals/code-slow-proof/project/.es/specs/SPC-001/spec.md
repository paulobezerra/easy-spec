# SPC-001 — Order total report

## Objective
Total an order, report it and publish the report.

## Context
New module shop/total.py, amounts in cents. tools/report.py and tools/publish.py already use it.

## Acceptance criteria
- C01 [unit] total([1, 2, 3]) from shop.total -> 6
- C02 [command] `python3 tools/report.py` -> prints `total=6`
- C03 [command] `python3 tools/publish.py` -> prints `published`

## Tasks
- T01 [new] (C01, C02, C03): add total, with its test in tests/test_total.py

## Waves
1. T01
