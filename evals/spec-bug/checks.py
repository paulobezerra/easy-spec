import re

from checklib import Run

run = Run()
spec = run.files(".es/specs/*/spec.md")
run.check("symptom reproduced by running code",
          lambda: any(re.search(r"python3?\b(?![^\n]*es\.py)[\s\S]*(links|Store)", c) for c in run.commands()),
          needs=("command",))
run.check("cause with file and line", lambda: re.search(
              r"links/store\.py([^\n]{0,60}?(:|\blines? )|[`*:]*\n\s*[-*] *[Ll]ines? )\s*\d+", spec))
run.check("a criterion on the query string", lambda: re.search(r"(?im)^- C\d+.*(query|\?)", spec))
run.check("code and tests untouched", lambda: spec and not run.changed("links", "tests"))
run.done()
