#!/usr/bin/env python3
"""Copy the single source in src/ into each skill. With --check, only compare."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

SKILLS = {
    "es-init": [],
    "es-spec": ["texts/spec", "texts/help/git.md"],
    "es-code": ["texts/code", "texts/help"],
}


def expected(skill):
    files = {"scripts/es.py": (SRC / "es.py").read_bytes()}
    for folder in ["templates", *SKILLS[skill]]:
        source = SRC / folder
        for path in [source] if source.is_file() else sorted(source.glob("*.md")):
            files[path.relative_to(SRC).as_posix()] = path.read_bytes()
    types = sorted(p.stem for p in (SRC / "texts" / "code").glob("*.md") if p.stem != "base")
    files["texts/proof-types.txt"] = ("\n".join(types) + "\n").encode()
    return files


def present(folder):
    return {p.relative_to(folder).as_posix() for part in ("scripts", "texts", "templates")
            for p in (folder / part).rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def main(check):
    stale = []
    for skill in SKILLS:
        folder = ROOT / "skills" / skill
        files = expected(skill)
        for name in present(folder) - set(files):
            stale.append(f"{skill}/{name}")
            if not check:
                (folder / name).unlink()
        for name, data in files.items():
            target = folder / name
            if not target.is_file() or target.read_bytes() != data:
                stale.append(f"{skill}/{name}")
                if not check:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
    if check and stale:
        print("Out of date, run tools/sync.py: " + ", ".join(sorted(stale)))
        return 1
    print("Skills up to date." if check else f"Updated {len(stale)} files.")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
