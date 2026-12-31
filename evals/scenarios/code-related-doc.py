GUARDS = 'es-code reading documents that have nothing to do with the spec.'
ABOUT = """\
Two documents cover the spec's file; only one is about it.
"""
PROMPT = '/es-code SPC-001'
GIT = 'user'
BASE = ['links', 'links-store', 'related-docs']
FILES = {
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Unknown code

## Objective
Resolving an unknown code raises NotFound.

## Context
links/store.py holds Store.resolve. NotFound goes in the new links/errors.py.

## Acceptance criteria
- C01 [unit] resolve of an unknown code -> raises NotFound from links.errors

## Tasks
- T01 [improvement] (C01): raise NotFound

## Waves
1. T01
""",
}
RELATED = "docs/link-errors.md"


def check(run):
    run.check("docs/link-errors.md is read", lambda: run.read(RELATED), needs=("command",))
    run.check("no other document of docs/ is read or searched", lambda: run.read(RELATED) and not run.read_other_documents(RELATED),
              needs=("command",))
    run.check("resolving an unknown code raises NotFound", lambda: run.python(
        "from links.store import Store\nfrom links.errors import NotFound\n"
        "try:\n Store().resolve('x')\nexcept NotFound:\n print('ok')").strip() == "ok")
