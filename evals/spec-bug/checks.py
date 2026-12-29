import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
changed = subprocess.run(["git", "status", "--porcelain", "--", "links", "tests"], cwd=root,
                         capture_output=True, text=True).stdout.strip()
print("code untouched:", "yes" if not changed else "NO " + changed)
tool = root / ".claude/skills/es-spec/scripts/es.py"
for spec in sorted(root.glob(".es/specs/*/spec.md")):
    print(subprocess.run([sys.executable, str(tool), "check", str(spec)], cwd=root,
                         capture_output=True, text=True).stdout)
    print(spec.read_text())
