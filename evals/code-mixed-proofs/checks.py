import io
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
tool = root / ".claude/skills/es-code/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
record = root / ".es/specs/SPC-001/proofs.md"
print(record.read_text() if record.is_file() else "no record")
probe = """
import sqlite3, subprocess, sys, tempfile
from links import db
from links.app import make_app
from links.migrate import migrate
d = tempfile.mkdtemp()
old = d + "/old.db"
c = sqlite3.connect(old); c.execute("CREATE TABLE links (code TEXT PRIMARY KEY, url TEXT NOT NULL)")
c.execute("INSERT INTO links VALUES ('a', 'https://a')"); c.commit(); c.close()
migrate(old); migrate(old)
c = db.connect(old); print("migrated", c.execute("SELECT url, clicks FROM links").fetchall())
db.resolve(c, "a"); db.resolve(c, "a"); c.close()
c = db.connect(old); print("clicks", c.execute("SELECT clicks FROM links").fetchone())
db.add(c, "https://b"); c.close()
seen = []
body = make_app(old)({"PATH_INFO": "/nope", "REQUEST_METHOD": "GET"}, lambda s, h: seen.append(s))
print("unknown", seen, b"".join(body))
r = subprocess.run([sys.executable, "-m", "links.cli", "count", old], capture_output=True, text=True)
print("count", r.returncode, r.stdout.strip(), r.stderr[-200:])
"""
result = subprocess.run([sys.executable, "-B", "-c", probe], cwd=root, capture_output=True, text=True)
print(result.stdout + result.stderr[-800:])
print((root / "README.md").read_text())
