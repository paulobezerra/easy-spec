FILES = {
    '.es/project.md': """\
# Project: links

## Context
A small link shortener library in Python. Code in links/, tests in tests/.

## Practices
Standard library only. Tests use unittest.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
""",
    'links/store.py': """\
import hashlib


class Store:
    def __init__(self):
        self.links = {}

    def add(self, url):
        code = hashlib.sha256(url.encode()).hexdigest()[:6]
        self.links[code] = url
        return code

    def resolve(self, code):
        return self.links[code]
""",
}
