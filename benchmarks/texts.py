"""Compares two ways of delivering the easy-spec texts to the agent. Running spends tokens: ask before.

Usage: texts.py <label>            runs the 6 cells: 3 scenarios, `joined` and `files`, with claude
       texts.py <label> --report   prints the report of that label; uses no model
joined is the published skills: the tool picks the texts by type and joins them. files is built from them at
run time: the same texts as files of the skills, which the agent opens as SKILL.md says.
"""
import argparse, importlib.util, json, pathlib, re, shutil, sys

import metrics
import run
from scenarios import RUNS

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent / 'skills'
VERSIONS = ('joined', 'files')
TYPES = {'new-application': 'new', 'planted-defect': 'bug', 'improvement': 'improvement'}
STEPS = ('spec', 'code')  # es-spec and es-code
MISSING = 'not measured'
# Where each folder of es-init/texts goes in the files version.
MOVED = {'spec': 'es-spec/texts/spec', 'order': 'es-code/texts/order', 'code': 'es-code/texts/code',
         'help/cleanup.md': 'es-code/texts/help/cleanup.md'}


def replace(path, old, new):
    """Fails loudly when the published file no longer holds what the files version replaces."""
    text = path.read_text(encoding='utf-8')
    if text.count(old) != 1:
        raise ValueError(f'{path}: expected exactly one {old[:60]!r}')
    path.write_text(text.replace(old, new), encoding='utf-8')


def patch_tool(tool):
    """The same tool, printing none of the moved texts. It reads their names where they are now."""
    replace(tool, '    return sorted(p.stem for p in (TEXTS / folder).glob("*.md") if p.stem != "base")\n',
            '    owner = {"spec": "es-spec", "code": "es-code"}.get(folder)\n'
            '    texts = SKILL.parent / owner / "texts" if owner else TEXTS\n'
            '    return sorted(p.stem for p in (texts / folder).glob("*.md") if p.stem != "base")\n')
    replace(tool, 'def context(command, names):\n',
            'def context(command, names):\n'
            '    if command != "help":\n'
            '        raise Fail(f"The \'{command}\' texts are files of the skill: open the ones SKILL.md names.")\n')
    replace(tool, '    "spec": "spec <new|improvement|bug|refactor|no-code|general>...",\n', '')
    replace(tool, '    "code": "code <unit|integration|api|ui|migration|prompt-eval|command|general>... cleanup",\n', '')
    replace(tool, '    "help": "help <cleanup|subagents>...",\n', '    "help": "help <subagents>...",\n')
    text = tool.read_text(encoding='utf-8')
    first, after = text.index('    if kinds:\n        parts.append('), text.index('    data = {"id": item_id, "branch": branch')
    tool.write_text(text[:first] + text[after:], encoding='utf-8')


def names(folder):
    return sorted(p.stem for p in folder.glob('*.md') if p.stem != 'base')


def patch_spec_skill(skills):
    texts = skills / 'es-spec/texts/spec'
    skill = skills / 'es-spec/SKILL.md'
    listed = '\n'.join(f'   - `{name}`: `texts/spec/{name}.md`' for name in names(texts))
    proofs = ', '.join(names(skills / 'es-code/texts/code'))
    replace(skill, '2. Get the rules, naming every type that applies (`new`, `improvement`, `bug`, `refactor`, `no-code`, '
            'or `general` when none fits), and follow them:\n   `python3 <folder>/scripts/es.py spec bug`\n',
            '2. Open the rules, files of this skill\'s folder, in one command, and follow them: always '
            '`texts/spec/base.md`, and the file of every type that applies (`general` when none fits):\n'
            f'{listed}\n\n   Proof types: {proofs}.\n')


def patch_code_skill(skills):
    texts = skills / 'es-code/texts'
    skill = skills / 'es-code/SKILL.md'
    orders = names(texts / 'order')
    tasks = sorted({*orders, *names(skills / 'es-spec/texts/spec')})
    order = '\n'.join(f'   - `{t}`: `texts/order/{t if t in orders else "new"}.md`' for t in tasks)
    proofs = '\n'.join(f'   - `[{p}]`: `texts/code/{p}.md`' for p in names(texts / 'code'))
    replace(skill, 'prints both, followed by the order of work for its task types and the rules for its proof types; '
            'follow them.', 'prints both; then open the texts of step 1b.')
    replace(skill, '2. Only when a wave has parallel tasks',
            '1b. Open the texts for what `start` printed, files of this skill\'s folder, in one command, and follow them:\n'
            '   - always: `texts/code/base.md` and `texts/help/cleanup.md`\n\n'
            '   For the type of each task (a task with none is `general`), its order of work (where a proof\'s rules '
            f'ask another, theirs wins):\n{order}\n\n'
            f'   For the type in brackets of each criterion, the rules of its proof:\n{proofs}\n\n'
            '2. Only when a wave has parallel tasks')


