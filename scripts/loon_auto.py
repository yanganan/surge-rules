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


def checked(text):
    if len(text.encode()) > 262144 or '\x00' in text:
        raise ValueError('invalid size')
    rules = sync.normalize(text)
    lines = [s.strip() for s in rules.splitlines() if s.strip() and not s.strip().startswith(('#', ';'))]
    if sum(s.startswith('FINAL,') for s in lines) != 1:
        raise ValueError('expected one FINAL')
    return rules


def current():
    name, text = sync.active()
    if sync.active() != (name, text):
        raise ValueError('profile changed while reading')
    rules = checked(sync.split(text)[1])
    sync.build(text, rules)
    return rules


def decision(local, incoming, accepted):
    if local == incoming:
        return 'current'
    if local != accepted:
        return 'conflict'
    return 'apply'


def receive():
    rules = checked(sys.stdin.read(262145))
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
