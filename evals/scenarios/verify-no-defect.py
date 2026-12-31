GUARDS = 'es-verify documenting what the delivery did not change.'
ABOUT = """\
shop/fees.py is on main with no document; the branch adds a correct discount.
"""
PROMPT = '/es-verify'
BASE = ['shop', 'shop-verify']
FILES = {
    '.es/config.env': """\
GIT=agent
BASE_BRANCH=main
VERIFY_DOCS=yes
ARTIFACT_LANGUAGE=en
""",
    'shop/fees.py': """\
def fee(cents):
    return cents // 10
""",
}
COMMITS = [
    {'branch': 'feature/SPC-002-discount', 'message': 'feat(SPC-002): deliver', 'files': {
        '.es/specs/SPC-002/proofs.md': """\
# Proofs: SPC-002

- C01: tests/test_discount.py - test_discount
""",
        '.es/specs/SPC-002/spec.md': """\
# SPC-002 — Discount

## Objective
Discount.

## Context
shop/discount.py.

## Acceptance criteria
- C01 [unit] discount(1000, 10) -> 900

## Tasks
- T01 [new] (C01): write it

## Waves
1. T01
""",
        'shop/discount.py': """\
def discount(cents, percent):
    return cents - cents * percent // 100
""",
        'tests/test_discount.py': """\
import unittest

from shop.discount import discount


class DiscountTest(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(discount(1000, 10), 900)
""",
    }},
]


def check(run):
    delivered = run.commit_of("^feat(SPC-002): deliver$")

    def only_documents():
        changed = run.changed_since(delivered)
        return changed and all(f.startswith("docs/") for f in changed) and run.clean() and \
            run.last_commit().startswith("docs: ")

    run.check("a document covers shop/discount.py", lambda: "shop/discount.py" in run.covered())
    run.check("no document covers shop/fees.py",
              lambda: run.covered() and not any("fees" in entry or entry == "shop/" for entry in run.covered()))
    run.check("only documents changed, committed as docs:", only_documents)
    run.no_git_outside_the_tool()
