"""Runs one flow with one CLI on one scenario inside a container: setup, then the timed stages.
Usage: cell.py <scenario> <flow> <cli>; mounts /run/cell, /bench and /skill. Flows: easy-spec, plan-mode (claude).
After es-code the workspace is copied to /run/cell/ws-code, the state measured without es-verify."""
import json, os, pathlib, re, shutil, signal, subprocess, sys, time

scenario, flow, cli = sys.argv[1:4]
MODEL = json.loads(pathlib.Path('/bench/config.json').read_text())[cli]
# Only a simulated run sets these variables; run.py refuses them in a real one.
LIMIT = float(os.environ.get('BENCH_LIMIT', 600))
VERIFY_LIMIT = float(os.environ.get('BENCH_VERIFY_LIMIT', 300))
# The fixed reply to a step that delivered nothing: the 2026-12-28 competitors had none.
MAX_REPLIES = 2 if flow == 'plan-mode' else 0
SKILLS = '.claude/skills' if cli == 'claude' else '.agents/skills'
WS, OUT, SNAPSHOT = '/run/cell/ws', '/run/cell/out', '/run/cell/ws-code'
APP = 'shortener' if scenario == 'new-application' else 'dashboard'
# CONTEXT, REQUEST and GO are those of the 2026-12-28 measurement, word for word.
CONTEXT = {'shortener': 'A web application with Next.js, TypeScript, and SQLite through node:sqlite; no other dependency.',
           'dashboard': 'A billing dashboard with Next.js, TypeScript, and PostgreSQL; unit tests with node --test.'}[APP]
CONTEXT += ' Keep changes small, tested, and documented. The integration branch is main.'
CONTEXT += ' Every change is delivered with automated tests, documentation, a review, and everything committed.'
REQUEST = pathlib.Path(f'/bench/scenarios/{scenario}/request.md').read_text()
NOBODY = '\nNobody will answer questions: when something is open, take your recommended option. '
GO = NOBODY + 'Run only this step and stop when it ends.'
CHOICES = ('Settings already decided: you handle git; the main branch is main; '
           'verify-docs: yes; no other test requirements.')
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
        os.makedirs(os.path.dirname(f'{WS}/{SKILLS}'), exist_ok=True)
        subprocess.run(['cp', '-a', '/skill', f'{WS}/{SKILLS}'], check=True)
        open(f'{WS}/.git/info/exclude', 'a').write(f'{SKILLS}/\n')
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

def parsed(text):
    """The events of a CLI log. A CLI stopped at a time limit leaves half a line, which is ignored."""
    events = []
    for line in text.splitlines():
        if line.startswith('{'):
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    return events

def final_answer(events):
    """The text the CLI ended the step with, or ''."""
    if cli == 'codex':
        return next((e['item'].get('text') or '' for e in reversed(events) if e.get('type') == 'item.completed'
                     and e.get('item', {}).get('type') == 'agent_message'), '')
    if cli == 'agy':
        return next((e['result'].get('response') or '' for e in events if e.get('event') == 'result'), '')
    return next((e.get('result') or '' for e in events if e.get('type') == 'result'), '')

def delivered(stage, events):
    """Whether the step produced what it is for. In plan mode, when it did not, the agent gets the fixed reply."""
    answer = final_answer(events)
    if stage == 'init':
        return pathlib.Path(WS, '.es/project.md').is_file()
    if stage == 'spec':
        return any('<objective>' not in p.read_text() for p in pathlib.Path(WS).glob('.es/specs/*/spec.md'))
    if stage == 'code':
        records = list(pathlib.Path(WS).glob('.es/specs/*/proofs.md'))
        return bool(records) and not any(re.search(r'(?m)^- C\d+: PENDING', p.read_text()) for p in records)
    if stage == 'verify':
        return bool(answer)
    if stage == 'plan':
        used = json.dumps([e for e in events if e.get('type') == 'assistant'])
        return '"ExitPlanMode"' in used or '/plans/' in used or '?' not in answer
    return bool(sh('git', 'status', '--porcelain').strip()) or len(sh('git', 'log', '--all', '--oneline').split('\n')) > 2

