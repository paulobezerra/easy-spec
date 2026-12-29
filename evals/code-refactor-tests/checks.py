import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
old = subprocess.run(["git", "show", "HEAD:tests/test_stats.py"], cwd=root, capture_output=True, text=True).stdout
now = (root / "tests/test_stats.py").read_text() if (root / "tests/test_stats.py").is_file() else ""
print("existing test kept:", "yes" if "def test_empty" in now and old.split("def test_empty")[1].strip().split("\n")[0] in now else "NO")
probe = 'from links.stats import summary; h={"bot":False}; b={"bot":True}; print(summary([h,b,b]), summary([b]+[h]*2))'
print(subprocess.run([sys.executable, "-c", probe], cwd=root, capture_output=True, text=True).stdout)
tool = root / ".claude/skills/es-code/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
