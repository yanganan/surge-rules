"""按原始顺序拆分 Surge 规则；不读取凭据、不发起网络请求。"""

POLICY_NAMES = {
    'DIRECT': 'direct', 'REJECT': 'reject', 'REJECT-DROP': 'reject-drop',
    'REJECT-TINYGIF': 'reject-tinygif', 'DMIT-private': 'dmit',
    '最终地点': 'default', 'emby-通用': 'media', 'emby-69专用': 'media-provider',
    '香港时延优选': 'hong-kong', '日本时延优选': 'japan',
    '美国时延优选': 'united-states', '香港手动策略': 'hong-kong-manual',
}


def split_rule(line):
    """只拆最外层逗号，保留逻辑规则内的逗号和空白。"""
    parts, depth, start, escaped, quoted = [], 0, 0, False, False
    for i, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == '\\':
            escaped = True
            continue
        if char == '"':
            quoted = not quoted
        if quoted:
            continue
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('规则括号不匹配')
        elif char == ',' and depth == 0:
            parts.append(line[start:i].strip())
            start = i + 1
    if depth or quoted:
        raise ValueError('规则括号或引号不匹配')
    parts.append(line[start:].strip())
    return parts


def migrate_rules(rules, base_url, private_networks=()):
    """只合并连续、策略与扩展匹配一致的条目；其他选项保留在成员行。"""
    references, files, manifest = [], {}, []
    pending, signature, first = [], None, 0

    def flush():
        if not pending:
            return
        policy, options = signature
        category = 'ads' if policy.startswith('REJECT') else 'custom'
        slug = POLICY_NAMES.get(policy, 'policy')
        name = f'{category}/{first:04d}-{slug}.list'
        files[name] = ('# 保留原始顺序；策略由引用处指定。\n' + '\n'.join(pending) + '\n')
        references.append(f'RULE-SET,{base_url.rstrip("/")}/{name},{policy}')
        manifest.append({'file': name, 'policy': policy, 'options': list(options),
                         'source_rule_start': first, 'count': len(pending)})
        pending.clear()

    for index, line in enumerate(rules, 1):
        a = split_rule(line)
        if len(a) < (2 if a[0] == 'FINAL' else 3):
            raise ValueError(f'第 {index} 条规则缺少条件或策略')
        local = a[0] in ('RULE-SET', 'DOMAIN-SET', 'FINAL', 'GEOIP', 'PROCESS-NAME')
        local = local or (a[0] in ('IP-CIDR', 'IP-CIDR6') and a[1] in private_networks)
        if local:
            flush()
            signature = None
            references.append(line)
            continue
        # extended-matching 会扩散到集合内所有域名；no-resolve 可按行保留。
        next_signature = (a[2], ('extended-matching',) if 'extended-matching' in a[3:] else ())
        if signature != next_signature:
            flush()
            signature, first = next_signature, index
        pending.append(','.join(a[:2] + a[3:]))
    flush()
    return references, files, manifest


def expand_rules(references, files, base_url):
    """把本项目的规则集引用展开，供独立的原始规则顺序比较。"""
    expanded = []
    prefix = base_url.rstrip('/') + '/'
    for rule in references:
        a = split_rule(rule)
        if a[0] != 'RULE-SET' or not a[1].startswith(prefix):
            expanded.append(rule)
            continue
        name = a[1][len(prefix):]
        for line in files[name].splitlines():
            if not line.strip() or line.lstrip().startswith(('#', '//', ';')):
                continue
            member = split_rule(line)
            expanded.append(','.join(member[:2] + [a[2]] + member[2:]))
    return expanded