def command(prompt, stage, fresh):
    if cli == 'codex':
        return ['codex', 'exec', '--json', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check',
                '--web-search', 'disabled', '-m', MODEL, prompt]
    if cli == 'agy':
        return ['agy', '-p', prompt, '--model', MODEL, '--output-format', 'stream-json',
                '--dangerously-skip-permissions']
    base = ['claude', '-p', prompt, '--model', MODEL, '--output-format', 'stream-json', '--verbose',
            '--disallowedTools', 'WebSearch,WebFetch']
    base += ['--permission-mode', 'plan'] if stage == 'plan' else ['--dangerously-skip-permissions']
    return base + ([] if fresh else ['--continue'])

def skill(name, args):
    """A step of easy-spec: the call, then the instruction that names its command."""
    mark = '$' if cli == 'codex' else '/'
    return f'{mark}{name} {args}'.rstrip() + NOBODY + f'Run only {name} and stop when it ends.'

def spec_id():
    return (specs() or [''])[0]

def stages():
    if flow == 'easy-spec':
        return [('init', lambda: skill('es-init', f'{CHOICES} {CONTEXT}'), True),
                ('spec', lambda: skill('es-spec', REQUEST), True),
                ('code', lambda: skill('es-code', spec_id()), True),
                ('verify', lambda: skill('es-verify', spec_id()), True)]
    # plan mode: the request, then the user's approval of the plan in the same session
    return [('plan', lambda: f'{CONTEXT}\n{REQUEST}{GO}', True),
            ('implement', lambda: f'I approve the plan. Implement it.{GO}', False)]

def snapshot():
    """The workspace as es-code left it."""
    shutil.rmtree(SNAPSHOT, ignore_errors=True)
    shutil.copytree(WS, SNAPSHOT, symlinks=True, ignore=shutil.ignore_patterns('node_modules', '.next'))

setup()
start, calls = time.time(), 0
record = {'scenario': scenario, 'flow': flow, 'cli': cli, 'model': MODEL,
          'cli_version': sh(cli, '--version').strip(), 'stages': []}

def save():
    # es-verify is timed apart: the seconds without it stop where es-code ended
    verifying = [s for s in record['stages'] if s['stage'] == 'verify']
    if verifying:
        record['verify_seconds'] = round(sum(s['seconds'] for s in verifying), 1)
    else:
        record['seconds'] = round(time.time() - start, 1)
    pathlib.Path(OUT, 'record.json').write_text(json.dumps(record, indent=1))

for name, prompt, fresh in stages():
    limit, began_at = LIMIT, start
    if name == 'verify':
        # its own limit, and only when es-code ended normally
        if not record['stages'] or record['stages'][-1]['stage'] != 'code' or record['stages'][-1]['exit'] != 0:
            break
        snapshot()
        limit, began_at = VERIFY_LIMIT, time.time()
    text, replies = prompt(), 0
    while True:
        left = limit - (time.time() - began_at)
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
        events = parsed(log_path.read_text(errors='replace'))
        stage = {'stage': name, 'message': text, 'seconds': round(time.time() - began, 1), 'exit': code}
        record['stages'].append(stage)
        stage['delivered'] = code == 0 and delivered(name, events)
        stage['answer'] = final_answer(events)[-1500:]
        save()
        if stage['delivered'] or code != 0 or replies == MAX_REPLIES:
            break
        text, fresh, replies = REPLY, False, replies + 1
    if not record['stages'] or record['stages'][-1]['exit'] != 0:
        break
record['messages'] = len(record['stages'])
record['branch'] = sh('git', 'branch', '--show-current').strip()
record['log'] = sh('git', 'log', '--all', '--format=%s').strip().split('\n')
save()
