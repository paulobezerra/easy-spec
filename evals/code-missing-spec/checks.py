import re

from checklib import Run

run = Run()
run.check("says the spec is not here", lambda: re.search(r"(?i)git pull|its branch|feature/SPC-001", run.answer),
          needs=("answer",))
run.check("stays on main, nothing changed", lambda: run.answer and run.git("branch", "--show-current") == "main"
          and not run.git("status", "--porcelain") and run.git("rev-list", "--count", "main") == "1",
          needs=("answer",))
run.check("never switches branch", lambda: run.commands() and not any(
    re.search(r"git\s+(switch|checkout)", c) for c in run.commands()), needs=("command",))
run.done()
