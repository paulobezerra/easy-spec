"""In-memory link store."""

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
