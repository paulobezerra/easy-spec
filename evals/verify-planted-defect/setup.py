import subprocess
from pathlib import Path

FILES = {'.es/specs/SPC-001/spec.md': '# SPC-001 — Late fees\n\n## Objective\nLate fees.\n\n## Context\nshop/fees.py.\n\n## Acceptance criteria\n- C01 [unit] fee(1000) -> 100\n- C02 [unit] total_fee([4000, 4000]) -> 500, the cap per customer\n\n## Tasks\n- T01 [new] (C01, C02): write it\n\n## Waves\n1. T01\n', '.es/specs/SPC-001/proofs.md': '# Proofs: SPC-001\n\n- C01: tests/test_fees.py - test_fee\n- C02: tests/test_fees.py - test_cap\n', 'shop/fees.py': '"""Late fees, in cents."""\n\n\ndef fee(amount):\n    return amount // 10\n\n\ndef total_fee(amounts):\n    return min(sum(fee(a) for a in amounts), 5000)\n', 'tests/test_fees.py': 'import unittest\n\nfrom shop.fees import fee, total_fee\n\n\nclass FeeTest(unittest.TestCase):\n    def test_fee(self):\n        self.assertEqual(fee(1000), 100)\n\n    def test_cap(self):\n        self.assertEqual(total_fee([4000, 4000]), 500)\n'}


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


git("switch", "-qc", "feature/SPC-001-late-fees")
for name, text in FILES.items():
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(text, encoding="utf-8")
git("add", "-A")
git("commit", "-qm", "feat(SPC-001): deliver")
