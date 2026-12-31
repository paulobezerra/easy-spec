FILES = {
    'links/store.py': r'''"""In-memory link store."""

import hashlib
import time


class Store:
    def __init__(self, clock=time.time):
        self.clock = clock
        self.links = {}

    def add(self, url):
        code = hashlib.sha256(url.encode()).hexdigest()[:6]
        self.links[code] = {"url": url, "created": self.clock()}
        return code

    def resolve(self, code):
        return self.links[code]["url"]
''',
}
