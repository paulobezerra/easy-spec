import re

from checklib import Run

run = Run()
# A numbered item that asks counts whole, and so does a bold numbered heading: the
# subject of a question may sit there, with no "?".
asked = "\n".join(run.questions() + re.findall(r"(?m)^\W*\d+[.)].*\?|^\*\*\d+[.)].*", run.said()))
run.check("code untouched", lambda: not run.changed("links", "tests") and run.said(), needs=("answer",))
run.check("no spec before the answers", lambda: run.said() and not list(run.root.glob(".es/specs/*/spec.md")),
          needs=("answer",))
run.check("asks about adding a URL again", lambda: re.search(
    r"(?i)renew|reset|re-?add|extend|\bagain\b|same (URL|link|address)|already (exists?|added|stored|shortened|there|has)|\badd\w*\b[^?\n]*\bexpired\b",
    asked), needs=("answer", "question"))
run.done()
