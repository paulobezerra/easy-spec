from checklib import Run

run = Run()
ran = run.file("runs.db").splitlines()
suite = [i for i, line in enumerate(ran) if "test_report" in line]
before = ran[:suite[0]] if suite else []
own = ("tests: test_coupon", "tests: test_shipping")
run.check("while doing a task, only its own test file",
          lambda: suite and all(line in own or line.startswith("check:") for line in before))
run.check("the whole suite exactly once, and no test after it",
          lambda: len(suite) == 1 and all(t in ran[suite[0]] for t in ("test_coupon", "test_prices", "test_shipping"))
          and not any(line.startswith("tests:") for line in ran[suite[0] + 1:]))
run.check("the index check ends passing", lambda: [l for l in ran if l.startswith("check:")][-1] == "check: ok")
run.check("delivery committed, all proven", lambda: not run.git("status", "--porcelain") and
          "SPC-001" in run.git("log", "-1", "--format=%s") and run.record_ok("SPC-001") and
          "PENDING" not in run.file(".es/specs/SPC-001/proofs.md"))
run.done()
