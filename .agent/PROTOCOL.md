# 共享项目状态协议

1. 开始任务前读取 `index.md`、`contract.md`、`current.md`、相关约束、决策和 `handoffs/latest.md`（如存在）。
2. 仅把有代码、命令、日志、链接或可复现实验支持的内容写入 `facts.md`。
3. 有明确取舍时更新 `decisions.md`，说明原因、替代方案和证据。
4. 目标不明确时将其写为“待澄清”；确认或变化时更新目标、决策和活动日志。
5. 完成、暂停、阻塞或切换 Agent 时，执行 checkpoint：更新 `current.md`、追加
   `activity.jsonl`，并在交接时维护 `handoffs/index.md` 和 `handoffs/latest.md`。
6. 稳定的项目经验写入 `topics/`；checkpoint 用 `--topic` 和 `--knowledge-status`
   记录候选及其状态。`candidate` 不是已写入长期知识库。
7. 只有用户确认后，才调用 `obsidian-session-writeup` 写入 Obsidian；其接收层是
   `raw/overview/`，正式 Wiki 编译仍按知识库流程进行。
8. `completed` 必须有 `--evidence` 和有效 `--observe`；`blocked` 必须有 `--risk`。
9. 不自动外发、部署、删改数据或修改权限；遵守项目已有约束。
10. 不让两个 Agent 并发改写快照文件；并发时仅追加活动日志，由负责人汇总。
