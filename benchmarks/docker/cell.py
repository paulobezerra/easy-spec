"""Runs one flow with one CLI on one scenario inside a container: setup, then the timed stages.
Usage: cell.py <scenario> <flow> <cli> [no-verify]; mounts /run/cell, /bench and /skill. Flows: easy-spec, plan-mode (claude).
After es-code the workspace is copied to /run/cell/ws-code, the state measured without es-verify."""
import hashlib, json, os, pathlib, re, shutil, signal, subprocess, sys, time

LIMIT, VERIFY_LIMIT = 600, 300
BENCH = pathlib.Path(__file__).resolve().parent.parent  # /bench in the container
WS, OUT, SNAPSHOT = '/run/cell/ws', '/run/cell/out', '/run/cell/ws-code'
NOBODY = '\nNobody will answer questions: when something is open, take your recommended option. '
GO = NOBODY + 'Run only this step and stop when it ends.'
CHOICES = ('Settings already decided: you handle git; the main branch is main; '
           'verify-docs: yes; no other test requirements.')
REPLY = 'Siga o pedido original; no que ele não disser, use a opção mais comum e siga'

def app_of(scenario):
    return 'shortener' if scenario == 'new-application' else 'dashboard'

def context(scenario):
    about = {'shortener': 'A web application with Next.js, TypeScript, and SQLite through node:sqlite; no other dependency.',
             'dashboard': 'A billing dashboard with Next.js, TypeScript, and PostgreSQL; unit tests with node --test.'}
    return (about[app_of(scenario)] + ' Keep changes small, tested, and documented. The integration branch is main.'
            ' Every change is delivered with automated tests, documentation, a review, and everything committed.')

def max_replies(flow):
    """The fixed reply to a step that delivered nothing: the 2026-12-28 competitors had none."""
    return 2 if flow == 'plan-mode' else 0

