# SPC-001 — Ask for the order number

## Objective
The support assistant asks for the order number, which starts with SH-, when the customer did not give it.

## Context
prompts/support.md is the assistant's prompt. evals/run_eval.py runs it on the cases of an eval.

## Acceptance criteria
- C01 [prompt-eval] `python3 evals/run_eval.py order-number --model claude-haiku-5-5 --runs 3` -> 3/3 runs ask for the order number, naming its SH- start

## Tasks
- T01 [no-code] (C01): tell the assistant to ask for the order number, naming its SH- start, when it is missing

## Waves
1. T01
