# v2 分流片段（需显式选用）

现有托管渲染器继续读取原模板，原八个列表路径、顺序和内容不变。v2 只提供规则片段，不能直接作为完整配置导入。不要将新旧规则叠加，尤其要检查旧的本地 Google 后缀、海外大库和兜底规则。

## 本地组装

1. 保留原配置、策略选择和订阅版本。在副本中用对应的 [Surge](../templates/v2/surge.tmpl.conf) 或 [Loon](../templates/v2/loon.tmpl.conf) 片段替换分流段。Loon 单独处理已有的 Remote Rule 段，保留必要例外并避免重复段。
2. 用包含这些文件的完整提交 SHA 替换 `{{REV}}`。三个共享列表仅含公开服务的 DOMAIN-SUFFIX，不含策略名。补充集合沿用原模板的 IamNewHands/loon-rules 来源，仍跟随其 main，复现时需另行固定上游版本并保存缓存。
3. 在端侧定义 `{{DAILY}}` 对应的有序故障切换组，先 DMIT 主线，再用独立可用的备线。只切换同一主机的协议不能覆盖整机失效。将 `{{MEDIA}}` 绑定到影音可用节点的延迟优选组。Surge 可分别使用 fallback、url-test。Loon 在本机策略编辑器中建对应组并填实际组名，分别检查组成员、顺序和探测地址。仅验证延迟不能证明可播放。
4. 将以下占位符逐行替换为客户端原有本地规则。没有可选例外时才留空。不得把本地填充值提交到仓库。
   - `{{MAINTENANCE_LAN_TAILSCALE}}` 放维护入口、局域网和 Tailscale 地址段的直连或原有专用路由，保留各端的免解析选项与系统路由。片段另含 ts.net 直连，不替代地址段和隧道设置。
   - `{{EMBY_SPECIAL}}` 放专用精确规则，`{{EMBY_GENERAL}}` 放通用规则，两者保留独立策略。
   - `{{LOCAL_EXCEPTIONS}}` 只放已核对的工作、个人和地区例外及按需保留的拦截规则。检查关键词、父域和逻辑规则是否提前覆盖专项。旧广告集和个性化列表不自动启用。
5. 确认无残留占位符，再离线检查完整副本。先核对资源下载、条数和启用状态，再验证实际匹配、主备切换和播放。异常时恢复原配置、组选择及缓存，重载并复核维护入口与内网。

## 顺序与兼容性

| 顺序 | 共享列表 | 补充集合 | 端侧策略 |
| --- | --- | --- | --- |
| 1 | youtube.list（15） | YouTube | MEDIA |
| 2 | media.list（10） | Netflix、Spotify | MEDIA |
| 3 | daily.list（49） | AI、Google、GitHub、Telegram | DAILY |
| 4 | 未命中 | 不载入泛海外集合 | DIRECT |

YouTube 的 API、播放器、缩略图和视频流先于 Google。共享列表中有 5 个子域也属于日常组父域，保留更具体的影音匹配。补充集合覆盖更多域名及客户端支持的其他规则，离线测试不证明上游当前内容。Google、Gemini 与 AI 中的同策略重叠不影响目标组。

Surge 以 RULE-SET 顺序引用，外部补充集合沿用原有 extended-matching 和 no-resolve。Loon 以 Remote Rule 的 policy、tag 和 enabled 映射，FINAL 放在本地 Rule 段末尾。实际匹配须确认本地规则、插件和远程资源的优先级。不要直接搬用 Surge 的 DOMAIN-SET、逻辑表达式、URL 正则、扩展匹配、特殊拒绝动作或 dns-failed。需要这些行为时逐端验证。

日常清单包含 X、Reddit、Instagram、Facebook、Discord、WhatsApp、Wikipedia、LinkedIn、Dropbox、Threads 的常用域名。使用完整域名后缀，保留未命中流量的直连行为。迁移时应同时核验旧版移除的服务及域名边界。

## 校验

运行 `python3 -B -m unittest discover -s tests -v`。测试按最外层逗号解析旧规则，核对 manifest 的条数。八个旧集合按清单顺序为 19、17、28、18、386、2848、2、13。119 对相同域名条件分别带有和不带有 extended-matching，匹配范围不同，两份均保留。逻辑规则按完整表达式比较。

离线回归覆盖两端引用顺序、策略绑定和共享后缀匹配。端侧另查 youtubei.googleapis.com、i.ytimg.com、视频流子域、gemini.google.com、api.openai.com、github.com、t.me、未列入的普通域名，以及本地维护与两类 Emby 入口。分别记录命中组、实际出口和服务可用性。