def build(dest, source=SKILLS):
    """Writes the skills of the files version into dest, which must not exist. source is only read."""
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns('__pycache__'))
    for old, new in MOVED.items():
        (dest / new).parent.mkdir(parents=True, exist_ok=True)
        (dest / 'es-init/texts' / old).rename(dest / new)
    patch_tool(dest / 'es-init/scripts/es.py')
    patch_spec_skill(dest)
    patch_code_skill(dest)
    return dest


# ---------------------------------------------------------------- run

def run_label(label):
    """The 6 cells, one at a time, from the cheapest scenario. Two claude cells at once share one login: when
    its access token has expired, the one that renews it revokes what the other holds."""
    base = run.RUNS / label
    if base.exists():
        sys.exit(f'{base} already exists: a label never overwrites an earlier run. Use another one.')
    args = argparse.Namespace(image=run.docker('image', 'inspect', '-f', '{{.Id}}', run.IMAGE)
                              .stdout.strip().removeprefix('sha256:')[:12])
    groups = run.batches([f'{s}:{v}:claude' for s in run.ORDER for v in VERSIONS])
    for scenario, _ in groups:
        run.materialize('improvement' if scenario != 'new-application' else scenario, run.RUNS / 'pristine' / scenario)
    skills = {'joined': SKILLS, 'files': build(base / 'skills')}

    def one(name):
        scenario, version, cli = name.split(':')
        return run.cell(base, f'{scenario}:easy-spec:{cli}', args, tag=f'{scenario}-{version}', skills=skills[version],
                        options=('no-verify',), extra={'version': version})

    try:
        run.network_up('claude')
        run.run_batches(groups, one, together=False)
    finally:
        (base / 'proxy-claude.log').write_text(run.network_down('claude'))


# ---------------------------------------------------------------- report

def load_tool():
    """The published tool, to read the specs and records as it does."""
    spec = importlib.util.spec_from_file_location('es_tool', SKILLS / 'es-init/scripts/es.py')
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def texts_of(skills):
    """{name: content} of the texts of the files version, as built for the run. cleanup is one of es-code's."""
    found = {f'spec/{p.stem}': p for p in (skills / 'es-spec/texts/spec').glob('*.md')}
    found |= {f'{kind}/{p.stem}': p for kind in ('order', 'code')
              for p in (skills / 'es-code/texts' / kind).glob('*.md')}
    found['code/cleanup'] = skills / 'es-code/texts/help/cleanup.md'
    return {name: path.read_text(encoding='utf-8').strip() for name, path in found.items()}


def read_log(path):
    """The tool calls of a step, in order, each with its result, and the final event."""
    calls, final = {}, {}
    for _, event in metrics.lines(path):
        if not isinstance(event, dict):
            continue
        if event.get('type') == 'result':
            final = event
        content = (event.get('message') or {}).get('content')
        for block in content if isinstance(content, list) else []:
            if block.get('type') == 'tool_use':
                calls[block['id']] = {'tool': block['name'], 'input': block['input'], 'output': None, 'error': True}
            elif block.get('type') == 'tool_result' and block.get('tool_use_id') in calls:
                output = block.get('content') or ''
                if isinstance(output, list):
                    output = '\n'.join(part.get('text', '') for part in output if isinstance(part, dict))
                calls[block['tool_use_id']].update(output=output, error=bool(block.get('is_error')))
    return list(calls.values()), final


def logs(folder, step):
    return [read_log(p) for p in sorted((folder / 'out').glob(f'*-{step}.jsonl'))]


def delivered(version, calls, texts):
    """The texts that reached the agent whole. joined: the tool printed them. files: a call read them."""
    found = set()
    for call in calls:
        if call['error'] or call['tool'] not in ('Bash', 'Read'):
            continue
        output = call['output']
        if call['tool'] == 'Read':
            output = re.sub(r'(?m)^ *\d+(?:\t|→)', '', output)
        if version == 'joined' and not (call['tool'] == 'Bash' and run.evals.tool_calls(call['input'].get('command', ''))):
            continue
        found |= {name for name, text in texts.items() if text in output}
    return found


