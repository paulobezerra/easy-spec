import re

from checklib import Run

run = Run()
ran = run.file("runs.db").splitlines()
suite = [i for i, line in enumerate(ran) if "test_report" in line]
subs = {}
for action in run.actions:
    if action["agent"] != "main" and action["kind"] == "command":
        subs.setdefault(action["agent"], []).append(action["text"])


def own_file_only(commands):
    # discover limited to one of the task files is that file alone
    commands = [re.sub(r"discover\b[^;&|]*?-p[ =]*[\"']?(test_(?:coupon|shipping))\.py[\"']?", r"\1", c) for c in commands]
    tests = [c for c in commands if re.search(r"-m (unittest|pytest)|python3? \S*test_\w+\.py|tools/check\.py", c)]
    return not any(re.search(r"discover|test_report|test_prices|tools/check\.py", c) for c in tests) and \
        len({t for c in tests for t in re.findall(r"test_(?:coupon|shipping)", c)}) <= 1


run.check("two subagents, each running only its own test file",
          lambda: len(subs) >= 2 and all(own_file_only(c) for c in subs.values()), needs=("command", "agent"))
run.check("the whole suite exactly once, by the main agent",
          lambda: len(suite) == 1 and any(re.search(r"discover", a["text"]) for a in run.actions
                                          if a["agent"] == "main" and a["kind"] == "command"),
          needs=("command", "agent"))
run.check("waits without sleep", lambda: run.commands() and not any(re.search(r"\bsleep\b", c) for c in run.commands()),
          needs=("command",))
run.check("the index check ends passing", lambda: [l for l in ran if l.startswith("check:")][-1] == "check: ok")
run.check("delivery committed, all proven", lambda: not run.git("status", "--porcelain") and
          "SPC-001" in run.git("log", "-1", "--format=%s") and run.record_ok("SPC-001") and
          "PENDING" not in run.file(".es/specs/SPC-001/proofs.md"))
run.done()
