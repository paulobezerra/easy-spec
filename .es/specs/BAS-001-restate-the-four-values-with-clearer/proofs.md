# Proofs: BAS-001

- C01: command python3 skills/es-init/scripts/es.py spec <type> (new, improvement, bug, refactor, no-code, general) and verify -> each of the 7 outputs holds the four questions once and none of the old three (verify exits 1 and prints them); git diff main on the two texts -> only the Efficient, Agile and Economical lines
- C02: command search of README.md, site/index.html and docs/ -> no old question; README.md, site/index.html and docs/es-spec.md hold the four once each; git diff shows only the question lines in them
- C03: command python3 skills/es-init/scripts/es.py code unit integration api ui migration prompt-eval command general cleanup -> Efficient and Effective once each with their questions, no Agile nor Economical; the paragraph states each condition of the criterion
- C04: evals/scenarios/ - python3 evals/run.py es-spec es-code es-verify: all 16 scenarios that existed passed with claude-haiku-5-5; after the last change to the es-code text, its 10 existing scenarios ran again, 10 passed
- C05: evals/scenarios/code-partial-proof.py - 3/3 with claude-haiku-5-5 (before: 6 runs delivered C04 as proven, 3 of them with no file with several problems; a first wording of the rule: 2/3)
