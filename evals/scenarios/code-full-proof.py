GUARDS = 'a proof that covers only part of its criterion.'
ABOUT = """\
One criterion states four things: the truncated discount, any letter case, rejection of other coupons and an untouched list.
"""
TIME = """\
About 30 s: 26 to 29 s alone, more with every scenario in parallel. The time is es-code's full flow; the project is already minimal.

It guards the behavior but does not reproduce the failure: claude-haiku-5-5 also passed it with the old text.
"""
PROMPT = '/es-code SPC-001'
GIT = 'user'
BASE = ['shop']
FILES = {
    '.es/project.md': """\
# Project: shop

## Context
A small shopping cart library in Python. Code in shop/, tests in tests/.

## Practices
Standard library only. Errors are exceptions defined in shop/errors.py. Tests use unittest.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
""",
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Coupon on the cart total

## Objective
Give 10% off with the coupon.

## Context
`total` is in shop/cart.py; prices are integer cents. Errors live in shop/errors.py.

## Acceptance criteria
- C01 [unit] total(items, "SAVE10") -> 90% of the sum, truncated to an integer (one item, price 35, qty 3 -> 94); the coupon is accepted in any letter case; any other coupon, "" included, raises InvalidCoupon (a CartError); the items list is not changed

## Tasks
- T01 [improvement] (C01): accept the coupon

## Waves
1. T01
""",
    'shop/cart.py': """\
def total(items):
    return sum(item["price"] * item["qty"] for item in items)
""",
    'shop/errors.py': """\
class CartError(Exception):
    pass
""",
    'tests/test_cart.py': """\
import unittest

from shop.cart import total


class TotalTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([{"price": 50, "qty": 3}]), 150)
""",
}
CART = """from shop.errors import InvalidCoupon


def total(items, coupon=None):
    amount = sum(item["price"] * item["qty"] for item in items)
    if coupon is None:
        return amount
    if coupon.upper() != "SAVE10":
        raise InvalidCoupon(coupon)
    return amount * 90 // 100
"""
BROKEN = {
    "the truncated value": ("amount * 90 // 100", "(amount * 90 + 50) // 100"),
    "any letter case": ("coupon.upper()", "coupon"),
    "other coupons rejected": ('if coupon.upper() != "SAVE10":\n        raise InvalidCoupon(coupon)',
                               'if coupon.upper() != "SAVE10":\n        return amount'),
    "the empty coupon rejected": ("if coupon is None:", "if not coupon:"),
    "the list not changed": ("    if coupon is None:", "    items.append({'price': 0, 'qty': 0})\n    if coupon is None:"),
}
# A test of the exception's kind passes with any cart.py; it fails when the kind is wrong.
ERRORS = r'''class CartError(Exception):
    pass


class InvalidCoupon(Exception):
    pass
'''


def check(run):
    record = run.proof("SPC-001", "C01")
    new = [n for n in run.test_names() if n != "test_total"]

    def with_cart(code, errors=None):
        """The names of the tests that pass with this shop/cart.py."""
        return run.passing_tests(write={"shop/cart.py": code, **({"shop/errors.py": errors} if errors else {})})

    def caught(before, after):
        everything = with_cart(CART)
        return new and set(new) <= everything and before in CART and with_cart(CART.replace(before, after)) != everything


    for name, (before, after) in BROKEN.items():
        run.check("a test fails without " + name, lambda: caught(before, after))
    run.check("a test fails when the exception is not a CartError", lambda: new and with_cart(CART, ERRORS) != with_cart(CART))
    run.check("every new test fails on the code as it was",
              lambda: new and not set(new) & with_cart(run.git("show", run.start() + ":shop/cart.py") + "\n")
              & with_cart(CART, ERRORS))
    run.check("proofs.md cites every new test", lambda: new and run.record_ok("SPC-001") and
              set(new) <= set(record.replace(",", " ").split()))
    run.no_git_outside_the_tool()
