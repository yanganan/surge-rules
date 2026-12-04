import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
try:
    from migrate import split_rule, migrate_rules, expand_rules
except ImportError:
    split_rule = migrate_rules = expand_rules = None


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(migrate_rules, '缺少迁移器实现')

    def test_nested_logical_rule_is_one_condition(self):
        rule = 'AND,((DOMAIN,a.example), (OR,((DOMAIN,b.example), (DOMAIN,c.example)))),Proxy,no-resolve'
        self.assertEqual(split_rule(rule), ['AND', '((DOMAIN,a.example), (OR,((DOMAIN,b.example), (DOMAIN,c.example))))', 'Proxy', 'no-resolve'])

    def test_roundtrip_keeps_priority_duplicates_flags_and_external_rules(self):
        rules = [
            'DOMAIN-SUFFIX,example.com,Proxy,extended-matching',
            'DOMAIN,example.com,DIRECT',
            'DOMAIN-SUFFIX,example.com,Proxy,extended-matching',
            'IP-CIDR,203.0.113.0/24,Proxy,no-resolve',
            'AND,((DOMAIN,a.example), (DOMAIN,b.example)),REJECT',
            'RULE-SET,https://example.org/remote.list,Proxy,no-resolve,extended-matching',
            'GEOIP,CN,DIRECT', 'FINAL,Proxy,dns-failed',
        ]
        migrated, files, manifest = migrate_rules(rules, 'https://example.org/rules')
        self.assertEqual(expand_rules(migrated, files, 'https://example.org/rules'), rules)
        self.assertEqual(sum(x['count'] for x in manifest), 5)

    def test_extended_matching_never_spreads_to_plain_domain(self):
        rules = ['DOMAIN,a.example,REJECT,extended-matching', 'DOMAIN,b.example,REJECT']
        migrated, files, _ = migrate_rules(rules, 'https://example.org/rules')
        self.assertEqual(len(files), 2)
        self.assertEqual(len(migrated), 2)

    def test_per_line_no_resolve_does_not_create_another_download(self):
        rules = ['DOMAIN,a.example,REJECT', 'IP-CIDR,203.0.113.0/24,REJECT,no-resolve',
                 'DOMAIN,b.example,REJECT']
        migrated, files, _ = migrate_rules(rules, 'https://example.org/rules')
        self.assertEqual(len(files), 1)
        self.assertEqual(expand_rules(migrated, files, 'https://example.org/rules'), rules)
        self.assertNotIn('no-resolve', migrated[0])

    def test_private_overrides_stay_local_and_split_public_runs(self):
        rules = ['DOMAIN,a.example,DIRECT', 'IP-CIDR,192.0.2.9/32,DIRECT,no-resolve',
                 'PROCESS-NAME,/Applications/Private.app/,DIRECT', 'DOMAIN,b.example,DIRECT']
        migrated, files, manifest = migrate_rules(rules, 'https://example.org/rules', private_networks={'192.0.2.9/32'})
        public = '\n'.join(files.values())
        self.assertNotIn('192.0.2.9', public)
        self.assertNotIn('Private.app', public)
        self.assertEqual(len(manifest), 2)
        self.assertEqual(expand_rules(migrated, files, 'https://example.org/rules'), rules)

    def test_malformed_input_is_rejected(self):
        with self.assertRaises(ValueError):
            split_rule('AND,((DOMAIN,example.com),Proxy')
        with self.assertRaises(ValueError):
            migrate_rules(['DOMAIN,example.com'], 'https://example.org/rules')


if __name__ == '__main__':
    unittest.main()
