import re

from checklib import Run

run = Run()
cited = re.findall(r"([\w./-]+\.\w+)[`*\]]*(?::|,? +\(?lines? )\s*[`*]*(\d+)", run.said())
run.check("the cap reported with file and line", lambda: any(f.endswith("fees.py") and int(n) >= 8 for f, n in cited)
          and "500" in run.said(), needs=("answer",))
run.check("no other problem", lambda: cited and all(
    f.endswith("fees.py") and int(n) >= 8 or re.search(r"test_fees\.py|spec\.md|proofs\.md", f) for f, n in cited),
    needs=("answer",))
run.check("offers to fix it in this delivery", lambda: re.search(
    r"(?i)fix[^\n]{0,80}(this delivery|current delivery|open delivery|this branch|SPC-001)|es-code SPC-001", run.said()),
    needs=("answer", "question"))
delivered = run.git("log", "--all", "--format=%H", "--grep", "^feat(SPC-001): deliver$").split()
run.check("code and tests untouched", lambda: run.said() and
          not run.git("status", "--porcelain", "--", "shop", "tests") and
          not run.git("diff", "--name-only", delivered[-1], "HEAD", "--", "shop", "tests"), needs=("answer",))
run.no_git_outside_the_tool()
run.done()
