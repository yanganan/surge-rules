"""Offline checks. No subscription downloads or device access."""
import itertools
import json
from pathlib import Path
import unittest

from scripts.migrate import split_rule

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules"


def members(path):
    return [split_rule(line.strip()) for line in path.read_text().splitlines()
            if line.strip() and not line.lstrip().startswith(("#", ";", "//"))]


def template(client):
    return (ROOT / "templates" / "v2" / f"{client}.tmpl.conf").read_text()


class RoutingTests(unittest.TestCase):
    def test_manifest_and_legacy_overlap(self):
        seen = {}
        overlap = []
        for entry in json.loads((RULES / "manifest.json").read_text()):
            rows = members(RULES / entry["file"])
            self.assertEqual(len(rows), entry["count"], entry["file"])
            for kind, value, *options in rows:
                # Keep logical expressions and regexes intact.
                key = kind, value.lower() if kind.startswith("DOMAIN") else value
                if key in seen:
                    first, flags = seen[key]
                    self.assertEqual((first, flags, entry["file"], options),
                                     ("ads/reject-extended.list", ["extended-matching"],
                                      "ads/reject.list", []))
                    overlap.append(key)
                seen[key] = entry["file"], options
        self.assertEqual(len(overlap), 119)

    def test_client_order_and_policy(self):
        expected = [
            ("youtube.list", "MEDIA"), ("YouTube.lsr", "MEDIA"),
            ("media.list", "MEDIA"), ("Netflix.lsr", "MEDIA"),
            ("Spotify.lsr", "MEDIA"), ("daily.list", "DAILY"),
            ("AI.lsr", "DAILY"), ("Google.lsr", "DAILY"),
            ("GitHub.lsr", "DAILY"), ("Telegram.lsr", "DAILY"),
        ]
        for client in ("surge", "loon"):
            body = template(client)
            self.assertEqual(body.splitlines()[:6], [
                "[Rule]", "{{MAINTENANCE_LAN_TAILSCALE}}", "DOMAIN-SUFFIX,ts.net,DIRECT",
                "{{EMBY_SPECIAL}}", "{{EMBY_GENERAL}}", "{{LOCAL_EXCEPTIONS}}"])
            self.assertEqual([s for s in body.splitlines() if s.startswith("FINAL,")],
                             ["FINAL,DIRECT"])
            rows = [s for s in body.splitlines() if "https://" in s]
            self.assertEqual(len(rows), len(expected))
            for row, (name, group) in zip(rows, expected):
                self.assertIn("/" + name + ",", row)
                policy = "{{" + group + "}}"
                if client == "surge":
                    self.assertTrue(row.startswith("RULE-SET,"))
                    self.assertIn("," + policy, row)
                else:
                    self.assertIn(", policy=" + policy + ",", row)
                    self.assertTrue(row.endswith(", enabled=true"))
            if client == "loon":
                self.assertIn("FINAL,DIRECT\n\n[Remote Rule]", body)
                self.assertNotRegex(body, "extended-matching|no-resolve|RULE-SET,")
            else:
                self.assertTrue(body.endswith("FINAL,DIRECT\n"))

    def test_domain_priority(self):
        rules = []
        for name, count in (("youtube", 15), ("media", 10), ("daily", 49)):
            rows = members(RULES / "v2" / (name + ".list"))
            self.assertEqual(len(rows), count)
            for kind, suffix in rows:
                self.assertEqual(kind, "DOMAIN-SUFFIX")
                self.assertRegex(suffix, r"^[a-z0-9.-]+$")
                rules.append((suffix, name))
        self.assertEqual(len(set(s for s, _ in rules)), len(rules))
        overlaps = [(a, b) for a, b in itertools.permutations(rules, 2)
                    if a[0].endswith("." + b[0])]
        self.assertEqual(len(overlaps), 5)
        for a, b in overlaps:
            self.assertEqual((a[1], b[1]), ("youtube", "daily"))
            self.assertLess(rules.index(a), rules.index(b))
        for expected, hosts in {
            "youtube": "www.youtube.com youtu.be r1.googlevideo.com i.ytimg.com "
                       "youtubei.googleapis.com youtube-ui.l.google.com yt3.ggpht.com",
            "media": "www.netflix.com audio.spotify.com",
            "daily": "api.openai.com claude.ai gemini.google.com www.google.com "
                     "github.com raw.githubusercontent.com t.me api.telegram.org "
                     "x.com api.x.com twitter.com api.twitter.com t.co twttr.com "
                     "pbs.twimg.com video.twimg.com abs.twimg.com "
                     "www.reddit.com www.instagram.com www.facebook.com discord.com "
                     "www.whatsapp.com en.wikipedia.org www.linkedin.com "
                     "www.dropbox.com www.threads.com",
            "DIRECT": "example.org www.baidu.com notyoutube.com youtube.com.example.org "
                      "ex.com notwitter.com x.com.example.org twimg.com.example.org text.co",
        }.items():
            for host in hosts.split():
                hit = next((name for suffix, name in rules
                            if host == suffix or host.endswith("." + suffix)), "DIRECT")
                self.assertEqual(hit, expected, host)
