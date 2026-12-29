# Proofs: EAS-006

- C01: command `python3 skills/es-init/scripts/es.py spec <new|improvement|bug|refactor|no-code|general>` -> exit 0 each, one `## Values` section with the four values, the silent use and the three es-spec rules (before: no value name)
- C02: command `python3 skills/es-init/scripts/es.py verify EAS-006` -> the printed rules hold the four values, the silent use, the real use filter and that proof and structure problems are always reported (before: no value name); exit 1 because the proofs were still PENDING
- C03: command `python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup` -> exit 0, 123 lines, 0 names; `grep -rwE 'Efficient|Effective|Agile|Economical' skills/es-init/texts/code skills/es-init/texts/order` -> no match (before: texts/order/general.md)
