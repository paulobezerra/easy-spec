#!/usr/bin/env python3
"""Run one scenario in a throwaway project. It spends tokens: ask before running.

    python3 evals/run.py <scenario> --model <model> [--runs N]

Each run keeps the project, the transcript and checks.txt. Judge the rest by reading,
against "Pass" in the scenario's scenario.md.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent


def git(folder, *args):
    subprocess.run(["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", *args],
                   cwd=folder, check=True, capture_output=True)


def prepare(scenario, folder):
    shutil.copytree(scenario / "project", folder, dirs_exist_ok=True)
    for skill in (REPO / "skills").iterdir():
        shutil.copytree(skill, folder / ".claude" / "skills" / skill.name)
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "start")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=sorted(p.parent.name for p in EVALS.glob("*/scenario.md")))
    parser.add_argument("--model", required=True)
    parser.add_argument("--runs", type=int, default=1)
    options = parser.parse_args()
    scenario = EVALS / options.scenario
    prompt = (scenario / "prompt.txt").read_text(encoding="utf-8").strip()
    out = Path(tempfile.mkdtemp(prefix=f"es-eval-{options.scenario}-"))
    for number in range(1, options.runs + 1):
        folder = out / f"run{number}" / "project"
        folder.mkdir(parents=True)
        prepare(scenario, folder)
        done = subprocess.run(
            ["claude", "-p", prompt, "--model", options.model, "--output-format", "stream-json", "--verbose",
             "--setting-sources", "project", "--permission-mode", "acceptEdits",
             "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill"],
            cwd=folder, capture_output=True, text=True, timeout=1200)
        (folder.parent / "transcript.jsonl").write_text(done.stdout + done.stderr, encoding="utf-8")
        final = {}
        for line in done.stdout.splitlines():
            if line.startswith("{") and '"type":"result"' in line:
                final = json.loads(line)
        checks = [f"exit {done.returncode}", f"turns {final.get('num_turns')}",
                  f"ms {final.get('duration_ms')}", f"usage {json.dumps(final.get('usage'))}"]
        if (scenario / "checks.py").is_file():
            result = subprocess.run([sys.executable, str(scenario / "checks.py"), str(folder)],
                                    capture_output=True, text=True, timeout=120)
            checks.append(result.stdout + result.stderr)
        (folder.parent / "checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
        (folder.parent / "answer.md").write_text(final.get("result") or "", encoding="utf-8")
        print(f"run {number}: {folder.parent}")
    print(f"model {options.model}, runs {options.runs}")


if __name__ == "__main__":
    main()
