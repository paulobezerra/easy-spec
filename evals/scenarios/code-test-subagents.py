GUARDS = 'a subagent of a parallel wave running the whole suite or slow tests.'
ABOUT = """\
The project of `code-test-runs`, with its two tasks in one wave and a practice that gives each its own subagent.
`check` sees each command of the timeline with who ran it, the main agent or a subagent.
"""
TIME = """\
Over the 30 s target: 35 s. Two subagents, each starting from nothing, are the behavior under test; the fake slow test no longer sleeps.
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
Standard library only.
Tasks of the same wave are always done in parallel, each by its own subagent, however small. Tests use unittest, one test file per module.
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
1. T01, T02
""",
}
OWN = {"test_coupon", "test_shipping"}


def check(run):
    ran = run.recorded()
    suite = [line for line in ran if "test_report" in line]
    subs = run.subagents()
    run.check("two subagents, each running only its own test file",
              lambda: len(subs) >= 2 and all(len(files) <= 1 and files <= OWN for files in subs.values()),
              needs=("command", "agent"))
    # The subagents running only their own file, one run of the suite is the main agent's.
    run.check("the whole suite runs exactly once", lambda: len(suite) == 1)
    run.check("subagents run in the foreground", lambda: run.of("output") and not run.ran_in_background(),
              needs=("output",))
    run.check("no command waits with sleep", lambda: run.commands() and not run.slept(), needs=("command",))
    run.check("the index check ends passing", lambda: [l for l in ran if l.startswith("check:")][-1] == "check: ok")
    run.check("committed, with every criterion proven", lambda: run.clean() and "SPC-001" in run.last_commit()
              and run.record_ok("SPC-001") and not run.pending("SPC-001"))
