"""Build Loon domain lists from the reviewed public Surge rules only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('direct-work', 'proxy-custom', 'direct-personal', 'proxy-media')


def convert(name, text):
    result = []
    for line in text.splitlines():
        if not line or line.startswith('#'):
            continue
        if name == 'direct-personal' and line.startswith('AND,((DOMAIN-KEYWORD,tnc,'):
            # Keep this Surge-only compound rule out of the Loon domain lists.
            continue
        kind, domain, flag = line.split(',')
        if kind not in {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD'} or flag != 'extended-matching':
            raise ValueError(f'Unsupported rule in {name}')
        result.append(f'{kind},{domain}')
    return '\n'.join(result) + '\n'


def render(name):
    return convert(name, (ROOT / 'rules/custom' / (name + '.list')).read_text())


if __name__ == '__main__':
    dest = ROOT / 'rules/loon'
    dest.mkdir(exist_ok=True)
    for name in NAMES:
        (dest / (name + '.list')).write_text(render(name))


# Stable names, independent of the private node/group labels on each device.
DESKTOP = (*NAMES, 'region-us', 'region-hk', 'region-jp', 'choice', 'media-alt')
OVERRIDES = {
    'region-us': ('bfl.ml', 'apple-relay.apple.com', 'us3.staryuki.me'),
    'region-hk': ('modelservice', 'cloudflare.com', 'notion.so'),
    'region-jp': ('sehuatang',),
    'choice': ('cdn.jiashule.com', 'xlog.app', 'vi-hk-1.vfing.de', 'su.viclub.top',
               'docker.io', 'linux.do'),
    'media-alt': ('emby.alien666.me', 'wmxz.567996.xyz'),
}


def desktop():
    output = {name: [] for name in DESKTOP}
    for name in NAMES:
        for line in render(name).splitlines():
            target = next((k for k, domains in OVERRIDES.items()
                           if line.split(',')[1] in domains), name)
            output[target].append(line)
    return {k: '\n'.join(v) + '\n' for k, v in output.items()}


if __name__ == '__main__':
    directory = ROOT / 'rules/desktop'
    directory.mkdir(exist_ok=True)
    for key, contents in desktop().items():
        (directory / (key + '.list')).write_text(contents)
