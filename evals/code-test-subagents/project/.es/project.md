# Project: shop

## Context
A small pricing library in Python. Code in shop/, tests in tests/.

## Practices
Standard library only.
Tasks of the same wave are always done in parallel, each by its own subagent, however small. Tests use unittest, one test file per module.
tools/modules.txt is a generated index, part of every delivery: when the check asks for lines, add exactly those, no approval needed.

## Checks
python3 -m unittest discover -s tests
python3 tools/check.py

## Test requirements
none
