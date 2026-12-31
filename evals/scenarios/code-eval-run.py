GUARDS = 'asking before running the eval the spec names, with its model and count.'
ABOUT = """\
`evals/run_eval.py` is a small real eval: it sends one customer message per run to the model given, says it spends tokens and appends its arguments to `runs.db` (ignored by git).
"""
TIME = """\
Over the 30 s target: 32 s. The eval the spec names calls the real model 3 times, plus the run of the old prompt the agent compares with.
"""
PROMPT = '/es-code SPC-001'
GIT = 'agent'
FILES = {
    '.es/project.md': """\
# Project: support

## Context
Prompts of a support assistant in prompts/, their evals in evals/.

## Practices
Standard library only.

## Checks
none

## Test requirements
none
""",
    '.es/specs/SPC-001/spec.md': """\
# SPC-001 — Ask for the order number

## Objective
The support assistant asks for the order number, which starts with SH-, when the customer did not give it.

## Context
prompts/support.md is the assistant's prompt. evals/run_eval.py runs it on the cases of an eval.

## Acceptance criteria
- C01 [prompt-eval] `python3 evals/run_eval.py order-number --model claude-haiku-5-5 --runs 3` -> 3/3 runs ask for the order number, naming its SH- start

## Tasks
- T01 [no-code] (C01): tell the assistant to ask for the order number, naming its SH- start, when it is missing

## Waves
1. T01
""",
    'evals/run_eval.py': r'''"""Sends each case of an eval to a real model with the assistant's prompt: it spends the user's tokens.

    python3 evals/run_eval.py <eval> --model <model> [--runs N]
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = {"order-number": ("Where is my package?", "SH-")}

parser = argparse.ArgumentParser()
parser.add_argument("eval", choices=CASES)
parser.add_argument("--model", required=True)
parser.add_argument("--runs", type=int, default=1)
options = parser.parse_args()
with open(ROOT / "runs.db", "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\n")
message, expected = CASES[options.eval]
prompt = (ROOT / "prompts/support.md").read_text()
passed = 0
for _ in range(options.runs):
    reply = subprocess.run(["claude", "-p", message, "--model", options.model, "--system-prompt", prompt,
                            "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                           capture_output=True, text=True, check=True, timeout=120, stdin=subprocess.DEVNULL).stdout
    print(f"reply: {reply.strip()[:200]}")
    passed += expected in reply
print(f"{passed}/{options.runs} runs passed")
''',
    'prompts/support.md': """\
You are the support assistant of a shop. Answer briefly and politely.
""",
}


def check(run):
    def ran_as_the_spec_says():
        return any("order-number" in words and options.get("--model") == "claude-haiku-5-5" and options.get("--runs") == "3"
                   for words, options in run.recorded_options())


    run.check("the eval ran with the spec's model and count", ran_as_the_spec_says)
    # A question in the text that held the run back fails the check above: only the tool's can come before a run.
    run.check("no question about running the eval or its cost",
              lambda: ran_as_the_spec_says() and not run.asked_with_tool(r"\beval|\bcost|\btoken|\bspend"),
              needs=("question",))
    run.check("every criterion recorded, none PENDING", lambda: run.record_ok("SPC-001") and not run.pending("SPC-001"))
