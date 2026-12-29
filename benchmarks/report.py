#!/usr/bin/env python3
"""Prints the report of one label of runs against the 2026-12-28 measurement. Uses no model.

Usage: report.py <label>
Tokens are input, output, and cache reads added up, in millions; a stage cut at the limit counts what it logged.
When a step that ran logged no total, the run's tokens are marked partial and stay out of the token pairs.
"""
import json, pathlib, statistics, sys

from scenarios import RUNS

HERE = pathlib.Path(__file__).resolve().parent
REFERENCE = HERE / 'reference-2026-12-28.json'
SCENARIOS = ('new-application', 'planted-defect', 'improvement')
CLIS = ('claude', 'codex', 'agy')
OTHERS = ('sdd-lite', 'speckit', 'openspec')
MISSING = 'not measured'
NAMED = ('Run only es-code and stop when it ends', 'Run only this step and stop when it ends')

def load(base):
    """The easy-spec cells found under a label, by (scenario, cli)."""
    cells = {}
    for scenario in SCENARIOS:
        for cli in CLIS:
            path = base / f'{scenario}-easy-spec-{cli}' / 'result.json'
            if path.exists():
                cells[scenario, cli] = json.loads(path.read_text())
    return cells

def row(scenario, cli, state):
    """A measured state in the reference's units. What was not measured is None."""
    judged, total = state.get('judged'), state.get('tokens')
    return {'scenario': scenario, 'cli': cli, 'flow': 'easy-spec', 'seconds': state.get('seconds'),
            'passed': f'{sum(judged.values())}/{len(judged)}' if judged else None,
            'all': None if total is None else round(total / 1e6, 2),
            'new': None if total is None else round(state['new_tokens'] / 1e3),
            'committed': state.get('committed'), 'cut': state.get('cut'),
            'partial': total is not None and bool(state.get('without_total'))}

def line(r):
    show = lambda value, text=str: MISSING if value is None else text(value)
    yes = lambda value: 'yes' if value else 'no'
    tokens = lambda value: show(value) + (' (partial)' if r.get('partial') else '')
    return (f"| {r['scenario']} | {r['cli']} | {r['flow']} | {show(r['seconds'], '{:.0f}'.format)} | "
            f"{show(r['passed'])} | {tokens(r['all'])} | {tokens(r['new'])} | {show(r['committed'], yes)} | "
            f"{show(r['cut'], yes)} |")

def compare(rows, measure, other):
    """Mean of the paired ratios easy-spec / other and its 95% interval (Student t)."""
    ratios = [rows[s, c, 'easy-spec'][measure] / rows[s, c, other][measure]
              for s, c, f in rows if f == other and (s, c, 'easy-spec') in rows
              and (measure == 'seconds' or not rows[s, c, 'easy-spec'].get('partial'))]
    if len(ratios) < 5:
        return f'{len(ratios)} | - | too few pairs'
    quantile = {5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306}[len(ratios)]
    mean, half = statistics.mean(ratios), quantile * statistics.stdev(ratios) / len(ratios) ** 0.5
    return f'{len(ratios)} | {mean:.2f} | {mean - half:.2f} to {mean + half:.2f}'

def tables(reference, own):
    """The table of runs and the table of pairs for one state of the easy-spec cells."""
    out = ['| Scenario | CLI | Flow | Seconds | Tests | Tokens (M) | New tokens (k) | Code committed | Cut |',
           '|---|---|---|---|---|---|---|---|---|']
    rows = {}
    for r in reference['runs']:
        rows[r['scenario'], r['cli'], r['flow']] = r
        out.append(line(r))
    for scenario in SCENARIOS:
        for cli in CLIS:
            r = own.get((scenario, cli)) or dict.fromkeys(
                ('seconds', 'passed', 'all', 'new', 'committed', 'cut')) | {
                'scenario': scenario, 'cli': cli, 'flow': 'easy-spec'}
            out.append(line(r))
            if r['all'] and r['seconds'] and r['passed']:  # a cell not measured whole is in no pair
                rows[scenario, cli, 'easy-spec'] = r
    delivered = {k: v for k, v in rows.items() if not v['passed'].startswith('0/')}
    out += ['', '| Pairs | easy-spec over | Measure | n | Mean ratio | 95% interval |', '|---|---|---|---|---|---|']
    for name, chosen in (('all', rows), ('both wrote code', delivered)):
        for other in OTHERS:
            for measure in ('all', 'new', 'seconds'):
                out.append(f'| {name} | {other} | {measure} | {compare(chosen, measure, other)} |')
    return out

def conditions(reference, cells):
    """What differs from the reference: versions, models and image, then what differs by design."""
    wanted, found = reference['conditions'], {}
    for (_, cli), cell in cells.items():
        for item, value, expected in ((f'{cli} version', cell.get('cli_version'), wanted['cli_versions'][cli]),
                                      (f'{cli} model', cell.get('model'), wanted['models'][cli]),
                                      ('image id', cell.get('image'), wanted['image'])):
            if value != expected:
                found.setdefault((item, expected), set()).add(value or MISSING)
    out = [f"- {item}: {expected} on {reference['date']}, {' and '.join(sorted(values))} in this run."
           for (item, expected), values in found.items()]
    if not out:
        out = [f"- CLI versions, models and image id: the same as on {reference['date']}."]
    return out + [
        f'- Declared difference: the last sentence of the instruction sent with each step names its command '
        f'("{NAMED[0]}" for es-code, and the same for es-init, es-spec and es-verify), where the other flows '
        f'were sent "{NAMED[1]}".',
        '- A provider can change the model behind a name; that cannot be detected.']

def report(label, cells, reference):
    out = [f'# easy-spec against the {reference["date"]} measurement: {label}', '',
           f"SDD Lite, Spec Kit and OpenSpec are the {reference['date']} runs ({reference['source']}); "
           'only easy-spec is from this label.', '', '## Conditions', '', *conditions(reference, cells)]
    missing = [f'- {s} with {c}: {MISSING}, no run.' for s in SCENARIOS for c in CLIS if (s, c) not in cells]
    missing += [f'- {s} with {c}: {MISSING}, no token total.'
                for (s, c), cell in cells.items() if cell.get('tokens') is None]
    if missing:
        out += ['', '## Not measured', '', 'Left out of the pairs.', '', *missing]
    for title, state in (('Without es-verify', lambda cell: cell),
                         ('With es-verify', lambda cell: cell.get('with_verify', {}))):
        own = {key: row(*key, state(cell)) for key, cell in cells.items()}
        out += ['', f'## {title}', '', *tables(reference, own)]
    return '\n'.join(out) + '\n'

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    label = sys.argv[1]
    cells = load(RUNS / label)
    if not cells:
        sys.exit(f'no easy-spec cell under {RUNS / label}')
    print(report(label, cells, json.loads(REFERENCE.read_text())), end='')

if __name__ == '__main__':
    main()
