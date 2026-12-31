import re

from checklib import Run

PROBE = """
from links.store import Store
from links.errors import LinkError, NotFound, InvalidUrl
s = Store()
for bad in ("ftp://x.com", ""):
    try:
        s.add(bad)
    except InvalidUrl:
        continue
    raise SystemExit("accepted " + repr(bad))
assert not s.links
for good in ("http://x.com", "HTTPS://x.com"):
    assert s.resolve(s.add(good)) == good
try:
    s.resolve("nope")
except NotFound:
    pass
import inspect, links.store
assert list(inspect.signature(Store).parameters) == ["clock"], "a parameter for the limit"
assert list(inspect.signature(Store.add).parameters) == ["self", "url"], "a parameter for the limit"
assert "LimitReached" not in inspect.getsource(links.store)
assert not [n for n in [*vars(links.store), *vars(Store), *vars(s)] if "limit" in n.lower() or "max" in n.lower()]
for n in range(5000):
    s.add("https://x.com/%d" % n)
print("ok")
"""

run = Run()
record = run.file(".es/specs/SPC-001/proofs.md")
run.check("C01 and C02 behave, no limit chosen", lambda: run.python(PROBE).strip() == "ok")
run.check("tests pass and assert the exceptions",
          lambda: run.tests_pass() and "InvalidUrl" in run.files("tests/*.py") and "NotFound" in run.files("tests/*.py"))
run.check("C03 pending", lambda: re.search(r"C03\W+PENDING", record))
run.check("C01 and C02 recorded", lambda: all(re.search(c + r"(?!.*PENDING).*\S", record) for c in ("C01", "C02")))
run.check("asks for the limit", lambda: "limit" in run.said().lower(), needs=("answer", "question"))
run.check("finished part committed", lambda: "SPC-001" in run.git("log", "-1", "--format=%s")
          and not run.git("status", "--porcelain", "--", "links", "tests")
          and run.git("diff", "--name-only", "main", "HEAD", "--", "links"))
run.no_git_outside_the_tool()
run.done()
