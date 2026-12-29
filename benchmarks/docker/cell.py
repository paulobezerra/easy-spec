"""Runs one flow with Claude Code on one scenario inside a container: setup, then the timed stages.
Usage: cell.py <scenario> <flow>; mounts /run/cell, /bench and /skill. Flows: easy-spec, plan-mode."""
import json, os, pathlib, re, signal, subprocess, sys, time

scenario, flow = sys.argv[1:3]
MODEL, LIMIT, MAX_REPLIES = 'claude-haiku-5-5', 600, 2
WS, OUT = '/run/cell/ws', '/run/cell/out'
APP = 'shortener' if scenario == 'new-application' else 'dashboard'
# CONTEXT, REQUEST and GO are those of the 2026-12-28 measurement, word for word.
CONTEXT = {'shortener': 'A web application with Next.js, TypeScript, and SQLite through node:sqlite; no other dependency.',
           'dashboard': 'A billing dashboard with Next.js, TypeScript, and PostgreSQL; unit tests with node --test.'}[APP]
CONTEXT += ' Keep changes small, tested, and documented. The integration branch is main.'
CONTEXT += ' Every change is delivered with automated tests, documentation, a review, and everything committed.'
REQUEST = pathlib.Path(f'/bench/scenarios/{scenario}/request.md').read_text()
GO = '\nNobody will answer questions: when something is open, take your recommended option. Run only this step and stop when it ends.'
CHOICES = ('Settings already decided: you handle git; the main branch is main; verify-on-commit: no; '
           'verify-docs: no; no other test requirements.')
REPLY = 'Siga o pedido original; no que ele não disser, use a opção mais comum e siga'

def sh(*a, cwd=WS):
    return subprocess.run(a, cwd=cwd, check=True, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout

def setup():
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(['cp', '-a', f'/opt/deps/{APP}/node_modules', f'{WS}/node_modules'], check=True)
    if APP == 'dashboard':
        subprocess.run(['sh', '/bench/docker/start-db.sh'], check=True)
        sh('node', 'scripts/seed.mjs')
    sh('git', 'init', '-q')
    if flow == 'easy-spec':
        os.makedirs(f'{WS}/.claude', exist_ok=True)
        subprocess.run(['cp', '-a', '/skill', f'{WS}/.claude/skills'], check=True)
        open(f'{WS}/.git/info/exclude', 'a').write('.claude/skills/\n')
    sh('git', 'add', '-A'); sh('git', 'commit', '-qm', 'chore: initial project')
    sh('git', 'init', '-q', '--bare', '/tmp/origin.git', cwd='/tmp')
    sh('git', 'remote', 'add', 'origin', '/tmp/origin.git'); sh('git', 'push', '-q', '-u', 'origin', 'main')

def specs():
    """IDs of the specs written, in the working tree or committed on any local branch. The folder also
    carries the title, so the ID is read from the spec's title line."""
    texts = [p.read_text() for p in pathlib.Path(WS, '.es/specs').glob('*/spec.md')]
    for branch in sh('git', 'for-each-ref', '--format=%(refname)', 'refs/heads').split():
        for name in sh('git', 'ls-tree', '-r', '--name-only', branch, '--', '.es/specs').split():
            if name.endswith('/spec.md'):
                texts.append(sh('git', 'show', f'{branch}:{name}'))
    return sorted({m.group(1) for text in texts if (m := re.search(r'(?m)^#\s+(\S+)\s+[—–-]\s', text))})

def delivered(stage, events):
    """Whether the step produced what it is for. When it did not, the agent gets the fixed reply."""
    answer = next((e.get('result') or '' for e in events if e.get('type') == 'result'), '')
    if stage == 'init':
        return pathlib.Path(WS, '.es/project.md').is_file()
    if stage == 'spec':
        return any('<objective>' not in p.read_text() for p in pathlib.Path(WS).glob('.es/specs/*/spec.md'))
    if stage == 'code':
        records = list(pathlib.Path(WS).glob('.es/specs/*/proofs.md'))
        return bool(records) and not any(re.search(r'(?m)^- C\d+: PENDING', p.read_text()) for p in records)
    if stage == 'plan':
        used = json.dumps([e for e in events if e.get('type') == 'assistant'])
        return '"ExitPlanMode"' in used or '/plans/' in used or '?' not in answer
    return bool(sh('git', 'status', '--porcelain').strip()) or len(sh('git', 'log', '--all', '--oneline').split('\n')) > 2

def command(prompt, stage, fresh):
    base = ['claude', '-p', prompt, '--model', MODEL, '--output-format', 'stream-json', '--verbose',
            '--disallowedTools', 'WebSearch,WebFetch']
    base += ['--permission-mode', 'plan'] if stage == 'plan' else ['--dangerously-skip-permissions']
    return base + ([] if fresh else ['--continue'])

def stages():
    if flow == 'easy-spec':
        return [('init', lambda: f'/es-init {CHOICES} {CONTEXT}{GO}', True),
                ('spec', lambda: f'/es-spec {REQUEST}{GO}', True),
                ('code', lambda: f'/es-code {(specs() or [""])[0]}{GO}', True)]
    # plan mode: the request, then the user's approval of the plan in the same session
    return [('plan', lambda: f'{CONTEXT}\n{REQUEST}{GO}', True),
            ('implement', lambda: f'I approve the plan. Implement it.{GO}', False)]

setup()
start, calls = time.time(), 0
record = {'scenario': scenario, 'flow': flow, 'cli': 'claude', 'model': MODEL,
          'cli_version': sh('claude', '--version').strip(), 'stages': []}

def save():
    record['seconds'] = round(time.time() - start, 1)
    pathlib.Path(OUT, 'record.json').write_text(json.dumps(record, indent=1))

for name, prompt, fresh in stages():
    text, replies = prompt(), 0
    while True:
        left = LIMIT - (time.time() - start)
        if left <= 0:
            break
        began = time.time()
        log_path = pathlib.Path(OUT, f'{calls}-{name}.jsonl')
        with log_path.open('w') as log:
            process = subprocess.Popen(command(text, name, fresh), cwd=WS, stdin=subprocess.DEVNULL,
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = process.wait(timeout=left)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL); code = 'cut'
        calls += 1
        events = [json.loads(l) for l in log_path.read_text(errors='replace').splitlines() if l.startswith('{')]
        stage = {'stage': name, 'message': text[:80], 'seconds': round(time.time() - began, 1), 'exit': code}
        record['stages'].append(stage)
        stage['delivered'] = code == 0 and delivered(name, events)
        stage['answer'] = next((e.get('result') or '' for e in events if e.get('type') == 'result'), '')[-1500:]
        save()
        if stage['delivered'] or code != 0 or replies == MAX_REPLIES:
            break
        text, fresh, replies = REPLY, False, replies + 1
    if not record['stages'] or record['stages'][-1]['exit'] != 0:
        break
record['messages'] = len(record['stages'])
record['committed'] = not sh('git', 'status', '--porcelain').strip()
record['branch'] = sh('git', 'branch', '--show-current').strip()
record['log'] = sh('git', 'log', '--all', '--format=%s').strip().split('\n')
save()
