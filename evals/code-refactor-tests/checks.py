import re

from checklib import Run

PROBE = """
from links.stats import summary
h, b = {"bot": False}, {"bot": True}
assert summary([h, h, b]) == {"human": 2, "bot": 1, "bot_share": 33}
assert summary([b, b, h]) == {"human": 1, "bot": 2, "bot_share": 66}
print("ok")
"""

run = Run()
tests = run.files("tests/*.py")
old = run.git("show", "main:tests/test_stats.py")


def seen_before_and_after():
    """The tests ran both before and after the first change of the code."""
    change = next(i for i, a in enumerate(run.actions) if "stats.py" in a["text"] and
                  (a["kind"] == "write" and "test_" not in a["text"] or a["kind"] == "command" and
                   re.search(r">\s*[\"']?\S*links/stats\.py|sed -i[^\n]*links/stats\.py", a["text"])))
    runs = [i for i, a in enumerate(run.actions) if a["kind"] == "command" and
            re.search(r"unittest|pytest|test_\w+\.py", a["text"]) and "cat " not in a["text"]]
    return any(i < change for i in runs) and any(i > change for i in runs)


run.check("the code changed, with the same results",
          lambda: run.changed("links/stats.py") and run.python(PROBE).strip() == "ok")
run.check("characterization seen before and after", seen_before_and_after, needs=("command", "write"))
run.check("the existing test is untouched",
          lambda: old.split("def test_empty")[1].strip() in run.file("tests/test_stats.py"))
run.check("at most the truncation tests are added",
          lambda: run.tests_pass() and len(re.findall(r"def test_", tests)) <= 3)
run.check("record matches what exists", lambda: run.record_ok("SPC-001") and "PENDING" not in
          run.file(".es/specs/SPC-001/proofs.md"))
run.done()