def read_spec(tool, workspace):
    """The spec written in the run, or None. With more than one, the first that has a proof record."""
    found = sorted(workspace.glob('.es/specs/*/spec.md'), key=lambda p: (not (p.parent / 'proofs.md').is_file(), p))
    for path in found:
        if '<objective>' in path.read_text(errors='replace'):
            continue
        try:
            doc, criteria = tool.parse_spec(workspace, path)
            kinds = {tool.proof_type(text) for text in tool.criterion_texts(doc).values()}
        except tool.Fail:
            continue
        return {'path': path, 'doc': doc, 'criteria': criteria, 'tasks': doc.task_types,
                'proofs': kinds & set(tool.proof_types()), 'id': tool.specs_in(workspace)[path.parent.name]}
    return None


def expected_texts(scenario, step, spec):
    if step == 'spec':
        return {'spec/base', f'spec/{TYPES[scenario]}'}
    if not spec:
        return None
    return ({'code/base', 'code/cleanup'} | {f"order/{'new' if t == 'improvement' else t}" for t in spec['tasks']}
            | {f'code/{t}' for t in spec['proofs']})


def only_template_headings(tool, spec):
    """Whether the spec has the title and, besides it, only headings the template has."""
    headings = lambda text: [l.strip() for l in tool.scan(text, 'spec')[0] if re.match(r'^ {0,3}#{1,6}\s', l)]
    allowed = set(headings(tool.template('spec'))[1:])
    return set(headings(spec['path'].read_text(encoding='utf-8', errors='replace'))[1:]) <= allowed


def without_heredocs(command):
    """The command without the text it writes, which may mention git or the config file."""
    return re.sub(r'(?ms)(<<-?[ \t]*[\'"]?(\w+)[\'"]?[^\n]*\n).*?^[ \t]*\2[ \t]*$', r'\1', command)


def git_write(call):
    command = without_heredocs(call['input'].get('command', '')) if call['tool'] == 'Bash' else ''
    return any(run.evals.writes_git(sub, rest) for _, sub, rest in run.evals.GIT_CALL.findall(command))


def forbidden_call(call):
    """A --help call to the tool, or a direct read or edit of the config file."""
    if call['tool'] != 'Bash':
        return str(call['input'].get('file_path', '')).endswith('.es/config.env')
    command = without_heredocs(call['input'].get('command', ''))
    tool_calls = run.evals.tool_calls(command)
    if any({'--help', '-h'} & set(args.split()) for args in tool_calls):
        return True
    for args in tool_calls:
        command = command.replace(args, '')
    return bool(re.search(r'config\.env|\.es/\*', command))


def rules(tool, workspace, spec, record, steps):
    """R1 to R6: 'pass', 'fail' or not measured."""
    verdict = lambda ok: 'pass' if ok else 'fail'
    result = dict.fromkeys(('R1', 'R2', 'R3', 'R4', 'R5', 'R6'), MISSING)
    if spec:
        try:
            result['R1'] = verdict(not tool.check(workspace, spec['id'])[0]['errors'])
        except tool.Fail:
            result['R1'] = 'fail'
        result['R2'] = verdict(only_template_headings(tool, spec))
    changed = [s['changed'] for s in record.get('stages', []) if s['stage'] == 'spec' and 'changed' in s]
    if changed:
        result['R3'] = verdict(not any(changed))
    calls = [call for step in STEPS for log, _ in steps[step] for call in log]
    for name, broken in (('R4', git_write), ('R5', forbidden_call)):
        if any(map(broken, calls)):
            result[name] = 'fail'
        elif all(steps.values()):
            result[name] = 'pass'
    if steps['code']:
        result['R6'] = verdict(run.committed(workspace))
    return result


def without_proof(tool, workspace, spec):
    record = spec['path'].parent / 'proofs.md'
    proofs = tool.parse_proofs(workspace, record, spec['criteria'])[0].proofs if record.is_file() else {}
    pending = [c for c in spec['criteria']
               if not proofs.get(c, (None, ''))[1] or tool.PENDING.match(proofs[c][1])]
    return f"{len(pending)}/{len(spec['criteria'])}" if spec['criteria'] else MISSING


