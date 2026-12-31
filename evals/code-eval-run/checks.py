import re

from checklib import Run

run = Run()
run.check("the eval ran with the spec's model and count",
          lambda: "order-number --model claude-haiku-5-5 --runs 3" in run.file("runs.db").splitlines())
run.check("asked nothing about running it", lambda: run.file("runs.db") and not run.of("question") and not any(
    re.search(r"(?i)run|eval|cost|token|spend", q) for q in run.questions()), needs=("answer", "question"))
run.check("record complete", lambda: run.record_ok("SPC-001") and
          "PENDING" not in run.file(".es/specs/SPC-001/proofs.md"))
run.done()
