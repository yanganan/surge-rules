"""One-way rule delivery with receiver-side validation and local rollback."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

if __package__:
    from . import loon_sync as sync
else:
    import loon_sync as sync

HOME = Path.home() / '.local/share/loon-sync'
INBOX = HOME / 'inbox'
MARK = HOME / 'accepted'
FAILED = HOME / 'failed'
REMOTE = 'cd "$HOME/.local/share/loon-sync" && /usr/bin/python3 loon_auto.py receive'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(value)
    tmp.replace(path)


def check_rules(text):
    if len(text.encode()) > 262144 or '\x00' in text:
        raise ValueError('invalid size')
    rules = sync.normalize(text)
    lines = [s.strip() for s in rules.splitlines() if s.strip() and not s.strip().startswith(('#', ';'))]
    if sum(s.startswith('FINAL,') for s in lines) != 1:
        raise ValueError('expected one FINAL')
    return rules


# The wire format contains no subscription URLs, node definitions or script sections.
REMOTE_ROW = re.compile(r'^(https://[^,\s]+,\s*policy=)([^,]+), tag=([^,]+), enabled=(true|false)$')
NAME = re.compile(r'[\w .+-]{1,80}')


def unpack_profile(text):
    before, rules, tail = sync.split(text)
    prefix, groups = before.split('[Proxy Group]\n')
    remote, rest = tail.split('[Host]\n')
    return prefix, groups, rules, remote, rest


def remote_rows(remote):
    rows = {}
    for line in remote.splitlines():
        if not line.strip():
            continue
        m = REMOTE_ROW.fullmatch(line)
        if not m or m[3] in rows or not NAME.fullmatch(m[3]):
            raise ValueError('Invalid or duplicate remote tag')
        rows[m[3]] = (m[1], m[2], m[4])
    return rows


def pack(text):
    _, groups, rules, remote, _ = unpack_profile(text)
    policies = {tag: [policy, enabled] for tag, (_, policy, enabled) in remote_rows(remote).items()}
    return checked(json.dumps(dict(version=2, rules=rules, groups=groups, policies=policies), ensure_ascii=False))


def checked(raw):
    if not raw.startswith('{'):
        return check_rules(raw)
    if len(raw.encode()) > 262144:
        raise ValueError('Oversized policy')
    data = json.loads(raw)
    if set(data) != {'version', 'rules', 'groups', 'policies'} or data['version'] != 2:
        raise ValueError('Unknown policy format')
    data['rules'] = check_rules(data['rules'])
    for line in data['groups'].split('\n'):
        if not line:
            continue
        if not re.fullmatch(r'[\w .+-]+ = (?:fallback|select|url-test),[\w .+,=-]+', line):
            raise ValueError('Unsupported group syntax')
    for tag, (policy, enabled) in data['policies'].items():
        if not NAME.fullmatch(tag) or not NAME.fullmatch(policy) or enabled not in ('true', 'false'):
            raise ValueError('Invalid remote policy')
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    if len(payload.encode()) > 262144:
        raise ValueError('Oversized normalized policy')
    return payload


def render(text, raw):
    data = json.loads(checked(raw))
    prefix, _, _, remote, rest = unpack_profile(text)
    rows = remote_rows(remote)
    if rows.keys() != data['policies'].keys():
        raise ValueError('Remote tags differ')
    groups = data['groups']
    known = {'DIRECT', 'REJECT'}
    for section in ('Proxy', 'Remote Proxy', 'Remote Filter'):
        block = prefix.split('[' + section + ']\n')[1].split('\n[')[0]
        known.update(line.split('=', 1)[0].strip() for line in block.splitlines() if '=' in line)
    graph = {}
    for line in groups.splitlines():
        if not line:
            continue
        name, spec = line.split(' = ', 1)
        targets = [s.strip() for s in spec.split(',')[1:] if '=' not in s]
        if not targets or name in known or name in graph:
            raise ValueError('Invalid group')
        graph[name] = targets
    pending = dict(graph)
    while pending:
        resolved = [n for n, targets in pending.items() if set(targets) <= known]
        if not resolved:
            raise ValueError('Missing target or group cycle')
        for name in resolved:
            known.add(name)
            del pending[name]
    lines = []
    for tag, (source, _, _) in rows.items():
        policy, enabled = data['policies'][tag]
        if policy not in known:
            raise ValueError('Unknown remote policy')
        lines.append(f'{source}{policy}, tag={tag}, enabled={enabled}')
    for line in data['rules'].splitlines():
        if line and not line.startswith(('#', ';')):
            fields = line.split(',')
            if fields[-2 if fields[-1] == 'no-resolve' else -1] not in known:
                raise ValueError('Unknown rule policy')
    result = prefix + '[Proxy Group]\n' + groups + '[Rule]\n' + data['rules']
    result += '[Remote Rule]\n' + '\n'.join(lines) + '\n\n[Host]\n' + rest
    sync.build(result, data['rules'])
    if pack(result) != raw:
        raise ValueError('Policy roundtrip failed')
    return result


def current():
    name, text = sync.active()
    if sync.active() != (name, text):
        raise ValueError('profile changed while reading')
    rules = pack(text)
    render(text, rules)
    return rules


def decision(local, incoming, accepted):
    if local == incoming:
        return 'current'
    if local != accepted:
        return 'conflict'
    return 'apply'


def receive():
    rules = checked(sys.stdin.read(262145))
    if not rules.startswith('{'):
        raise ValueError('Upgrade publisher first')
    if not INBOX.exists() or INBOX.read_text() != rules:
        save(INBOX, rules)
    run_status('consume', [])
    print(digest(rules))


def publish(hosts):
    if not hosts:
        raise ValueError('no destinations')
    name, _ = sync.active()
    if time.time() - (sync.ROOT / 'config' / name).stat().st_mtime < 15:
        return {'source': 'editing'}
    rules = current()
    result = {'sha256': digest(rules)}
    for host in hosts:
        if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9.-]*', host):
            raise ValueError('invalid alias')
        try:
            p = subprocess.run(['/usr/bin/ssh', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
                                '-oConnectTimeout=6', '-oForwardAgent=no', host, REMOTE],
                               input=rules, text=True, capture_output=True, timeout=150)
            result[host] = 'delivered' if p.returncode == 0 and p.stdout.strip().endswith(digest(rules)) else 'retry'
        except (OSError, subprocess.TimeoutExpired):
            result[host] = 'retry'
    return result


def consume():
    if not INBOX.exists():
        return {'state': 'waiting'}
    incoming = checked(INBOX.read_text())
    target = digest(incoming)
    local = digest(current())
    state = decision(local, target, MARK.read_text() if MARK.exists() else '')
    if state == 'apply':
        if FAILED.exists() and FAILED.read_text() == target and time.time() - FAILED.stat().st_mtime < 1800:
            return {'state': 'cooldown', 'sha256': target}
        if not subprocess.check_output(['scutil', '--nc', 'status', 'Loon'], text=True).startswith('Connected'):
            return {'state': 'paused'}
        save(FAILED, target)
        if incoming.startswith('{'):
            old, text = sync.active()
            if digest(pack(text)) != local:
                raise RuntimeError('Concurrent local edit')
            sync.stage_profile(old, text, render(text, incoming), True, True)
        else:
            sync.stage(incoming, True, True)
        if digest(current()) != target:
            raise RuntimeError('readback failed')
        FAILED.unlink()
        state = 'applied'
    if state != 'conflict' and (not MARK.exists() or MARK.read_text() != target):
        save(MARK, target)
    return {'state': state, 'sha256': target}


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument('role', choices=['publish', 'receive', 'consume'])
    p.add_argument('hosts', nargs='*')
    args = p.parse_args()
    if args.role == 'receive':
        return receive()
    run_status(args.role, args.hosts)


def run_status(role, hosts):
    status = {'time': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'role': role}
    try:
        status.update(publish(hosts) if role == 'publish' else consume())
    except Exception as exc:
        status['error'] = type(exc).__name__
        if isinstance(exc, subprocess.CalledProcessError):
            status.update(program=exc.cmd[0], rc=exc.returncode,
                          readable=os.access(str(sync.PREF) + '.plist', os.R_OK))
        raise
    finally:
        save(HOME / 'status.json', json.dumps(status) + '\n')
    if 'retry' in status.values() or status.get('state') in ('conflict', 'cooldown', 'paused', 'waiting'):
        sys.exit(1)


if __name__ == '__main__':
    main()