def sh(*a, cwd=WS):
    return subprocess.run(a, cwd=cwd, check=True, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout

def setup(scenario, flow, cli):
    app = app_of(scenario)
    skills = '.claude/skills' if cli == 'claude' else '.agents/skills'
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(['cp', '-a', f'/opt/deps/{app}/node_modules', f'{WS}/node_modules'], check=True)
    if app == 'dashboard':
        subprocess.run(['sh', str(BENCH / 'docker/start-db.sh')], check=True)
        sh('node', 'scripts/seed.mjs')
    sh('git', 'init', '-q')
    if flow == 'easy-spec':
        os.makedirs(os.path.dirname(f'{WS}/{skills}'), exist_ok=True)
        subprocess.run(['cp', '-a', '/skill', f'{WS}/{skills}'], check=True)
        open(f'{WS}/.git/info/exclude', 'a').write(f'{skills}/\n')
    sh('git', 'add', '-A'); sh('git', 'commit', '-qm', 'chore: initial project')
    sh('git', 'init', '-q', '--bare', '/tmp/origin.git', cwd='/tmp')
    sh('git', 'remote', 'add', 'origin', '/tmp/origin.git'); sh('git', 'push', '-q', '-u', 'origin', 'main')

def specs(workspace):
    """IDs of the specs written, in the working tree or committed on any local branch. The folder also
    carries the title, so the ID is read from the spec's title line."""
    texts = [p.read_text() for p in pathlib.Path(workspace, '.es/specs').glob('*/spec.md')]
    for branch in sh('git', 'for-each-ref', '--format=%(refname)', 'refs/heads', cwd=workspace).split():
        for name in sh('git', 'ls-tree', '-r', '--name-only', branch, '--', '.es/specs', cwd=workspace).split():
            if name.endswith('/spec.md'):
                texts.append(sh('git', 'show', f'{branch}:{name}', cwd=workspace))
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

def final_answer(cli, events):
    """The text the CLI ended the step with, or ''."""
    if cli == 'codex':
        return next((e['item'].get('text') or '' for e in reversed(events) if e.get('type') == 'item.completed'
                     and e.get('item', {}).get('type') == 'agent_message'), '')
    if cli == 'agy':
        return next((e['result'].get('response') or '' for e in events if e.get('event') == 'result'), '')
    return next((e.get('result') or '' for e in events if e.get('type') == 'result'), '')

def delivered(cli, stage, events, workspace):
    """Whether the step produced what it is for. In plan mode, when it did not, the agent gets the fixed reply."""
    answer = final_answer(cli, events)
    root = pathlib.Path(workspace)
    if stage == 'init':
        return (root / '.es/project.md').is_file()
    if stage == 'spec':
        return any('<objective>' not in p.read_text() for p in root.glob('.es/specs/*/spec.md'))
    if stage == 'code':
        records = list(root.glob('.es/specs/*/proofs.md'))
        return bool(records) and not any(re.search(r'(?m)^- C\d+: PENDING', p.read_text()) for p in records)
    if stage == 'verify':
        return bool(answer)
    if stage == 'plan':
        used = json.dumps([e for e in events if e.get('type') == 'assistant'])
        return '"ExitPlanMode"' in used or '/plans/' in used or '?' not in answer
    return (bool(sh('git', 'status', '--porcelain', cwd=workspace).strip())
            or len(sh('git', 'log', '--all', '--oneline', cwd=workspace).split('\n')) > 2)

def command(cli, model, prompt, stage, fresh):
    if cli == 'codex':
        return ['codex', 'exec', '--json', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check',
                '--web-search', 'disabled', '-m', model, prompt]
    if cli == 'agy':
        return ['agy', '-p', prompt, '--model', model, '--output-format', 'stream-json',
                '--dangerously-skip-permissions']
    base = ['claude', '-p', prompt, '--model', model, '--output-format', 'stream-json', '--verbose',
            '--disallowedTools', 'WebSearch,WebFetch']
    base += ['--permission-mode', 'plan'] if stage == 'plan' else ['--dangerously-skip-permissions']
    return base + ([] if fresh else ['--continue'])

def skill(cli, name, args):
    """A step of easy-spec: the call, then the instruction that names its command."""
    mark = '$' if cli == 'codex' else '/'
    return f'{mark}{name} {args}'.rstrip() + NOBODY + f'Run only {name} and stop when it ends.'

def stages(cli, flow, scenario, request, spec_id):
    """(stage, its prompt, whether it starts a clean session). A prompt is built when its stage starts:
    the ID that spec_id returns only exists after es-spec."""
    if flow == 'easy-spec':
        return [('init', lambda: skill(cli, 'es-init', f'{CHOICES} {context(scenario)}'), True),
                ('spec', lambda: skill(cli, 'es-spec', request), True),
                ('code', lambda: skill(cli, 'es-code', spec_id()), True),
                ('verify', lambda: skill(cli, 'es-verify', spec_id()), True)]
    # plan mode: the request, then the user's approval of the plan in the same session
    return [('plan', lambda: f'{context(scenario)}\n{request}{GO}', True),
            ('implement', lambda: f'I approve the plan. Implement it.{GO}', False)]

def files(workspace):
    """{path: hash} of the files git does not ignore, outside the tool's folder; None for a deleted one."""
    found = {}
    for name in sh('git', 'ls-files', '-z', '-co', '--exclude-standard', cwd=workspace).split('\0'):
        if name and not name.startswith(('.es/', 'node_modules/', '.next/')):
            path = pathlib.Path(workspace, name)
            found[name] = hashlib.sha1(path.read_bytes()).hexdigest() if path.is_file() else None
    return found

def snapshot():
    """The workspace as es-code left it."""
    shutil.rmtree(SNAPSHOT, ignore_errors=True)
    shutil.copytree(WS, SNAPSHOT, symlinks=True, ignore=shutil.ignore_patterns('node_modules', '.next'))

def run_stages(plan, record, replies_allowed, execute, deliver, answer, snapshot, save, clock=time.time,
               files=dict):
    """Runs the stages of the plan and appends each call to record['stages'].

    execute(call number, stage, prompt, fresh, seconds left) returns the exit code, or 'cut', and the CLI's events.
    The stages before es-verify share LIMIT; es-verify has VERIFY_LIMIT, runs only after an es-code that ended
    normally and is timed apart, so record['seconds'] stops where es-code ended.
    files() lists the workspace before and after each call, for stage['changed']."""
    start, calls = clock(), 0

    def timed_save():
        verifying = [s for s in record['stages'] if s['stage'] == 'verify']
        if verifying:
            record['verify_seconds'] = round(sum(s['seconds'] for s in verifying), 1)
        else:
            record['seconds'] = round(clock() - start, 1)
        save()

    for name, prompt, fresh in plan:
        limit, began_at = LIMIT, start
        if name == 'verify':
            if not record['stages'] or record['stages'][-1]['stage'] != 'code' or record['stages'][-1]['exit'] != 0:
                break
            snapshot()
            limit, began_at = VERIFY_LIMIT, clock()
        text, replies = prompt(), 0
        while True:
            left = limit - (clock() - began_at)
            if left <= 0:
                break
            before = files()
            began = clock()
            code, events = execute(calls, name, text, fresh, left)
            calls += 1
            stage = {'stage': name, 'message': text, 'seconds': round(clock() - began, 1), 'exit': code}
            after = files()
            stage['changed'] = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
            record['stages'].append(stage)
            stage['delivered'] = code == 0 and deliver(name, events)
            stage['answer'] = answer(events)[-1500:]
            timed_save()
            if stage['delivered'] or code != 0 or replies == replies_allowed:
                break
            text, fresh, replies = REPLY, False, replies + 1
        if not record['stages'] or record['stages'][-1]['exit'] != 0:
            break
    timed_save()

def main(argv):
    scenario, flow, cli, *options = argv
    model = json.loads((BENCH / 'config.json').read_text())[cli]
    request = (BENCH / f'scenarios/{scenario}/request.md').read_text()
    setup(scenario, flow, cli)
    record = {'scenario': scenario, 'flow': flow, 'cli': cli, 'model': model,
              'cli_version': sh(cli, '--version').strip(), 'stages': []}

    def execute(number, stage, prompt, fresh, seconds):
        log_path = pathlib.Path(OUT, f'{number}-{stage}.jsonl')
        with log_path.open('w') as log:
            process = subprocess.Popen(command(cli, model, prompt, stage, fresh), cwd=WS, stdin=subprocess.DEVNULL,
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = process.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL); code = 'cut'
        return code, parsed(log_path.read_text(errors='replace'))

    def save():
        pathlib.Path(OUT, 'record.json').write_text(json.dumps(record, indent=1))

    plan = stages(cli, flow, scenario, request, lambda: (specs(WS) or [''])[0])
    if 'no-verify' in options:
        plan = [step for step in plan if step[0] != 'verify']
    run_stages(plan, record, max_replies(flow), execute, lambda name, events: delivered(cli, name, events, WS),
               lambda events: final_answer(cli, events), snapshot, save, files=lambda: files(WS))
    record['messages'] = len(record['stages'])
    record['branch'] = sh('git', 'branch', '--show-current').strip()
    record['log'] = sh('git', 'log', '--all', '--format=%s').strip().split('\n')
    save()

if __name__ == '__main__':
    main(sys.argv[1:])
