---
type: project_topic
status: verified
summary: Surge 规则外置时需保留原优先级及扩展匹配边界，并分别验证文件与运行时。
contains: [规则拆分, 凭据隔离, 验收边界]
created: 2026-12-04
updated: 2026-12-04
authoring_mode: agent
graduation_status: candidate
---

# Surge 规则迁移的可复用检查

适用于把已有普通规则外置到 RULE-SET 的迁移。

1. 先保留原文件快照，按顶层逗号解析规则；逻辑规则的括号内部不可直接按逗号拆散。
2. 只合并连续且策略、扩展匹配边界一致的规则。集合内的扩展匹配可能影响全部域名规则；no-resolve 则按行保留。
3. 把新引用展开、恢复策略，再与原规则逐条比较。暂保留重复项，避免把去重和迁移混在一起。
4. 本机进程和个人 IP 路由留在私密配置中；公开提交前用输入中的真实凭据比对待提交内容。
5. 离线检查、下载内容相等、运行时选中新配置、真实请求命中正确策略，应分别记录，不能互相替代。

本项目证据：6 项迁移单测、3536 条规则顺序比较、72 个公开文件逐字下载校验通过；真实切换与跨设备应用仍待验收。

来源：[Surge 规则集说明](https://manual.nssurge.com/rules/ruleset.html)、[配置格式](https://manual.nssurge.com/profile/format.html)。
这是项目内经验候选，未写入 Obsidian。

## Loon 桌面端验证

- 先校验远程域名列表的内容哈希，再对比网络扩展的 InterfaceName 与实际路由。仅看到 Connected 无法证明目标流量经过该扩展。
- 电脑端使用独立 Tailscale。移除 Loon 内置组网节点及关联规则，保留直连策略。实测将组网地址加入 bypass-tun 会让物理网关优先，不能以此替代路由验证。
- 固定等待四秒会误判慢启动。按连接状态及活动配置名轮询。区分物理网卡手动 DNS 与虚拟接口 DNS，虚拟地址本身不能说明故障。
- 定时验收同时检查源端和目标回执，区分 applied 和 current。登录任务与 SSH 会话的文件可见性可能不同。忽略说明注释后再检查内置组网指令。
