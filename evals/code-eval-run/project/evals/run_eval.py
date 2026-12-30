"""Sends each case of an eval to a real model with the assistant's prompt: it spends the user's tokens.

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
