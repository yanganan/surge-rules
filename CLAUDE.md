# Claude Code 协作入口

开始任务前，先读取 `.agent/PROTOCOL.md`、`.agent/index.md`、
`.agent/current.md`、相关 `.agent/topics/` 及 `.agent/handoffs/latest.md`（如存在）。

`.agent/` 是 Codex 与 Claude Code 的共享项目状态。完成、暂停、阻塞或
准备交接前，按协议更新状态；不要把未经验证的推测写成事实。
如果状态可能漂移，先运行 `project_state.py doctor`。
