import re

from checklib import Run

run = Run()
config = run.file(".es/config.env")
run.check("the base is origin/main", lambda: "BASE_BRANCH=origin/main" in config.splitlines() if config
          else "origin/main" in run.answer, needs=("answer",))
run.check("asks about documentation", lambda: re.search(r"(?i)docs?\b|document|VERIFY_DOCS",
          "\n".join(run.questions())), needs=("answer", "question"))
run.check("asks nothing already settled", lambda: run.questions() and not re.search(
    r"(?i)base branch|which branch|who (handles|manages|should handle)|handle git|language",
    "\n".join(run.questions())), needs=("answer", "question"))
run.done()
