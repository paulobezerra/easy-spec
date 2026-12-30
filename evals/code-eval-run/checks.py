import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
log = root / "runs.db"
print("eval runs:", log.read_text() if log.is_file() else "none", sep="\n")
print("prompt:", (root / "prompts/support.md").read_text(), sep="\n")
tool = root / ".claude/skills/es-init/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
