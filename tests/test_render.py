import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render import (  # noqa: E402
    load_surge_proxies,
    normalize_proxy_name,
    render_managed_profile,
    render_nodes_list,
)

SAMPLE_CLASH_YAML = """
proxies:
  - name: "🇸🇦 沙特-arm"
    type: vless
    server: 198.51.100.21
    port: 2083
    uuid: 00000000-0000-0000-0000-000000000001
    tls: true
    udp: true
    flow: xtls-rprx-vision
    servername: www.microsoft.com
    reality-opts:
      public-key: AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
      short-id: "01234567"
  - name: "🇺🇸 美国-arm"
    type: vless
    server: 198.51.100.11
    port: 443
    uuid: 00000000-0000-0000-0000-000000000002
    tls: true
    udp: true
    flow: xtls-rprx-vision
    servername: www.microsoft.com
    reality-opts:
      public-key: BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB
      short-id: "89abcdef"
  - name: "美国-arm-HY2"
    type: hysteria2
    server: hy2-us-arm.example.invalid
    port: 10443
    password: dummy-password
    sni: hy2-us-arm.example.invalid
    skip-cert-verify: false
  - name: "沙特-arm-HY2"
    type: hysteria2
    server: hy2-sa-arm.example.invalid
    port: 8443
    password: dummy-password
    sni: hy2-sa-arm.example.invalid
    skip-cert-verify: false
  - name: "DMIT-HY2-8443"
    type: hysteria2
    server: hy2.example.invalid
    port: 8443
    password: dummy-password
    sni: hy2.example.invalid
    skip-cert-verify: false
  - name: "DMIT-HY2-443-canary"
    type: hysteria2
    server: hy2.example.invalid
    port: 443
    password: dummy-password
    sni: hy2.example.invalid
    skip-cert-verify: false
"""

SAMPLE_EXTRA = """
[Proxy]
DMIT-private = vless, 198.51.100.1, 443, username=00000000-0000-0000-0000-000000000000, ip-version=v4-only, block-quic=off, sni=origin.example.invalid, flow=xtls-rprx-vision, reality-public-key=CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC, reality-short-id=1122334455667788
"""


class RenderTests(unittest.TestCase):
    def test_name_normalization(self):
        self.assertEqual(normalize_proxy_name("DMIT-private"), "🇺🇸 DMIT-Reality")
        self.assertEqual(normalize_proxy_name("DMIT-HY2-8443"), "🇺🇸 DMIT-HY2-8443")
        self.assertEqual(normalize_proxy_name("美国-arm-HY2"), "🇺🇸 美国-arm-HY2")
        self.assertEqual(normalize_proxy_name("沙特-正式-HY2"), "🇸🇦 沙特-正式-HY2")
        self.assertEqual(normalize_proxy_name("🇺🇸 美国-arm"), "🇺🇸 美国-arm")

    def test_load_proxies_order_and_ipv4_extraction(self):
        lines, ipv4s = load_surge_proxies(SAMPLE_CLASH_YAML, SAMPLE_EXTRA)
        names = [l.split("=", 1)[0].strip() for l in lines]
        self.assertEqual(
            names,
            [
                "🇺🇸 DMIT-Reality",
                "🇺🇸 DMIT-HY2-8443",
                "🇺🇸 DMIT-HY2-443-canary",
                "🇺🇸 美国-arm",
                "🇺🇸 美国-arm-HY2",
                "🇸🇦 沙特-arm",
                "🇸🇦 沙特-arm-HY2",
            ],
        )
        self.assertEqual(ipv4s, ["198.51.100.1", "198.51.100.11", "198.51.100.21"])
        nodes_text = render_nodes_list(lines)
        self.assertIn("reality-public-key=", nodes_text)
        self.assertIn("hysteria2, hy2.example.invalid, 8443", nodes_text)

    def test_render_all_managed_profiles(self):
        lines, ipv4s = load_surge_proxies(SAMPLE_CLASH_YAML, SAMPLE_EXTRA)
        tmpl_dir = ROOT / "templates"
        for profile in ("surge-office.conf", "surge-home.conf", "surge-ios.conf"):
            rendered = render_managed_profile(
                profile,
                tmpl_dir,
                f"https://example.invalid/s/token/{profile}",
                lines,
                ipv4s,
                http_api_key="dummy-local-key",
            )
            self.assertIn(f"#!MANAGED-CONFIG https://example.invalid/s/token/{profile}", rendered)
            self.assertIn("IP-CIDR,198.51.100.1/32,DIRECT,no-resolve", rendered)
            self.assertIn("🔗 美国-arm = vless,", rendered)
            self.assertIn("underlying-proxy=⚡️ DMIT 节点", rendered)
            self.assertNotIn("🔗 DMIT", rendered)
            self.assertNotIn("{{", rendered)
            self.assertNotIn("69yun69", rendered)
            # 100.64.0.0/10 must NOT be in tun-excluded-routes on macOS (it overrides Tailscale utun!)
            for rline in rendered.splitlines():
                if rline.startswith("tun-excluded-routes"):
                    self.assertNotIn("100.64.0.0/10", rline)
            if profile == "surge-ios.conf":
                self.assertIn("[Tailscale tailnet]", rendered)
                self.assertNotIn("http-api =", rendered)
            else:
                self.assertNotIn("[Tailscale tailnet]", rendered)
                self.assertIn("http-api = dummy-local-key@127.0.0.1:6171", rendered)

    def test_repo_rules_have_no_69yun_references(self):
        for p in (ROOT / "rules").rglob("*.list"):
            text = p.read_text(encoding="utf-8")
            self.assertNotIn("69yun69", text, f"Found legacy 69yun69 in {p}")


if __name__ == "__main__":
    unittest.main()
