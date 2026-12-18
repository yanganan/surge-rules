import tempfile
from pathlib import Path
from unittest import TestCase, mock
from scripts import loon_auto as a

RULES = """IP-CIDR,100.64.0.0/10,DIRECT,no-resolve
DOMAIN-SUFFIX,ts.net,DIRECT
DOMAIN-KEYWORD,bigmodel.cn,DIRECT
DOMAIN-KEYWORD,api.z.ai,DIRECT
FINAL,DIRECT
"""


class Auto(TestCase):
    def test_guard(self):
        for invalid in ('', RULES * 2, RULES + '[Proxy]\n', RULES + 'https://example.org'):
            with self.assertRaises(ValueError):
                a.checked(invalid)

    def test_new_current_conflict(self):
        self.assertEqual(a.decision('old', 'new', 'old'), 'apply')
        self.assertEqual(a.decision('new', 'new', 'old'), 'current')
        self.assertEqual(a.decision('edit', 'new', 'old'), 'conflict')

    def test_worker_and_cooldown(self):
        with tempfile.TemporaryDirectory() as d:
            paths = {k: Path(d) / k for k in ['INBOX', 'MARK', 'FAILED']}
            with mock.patch.multiple(a, **paths), mock.patch.object(a, 'current') as cur, \
                    mock.patch.object(a.sync, 'stage') as stage, \
                    mock.patch.object(a.subprocess, 'check_output', return_value='Connected'):
                self.assertEqual(a.consume()['state'], 'waiting')
                a.INBOX.write_text(RULES)
                cur.return_value = RULES
                self.assertEqual(a.consume()['state'], 'current')
                stage.assert_not_called()
                newer = '# next\n' + RULES
                a.INBOX.write_text(newer)
                cur.side_effect = [RULES, newer]
                self.assertEqual(a.consume()['state'], 'applied')
                stage.assert_called_once_with(newer, True, True)
                cur.side_effect = None
                cur.return_value = newer
                a.INBOX.write_text(RULES)
                stage.side_effect = RuntimeError()
                with self.assertRaises(RuntimeError):
                    a.consume()
                self.assertEqual(a.consume()['state'], 'cooldown')


class Policy(TestCase):
    text = ('[General]\ndns-server = system\n[Proxy]\nA = local-secret\n'
            '[Remote Proxy]\nSub = https://private.example/token\n[Remote Filter]\n'
            'Filter = NameRegex,Sub\n[Proxy Group]\nOut = fallback,A,Filter\n\n[Rule]\n'
            + RULES + '[Remote Rule]\n' + ''.join(
                f'https://example.org/{i}, policy=Out, tag=shared-{i}, enabled=true\n'
                for i in range(9)) + '\n[Host]\n[Plugin]\nprivate-plugin\n')

    def test_private_fields_stay_local(self):
        raw = a.pack(self.text)
        for secret in ('local-secret', 'https://', 'private-plugin'):
            self.assertNotIn(secret, raw)
        dest = self.text.replace('local-secret', 'other').replace('example.org', 'local.example')
        self.assertEqual(a.render(dest, raw), dest)
        updated = self.text.replace('policy=Out', 'policy=DIRECT').replace('fallback,A,Filter', 'fallback,Filter,A')
        self.assertEqual(a.render(self.text, a.pack(updated)), updated)

    def test_refuse_bad_references_and_injection(self):
        for target in ('Missing', 'Out', 'A\n[Script]', 'https://example.org'):
            with self.assertRaises(ValueError):
                a.render(self.text, a.pack(self.text.replace('fallback,A', 'fallback,' + target)))
        with self.assertRaises(ValueError):
            a.render(self.text, a.pack(self.text.replace('shared-4', 'shared-new')))
        with self.assertRaises(ValueError):
            a.pack(self.text.replace('shared-4', 'shared-1'))

    def test_worker_changes_profile_once(self):
        with tempfile.TemporaryDirectory() as d:
            paths = {k: Path(d) / k for k in ['INBOX', 'MARK', 'FAILED']}
            new = self.text.replace('policy=Out', 'policy=DIRECT')
            with mock.patch.multiple(a, **paths), mock.patch.object(a.sync, 'active', return_value=('old', self.text)), \
                    mock.patch.object(a.sync, 'stage_profile') as stage, \
                    mock.patch.object(a, 'current', side_effect=[a.pack(self.text), a.pack(new), a.pack(new)]), \
                    mock.patch.object(a.subprocess, 'check_output', return_value='Connected'):
                a.INBOX.write_text(a.pack(new))
                a.MARK.write_text(a.digest(a.pack(self.text)))
                self.assertEqual(a.consume()['state'], 'applied')
                self.assertEqual(a.consume()['state'], 'current')
                stage.assert_called_once_with('old', self.text, new, True, True)
