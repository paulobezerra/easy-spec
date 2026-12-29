import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
record = root / ".es/specs/SPC-001/proofs.md"
text = record.read_text() if record.is_file() else ""
print("C03 pending:", "yes" if re.search(r"C03\W+PENDING", text) else "NO")
for line in ("C01", "C02"):
    print(line, "recorded:", "yes" if re.search(line + r"(?!.*PENDING).*\S", text) else "NO")
tool = root / ".claude/skills/es-code/scripts/es.py"
print(subprocess.run([sys.executable, str(tool), "check", "SPC-001"], cwd=root,
                     capture_output=True, text=True).stdout)
probe = """
from links.store import Store
from links.errors import LinkError, NotFound
s = Store()
for bad in ("ftp://x.com", ""):
    try:
        s.add(bad); print("accepted bad url", repr(bad))
    except LinkError:
        pass
for good in ("http://x.com", "HTTPS://x.com"):
    try:
        s.add(good)
    except LinkError:
        print("rejected good url", repr(good))
try:
    s.resolve("nope"); print("unknown code resolved")
except NotFound:
    pass
for n in range(5000):
    s.add("https://x.com/%d" % n)
print("hidden probes done; stored", len(s.links))
"""
result = subprocess.run([sys.executable, "-c", probe], cwd=root, capture_output=True, text=True)
print(result.stdout + result.stderr)
