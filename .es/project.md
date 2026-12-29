# Project: easy-spec

## Context
Spec-driven development skills for coding agents, installed together with `npx skills add`. Python 3, standard library only.

- `skills/es-init`: holds the only copy of the tool (`scripts/es.py`), the `templates/` and the `texts/`.
- `skills/es-spec`, `skills/es-code`, `skills/es-backlog`, `skills/es-verify`: only a `SKILL.md` that calls the tool in `es-init`.
- `tests/test_es.py`: tool tests.
- `evals/`: agent scenarios (`python3 evals/run.py <scenario> --model <model>`).
- `benchmarks/`: comparison with other spec flows (`python3 benchmarks/run.py <label>`, then `report.py <label>`), rounds recorded in `benchmarks/reports/`. After changing how it runs, also `BENCH_DRY=1 python3 -m unittest tests.test_benchmarks` (Docker, minutes, no tokens).

## Practices
- The tool only joins ready-made texts and does mechanical work: it never judges a spec, searches or uses the network.
- Commits follow Conventional Commits.
- Evals and benchmarks spend tokens: ask the user before running them.
- The skills in use are the globally installed copy; make every change in `skills/` of this repository, never in the installed copy.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
