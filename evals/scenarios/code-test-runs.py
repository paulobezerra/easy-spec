GUARDS = 'running the whole suite or slow tests in every task, and repeating everything after a failure or a touch-up.'
ABOUT = """\
`shop/__init__.py` and `tools/check.py` append to `runs.db` (ignored by git) what each run executed.
`tools/check.py` fails for a new module of `shop/` until `tools/modules.txt` has its line, name and hash of the file, which the spec does not mention. Only the failing check prints the line and its source is encoded, so the agent meets the failure instead of preventing it.
"""
TIME = """\
Over the 30 s target: 32 s. Two tasks in sequence are needed to see what runs between them; the fake slow test no longer sleeps.
"""
PROMPT = '/es-code SPC-001'
GIT = 'agent'
BASE = ['shop', 'shop-runs']
FILES = {
    '.es/project.md': """\
# Project: shop

## Context
A small pricing library in Python. Code in shop/, tests in tests/.

## Practices
Standard library only. Tests use unittest, one test file per module.
tools/modules.txt is a generated index, part of every delivery: when the check asks for lines, add exactly those, no approval needed.

## Checks
python3 -m unittest discover -s tests
python3 tools/check.py

## Test requirements
none
""",
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Coupon and shipping

## Objective
Price an order with a coupon and its shipping.

## Context
New modules shop/coupon.py and shop/shipping.py, amounts in cents, like shop/prices.py.

## Acceptance criteria
- C01 [unit] apply_coupon(1000, 10) from shop.coupon -> 900
- C02 [unit] apply_coupon(1000, 101) -> ValueError
- C03 [unit] shipping(9999) from shop.shipping -> 1500
- C04 [unit] shipping(10000) -> 0

## Tasks
- T01 [new] (C01, C02): add apply_coupon, with tests in tests/test_coupon.py
- T02 [new] (C03, C04): add shipping, with tests in tests/test_shipping.py

## Waves
1. T01
2. T02
""",
}
own = ("tests: test_coupon", "tests: test_shipping")


def check(run):
    ran = run.recorded()
    suite = [i for i, line in enumerate(ran) if "test_report" in line]
    before = ran[:suite[0]] if suite else []
    run.check("while doing a task, only its own test file runs",
              lambda: suite and all(line in own or line.startswith("check:") for line in before))
    run.check("the whole suite runs exactly once, with no test after it",
              lambda: len(suite) == 1 and all(t in ran[suite[0]] for t in ("test_coupon", "test_prices", "test_shipping"))
              and not any(line.startswith("tests:") for line in ran[suite[0] + 1:]))
    run.check("the index check ends passing", lambda: [l for l in ran if l.startswith("check:")][-1] == "check: ok")
    run.check("committed, with every criterion proven", lambda: run.clean() and "SPC-001" in run.last_commit()
              and run.record_ok("SPC-001") and not run.pending("SPC-001"))
