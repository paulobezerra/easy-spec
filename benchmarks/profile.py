#!/usr/bin/env python3
"""Where the turns and tokens of a benchmark run went. Reads saved logs; uses no model.

Usage: profile.py <label> [<cell> ...]   (cells are folders under ~/.cache/easy-spec-bench/runs/<label>/)

A turn is one model message of the main session (subagents left out, as in the report's totals).
Its tokens are its context plus output, scaled so that each step adds up to the CLI's result total,
and split equally among the kinds of work its tool calls did.
"""
import collections, importlib.util, json, pathlib, re, sys

_spec = importlib.util.spec_from_file_location('evals_run', pathlib.Path(__file__).resolve().parent.parent / 'evals/run.py')
evals = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(evals)

RUNS = pathlib.Path.home() / '.cache/easy-spec-bench/runs'
KINDS = ('tool', 'read', 'tests', 'code', 'app', 'closing', 'other')
TESTS = re.compile(r'\bnode\s+(?:--[\w=-]+\s+)*--test\b|\b(?:npm|pnpm)\s+(?:run\s+)?test\b|\bpytest\b|-m\s+unittest')
APP = re.compile(r'\b(?:next\s+(?:start|dev|build)|(?:npm|pnpm)\s+(?:run\s+)?(?:start|dev|build)|curl|playwright|pg_ctl|psql)\b')
READ = re.compile(r'(?:^|[;&|\n(])\s*(?:cat|head|tail|sed\s+-n|ls|find|grep|rg|wc|tree)\b')
WRITE = re.compile(r'(?<![0-9&])>{1,2}\s*(?!/dev/null|&)[\w./"\'$-]|\bsed\s+-i\b|write_text|\bpatch\b')
CLOSING = re.compile(r'(?:^|[;&|\n])\s*git\s')

def kinds(name, args):
    if name in ('Read', 'Glob', 'Grep'):
        return {'read'}
    if name in ('Write', 'Edit', 'NotebookEdit'):
        return {'code'}
    if name != 'Bash':
        return {'other'}
    command = args.get('command', '')
    head = command.split('<<')[0] if '<<' in command else command
    found = set()
    if evals.tool_calls(command): found.add('tool')
    if TESTS.search(head): found.add('tests')
    if APP.search(head): found.add('app')
    if WRITE.search(head): found.add('code')
    if READ.search(head) and 'code' not in found: found.add('read')
    if CLOSING.search(head): found.add('closing')
    return found or {'other'}

def files_read(name, args):
    if name == 'Read':
        return [args.get('file_path', '').split('/ws/')[-1]]
    if name == 'Bash':
        command = args.get('command', '')
        return [w.strip('"\'').split('/ws/')[-1] for part in re.findall(r'(?:^|[;&|\n])\s*(?:cat|head|tail|sed -n)\b([^;&|<>\n]*)', command)
                for w in part.split() if re.search(r'\.\w{1,5}$', w.strip('"\'')) ]
    return []

def stage(path):
    turns, order, result, errors, calls = {}, [], {}, {}, []
    for line in path.read_text(errors='replace').splitlines():
        if not line.startswith('{'):
            continue
        try:
            e = json.loads(line)
        except ValueError:  # a CLI stopped at a time limit leaves half a line
            continue
        if e.get('type') == 'result':
            result = e
        if e.get('parent_tool_use_id'):
            continue
        content = (e.get('message') or {}).get('content')
        if e.get('type') == 'assistant':
            m = e['message']
            if m['id'] not in turns:
                turns[m['id']] = {'blocks': []}
                order.append(m['id'])
            turns[m['id']]['usage'] = m.get('usage') or {}
            turns[m['id']]['blocks'] += [b for b in content if b.get('type') == 'tool_use']
        elif isinstance(content, list):
            for b in content:
                if b.get('type') == 'tool_result' and b.get('is_error'):
                    errors[b['tool_use_id']] = True
    total = result.get('usage') or {}
    total = sum(total.get(k, 0) for k in ('input_tokens', 'output_tokens', 'cache_read_input_tokens',
                                           'cache_creation_input_tokens'))
    rows, context, tests, reads = [], [], 0, collections.Counter()
    for i in order:
        u, blocks = turns[i]['usage'], turns[i]['blocks']
        size = sum(u.get(k, 0) for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
        context.append(size)
        found = set()
        for b in blocks:
            found |= kinds(b['name'], b['input'])
            command = b['input'].get('command', '')
            tests += len(TESTS.findall(command.split('<<')[0]))
            reads.update(files_read(b['name'], b['input']))
            calls += [(c, errors.get(b['id'], False)) for c in evals.tool_calls(command)]
        rows.append((found or {'closing'}, size + u.get('output_tokens', 0)))
    scale = total / sum(n for _, n in rows) if rows and total else 1
    by_turns, by_tokens = collections.Counter(), collections.Counter()
    for found, n in rows:
        for kind in found:
            by_turns[kind] += 1
            by_tokens[kind] += n * scale / len(found)
    return {'turns': len(order), 'context': sum(context) / len(context) if context else 0, 'total': total,
            'by_turns': by_turns, 'by_tokens': by_tokens, 'tests': tests, 'reads': reads, 'calls': calls}

def main(label, *cells):
    base = RUNS / label
    for cell in cells or sorted(p.name for p in base.iterdir() if p.is_dir()):
        print(f'\n## {cell}\n')
        if cell.endswith(('-codex', '-agy')):
            print('Not read: profile.py reads only Claude Code logs.')
            continue
        print('| Step | Turns | Mean context (k) | Total (M) | ' + ' | '.join(f'{k} turns / k' for k in KINDS) +
              ' | Test runs | Files read again |')
        print('|---' * (6 + len(KINDS)) + '|')
        calls, everything = [], collections.Counter()
        for path in sorted((base / cell / 'out').glob('*.jsonl'), key=lambda p: int(p.name.split('-')[0])):
            s = stage(path)
            calls += s['calls']
            everything.update(s['reads'])
            again = sum(n - 1 for n in s['reads'].values() if n > 1)
            print(f"| {path.stem.split('-', 1)[1]} | {s['turns']} | {s['context']/1e3:.1f} | {s['total']/1e6:.2f} | " +
                  ' | '.join(f"{s['by_turns'][k]} / {s['by_tokens'][k]/1e3:.0f}" for k in KINDS) +
                  f" | {s['tests']} | {again} |")
        repeated = ', '.join(f'{f} x{n}' for f, n in everything.most_common(6) if n > 1)
        print(f'\nMost read across the flow: {repeated or "nothing twice"}')
        if calls:
            print(f"Tool calls ({len(calls)}): " + '; '.join(c[:70] + (' [error]' if e else '') for c, e in calls))

if __name__ == '__main__':
    main(*sys.argv[1:])
