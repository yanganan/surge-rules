# 任务合同

- 项目目标：整理 Surge 节点订阅、规则集、iOS Tailscale 与跨设备配置同步
- project_id：surge-rules
- 主目录：/Users/xavier/Documents/project/surge-rules（唯一主路径）
- 分支：codex/organize-surge；基线 485e588
- 真实入口：本机 Surge 原配置、用户提供的订阅、公开仓库 yanganan/surge-rules
- 允许修改：本仓库规则、脱敏模板、迁移校验及共享状态；独立的本地私密配置副本。
- 禁止事项：上传订阅凭据、节点服务器与认证信息、证书、私密配置；覆盖原配置；修改其他项目；直接推送 main。
- 输入输出：本机原配置和订阅 → 公开规则集、Mac/iOS 本地私密安装包、验证回执。
- 验收标准：DMIT 定义逐字保留；原 3536 条规则可按相同顺序和参数展开；Surge 离线语法通过；公开规则可从 GitHub 下载。
- 真实观察：新配置联网、iOS Tailscale 登录及节点访问、iCloud 跨设备同步与重载独立验收；未验证则保持 in_progress。
- 停止条件：工作树冲突、输入来源变化、凭据外泄风险、配置校验失败；保留证据后处理。
- 下一步：生成、校验、推送当前 codex 分支，交付可安装副本并记录尚待设备端验证的步骤。
