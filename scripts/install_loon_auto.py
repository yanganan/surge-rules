"""Install locally, reading a JSON bundle on stdin, or send it over SSH."""
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys

LABEL = 'com.xavier.loon-sync'
BASE = Path.home() / '.local/share/loon-sync'


def install(data):
    os.umask(0o077)
    BASE.mkdir(parents=True, exist_ok=True)
    for name in ('loon_sync.py', 'loon_auto.py'):
        dest = BASE / name
        tmp = dest.with_suffix('.new')
        tmp.write_text(data[name])
        tmp.replace(dest)
    hosts = data['hosts']
    args = ['/usr/bin/python3', str(BASE / 'loon_auto.py')]
    args += ['publish', *hosts]
    plist = Path.home() / 'Library/LaunchAgents' / (LABEL + '.plist')
    plist.parent.mkdir(parents=True, exist_ok=True)
    domain = 'gui/' + str(os.getuid())
    job = domain + '/' + LABEL
    if subprocess.run(['launchctl', 'print', job], capture_output=True).returncode == 0:
        subprocess.run(['launchctl', 'bootout', job], check=True)
    if not hosts:
        if plist.exists():
            plist.rename(BASE / 'retired-consumer.plist')
        return
    plist.write_bytes(plistlib.dumps(dict(Label=LABEL, ProgramArguments=args,
                                         StartInterval=90, RunAtLoad=True)))
    subprocess.run(['plutil', '-lint', str(plist)], check=True)
    subprocess.run(['launchctl', 'enable', job], check=True)
    subprocess.run(['launchctl', 'bootstrap', domain, str(plist)], check=True)


if __name__ == '__main__':
    hosts = sys.argv[1:]
    if not hosts or any(not h.replace('-', '').isalnum() or h.startswith('-') for h in hosts):
        sys.exit('provide SSH aliases')
    src = Path(__file__)
    bundle = {n: src.with_name(n).read_text() for n in ('loon_sync.py', 'loon_auto.py')}
    code = src.read_text().split("if __name__ ==")[0]
    for host in hosts:
        subprocess.run(['ssh', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes', '-oConnectTimeout=6',
                        host, '/usr/bin/python3 -'], check=True, text=True,
                       input=code + '\ninstall(' + repr(dict(bundle, hosts=[])) + ')\n')
    install(dict(bundle, hosts=hosts))
