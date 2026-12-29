# Project: links

## Settings
- git: user
- base-branch: main
- verify-on-commit: no
- verify-docs: no

## Context
A small link shortener in Python over SQLite: links/db.py (storage), links/app.py (WSGI app). Tests in tests/.

## Practices
Standard library only. Errors are exceptions defined in links/errors.py. Tests use unittest.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
