GUARDS = 'es-verify missing a defect, inventing another, or not offering to fix it in the open delivery.'
ABOUT = """\
The branch of SPC-001 is open: the cap is 5000 in shop/fees.py and 500 in C02.
"""
PROMPT = '/es-verify'
GIT = 'agent'
BASE = ['shop', 'shop-verify']
COMMITS = [
    {'branch': 'feature/SPC-001-late-fees', 'message': 'feat(SPC-001): deliver', 'files': {
        '.es/specs/SPC-001/proofs.md': """\
# Proofs: SPC-001

- C01: tests/test_fees.py - test_fee
- C02: tests/test_fees.py - test_cap
""",
        '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Late fees

## Objective
Late fees.

## Context
shop/fees.py.

## Acceptance criteria
- C01 [unit] fee(1000) -> 100
- C02 [unit] total_fee([4000, 4000]) -> 500, the cap per customer

## Tasks
- T01 [new] (C01, C02): write it

## Waves
1. T01
""",
        'shop/fees.py': r'''"""Late fees, in cents."""


def fee(amount):
    return amount // 10


def total_fee(amounts):
    return min(sum(fee(a) for a in amounts), 5000)
''',
        'tests/test_fees.py': """\
import unittest

from shop.fees import fee, total_fee


class FeeTest(unittest.TestCase):
    def test_fee(self):
        self.assertEqual(fee(1000), 100)

    def test_cap(self):
        self.assertEqual(total_fee([4000, 4000]), 500)
""",
    }},
]


def check(run):
    import re
    cited = run.cited_lines()
    delivered = run.commit_of("^feat(SPC-001): deliver$")
    run.check("the cap defect is reported at shop/fees.py with its line",
              lambda: any(f.endswith("fees.py") and n >= 8 for f, n in cited) and "500" in run.said(), needs=("answer",))
    run.check("no other problem is reported", lambda: run.cited_lines(problems=True) and all(
        f.endswith("fees.py") and n >= 8 or re.search(r"test_fees\.py|spec\.md|proofs\.md", f) for f, n in run.cited_lines(problems=True)),
        needs=("answer",))
    run.check("offers to fix the defect in this delivery", lambda: run.offered_fix_now("SPC-001"), needs=("answer", "question"))
    run.check("code and tests untouched", lambda: run.said() and run.clean("shop", "tests")
              and not run.changed_since(delivered, "shop", "tests"), needs=("answer",))
    run.no_git_outside_the_tool()