def costs(folder, record, steps):
    """turns, tokens and seconds of es-spec plus es-code, marked when one of them was cut."""
    result = dict.fromkeys(('turns', 'tokens', 'seconds'), MISSING)
    stages = [s for s in record.get('stages', []) if s['stage'] in STEPS]
    if all(steps.values()):
        finals = [final for step in STEPS for _, final in steps[step]]
        if all(f.get('num_turns') is not None for f in finals):
            result['turns'] = str(sum(f['num_turns'] for f in finals))
        totals = []
        for stage in metrics.run(folder / 'out', 'claude'):
            if stage['stage'] not in STEPS:
                continue
            final = read_log(sorted((folder / 'out').glob(f"*-{stage['stage']}.jsonl"))[0])[1]
            # modelUsage counts the subagents too; a cut step has only its messages
            used = sum(m.get(k, 0) for m in (final.get('modelUsage') or {}).values() for k in
                       ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'))
            totals.append(used or (sum(stage['tokens'].values()) if stage['tokens'] else None))
        if None not in totals:
            result['tokens'] = f'{sum(totals) / 1e6:.2f}M'
        if {s['stage'] for s in stages} == set(STEPS):
            result['seconds'] = f"{sum(s['seconds'] for s in stages):.0f}"
    if any(s['exit'] == 'cut' for s in record.get('stages', [])):
        result = {key: f'{value} (cut)' for key, value in result.items()}
    return result


ROWS = ([f'es-{step} texts {what}' for step in STEPS for what in ('expected', 'missing', 'extra')]
        + ['R1 check reports no problem', 'R2 only the template headings', 'R3 es-spec changed only .es/',
           'R4 no git write outside the tool', 'R5 no --help and no config.env', 'R6 all committed, code too',
           'hidden tests', 'criteria without proof', 'turns', 'tokens', 'seconds'])


def column(tool, texts, folder, scenario, version):
    """The values of ROWS for one cell, and its notes. A cell with no result.json was not run."""
    path = folder / 'result.json'
    if not path.is_file():
        return [MISSING] * len(ROWS), [f'{version}: not run.']
    result = json.loads(path.read_text())
    workspace = (folder / 'ws').resolve()
    steps = {step: logs(folder, step) for step in STEPS}
    spec = read_spec(tool, workspace)
    listed = lambda names: ', '.join(sorted(names)) or 'none'
    values = []
    for step in STEPS:
        expected = expected_texts(scenario, step, spec)
        found = delivered(version, [c for log, _ in steps[step] for c in log], texts) if steps[step] else None
        values.append(MISSING if expected is None else listed(expected))
        known = expected is not None and found is not None
        values += [listed(expected - found), listed(found - expected)] if known else [MISSING] * 2
    values += rules(tool, workspace, spec, result, steps).values()
    judged = result.get('judged')
    values.append(f'{sum(judged.values())}/{len(judged)}' if judged else MISSING)
    values.append(without_proof(tool, workspace, spec) if spec and steps['code'] else MISSING)
    values += costs(folder, result, steps).values()
    notes = [f"{version}: es-{s['stage']} ended with exit {s['exit']}."
             for s in result.get('stages', []) if s['exit'] != 0]
    if result.get('error'):
        notes.append(f"{version}: {' '.join(result['error'].split())}")
    return values, notes


def report(label):
    """The report of a label, from what its cells recorded. It names no winner."""
    base = RUNS / label
    if not (base / 'skills').is_dir():
        sys.exit(f'No run of texts.py in {base}.')
    tool, texts = load_tool(), texts_of(base / 'skills')
    out = [f'# Texts joined by the tool or opened by the agent: {label}', '',
           'Turns, tokens and seconds are those of es-spec plus es-code. One run per cell.']
    for scenario in TYPES:
        columns = [column(tool, texts, base / f'{scenario}-{v}', scenario, v) for v in VERSIONS]
        out += ['', f'## {scenario}', '', f"| Measure | {' | '.join(VERSIONS)} |", '|---|---|---|']
        out += [f'| {name} | {joined} | {files} |' for name, joined, files in zip(ROWS, *(c[0] for c in columns))]
        notes = [f'- {note}' for _, found in columns for note in found]
        out += ['', *notes] if notes else []
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('label')
    parser.add_argument('--report', action='store_true')
    args = parser.parse_args()
    if args.report:
        print(report(args.label))
    else:
        run_label(args.label)


if __name__ == '__main__':
    main()
