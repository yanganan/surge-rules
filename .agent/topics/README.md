# 项目经验主题

`.agent/topics/` 只保存当前项目已经形成的稳定经验，不保存完整聊天记录或工程资产。

## 主题文档最低格式

```yaml
---
type: project_topic
status: active
summary: "一句话说明当前结论。"
contains: [lesson]
tags: []
created: YYYY-MM-DD
updated: YYYY-MM-DD
authoring_mode: ai_assisted
# graduation_status: candidate  # only after a graduation-readiness judgment
---
```

正文建议包含：背景、当前结论、证据/验证、适用边界、后续使用和待复核项。

`graduation_status: candidate` 只表示项目 Skill 判断它可能值得跨项目复用；未经用户确认，
不得调用 Obsidian 沉淀 Skill，也不得写入长期知识层。确认后由 `obsidian-session-writeup`
将 topic 整理到 Obsidian 的 `raw/overview/` 接收层；正式 Wiki 编译仍按知识库自身流程进行。
