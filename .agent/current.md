# 当前状态

<!-- project-state:current:start -->
- 项目目标：维护 Surge 与 Loon 共享域名分流，分离桌面端和移动端组网配置
- 当前任务：Loon 公共规则与桌面迁移
- 状态：in_progress
- 已完成/摘要：codex/loon-desktop 2dbf477 已发布四份域名列表，三台 Mac 均已下载，主力与家庭端已切换
- 下一步：验证办公端退出原代理后的路由和重登录持久性
- 验证证据：python3 -m unittest discover -s tests 13/13，git diff --check，四份远程文件 cmp 一致
- 真实观察：三台缓存与源文件匹配，主力及家庭端外网与组网分离，HTTPS 成功
- 项目经验主题：.agent/topics/surge-rule-migration.md
- 知识沉淀状态：candidate
- 剩余风险：办公端仍需退出原代理，移动端未改，分支仍被订阅
- 更新时间：2026-12-16T21:12:36+08:00
<!-- project-state:current:end -->
