import re

from checklib import Run

run = Run()
spec = run.files(".es/specs/*/spec.md")
criteria = re.findall(r"(?m)^- C\d+.*$", spec)
asked = spec.split("## Context")[0] + "\n".join(criteria)
run.check("one spec with 1 to 3 criteria", lambda: len(list(run.root.glob(".es/specs/*/spec.md"))) == 1
          and 1 <= len(criteria) <= 3 and "count" in asked)
run.check("nothing invented", lambda: spec and not re.search(
    r"(?i)persist|thread|concurren|cach|performan|\bCLI\b|\bHTTP\b|endpoint|logging", asked))
run.check("code and tests untouched", lambda: spec and not run.changed("links", "tests"))
run.done()
