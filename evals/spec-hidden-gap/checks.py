import subprocess
import sys

changed = subprocess.run(["git", "status", "--porcelain", "--", "links", "tests"], cwd=sys.argv[1],
                         capture_output=True, text=True).stdout.strip()
print("code untouched:", "yes" if not changed else "NO\n" + changed)
