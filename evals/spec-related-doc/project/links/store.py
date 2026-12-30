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
