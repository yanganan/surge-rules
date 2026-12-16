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
