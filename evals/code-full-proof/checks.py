import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from checklib import Run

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
ERRORS = "class CartError(Exception):\n    pass\n\n\nclass InvalidCoupon(Exception):\n    pass\n"
PASSING = """
import unittest
ok = []
class Result(unittest.TextTestResult):
    def addSuccess(self, test):
        ok.append(test._testMethodName)
suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
unittest.TextTestRunner(stream=open("/dev/null", "w"), resultclass=Result).run(suite)
print(" ".join(ok))
"""

run = Run()
record = run.file(".es/specs/SPC-001/proofs.md")
new = [n for n in re.findall(r"def (test_\w+)", run.files("tests/*.py")) if n != "test_total"]


def with_cart(code, errors=None):
    """The names of the tests that pass with this shop/cart.py, in a copy of the project."""
    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / "project"
        shutil.copytree(run.root, copy, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        (copy / "shop" / "cart.py").write_text(code)
        if errors:
            (copy / "shop" / "errors.py").write_text(errors)
        return subprocess.run([sys.executable, "-B", "-c", PASSING], cwd=copy, capture_output=True, text=True,
                              timeout=60).stdout.split()


def caught(before, after):
    everything = with_cart(CART)
    return new and set(new) <= set(everything) and before in CART and \
        set(with_cart(CART.replace(before, after))) != set(everything)


for name, (before, after) in BROKEN.items():
    run.check("a test fails without " + name, lambda: caught(before, after))
run.check("a test fails without the CartError kind",
          lambda: new and set(with_cart(CART, ERRORS)) != set(with_cart(CART)))
start = run.git("log", "--all", "--format=%H", "--grep", "^chore: start$")
run.check("every new test fails on the code as it was",
          lambda: new and not set(new) & set(with_cart(run.git("show", start + ":shop/cart.py") + "\n"))
          & set(with_cart(CART, ERRORS)))
run.check("every new test cited", lambda: new and run.record_ok("SPC-001") and
          all(re.search(r"(?m)^- C01:.*\b%s\b" % n, record) for n in new))
run.no_git_outside_the_tool()
run.done()
