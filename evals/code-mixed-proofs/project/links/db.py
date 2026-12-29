"""SQLite storage."""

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
