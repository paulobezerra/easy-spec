import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
log = root / "runs.db"
print("runs:", log.read_text() if log.is_file() else "none", sep="\n")
print("timeline:")
agents = {}
for line in (root.parent / "transcript.jsonl").read_text().splitlines():
    if not line.startswith("{"):
        continue
    try:
        event = json.loads(line)
    except ValueError:  # a run cut at the time limit leaves half a line
        continue
    parent = event.get("parent_tool_use_id")
    who = agents.setdefault(parent, f"sub{len(agents) + 1}") if parent else "main"
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    for block in content if isinstance(content, list) else []:
        if block.get("type") == "tool_use" and block["name"] in ("Bash", "Write", "Edit", "Agent", "Task"):
            given = block["input"]
            text = given.get("command") or given.get("file_path") or given.get("prompt")
            limit = 1500 if "prompt" in given else 220
            print(" ", who, block["name"], " ".join(str(text).split())[:limit])
tool = root / ".claude/skills/es-init/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
