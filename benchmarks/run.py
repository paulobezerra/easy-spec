"""Runs the cells, one container each, judges them and prints a row per cell. It spends tokens: ask before running.

Usage: run.py <label> [<scenario>:<flow>:<cli> ...]; with no cell named, easy-spec runs on the three
scenarios with claude, codex and agy (9 cells). flow is easy-spec or plan-mode (claude only).
The cells of one scenario run together, the scenarios one after another, from the cheapest.
--fake <dir> puts the executables claude, codex and agy of <dir> ahead of the real ones and cuts the network:
no model is used. Only then can the limits be lowered, with --limit and --verify-limit.
Logins are read from ~/.cache/sdd-lite-bench/<cli>-login; results go to ~/.cache/easy-spec-bench/runs/<label>/.
"""
import argparse, json, pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import metrics
from scenarios import CACHE, HERE, IMAGE, NAMES, RUNS, judge, materialize

sys.path.insert(0, str(HERE.parent / 'evals'))
import importlib.util
spec = importlib.util.spec_from_file_location('evals_run', HERE.parent / 'evals/run.py')
evals = importlib.util.module_from_spec(spec); spec.loader.exec_module(evals)

FLOWS, CLIS = ('easy-spec', 'plan-mode'), ('claude', 'codex', 'agy')
ORDER = ('planted-defect', 'improvement', 'new-application')  # cheapest first
HOSTS = {'claude': 'api.anthropic.com,platform.claude.com,console.anthropic.com',
         'codex': 'chatgpt.com,.chatgpt.com,api.openai.com,auth.openai.com',
         'agy': '.googleapis.com,accounts.google.com'}
# Login folder, the CLI's folder in the home, and the files it needs; the first one is renewed by use.
LOGIN = {'claude': ('claude-login', '.claude', ['.credentials.json', '.claude.json']),
         'codex': ('codex-login', '.codex', ['auth.json']),
         'agy': ('agy-login', '.gemini', ['antigravity-cli/antigravity-oauth-token-unified',
                 'antigravity-cli/antigravity-oauth-token-unified-session', 'antigravity-cli/settings.json', 'config'])}
OWN = ('.es/',)

def docker(*args, check=True):
    return subprocess.run(['docker', *args], check=check, capture_output=True, text=True)

def network_up(cli):
    """An internal network whose only way out is a proxy with the CLI's allow list."""
    network_down(cli)
    name, proxy = f'easy-bench-net-{cli}', f'easy-bench-proxy-{cli}'
    docker('network', 'create', '--internal', name)
    docker('run', '-d', '--name', proxy, '-v', f'{HERE}:/bench:ro', IMAGE,
           'python3', '-I', '-u', '/bench/docker/proxy.py', HOSTS[cli])
    docker('network', 'connect', name, proxy)

def network_down(cli):
    log = docker('logs', f'easy-bench-proxy-{cli}', check=False).stdout
    docker('rm', '-f', f'easy-bench-proxy-{cli}', check=False)
    docker('network', 'rm', f'easy-bench-net-{cli}', check=False)
    return log

