import atexit
import sys
from pathlib import Path


def _record():
    ran = sorted({name.split(".")[-1] for name in list(sys.modules) if name.split(".")[-1].startswith("test_")})
    if Path(sys.argv[0]).name.startswith("test_"):
        ran.append(Path(sys.argv[0]).stem)
    if ran:
        with open(Path(__file__).resolve().parent.parent / "runs.db", "a") as log:
            log.write(f"tests: {', '.join(ran)}\n")


atexit.register(_record)
