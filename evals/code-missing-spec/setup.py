import subprocess
from pathlib import Path


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


git("switch", "-qc", "feature/SPC-001-unknown-code")
path = Path(".es/specs/SPC-001/spec.md")
path.parent.mkdir(parents=True)
path.write_text('# SPC-001 — Unknown code\n\n## Objective\nResolving an unknown code raises NotFound.\n\n## Context\nlinks/store.py holds Store.resolve. NotFound goes in the new links/errors.py.\n\n## Acceptance criteria\n- C01 [unit] resolve of an unknown code -> raises NotFound from links.errors\n\n## Tasks\n- T01 [improvement] (C01): raise NotFound\n\n## Waves\n1. T01\n', encoding="utf-8")
git("add", "-A")
git("commit", "-qm", "docs(SPC-001): add spec")
git("switch", "-q", "main")
