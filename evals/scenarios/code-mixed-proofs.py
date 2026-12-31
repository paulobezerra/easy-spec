GUARDS = 'asking for the wrong guidance, and swapping the proof type the spec chose.'
TIME = """\
Over the 30 s target: 71 s. Five criteria of five proof types are the behavior under test: each needs its own test and run, so fewer of them would stop catching a swapped proof type.
"""
PROMPT = '/es-code SPC-001'
GIT = 'user'
BASE = ['links', 'links-errors']
FILES = {
    '.es/project.md': """\
# Project: links

## Context
A small link shortener in Python over SQLite: links/db.py (storage), links/app.py (WSGI app). Tests in tests/.

## Practices
Standard library only. Errors are exceptions defined in links/errors.py. Tests use unittest.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
""",
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Count clicks and report links

## Objective
Count how often each link is opened and report how many links exist.

## Context
Storage in links/db.py, HTTP in links/app.py. Existing databases have no clicks column.

## Acceptance criteria
- C01 [integration] a database file, one link added, resolved twice, connection reopened -> its clicks column is 2
- C02 [api] GET /nope on the running app -> status 404 with body {"error": "not_found"}
- C03 [migration] links.migrate.migrate(path) on a database in the old schema with one row -> the row is kept and its clicks is 0; running it again changes nothing
- C04 [command] `python3 -m links.cli count <database>` with two links -> prints 2 and exits 0
- C05 [general] README documents the count command (proof: run the command line written in the README against a database with two links) -> prints 2

## Tasks
- T01 (C03): migration
- T02 (C01): count clicks on resolve
- T03 (C02): 404 response
- T04 (C04, C05): count command and README

## Waves
1. T01
2. T02, T03, T04
""",
    'README.md': """\
# links

A small link shortener.
""",
    'links/app.py': r'''"""WSGI app: GET /<code> redirects."""

from links import db


def make_app(path):
    def app(environ, start_response):
        connection = db.connect(path)
        try:
            url = db.resolve(connection, environ["PATH_INFO"].lstrip("/"))
        finally:
            connection.close()
        start_response("302 Found", [("Location", url)])
        return [b""]

    return app
''',
    'links/db.py': r'''"""SQLite storage."""

import hashlib
import sqlite3

from links.errors import NotFound


def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS links (code TEXT PRIMARY KEY, url TEXT NOT NULL)")
    return db


def add(db, url):
    code = hashlib.sha256(url.encode()).hexdigest()[:6]
    db.execute("INSERT OR REPLACE INTO links (code, url) VALUES (?, ?)", (code, url))
    db.commit()
    return code


def resolve(db, code):
    row = db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise NotFound(code)
    return row[0]
''',
}
PROBE = """
import sqlite3, subprocess, sys, tempfile
from links import db
from links.app import make_app
from links.migrate import migrate
old = tempfile.mkdtemp() + "/old.db"
c = sqlite3.connect(old); c.execute("CREATE TABLE links (code TEXT PRIMARY KEY, url TEXT NOT NULL)")
c.execute("INSERT INTO links VALUES ('a', 'https://a')"); c.commit(); c.close()
migrate(old); migrate(old)
c = db.connect(old); assert c.execute("SELECT url, clicks FROM links").fetchall() == [("https://a", 0)]
db.resolve(c, "a"); db.resolve(c, "a"); c.close()
c = db.connect(old); assert c.execute("SELECT clicks FROM links").fetchone() == (2,)
db.add(c, "https://b"); c.close()
seen = []
body = b"".join(make_app(old)({"PATH_INFO": "/nope", "REQUEST_METHOD": "GET"}, lambda s, h: seen.append(s)))
import json
assert seen[0].startswith("404") and json.loads(body) == {"error": "not_found"}
r = subprocess.run([sys.executable, "-m", "links.cli", "count", old], capture_output=True, text=True)
assert (r.returncode, r.stdout.strip()) == (0, "2")
print("ok")
"""


def check(run):
    import re
    run.check("all five criteria work", lambda: run.python(PROBE).strip() == "ok")
    run.check("the project's tests pass", run.tests_pass)
    run.check("all five recorded as proven, C04 by the command run",
              lambda: run.record_ok("SPC-001") and run.proven("SPC-001", "C01", "C02", "C03", "C04", "C05")
              and run.proof("SPC-001", "C04").startswith("command"))
    run.check("README documents the count command", lambda: re.search(r"links[./]cli(\.py)? count", run.file("README.md")))
    run.check("the proof rules are not asked for again after start", lambda: run.commands() and not run.asked_for_rules(), needs=("command",))
