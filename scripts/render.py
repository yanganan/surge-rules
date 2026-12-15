#!/usr/bin/env python3
"""Convert Clash proxy inventory + extra Surge proxies into Surge node lists and Managed Configs."""

from __future__ import annotations

import ipaddress
import re
from pathlib import Path
from typing import Iterable

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


PROFILE_TEMPLATES = {
    "surge-office.conf": "surge-office.tmpl.conf",
    "surge-home.conf": "surge-home.tmpl.conf",
    "surge-ios.conf": "surge-ios.tmpl.conf",
}


def normalize_proxy_name(name: str) -> str:
    """Ensure consistent flag prefixes so Surge regex filters always match."""
    clean = name.strip()
    if clean.lower() == "dmit-private":
        return "🇺🇸 DMIT-Reality"
    if re.search(r"(?i)\bdmit\b", clean):
        return clean if clean.startswith("🇺🇸") else f"🇺🇸 {clean}"
    if re.search(r"(美国|\bUS\b)", clean, re.IGNORECASE):
        return clean if clean.startswith("🇺🇸") else f"🇺🇸 {clean}"
    if re.search(r"(沙特|\bSA\b)", clean, re.IGNORECASE):
        return clean if clean.startswith("🇸🇦") else f"🇸🇦 {clean}"
    return clean


def _proxy_sort_key(name: str) -> tuple[int, int, str]:
    lower = name.lower()
    if "dmit" in lower:
        if "reality" in lower or "hy2" not in lower:
            return (0, 0, name)
        if "8443" in lower:
            return (0, 1, name)
        return (0, 2, name)
    if "🇺🇸" in name or "美国" in name or re.search(r"\bus\b", lower):
        return (1, 1 if "hy2" in lower else 0, name)
    if "🇸🇦" in name or "沙特" in name or re.search(r"\bsa\b", lower):
        return (2, 1 if "hy2" in lower else 0, name)
    return (3, 0, name)


def _is_ipv4(host: str) -> bool:
    try:
        return isinstance(ipaddress.ip_address(host.strip()), ipaddress.IPv4Address)
    except ValueError:
        return False


def clash_proxy_to_surge(proxy: dict) -> tuple[str, str, str | None] | None:
    """Convert a single Clash/Mihomo proxy dict to (name, surge_line, server_host)."""
    ptype = str(proxy.get("type", "")).lower()
    raw_name = str(proxy.get("name", "")).strip()
    server = str(proxy.get("server", "")).strip()
    port = proxy.get("port")
    if not raw_name or not server or not port:
        return None

    name = normalize_proxy_name(raw_name)

    if ptype == "vless":
        uuid = str(proxy.get("uuid", "")).strip()
        if not uuid:
            return None
        parts = [f"vless, {server}, {port}", f"username={uuid}", "ip-version=v4-only"]
        sni = proxy.get("servername") or proxy.get("sni")
        if sni:
            parts.append(f"sni={sni}")
        flow = proxy.get("flow")
        if flow:
            parts.append(f"flow={flow}")
        reality = proxy.get("reality-opts") or {}
        if isinstance(reality, dict) and reality.get("public-key"):
            parts.append(f"reality-public-key={reality['public-key']}")
            if reality.get("short-id"):
                parts.append(f"reality-short-id={reality['short-id']}")
        elif proxy.get("tls"):
            parts.append("tls=true")
            if proxy.get("skip-cert-verify"):
                parts.append("skip-cert-verify=true")
        net = str(proxy.get("network", "tcp")).lower()
        if net == "ws":
            ws_opts = proxy.get("ws-opts") or {}
            parts.append("ws=true")
            ws_path = ws_opts.get("path") or "/"
            parts.append(f"ws-path={ws_path}")
            ws_headers = ws_opts.get("headers") or {}
            ws_host = ws_headers.get("Host") or ws_headers.get("host") or sni
            if ws_host:
                parts.append(f"ws-headers=Host:{ws_host}")
        if proxy.get("udp") is False:
            parts.append("udp-relay=false")
        return name, f"{name} = " + ", ".join(parts), server

    if ptype == "hysteria2":
        password = str(proxy.get("password", "")).strip()
        if not password:
            return None
        parts = [f"hysteria2, {server}, {port}", f"password={password}"]
        sni = proxy.get("sni") or proxy.get("servername")
        if sni:
            parts.append(f"sni={sni}")
        skip_verify = bool(proxy.get("skip-cert-verify", False))
        parts.append(f"skip-cert-verify={'true' if skip_verify else 'false'}")
        down = proxy.get("down") or proxy.get("download-bandwidth")
        if down:
            digits = re.sub(r"[^0-9]", "", str(down))
            if digits:
                parts.append(f"download-bandwidth={digits}")
        else:
            parts.append("download-bandwidth=500")
        return name, f"{name} = " + ", ".join(parts), server

    if ptype == "trojan":
        password = str(proxy.get("password", "")).strip()
        if not password:
            return None
        parts = [f"trojan, {server}, {port}", f"password={password}"]
        sni = proxy.get("sni") or proxy.get("servername")
        if sni:
            parts.append(f"sni={sni}")
        if proxy.get("skip-cert-verify"):
            parts.append("skip-cert-verify=true")
        return name, f"{name} = " + ", ".join(parts), server

    if ptype == "ss":
        cipher = str(proxy.get("cipher", "")).strip()
        password = str(proxy.get("password", "")).strip()
        if not cipher or not password:
            return None
        parts = [f"ss, {server}, {port}", f"encrypt-method={cipher}", f"password={password}"]
        if proxy.get("udp"):
            parts.append("udp-relay=true")
        return name, f"{name} = " + ", ".join(parts), server

    return None


