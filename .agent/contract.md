# 任务合同

- 项目目标：维护 Surge 与 Loon 共享域名分流，分离桌面端和移动端组网配置
- project_id：surge-rules
- 主目录：/Users/xavier/Documents/project/surge-rules（唯一主路径）
- 分支：codex/loon-desktop，基线 163ebf2
- 目标：从现有公开域名规则生成 Loon 列表并在 Mac 验收。
- 范围：rules/loon、生成器、测试、说明、共享状态与本地独立配置副本。
- 禁止：上传私密配置、凭据、订阅、证书或覆盖原始配置，不直接推送 main。
- 输入输出：rules/custom → rules/loon 四份域名列表。
- 验收：单元测试、静态检查、远程下载与设备缓存比对、外网及独立组网验证。
- 停止条件：工作树冲突、凭据风险、路由或网络异常，保留原有回退入口。
- 下一步：验证客户端切换和重新登录后的持久性。
