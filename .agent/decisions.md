# 已确认决策

- 按原聊天中用户的明确选择建立公开规则仓库；订阅地址和实际代理定义仅存本地。
- 用单一订阅来源和 include-other-group 复用节点；不把订阅的 General、规则和脚本导入本人的配置。
- 只在连续规则的策略和 extended-matching 边界相同时合并，no-resolve 按行保留；暂不去重或跨优先级合并。
- iOS 使用 Surge 内置 Tailscale 和交互登录，Mac 保留系统 Tailscale；两个入口共享三个依赖文件。
- 原配置保持不变；规则先发布当前 codex 分支，main 集成交由主力 Mac。

## 2026-12-16T21:08:53+08:00 项目目标更新

- 旧目标：整理 Surge 节点订阅、规则集、iOS Tailscale 与跨设备配置同步
- 新目标：维护 Surge 与 Loon 共享域名分流，分离桌面端和移动端组网配置
- 原因：统一三台 Mac 的分流并保留官方 Tailscale
- 依据：2dbf477
- 公共列表使用 GitHub Raw，私有分流从唯一编辑端经 SSH 发布，避免反向授权。目标独立 LaunchAgent 读取配置失败，改在投递会话中应用。
- 桌面改用 rules/desktop，地区及代理类别由公开列表分组，策略绑定留在设备本地。旧 rules/loon 兼容保留。公开分流走 GitHub，私有例外走定时任务。节点订阅与规则订阅独立计数。
