# 当前状态

<!-- project-state:current:start -->
- 项目目标：整理 Surge 自建节点订阅、规则集与多台 Mac（公司双机 + 家里 Mac mini 网关）+ iOS 自动同步方案
- 当前任务：规则集重构为 8 个精简集合、切换为全自建 VPS 节点（去除 69 云）并通过 vps-us-arm sub-server 托管同步
- 状态：active
- 已完成/摘要：合并 codex/organize-surge 到 main；72 个规则文件重构去重为 8 个；移除 69 云与 Mac 端 LocalFeatures 历史脚本；新增 render.py、3 套角色托管模板（office/home/ios）与 sync-fleet.sh 一键同步脚本；10 项单测与 3 份 surge-cli --check 全过
- 下一步：在 vps-us-arm 扩展 sub-server.py 输出 Surge 节点列表与三套 Managed Config，完成公网 HTTPS 与 surge-cli --check 端到端实测
- 验证证据：python3 -m unittest 10/10 OK；surge-cli --check surge-office/home/ios.conf 全部 OK
- 项目经验主题：.agent/topics/surge-rule-migration.md
- 知识沉淀状态：candidate
- 剩余风险：旧分支 codex/organize-surge 暂保留以防旧设备断链；家里 Mac mini 到货接入 Tailscale 后将其 SSH 别名加入 sync-fleet.sh
- 更新时间：2026-12-14T16:15:00+08:00
<!-- project-state:current:end -->
