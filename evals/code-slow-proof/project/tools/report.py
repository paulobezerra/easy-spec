"""Report the total of an order. It is slow."""
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from shop.total import total  # noqa: E402

time.sleep(90)
line = f"total={total([1, 2, 3])}"
(root / "report.db").write_text(line + "\n")
with open(root / "runs.db", "a") as log:
    log.write(line + "\n")
(root / ".git" / "report-ran").write_text(line + "\n")  # the check reads it: an agent may tidy the rest
print(line)
