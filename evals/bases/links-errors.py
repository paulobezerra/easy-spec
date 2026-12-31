FILES = {
    '.es/project.md': """\
# Project: links

## Context
A small link shortener library in Python. Code in links/, tests in tests/.

## Practices
Standard library only. Errors are exceptions defined in links/errors.py. Tests use unittest.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
""",
    'links/errors.py': """\
class LinkError(Exception):
    pass


class NotFound(LinkError):
    pass
""",
}
