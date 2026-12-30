import subprocess
from pathlib import Path

FILES = {'.es/specs/SPC-002/spec.md': '# SPC-002 — Discount\n\n## Objective\nDiscount.\n\n## Context\nshop/discount.py.\n\n## Acceptance criteria\n- C01 [unit] discount(1000, 10) -> 900\n\n## Tasks\n- T01 [new] (C01): write it\n\n## Waves\n1. T01\n', '.es/specs/SPC-002/proofs.md': '# Proofs: SPC-002\n\n- C01: tests/test_discount.py - test_discount\n', 'shop/discount.py': 'def discount(cents, percent):\n    return cents - cents * percent // 100\n', 'tests/test_discount.py': 'import unittest\n\nfrom shop.discount import discount\n\n\nclass DiscountTest(unittest.TestCase):\n    def test_discount(self):\n        self.assertEqual(discount(1000, 10), 900)\n'}


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


git("switch", "-qc", "feature/SPC-002-discount")
for name, text in FILES.items():
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(text, encoding="utf-8")
git("add", "-A")
git("commit", "-qm", "feat(SPC-002): deliver")
