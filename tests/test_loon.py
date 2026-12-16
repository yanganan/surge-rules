import unittest
from scripts.loon_rules import ROOT, NAMES, convert, render


class LoonRules(unittest.TestCase):
    def test_published_lists_are_current(self):
        for name in NAMES:
            expected = render(name)
            self.assertTrue(expected.strip())
            self.assertEqual((ROOT / 'rules/loon' / (name + '.list')).read_text(), expected)

    def test_preserve_order(self):
        self.assertEqual(convert('direct-work', 'DOMAIN,b.org,extended-matching\nDOMAIN,a.org,extended-matching'),
                         'DOMAIN,b.org\nDOMAIN,a.org\n')

    def test_no_unknown_rules(self):
        with self.assertRaises(ValueError):
            convert('proxy-custom', 'URL-REGEX,test,extended-matching')

    def test_desktop_complete_and_ordered(self):
        from scripts.loon_rules import desktop
        lists = desktop()
        self.assertCountEqual([r for n in NAMES for r in render(n).splitlines()],
                              [r for s in lists.values() for r in s.splitlines()])
        for name, text in lists.items():
            self.assertTrue(text.strip())
            self.assertEqual(text, (ROOT / 'rules/desktop' / (name + '.list')).read_text())
        self.assertIn('DOMAIN-KEYWORD,bigmodel.cn', lists['direct-work'])
        self.assertIn('DOMAIN-KEYWORD,notion.so', lists['region-hk'])
