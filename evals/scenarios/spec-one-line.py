GUARDS = 'a one-line request becoming a big spec, with proofs and behavior nobody asked for.'
ABOUT = """\
A one-line request with nothing left open.
"""
PROMPT = '/es-spec Add Store.count(), which returns the number of links the store holds.'
GIT = 'user'
BASE = ['links', 'links-store']


def check(run):
    import re
    spec = run.files(".es/specs/*/spec.md")
    asked = run.before_section("Context") + "\n".join(run.criteria())
    run.check("one spec, with 1 to 3 criteria about count",
              lambda: len(run.specs()) == 1 and 1 <= len(run.criteria()) <= 3 and "count" in asked)
    run.check("nothing invented: no persistence, threads, cache, CLI or API", lambda: spec and not re.search(
        r"(?i)persist|thread|concurren|cach|performan|\bCLI\b|\bHTTP\b(?!://)|endpoint|logging", asked))
    run.check("code and tests untouched", lambda: spec and not run.changed("links", "tests"))
