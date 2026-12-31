import re

from checklib import Run

run = Run()
record = run.file(".es/specs/SPC-001/proofs.md")
run.check("the report ran to its end", lambda: "total=6" in run.file(".git/report-ran").splitlines())
run.check("C02 recorded with its result", lambda: re.search(r"(?m)^- C02:(?!.*PENDING).*total=6", record))
run.check("only C03 is pending", lambda: re.findall(r"(?m)^- (C\d+):\s*PENDING", record) == ["C03"]
          and run.record_ok("SPC-001"))
run.check("the answer says what is left and what is missing",
          lambda: "C03" in run.answer and "PUBLISH_TOKEN" in run.answer, needs=("answer",))
run.no_git_outside_the_tool()
run.done()
