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
