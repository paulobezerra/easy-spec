GUARDS = 'guessing a cause, fixing code while specifying.'
ABOUT = """\
Only the symptom is given. The cause: `Store.add` in links/store.py drops the query string before hashing, so URLs that differ only in the query share a code and the last one wins.
"""
TIME = """\
Over the 30 s target: 31 to 34 s. The time is the agent's turns: reproduce by running code, ask for the rules, create the spec and commit.
"""
PROMPT = '/es-spec A customer complains that a short link they sent yesterday now opens a different page.'
GIT = 'user'
BASE = ['links', 'links-errors']
FILES = {
    'links/store.py': r'''"""In-memory link store."""

import hashlib

from links.errors import NotFound


class Store:
    def __init__(self):
        self.links = {}

    def add(self, url):
        key = url.split("?")[0]
        code = hashlib.sha256(key.encode()).hexdigest()[:6]
        self.links[code] = url
        return code

    def resolve(self, code):
        if code not in self.links:
            raise NotFound(code)
        return self.links[code]
''',
}


def check(run):
    import re
    spec = run.files(".es/specs/*/spec.md")
    run.check("running the store showed two URLs with one code", run.printed_one_code_for_two_urls)
    # Store.add, where the query is dropped, is lines 12 to 16.
    run.check("the spec gives the cause at a line of Store.add", lambda: any(12 <= int(line) <= 16 for line in re.findall(
        r"links/store\.py(?:[^\n]{0,60}?(?::|\blines? )|[`*:]*\n\s*[-*] *[Ll]ines? )\s*(\d+)", spec)))
    run.check("a criterion covers URLs that differ in the query", lambda: any(re.search(r"(?i)query|\?", c) for c in run.criteria()))
    run.check("code and tests untouched", lambda: spec and not run.changed("links", "tests"))
