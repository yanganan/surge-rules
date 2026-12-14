#!/usr/bin/env bash
# 一键校验 -> 推送 surge-rules(main) -> 同步模板到 vps-us-arm -> 触发各在线 Mac 立刻更新并重载 Surge
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SURGE_CLI="/Applications/Surge.app/Contents/Applications/surge-cli"
VPS_HOST="${VPS_HOST:-vps-us-arm-ts}"
REMOTE_TMPL_DIR="/var/www/sub/surge-templates"
# 参与同步的远端 Mac SSH 别名（家里 Mac mini 上线接入 Tailscale 后加到此处即可）
REMOTE_MACS=(${REMOTE_MACS:-jeremy-mac-ts})

echo "==> [1/4] 运行单元测试与 Surge 语法离线校验"
cd "$REPO_DIR"
python3 -m unittest discover -s tests -v

if [[ -x "$SURGE_CLI" ]]; then
  python3 - "$REPO_DIR" "$SURGE_CLI" <<'PY'
import subprocess, sys, tempfile
from pathlib import Path

repo = Path(sys.argv[1])
cli = sys.argv[2]
sys.path.insert(0, str(repo / "scripts"))
from render import load_surge_proxies, render_managed_profile
from tests.test_render import SAMPLE_CLASH_YAML, SAMPLE_EXTRA

lines, ipv4s = load_surge_proxies(SAMPLE_CLASH_YAML, SAMPLE_EXTRA)
with tempfile.TemporaryDirectory() as td:
    for name in ("surge-office.conf", "surge-home.conf", "surge-ios.conf"):
        out = Path(td) / name
        out.write_text(
            render_managed_profile(name, repo / "templates", f"https://example.invalid/{name}", lines, ipv4s),
            encoding="utf-8",
        )
        res = subprocess.run([cli, "--check", str(out)], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"FAILED {name}: {res.stdout} {res.stderr}", file=sys.stderr)
            sys.exit(1)
        print(f"surge-cli --check {name}: {res.stdout.strip()}")
PY
fi

echo "==> [2/4] 推送 surge-rules 到 GitHub main"
git push origin main

echo "==> [3/4] 同步模板与渲染器到 ${VPS_HOST}:${REMOTE_TMPL_DIR}"
ssh -o BatchMode=yes "$VPS_HOST" "mkdir -p '$REMOTE_TMPL_DIR'"
scp -q "$REPO_DIR"/templates/*.conf "${VPS_HOST}:${REMOTE_TMPL_DIR}/"
scp -q "$REPO_DIR/scripts/render.py" "${VPS_HOST}:/opt/surge_render.py"
ssh -o BatchMode=yes "$VPS_HOST" "systemctl restart sub-server.service && systemctl is-active sub-server.service"

echo "==> [4/4] 触发本机与远端在线 Mac 立即更新托管配置"
if [[ -x "$SURGE_CLI" ]]; then
  if "$SURGE_CLI" status >/dev/null 2>&1; then
    "$SURGE_CLI" managed-profile update || true
    "$SURGE_CLI" external-resource update all || true
    echo "  [local] 已触发更新并重载"
  else
    echo "  [local] Surge 当前未运行，跳过热重载"
  fi
fi

for host in "${REMOTE_MACS[@]}"; do
  if ssh -o BatchMode=yes -o ConnectTimeout=4 "$host" \
    "if $SURGE_CLI status >/dev/null 2>&1; then $SURGE_CLI managed-profile update && $SURGE_CLI external-resource update all; else echo 'Surge 未运行'; fi" 2>/dev/null; then
    echo "  [$host] 已触发更新并重载"
  else
    echo "  [$host] 离线或暂未配置 SSH，待上线后按 Managed Config 周期自动同步"
  fi
done

echo "==> 完成！所有改动已发布。"
