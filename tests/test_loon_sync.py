import unittest
from scripts.loon_sync import split, normalize, build

RULES = """IP-CIDR,100.64.0.0/10,DIRECT,no-resolve
DOMAIN-SUFFIX,ts.net,DIRECT
DOMAIN-KEYWORD,api.z.ai,DIRECT
DOMAIN-KEYWORD,bigmodel.cn,DIRECT
"""
TEXT = '[General]\ndns-server = system\n[Rule]\nold\n[Remote Rule]\n' + 'tag=shared-test\n' * 4


class Sync(unittest.TestCase):
    def test_only_rules(self):
        new = build(TEXT, RULES + 'DOMAIN-KEYWORD,bigmodel.cn,DIRECT\n')
        self.assertEqual(new, TEXT.replace('old\n', RULES))
        self.assertEqual(new, build(new, split(new)[1]))

    def test_comment_is_not_embedded_vpn(self):
        marked = '# Tailscale stays independent\n' + RULES
        new = build(TEXT, marked)
        self.assertEqual(build(new, marked), new)
        with self.assertRaises(ValueError):
            build(TEXT, RULES + 'DOMAIN,example.org,tailscal\n')

    def test_desktop_list_transition(self):
        updated = TEXT + 'tag=shared-region\n' * 5
        self.assertEqual(build(updated, RULES), updated.replace('old\n', RULES))
        with self.assertRaises(ValueError):
            build(updated + 'tag=shared-extra\n', RULES)

    def test_reject_unsafe_source(self):
        for bad in (RULES + '[Proxy]\n', RULES + 'https://example.org', ''):
            with self.assertRaises(ValueError):
                normalize(bad)

    def test_reject_mobile_or_wrong_dns(self):
        for bad in ('tailscale\n' + TEXT, TEXT.replace('system', '198.18.0.2')):
            with self.assertRaises(ValueError):
                build(bad, RULES)
