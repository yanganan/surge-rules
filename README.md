# 桌面 Loon 规则与 Surge 兼容配置

桌面现用 [九份 GitHub 分流列表](rules/desktop)，维护方法见 [Loon 操作说明](docs/loon.md)。
规则源在 rules/custom，地区与策略映射在 scripts/loon_rules.py。节点订阅在各客户端独立维护。
本分支仍被桌面引用，请保留订阅 URL。下方是旧 Surge 体系的历史记录，桌面已停用旧同步服务。

## 历史 Surge 方案

以单一来源（Git + 自建 `sub-server`）统一管理多台 Mac（公司双机 + 家里 Mac mini 网关）与 iOS 的 Surge 配置，彻底移除 69 云订阅和 Mac 端冗余 iOS 脚本，全部使用自部署 VPS 节点（DMIT + 6 台 Oracle）。

## 架构与同步方式（不依赖 iCloud）

1. **规则单源（本仓库 `main` 分支）**：
   - 将原 72 个碎片规则文件整理去重为 **8 个规则集**（`rules/custom/` 4 个 + `rules/ads/` 4 个），配合 12 个外部上游规则集。
   - 本仓库为公开仓库，**严禁保存任何订阅 Token、节点 UUID、私钥或真实 VPS IP**。
2. **动态托管配置（`vps-us-arm` 的 `sub-server`）**：
   - 读取现有自建代理清单 `config.yaml` 与服务端私密扩展节点 `/etc/sub-server/surge-extra-proxies.list`（`0600`），通过 `scripts/render.py` 实时渲染：
     - `/s/<token>/surge-nodes.list`：纯 Surge 节点订阅列表（可用于 `policy-path` 或 Shadowrocket/Stash）
     - `/s/<token>/surge-office.conf`：公司 Mac 托管配置（兼容 CorpLink、系统 Tailscale，无 iOS 去广告脚本）
     - `/s/<token>/surge-home.conf`：家里 Mac mini 网关托管配置（固定 DNS、放行 Tailscale/LAN/STUN，严禁泛 MITM）
     - `/s/<token>/surge-ios.conf`：iPhone/iPad 托管配置（内置 `[Tailscale tailnet]`）
   - 自动抽取所有自建 VPS 的 IPv4 地址生成 `IP-CIDR,<ip>/32,DIRECT,no-resolve`，防管理回环。
3. **自动同步与即时重载**：
   - 各设备通过 `#!MANAGED-CONFIG` 每小时自动拉取最新配置。
   - 在主力 Mac 修改规则或模板后，执行 `./scripts/sync-fleet.sh` 一键完成：单测 + `surge-cli --check` → 推送 `main` → 同步模板至 `vps-us-arm` → 通过 Tailscale 触发在线 Mac 立刻 `managed-profile update` 与 `external-resource update all`。

## 策略组结构

- `🚀 主力出口`（`select`）：日常总入口，默认走 `⚡️ DMIT 主力`
- `⚡️ DMIT 主力`（`fallback`）：`⚡️ DMIT 节点`（Reality → HY2）→ `🇺🇸 美区自动优选` → `🇸🇦 沙特备用优选`
- `🇺🇸 美区自动优选`（`url-test`）：覆盖 DMIT + 3 台 Oracle 美区（VLESS + HY2）
- `🇸🇦 沙特备用优选`（`url-test`）：覆盖 3 台 Oracle 沙特（VLESS + HY2）
- `🤖 AI 专用`（`select`）：Gemini / AI / Google
- `🎬 影音 Emby`（`select`）：Emby 与流媒体（已剔除 69 云）
- `🌐 全部节点手动`（`select`）：全部自建节点手动指定

## 日常修改与发布

```bash
# 仅跑本地测试
python3 -m unittest discover -s tests -v

# 校验 + 推送 GitHub + 同步 vps-us-arm + 触发各在线 Mac 立即生效
./scripts/sync-fleet.sh
```
