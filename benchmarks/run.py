"""Runs the cells, one container each, judges them and writes the table. It spends tokens: ask before running.

Usage: run.py <label> [<scenario>:<flow> ...]; with no cell named, the six run.
--fake <dir> puts an executable named claude from <dir> ahead of the real one and cuts the network: no model is used.
Login is read from ~/.cache/sdd-lite-bench/claude-login; results go to ~/.cache/easy-spec-bench/runs/<label>/.
"""
import argparse, json, pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import metrics
from scenarios import CACHE, HERE, IMAGE, NAMES, RUNS, judge, materialize

sys.path.insert(0, str(HERE.parent / 'evals'))
import importlib.util
spec = importlib.util.spec_from_file_location('evals_run', HERE.parent / 'evals/run.py')
evals = importlib.util.module_from_spec(spec); spec.loader.exec_module(evals)

FLOWS = ('easy-spec', 'plan-mode')
HOSTS = 'api.anthropic.com,platform.claude.com,console.anthropic.com'
LOGIN = ['.credentials.json', '.claude.json']
PROXY, NETWORK = 'easy-bench-proxy', 'easy-bench-net'

def docker(*args, check=True):
    return subprocess.run(['docker', *args], check=check, capture_output=True, text=True)

def network_up():
    """An internal network whose only way out is a proxy with the allow list."""
    network_down()
    docker('network', 'create', '--internal', NETWORK)
    docker('run', '-d', '--name', PROXY, '-v', f'{HERE}:/bench:ro', IMAGE,
           'python3', '-I', '-u', '/bench/docker/proxy.py', HOSTS)
    docker('network', 'connect', NETWORK, PROXY)

def network_down():
    log = docker('logs', PROXY, check=False).stdout
    docker('rm', '-f', PROXY, check=False)
    docker('network', 'rm', NETWORK, check=False)
    return log

def measure(out):
    """Tokens of every message sent: as the 2026-12-28 report counts them, and including subagents."""
    stages = metrics.run(out, 'claude')
    total = sum(sum(s['tokens'].values()) for s in stages if s['tokens'])
    new = sum(s['tokens']['input'] + s['tokens']['output'] for s in stages if s['tokens'])
    everything, calls, outside = {}, [], []
    for path in sorted(out.glob('*.jsonl'), key=lambda p: int(p.name.split('-')[0])):
        commands, result = evals.read_transcript(path.read_text(errors='replace'))
        # modelUsage adds up over a continued session: keep each session's largest figure, do not sum them
        used = sum(m.get(k, 0) for m in (result.get('modelUsage') or {}).values()
                   for k in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'))
        session = result.get('session_id') or path.name
        everything[session] = max(used, everything.get(session, 0))
        calls += [c for command in commands for c in evals.tool_calls(command)]
        outside += [f'git {s}{r}'.strip() for command in commands for _, s, r in evals.GIT_CALL.findall(command)
                    if evals.writes_git(s, r)]
    return {'tokens': total, 'new_tokens': new, 'tokens_with_subagents': sum(everything.values()), 'tool_calls': calls,
            'git_outside_tool': outside, 'without_total': sum(not s['tokens'] for s in stages), 'usage': stages}

def cell(base, name, args):
    scenario, flow = name.split(':')
    folder = base / f'{scenario}-{flow}'
    folder.mkdir(parents=True)  # never overwrite an earlier run
    materialize(scenario, folder / 'ws')
    home = folder / 'home'
    (home / '.claude').mkdir(parents=True)
    command = ['run', '--rm', '--name', f'easy-bench-{scenario}-{flow}', '-v', f'{folder}:/run/cell',
               '-v', f'{HERE}:/bench:ro', '-v', f'{HERE.parent / "skills"}:/skill:ro', '-e', 'HOME=/run/cell/home',
               '-e', 'CLAUDE_CONFIG_DIR=/run/cell/home/.claude', '-e', 'IS_SANDBOX=1']
    if args.fake:
        command += ['--network', 'none', '-v', f'{args.fake}:/fake:ro', '-e',
                    'PATH=/fake:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin']
    else:
        for file in LOGIN:
            source = CACHE / 'claude-login' / file
            if source.exists():
                shutil.copy2(source, home / '.claude' / file)
        proxy = f'http://{PROXY}:3128'
        command += ['--network', NETWORK, '-e', f'HTTPS_PROXY={proxy}', '-e', f'HTTP_PROXY={proxy}',
                    '-e', f'https_proxy={proxy}', '-e', 'NO_PROXY=127.0.0.1,localhost']
    command += [IMAGE, 'python3', '-I', '/bench/docker/cell.py', scenario, flow]
    try:
        done = subprocess.run(['docker', *command], capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        docker('rm', '-f', f'easy-bench-{scenario}-{flow}', check=False)
        done = subprocess.CompletedProcess(command, 'cut', '', 'container cut after 900 s')
    (folder / 'container.log').write_text(done.stdout + done.stderr)
    # keep a refreshed login usable for the next run
    first = home / '.claude' / LOGIN[0]
    saved = CACHE / 'claude-login' / LOGIN[0]
    if not args.fake and first.exists() and first.stat().st_size and first.read_bytes() != saved.read_bytes():
        shutil.copy2(first, saved)
    shutil.rmtree(home / '.claude', ignore_errors=True)
    path = folder / 'out/record.json'
    record = json.loads(path.read_text()) if path.exists() else {'scenario': scenario, 'flow': flow,
                                                                'error': done.stderr[-600:]}
    record.update(measure(folder / 'out'))
    record['judged'], log = judge(scenario, folder / 'ws', RUNS / 'pristine' / scenario)
    (folder / 'judge.log').write_text(log)
    (folder / 'result.json').write_text(json.dumps(record, indent=1))
    print(row(record), flush=True)
    return record

def row(r):
    judged = r.get('judged') or {}
    return (f"{r['scenario']:16} {r['flow']:10} tokens={r['tokens']/1e6:.2f}M new={r['new_tokens']/1e3:.0f}k "
            f"with-subagents={r['tokens_with_subagents']/1e6:.2f}M seconds={r.get('seconds')} "
            f"messages={r.get('messages')} tests={sum(judged.values())}/{len(judged)} "
            f"committed={r.get('committed')} no-total={r['without_total']} {r.get('error', '')}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('cells', nargs='*')
    parser.add_argument('--fake', type=pathlib.Path)
    args = parser.parse_args()
    cells = args.cells or [f'{s}:{f}' for s in NAMES for f in FLOWS]
    base = RUNS / args.label
    for scenario in {c.split(':')[0] for c in cells}:
        materialize('improvement' if scenario != 'new-application' else scenario, RUNS / 'pristine' / scenario)
    try:
        if not args.fake:
            network_up()
        # The first cell alone: it renews the saved login before the others copy it,
        # and if it cannot use the model the others are not started.
        first = cell(base, cells[0], args)
        if not args.fake and not first['tokens']:
            sys.exit('the first cell used no tokens: stopping before the others')
        if cells[1:]:
            with ThreadPoolExecutor(len(cells) - 1) as pool:
                list(pool.map(lambda name: cell(base, name, args), cells[1:]))
    finally:
        if not args.fake:
            (base / 'proxy.log').write_text(network_down())

if __name__ == '__main__':
    main()
