# 当前状态

<!-- project-state:current:start -->
- 项目目标：整理 Surge 节点订阅、规则集、iOS Tailscale 与跨设备配置同步
- 当前任务：Surge 规则发布与配置安装，等待实际切换验收
- 状态：in_progress
- 已完成/摘要：72 个规则集已发布且全部下载比对一致；草稿 PR #1；Mac/iOS 新配置已并排安装并在界面可见；私密安装包已生成
- 下一步：用户在更多→配置选择 Surge-Organized-Mac 并应用后，验证真实联网；再验证 iOS 内置 Tailscale 与 iCloud 跨设备重载；主力 Mac 集成 PR #1
- 验证证据：https://github.com/yanganan/surge-rules/pull/1；6 项单测通过；8 次离线语法检查通过；72/72 新规则下载逐字一致；12 个原规则源 HTTP 200；原文件哈希未变
- 真实观察：界面确认当前原配置、增强模式激活、新入口存在；外部修改自动重载关闭，配置仍在本地 Profiles；自动选择新入口未成功，未应用切换
- 项目经验主题：.agent/topics/surge-rule-migration.md
- 知识沉淀状态：candidate
- 剩余风险：CLI 暂无法连接运行时；需用户手动切换后验证；iOS 登录、服务访问与跨设备同步尚未观察；规则地址当前指向 codex 分支，集成后须改为 main 再删除分支
- 更新时间：2026-12-04T17:18:14+08:00
<!-- project-state:current:end -->
