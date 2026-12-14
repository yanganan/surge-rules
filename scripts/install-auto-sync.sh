#!/usr/bin/env bash
# 在任意 Mac 上安装轻量 LaunchAgent：每 90 秒检测订阅中心版本号，
# 一旦 Git 规则/模板或自建节点清单有变更，自动拉取新版配置、离线校验语法、原子替换并调用 Surge 本地 HTTP API 热重载。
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
  echo "  SUB_BASE_URL=https://sub.example.invalid"
  echo "  SUB_TOKEN=<你的订阅Token>"
  echo "  SURGE_HTTP_API_KEY=<你的本地HTTP-API密码>"
  echo "  PROFILE_FILE=surge-office.conf"
  echo "  LOCAL_PROFILE_NAME=Surge-SelfHosted-Office.conf"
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
PROFILES_DIR="${HOME}/Library/Application Support/Surge/Profiles"

[[ -f "$ENV_FILE" ]] || exit 0
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

BASE_URL="${SUB_BASE_URL:-}"
PROFILE_FILE="${PROFILE_FILE:-surge-office.conf}"
LOCAL_PROFILE_NAME="${LOCAL_PROFILE_NAME:-Surge-SelfHosted-Office.conf}"
[[ -n "${BASE_URL}" && -n "${SUB_TOKEN:-}" ]] || exit 0

REMOTE_VER="$(curl -fsS --max-time 8 "${BASE_URL%/}/s/${SUB_TOKEN}/version" 2>/dev/null | tr -d '[:space:]')" || exit 0
[[ -n "$REMOTE_VER" ]] || exit 0

LOCAL_VER=""
[[ -f "$STATE_FILE" ]] && LOCAL_VER="$(tr -d '[:space:]' < "$STATE_FILE" 2>/dev/null || true)"
[[ "$REMOTE_VER" == "$LOCAL_VER" ]] && exit 0

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/surge-sync.XXXXXX")"
TMP_CONF="${TMP_DIR}/profile.conf"
trap 'rm -rf "$TMP_DIR"' EXIT

curl -fsS --max-time 15 -A "Surge Mac/6.13.0" \
  "${BASE_URL%/}/s/${SUB_TOKEN}/${PROFILE_FILE}" -o "$TMP_CONF" || exit 0

if [[ -x "$SURGE_CLI" ]]; then
  "$SURGE_CLI" --check "$TMP_CONF" >/dev/null 2>&1 || exit 1
fi

mkdir -p "$PROFILES_DIR"
chmod 600 "$TMP_CONF"
mv -f "$TMP_CONF" "${PROFILES_DIR}/${LOCAL_PROFILE_NAME}"

RELOADED=0
if [[ -n "${SURGE_HTTP_API_KEY:-}" ]]; then
  code="$(curl --noproxy '*' -sS --max-time 8 -X POST \
    -H "X-Key: ${SURGE_HTTP_API_KEY}" \
    -o /dev/null -w '%{http_code}' \
    "http://127.0.0.1:6171/v1/profiles/reload" 2>/dev/null || echo "000")"
  if [[ "$code" == "200" ]]; then
    RELOADED=1
  fi
fi

if [[ "$RELOADED" -eq 1 ]]; then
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
echo "已安装并启动 LaunchAgent: com.xavier.surge-autosync (每 90 秒自动检查更新并热重载)"
