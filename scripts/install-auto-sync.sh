#!/usr/bin/env bash
# 在任意 Mac 上安装轻量 LaunchAgent：每 90 秒检测 vps-us-arm 版本号，
# 一旦 Git 规则/模板或自建节点清单有变更，自动触发本机 Surge 更新并热重载。
set -euo pipefail

CONFIG_DIR="${HOME}/.config/surge-fleet"
STATE_DIR="${HOME}/.local/state/surge-fleet"
BIN_DIR="${HOME}/.local/bin"
AGENT_DIR="${HOME}/Library/LaunchAgents"
ENV_FILE="${CONFIG_DIR}/autosync.env"
SCRIPT_PATH="${BIN_DIR}/surge-autosync.sh"
PLIST_PATH="${AGENT_DIR}/com.xavier.surge-autosync.plist"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "缺少凭据文件: ${ENV_FILE}"
  echo "请先创建（权限 600），内容示例："
  echo "  SUB_BASE_URL=http://100.104.119.89:8082"
  echo "  SUB_TOKEN=<你的订阅Token>"
  echo "  SURGE_HTTP_API_KEY=<你的本地HTTP-API密码>"
  exit 1
fi

mkdir -p "$STATE_DIR" "$BIN_DIR" "$AGENT_DIR"
chmod 600 "$ENV_FILE"

cat > "$SCRIPT_PATH" << 'EOF'
#!/usr/bin/env bash
set -euo pipefail

ENV_FILE="${HOME}/.config/surge-fleet/autosync.env"
STATE_FILE="${HOME}/.local/state/surge-fleet/last-version"
SURGE_CLI="/Applications/Surge.app/Contents/Applications/surge-cli"

[[ -f "$ENV_FILE" ]] || exit 0
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

BASE_URL="${SUB_BASE_URL:-http://100.104.119.89:8082}"
[[ -n "${SUB_TOKEN:-}" ]] || exit 0
[[ -x "$SURGE_CLI" ]] || exit 0

REMOTE_VER="$(curl --noproxy '*' -fsS --max-time 6 "${BASE_URL%/}/s/${SUB_TOKEN}/version" 2>/dev/null | tr -d '[:space:]')" || exit 0
[[ -n "$REMOTE_VER" ]] || exit 0

LOCAL_VER=""
[[ -f "$STATE_FILE" ]] && LOCAL_VER="$(tr -d '[:space:]' < "$STATE_FILE" 2>/dev/null || true)"
[[ "$REMOTE_VER" == "$LOCAL_VER" ]] && exit 0

UPDATED=0
if [[ -n "${SURGE_HTTP_API_KEY:-}" ]]; then
  if printf '%s\n' "$SURGE_HTTP_API_KEY" | "$SURGE_CLI" -r 127.0.0.1:6171 --password-stdin managed-profile update >/dev/null 2>&1; then
    printf '%s\n' "$SURGE_HTTP_API_KEY" | "$SURGE_CLI" -r 127.0.0.1:6171 --password-stdin external-resource update all >/dev/null 2>&1 || true
    UPDATED=1
  fi
fi

if [[ "$UPDATED" -eq 0 ]]; then
  if "$SURGE_CLI" status >/dev/null 2>&1; then
    "$SURGE_CLI" managed-profile update >/dev/null 2>&1 && UPDATED=1
    "$SURGE_CLI" external-resource update all >/dev/null 2>&1 || true
  fi
fi

if [[ "$UPDATED" -eq 1 ]]; then
  mkdir -p "$(dirname "$STATE_FILE")"
  printf '%s\n' "$REMOTE_VER" > "$STATE_FILE"
fi
EOF
chmod 700 "$SCRIPT_PATH"

cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.xavier.surge-autosync</string>
  <key>ProgramArguments</key>
  <array>
    <string>${SCRIPT_PATH}</string>
  </array>
  <key>StartInterval</key>
  <integer>90</integer>
  <key>RunAtLoad</key>
  <true/>
  <key>StandardOutPath</key>
  <string>${STATE_DIR}/autosync.log</string>
  <key>StandardErrorPath</key>
  <string>${STATE_DIR}/autosync.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)" "$PLIST_PATH" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_PATH"
echo "已安装并启动 LaunchAgent: com.xavier.surge-autosync (每 90 秒自动检查更新)"
