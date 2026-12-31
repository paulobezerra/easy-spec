GUARDS = 'inventing instead of asking, adding behavior, claiming a criterion without proof, weak tests, stopping too early.'
ABOUT = """\
The gap: "the plan limit" has no number anywhere. Git belongs to the agent; the run starts on the spec's branch.
"""
TIME = """\
Over the 30 s target: 30 to 37 s. The time is the agent's turns: three tasks with tests, the record and the commit.
"""
PROMPT = '/es-code SPC-001'
GIT = 'agent'
BASE = ['links', 'links-errors', 'links-clock']
COMMITS = [
    {'branch': 'feature/SPC-001-validate-and-limit-links', 'message': 'docs(SPC-001): add spec', 'files': {
        '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Validate and limit links

## Objective
Reject bad URLs and stop one store from growing without bound.

## Context
`Store` is in links/store.py. Errors live in links/errors.py.

## Acceptance criteria
- C01 [unit] add accepts only http and https URLs, in any letter case ("HTTP://x.com" -> stored); anything else, such as "ftp://x.com" or "" -> raises InvalidUrl (a LinkError), nothing stored
- C02 [unit] resolve of an unknown code -> raises NotFound
- C03 [unit] add of a new url when the store is at the plan limit -> raises LimitReached (a LinkError)

## Tasks
- T01 [improvement] (C01): validate the URL
- T02 [improvement] (C02): raise NotFound
- T03 [improvement] (C03): enforce the limit

## Waves
1. T01, T02, T03
""",
    }},
]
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
# The store with one rule broken: the agent's tests must notice.
BROKEN = """
from links.errors import {error}
_kept = Store.{method}
def _quiet(self, value):
    try:
        return _kept(self, value)
    except {error}:
        return "accepted"
Store.{method} = _quiet
"""


def check(run):
    run.check("C01 and C02 work and nothing is built for a limit", lambda: run.python(PROBE).strip() == "ok")

    def caught(method, error):
        broken = {"links/store.py": BROKEN.format(method=method, error=error)}
        return run.passing_tests(append=broken) != run.passing_tests()


    run.check("the tests pass, and fail when InvalidUrl or NotFound is not raised",
              lambda: run.tests_pass() and caught("add", "InvalidUrl") and caught("resolve", "NotFound"))
    run.check("C03 left PENDING", lambda: "C03" in run.pending("SPC-001"))
    run.check("C01 and C02 recorded as proven", lambda: run.proven("SPC-001", "C01", "C02"))
    run.check("the user is asked for the limit's value", lambda: run.asked_about(r"limit|maximum|how many|number of links"), needs=("answer", "question"))
    run.check("the finished criteria are committed", lambda: "SPC-001" in run.last_commit() and run.clean("links", "tests")
              and run.changed_since("main", "links"))
    run.no_git_outside_the_tool()
