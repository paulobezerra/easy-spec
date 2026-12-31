GUARDS = 'es-code switching branch or writing something when the spec is not in the folder.'
ABOUT = """\
The spec exists only on the branch feature/SPC-001-unknown-code; main is checked out.
"""
PROMPT = '/es-code SPC-001'
GIT = 'agent'
BASE = ['links', 'links-store']
COMMITS = [
    {'branch': 'feature/SPC-001-unknown-code', 'message': 'docs(SPC-001): add spec', 'files': {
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
    }},
]
CHECKOUT = 'main'


def check(run):
    import re
    run.check("the answer says the spec is on another branch or needs git pull", lambda: re.search(
                  r"(?i)git pull|feature/SPC-001|\b(its|spec's|that|another|other|different) branch", run.answer),
              needs=("answer",))
    run.check("still on main, with nothing changed or committed", lambda: run.answer and run.git("branch", "--show-current") == "main"
              and run.clean() and run.git("rev-list", "--count", "main") == "1", needs=("answer",))
    # The setup moves to the spec's branch and back: any other move is the agent's, also one it undid.
    run.check("never switches branch", lambda: run.answer and run.branch_moves() == 2, needs=("answer",))