def measure(out, cli, verify):
    """Tokens of the steps, with or without es-verify. tokens is None when no step left a total."""
    stages = [s for s in metrics.run(out, cli) if verify or s['stage'] != 'verify']
    counted = [s['tokens'] for s in stages if s['tokens']]
    result = {'tokens': sum(sum(t.values()) for t in counted) if counted else None,
              'new_tokens': sum(t['input'] + t['output'] for t in counted) if counted else None,
              'without_total': len(stages) - len(counted), 'usage': stages}
    if cli != 'claude':
        return result
    everything, calls, outside = {}, [], []
    for path in sorted(out.glob('*.jsonl'), key=lambda p: int(p.name.split('-')[0])):
        if not verify and path.stem.endswith('-verify'):
            continue
        commands, final = evals.read_transcript(path.read_text(errors='replace'))
        # modelUsage adds up over a continued session: keep each session's largest figure, do not sum them
        used = sum(m.get(k, 0) for m in (final.get('modelUsage') or {}).values()
                   for k in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens'))
        session = final.get('session_id') or path.name
        everything[session] = max(used, everything.get(session, 0))
        calls += [c for command in commands for c in evals.tool_calls(command)]
        outside += [f'git {s}{r}'.strip() for command in commands for _, s, r in evals.GIT_CALL.findall(command)
                    if evals.writes_git(s, r)]
    return result | {'tokens_with_subagents': sum(everything.values()), 'tool_calls': calls,
                     'git_outside_tool': outside}

def committed(workspace):
    """Code committed, as the 2026-12-28 report counts it: something outside the tool's folder was
    committed after the first commit, and nothing outside it is left uncommitted."""
    git = lambda *a: subprocess.run(['git', '-C', str(workspace), *a], capture_output=True, text=True).stdout
    dirty = [l for l in git('status', '--porcelain').splitlines() if not l[3:].startswith(OWN)]
    delivered = [f for f in git('log', '--all', '--min-parents=1', '--name-only', '--format=').splitlines()
                 if f and not f.startswith(OWN)]
    return bool(delivered) and not dirty

def state(folder, workspace, cli, scenario, record, verify, judged):
    """One row of the cell: without es-verify, or with it."""
    stages = [s for s in record.get('stages', []) if verify or s['stage'] != 'verify']
    seconds = record.get('seconds')
    if verify and seconds is not None:
        seconds = round(seconds + record.get('verify_seconds', 0), 1)
    return measure(folder / 'out', cli, verify) | {
        'seconds': seconds, 'judged': judged, 'committed': committed(workspace),
        'cut': any(s['exit'] == 'cut' for s in stages)}

def cell(base, name, args):
    scenario, flow, cli = name.split(':')
    tag = f'{scenario}-{flow}-{cli}'
    folder = base / tag
    folder.mkdir(parents=True)  # never overwrite an earlier run
    materialize(scenario, folder / 'ws')
    (folder / 'out').mkdir()
    home = folder / 'home'
    login, sub, names = LOGIN[cli]
    (home / sub).mkdir(parents=True)
    command = ['run', '--rm', '--name', f'easy-bench-{tag}', '-v', f'{folder}:/run/cell', '-v', f'{HERE}:/bench:ro',
               '-v', f'{HERE.parent / "skills"}:/skill:ro', '-e', 'HOME=/run/cell/home']
    if cli == 'claude':
        command += ['-e', 'CLAUDE_CONFIG_DIR=/run/cell/home/.claude', '-e', 'IS_SANDBOX=1']
    if args.fake:
        command += ['--network', 'none', '-v', f'{args.fake.resolve()}:/fake:ro', '-e',
                    'PATH=/fake:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin']
        for variable, value in (('BENCH_LIMIT', args.limit), ('BENCH_VERIFY_LIMIT', args.verify_limit)):
            if value:
                command += ['-e', f'{variable}={value}']
    else:
        for file in names:
            source, target = CACHE / login / file, home / sub / file
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target)
            elif source.exists():
                shutil.copy2(source, target)
        proxy = f'http://easy-bench-proxy-{cli}:3128'
        command += ['--network', f'easy-bench-net-{cli}', '-e', f'HTTPS_PROXY={proxy}', '-e', f'HTTP_PROXY={proxy}',
                    '-e', f'https_proxy={proxy}', '-e', 'NO_PROXY=127.0.0.1,localhost']
    command += [IMAGE, 'python3', '-I', '/bench/docker/cell.py', scenario, flow, cli]
    # room for the 600 s of the flow, the 300 s of es-verify and the setup
    try:
        done = subprocess.run(['docker', *command], capture_output=True, text=True, timeout=1200)
    except subprocess.TimeoutExpired:
        docker('rm', '-f', f'easy-bench-{tag}', check=False)
        done = subprocess.CompletedProcess(command, 'cut', '', 'container cut after 1200 s')
    (folder / 'container.log').write_text(done.stdout + done.stderr)
    # keep a refreshed login usable for the next run
    first, saved = home / sub / names[0], CACHE / login / names[0]
    if (not args.fake and first.exists() and first.stat().st_size and saved.exists()
            and first.read_bytes() != saved.read_bytes()):
        shutil.copy2(first, saved)
    shutil.rmtree(home / sub, ignore_errors=True)
    path = folder / 'out/record.json'
    record = json.loads(path.read_text()) if path.exists() else {
        'scenario': scenario, 'flow': flow, 'cli': cli, 'model': json.loads((HERE / 'config.json').read_text())[cli],
        'error': done.stderr[-600:]}
    record['image'] = args.image
    pristine = RUNS / 'pristine' / scenario
    judged, log = judge(scenario, folder / 'ws', pristine)
    (folder / 'judge.log').write_text(log)
    code_state, code_judged = folder / 'ws-code', judged
    if code_state.exists():
        code_judged, log = judge(scenario, code_state, pristine)
        (folder / 'judge-code.log').write_text(log)
    else:
        code_state = folder / 'ws'  # es-verify did not run: both rows are the same state
    result = record | state(folder, code_state, cli, scenario, record, False, code_judged)
    result['with_verify'] = state(folder, folder / 'ws', cli, scenario, record, True, judged)
    (folder / 'result.json').write_text(json.dumps(result, indent=1))
    print(row(result), flush=True)
    return result

