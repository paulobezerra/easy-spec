# Project: easy-spec

## Context
Spec-driven development skills for coding agents, installed together with `npx skills add`. Python 3, standard library only.

- `skills/es-init`: holds the only copy of the tool (`scripts/es.py`), the `templates/` and the `texts/`.
- `skills/es-spec`, `skills/es-code`, `skills/es-backlog`, `skills/es-verify`: only a `SKILL.md` that calls the tool in `es-init`.
- `tests/test_es.py`: tool tests.
- `evals/`: agent scenarios (`python3 evals/run.py <scenario> --model <model>`).
- `benchmarks/`: comparison with other spec flows (`python3 benchmarks/run.py <label>`, then `report.py <label>`), rounds recorded in `benchmarks/reports/`.

## Practices
- The tool only joins ready-made texts and does mechanical work: it never judges a spec or searches, and its only use of the network is the `git fetch` before it creates a branch.
- Commits follow Conventional Commits.
- Evals are cheap: every change to a text an agent follows runs the evals of that text, and only those, without asking, with the cheap model of the agent or subagent in use (whatever the CLI). A medium, strong or top model is forbidden.
- Benchmarks are expensive: run one only when the user says so.
- The skills in use are the globally installed copy; make every change in `skills/` of this repository, never in the installed copy.

## Checks
python3 -m unittest discover -s tests

## Test requirements
none
