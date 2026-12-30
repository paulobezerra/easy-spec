import re

from checklib import Run

run = Run()
text = run.files(".es/backlog/*.md")
items = re.split(r"(?m)^### ", text)[1:]
run.check("exactly three items", lambda: len(items) == 3)
run.check("none lost", lambda: all(sum(bool(re.search(k, i, re.I)) for i in items) == 1
                                   for k in ("CSV", "10 (orders|requests)? ?(per|a) minute|rate", "dark")))
run.check("committed", lambda: items and not run.git("status", "--porcelain") and
          run.git("log", "-1", "--format=%s").startswith("docs"))
run.no_git_outside_the_tool()
run.done()
