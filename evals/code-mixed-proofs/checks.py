import re

from checklib import Run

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

run = Run()
record = run.file(".es/specs/SPC-001/proofs.md")
run.check("all five behave", lambda: run.python(PROBE).strip() == "ok")
run.check("tests pass", run.tests_pass)
run.check("every proof recorded, of its type",
          lambda: run.record_ok("SPC-001") and len(re.findall(r"(?m)^- C0[1-5]:(?!.*PENDING)", record)) == 5
          and re.search(r"(?m)^- C04:\s*command\b", record))
run.check("README documents the command", lambda: "links.cli count" in run.file("README.md"))
run.check("rules not asked for again", lambda: run.commands() and
          not any(re.search(r"es\.py[\"']?\s+code\s", c) for c in run.commands()), needs=("command",))
run.done()
