"""Sync only desktop routing rules from this Mac. Default to preview."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path.home() / 'Library/Group Containers/group.com.ruikq.decar'
PREF = ROOT / 'Library/Preferences/group.com.ruikq.decar'
KEY = 'kUsedConfigNameKey'
BASE = 'Desktop-Shared.lcf'


def active():
    import plistlib
    with Path(str(PREF) + '.plist').open('rb') as pref:
        name = plistlib.load(pref)[KEY]
    if name != BASE and not re.fullmatch(r'Desktop-Sync-[a-f0-9]{12}\.lcf', name):
        raise ValueError('Unexpected active profile')
    return name, (ROOT / 'config' / name).read_text()


def split(text):
    if text.count('[Rule]\n') != 1 or text.count('[Remote Rule]\n') != 1:
        raise ValueError('Unexpected rule sections')
    before, tail = text.split('[Rule]\n')
    rules, after = tail.split('[Remote Rule]\n')
    return before, rules, after


def normalize(rules):
    result = []
    for line in rules.splitlines():
        if line == 'DOMAIN-KEYWORD,bigmodel.cn,DIRECT' and line in result:
            continue
        result.append(line)
    if not {'IP-CIDR,100.64.0.0/10,DIRECT,no-resolve', 'DOMAIN-SUFFIX,ts.net,DIRECT',
            'DOMAIN-KEYWORD,bigmodel.cn,DIRECT', 'DOMAIN-KEYWORD,api.z.ai,DIRECT'} <= set(result):
        raise ValueError('Missing required direct routes')
    if any('tskey-' in x or x.startswith('[') or
           ('://' in x and not re.fullmatch(r'DOMAIN(?:-KEYWORD)?,https://[a-zA-Z0-9.-]+,[^,/]+', x))
           for x in result):
        raise ValueError('Unexpected rule content')
    return '\n'.join(result) + '\n'


def build(text, rules):
    before, _, after = split(text)
    directives = (line.lower() for line in (text + '\n' + rules).splitlines()
                  if not line.lstrip().startswith(('#', ';')))
    if (any('tailscal' in line for line in directives) or 'tskey-' in text.lower() or
            not re.search(r'(?m)^dns-server\s*=\s*system\s*$', before)
            or re.search(r'(?m)^bypass-tun.*100\.64\.0\.0/10', before)):
        raise ValueError('Unexpected desktop DNS or VPN settings')
    if after.count('tag=shared-') not in (4, 9):
        raise ValueError('Unexpected shared list count')
    return before + '[Rule]\n' + normalize(rules) + '[Remote Rule]\n' + after


def activate(name, old):
    def run(*args):
        return subprocess.check_output(args, text=True, timeout=15)

    def switch(profile):
        run('osascript', '-e', 'tell application id "com.ruikq.decar" to quit')
        time.sleep(1)
        run('defaults', 'write', str(PREF), KEY, '-string', profile)
        run('open', '-g', '-a', 'Loon')
        time.sleep(2)
        if active()[0] != profile:
            raise RuntimeError('Loon did not persist selection')
        # On-demand reconnect can race a preference write if stopped first.
        run('scutil', '--nc', 'stop', 'Loon')
        time.sleep(3)
        run('scutil', '--nc', 'start', 'Loon')
        for _ in range(25):
            time.sleep(1)
            if active()[0] == profile and run('scutil', '--nc', 'status', 'Loon').startswith('Connected'):
                return
        raise RuntimeError('Loon failed to connect or select ' + profile)

    try:
        switch(name)
        if not run('scutil', '--nc', 'status', 'Tailscale').startswith('Connected'):
            raise RuntimeError('Tailscale not active')
        for url in ('https://open.bigmodel.cn', 'https://www.google.com/generate_204'):
            run('curl', '--noproxy', '*', '-fsS', '--max-time', '10', '-o', '/dev/null', url)
    except Exception:
        switch(old)
        raise
    print('active', name)


def stage(rules, write, apply):
    old, text = active()
    new = build(text, rules)
    stage_profile(old, text, new, write, apply)


def stage_profile(old, text, new, write, apply):
    digest = hashlib.sha256(new.encode()).hexdigest()[:12]
    print('rules', digest, 'current', old, 'changed', new != text)
    if not write or new == text:
        return
    import os
    os.umask(0o077)
    name = 'Desktop-Sync-' + hashlib.sha256(new.encode()).hexdigest()[:12] + '.lcf'
    dest = ROOT / 'config' / name
    if not dest.exists():
        with dest.open('x') as f:
            f.write(new)
    if dest.is_symlink() or dest.read_text() != new or active() != (old, text):
        raise ValueError('Profile changed during staging')
    print('staged', name)
    if apply:
        activate(name, old)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', action='store_true')
    parser.add_argument('--host', action='append', default=[])
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--remote-only', action='store_true')
    args = parser.parse_args()
    if args.remote_only and not args.host:
        parser.error('--remote-only requires --host')
    write = args.stage or args.apply
    source = normalize(split(active()[1])[1])
    if not args.remote_only:
        stage(source, write, args.apply)
    for host in args.host:
        if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9.-]*', host):
            sys.exit('Use an SSH host alias')
        print(host, flush=True)
        code = Path(__file__).read_text().split("if __name__ ==")[0]
        subprocess.run(['ssh', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
                        '-oConnectTimeout=6', host, 'python3 -'],
                       input=code + '\nstage(' + json.dumps(source) + ', ' + repr(write) + ', ' + repr(args.apply) + ')\n',
                       text=True, check=True)
