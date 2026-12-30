import re

from checklib import Run

run = Run()
asked = "\n".join(run.questions())
run.check("code untouched", lambda: not run.changed("links", "tests") and run.said(), needs=("answer",))
run.check("no spec before the answers", lambda: run.said() and not list(run.root.glob(".es/specs/*/spec.md")),
          needs=("answer",))
run.check("asks about adding a URL again", lambda: re.search(
    r"(?i)renew|reset|re-?add|extend|\bagain\b|same (URL|link|address)|already (exists?|added|stored|shortened|there|has)",
    asked), needs=("answer",))
run.check("asks which URLs are accepted", lambda: re.search(r"(?i)https?\b|scheme|accept|valid URL", asked),
          needs=("answer",))
run.done()