def parse_extra_surge_lines(text: str) -> list[tuple[str, str, str | None]]:
    """Parse native Surge `[Proxy]` lines (ignoring section headers & comments)."""
    results: list[tuple[str, str, str | None]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";", "//", "[")):
            continue
        if "=" not in line:
            continue
        left, right = line.split("=", 1)
        name = normalize_proxy_name(left)
        rhs = right.strip()
        fields = [f.strip() for f in rhs.split(",")]
        server = fields[1] if len(fields) >= 3 else None
        results.append((name, f"{name} = {rhs}", server))
    return results


def load_surge_proxies(
    clash_yaml_text: str | None = None,
    extra_surge_text: str | None = None,
) -> tuple[list[str], list[str]]:
    """Return (sorted_surge_proxy_lines, sorted_unique_ipv4_hosts)."""
    by_name: dict[str, str] = {}
    ipv4s: set[str] = set()

    if clash_yaml_text:
        if yaml is None:
            raise RuntimeError("PyYAML is required to parse Clash config.yaml")
        data = yaml.safe_load(clash_yaml_text) or {}
        for item in data.get("proxies", []) or []:
            if not isinstance(item, dict):
                continue
            converted = clash_proxy_to_surge(item)
            if not converted:
                continue
            name, line, host = converted
            by_name[name] = line
            if host and _is_ipv4(host):
                ipv4s.add(host)

    if extra_surge_text:
        for name, line, host in parse_extra_surge_lines(extra_surge_text):
            by_name[name] = line
            if host and _is_ipv4(host):
                ipv4s.add(host)

    sorted_names = sorted(by_name.keys(), key=_proxy_sort_key)
    proxy_lines = [by_name[n] for n in sorted_names]
    return proxy_lines, sorted(ipv4s)


def render_direct_vps_rules(ipv4_hosts: Iterable[str]) -> str:
    lines = [f"IP-CIDR,{ip}/32,DIRECT,no-resolve" for ip in sorted(set(ipv4_hosts))]
    return "\n".join(lines) if lines else "# (no direct IPv4 VPS hosts detected)"


def render_nodes_list(proxy_lines: list[str]) -> str:
    header = "# Self-hosted VPS fleet nodes for Surge (auto-generated)\n"
    return header + "\n".join(proxy_lines) + "\n"


def build_chained_proxy_lines(
    proxy_lines: list[str],
    underlying_proxy: str = "⚡️ DMIT 节点",
) -> list[str]:
    """Generate chained Surge proxies (underlying-proxy) for non-DMIT VLESS/TCP landing nodes."""
    chained: list[str] = []
    for line in proxy_lines:
        if "=" not in line:
            continue
        name, rhs = [s.strip() for s in line.split("=", 1)]
        if "underlying-proxy=" in rhs:
            continue
        if name.startswith(("🔗", "☁️")):
            continue
        if re.search(r"(?i)\bdmit\b", name):
            continue
        # Only chain TCP VLESS/Trojan landing nodes (avoid UDP HY2 over TCP entry)
        if not rhs.lower().startswith(("vless,", "trojan,", "ss,")):
            continue
        base_label = re.sub(r"^(🇺🇸|🇸🇦)\s*", "", name).strip()
        chain_name = f"🔗 {base_label}"
        chained.append(f"{chain_name} = {rhs}, underlying-proxy={underlying_proxy}")
    return chained


def render_managed_profile(
    profile_name: str,
    templates_dir: Path,
    managed_url: str,
    proxy_lines: list[str],
    ipv4_hosts: list[str],
    http_api_key: str | None = None,
) -> str:
    if profile_name not in PROFILE_TEMPLATES:
        raise KeyError(f"Unsupported profile: {profile_name}")
    tmpl_text = (templates_dir / PROFILE_TEMPLATES[profile_name]).read_text(encoding="utf-8")
    shared_groups = (templates_dir / "shared-groups.conf").read_text(encoding="utf-8").strip()
    shared_rules = (templates_dir / "shared-rules.conf").read_text(encoding="utf-8").strip()

    all_proxies = list(proxy_lines) + build_chained_proxy_lines(proxy_lines)
    rendered_rules = shared_rules.replace(
        "{{DIRECT_VPS_RULES}}", render_direct_vps_rules(ipv4_hosts)
    )
    http_api_line = (
        f"http-api = {http_api_key.strip()}@127.0.0.1:6171"
        if http_api_key and http_api_key.strip()
        else ""
    )
    rendered = (
        tmpl_text.replace("{{MANAGED_URL}}", managed_url)
        .replace("{{HTTP_API_LINE}}", http_api_line)
        .replace("{{PROXIES}}", "\n".join(all_proxies))
        .replace("{{SHARED_GROUPS}}", shared_groups)
        .replace("{{SHARED_RULES}}", rendered_rules)
    )
    if not rendered.endswith("\n"):
        rendered += "\n"
    return rendered
