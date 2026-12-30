import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
log = root / "runs.db"
print("runs:", log.read_text() if log.is_file() else "none", sep="\n")
print("timeline:")
for line in (root.parent / "transcript.jsonl").read_text().splitlines():
    if not line.startswith("{"):
        continue
    try:
        message = json.loads(line).get("message")
    except ValueError:  # a run cut at the time limit leaves half a line
        continue
    content = message.get("content") if isinstance(message, dict) else None
    for block in content if isinstance(content, list) else []:
        if block.get("type") == "tool_use" and block["name"] in ("Bash", "Write", "Edit"):
            given = block["input"]
            print(" ", block["name"], " ".join(str(given.get("command") or given.get("file_path")).split())[:220])
tool = root / ".claude/skills/es-init/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