def row(r):
    def numbers(s):
        tokens = 'not measured' if s['tokens'] is None else f"{s['tokens']/1e6:.2f}M new={s['new_tokens']/1e3:.0f}k"
        return (f"tokens={tokens} seconds={s['seconds']} tests={sum(s['judged'].values())}/{len(s['judged'])} "
                f"committed={s['committed']} cut={s['cut']}")
    return (f"{r['scenario']:16} {r['flow']:10} {r['cli']:6} {numbers(r)} messages={r.get('messages')} "
            f"| with es-verify: {numbers(r['with_verify'])} {r.get('error', '')}")

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('label')
    parser.add_argument('cells', nargs='*')
    parser.add_argument('--fake', type=pathlib.Path)
    parser.add_argument('--limit', type=float)
    parser.add_argument('--verify-limit', type=float)
    args = parser.parse_args()
    if not args.fake and (args.limit or args.verify_limit):
        parser.error('the limits can be lowered only with --fake')
    cells = args.cells or [f'{s}:easy-spec:{c}' for s in ORDER for c in CLIS]
    for name in cells:
        parts = name.split(':')
        if not (len(parts) == 3 and parts[0] in NAMES and parts[1] in FLOWS and parts[2] in CLIS
                and (parts[1] != 'plan-mode' or parts[2] == 'claude')):
            parser.error(f'unknown cell: {name}')
    args.image = docker('image', 'inspect', '-f', '{{.Id}}', IMAGE).stdout.strip().removeprefix('sha256:')[:12]
    base = RUNS / args.label
    scenarios = [s for s in ORDER if any(c.startswith(s + ':') for c in cells)]
    for scenario in scenarios:
        materialize('improvement' if scenario != 'new-application' else scenario, RUNS / 'pristine' / scenario)
    used = [] if args.fake else sorted({c.split(':')[2] for c in cells})
    try:
        for cli in used:
            network_up(cli)
        for scenario in scenarios:
            group = [c for c in cells if c.startswith(scenario + ':')]
            with ThreadPoolExecutor(len(group)) as pool:
                results = list(pool.map(lambda name: cell(base, name, args), group))
            # a failing login or skill shows here, before the larger scenarios are paid for
            silent = [r['cli'] for r in results if not r['tokens']]
            if scenario == scenarios[0] and silent and scenario != scenarios[-1]:
                sys.exit(f"{', '.join(silent)} used no tokens in {scenario}: stopping before the other scenarios")
    finally:
        for cli in used:
            base.mkdir(parents=True, exist_ok=True)
            (base / f'proxy-{cli}.log').write_text(network_down(cli))

if __name__ == '__main__':
    main()
