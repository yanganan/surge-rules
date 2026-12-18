# Loon 公共分流

桌面端在 [Remote Rule] 引用本分支 rules/desktop 的九份列表，Raw URL 前缀为
`https://raw.githubusercontent.com/yanganan/surge-rules/codex/loon-desktop/rules/desktop/`。
本地优先例外保留在 [Rule]。手机未切换。两条 [Remote Proxy] 分别是自建与第三方，
不计入域名列表。默认策略按顺序优先使用自建节点，故障时切到备用节点，不在公开仓库保存节点或订阅凭据。

| 文件名（.list） | 本地策略 |
|---|---|
| direct-work、direct-personal | 直连 |
| proxy-custom | 默认代理 |
| region-us、region-hk、region-jp | 默认主备、香港、日本策略组 |
| choice | 默认主备组 |
| proxy-media、media-alt | 通用影音、独立影音组 |

修改公共规则时，只编辑 rules/custom 源列表。若域名需要特殊地区或策略，在
scripts/loon_rules.py 的 OVERRIDES 中指定。运行以下命令，将源文件和生成结果一并提交到
codex/loon-desktop。不要直接修改生成物。rules/loon 保留旧四份列表兼容性。

```sh
python3 scripts/loon_rules.py
python3 -m unittest discover -s tests
git diff --check
```

Loon 按自身刷新机制读取 GitHub，必要时在客户端刷新远程规则。
GitHub 仅处理公共域名。新增节点请使用既有两路订阅，勿在此粘贴地址。

输出仅做域名匹配，不承诺 Surge 的 extended-matching 语义。含 tnc 的复合 AND
规则仍由 Surge 使用，不展开成宽泛的域名规则。Mac 的活动配置不加载插件，HTTPS 解密、脚本与重写均关闭。

移动端保留内置组网。桌面端由独立 Tailscale 管理组网，避免在 Loon 的
bypass-tun 中加入组网地址段。订阅、证书、节点、完整配置和设备身份仅留在本地。

## 三台 Mac 同步

在主力 Mac 的活动桌面配置维护以下内容。只有第一行使用 GitHub 更新规则内容。

| 内容 | 更新方式 |
|---|---|
| 九份公开域名列表 | 发布到当前订阅分支，客户端刷新 |
| 本地 Rule、Proxy Group、Remote Rule 的 policy 和 enabled | 主力 Mac 通过 SSH 定时分发 |
| 节点、订阅、过滤器、远程列表 URL 与排列、DNS、插件、证书和系统偏好 | 各机单独维护 |

同名 tag 必须唯一。新增列表或过滤器时，先分别在各机建立一致的标签和依赖。
策略组支持 select、fallback、url-test 的纯文本定义，参数按当前桌面格式填写。
不在组中放图标 URL、注释或脚本。移除旧组前应检查隧道日志，若仍有引用，保留指向主组的单选兼容入口。
旧版 loon_sync.py 手工命令只处理 Rule，日常使用下文的自动任务，避免绕过冲突检查。

如果从旧代理迁移后只有部分 HTTPS 失败，先比较 Wi-Fi 手动 DNS 和 DHCP 返回值。
确认手动项是过期的代理 DNS 后恢复自动获取，保留办公网解析能力。
不能仅凭虚拟 IP 判断故障。最终验证需包含已认证的模型请求。

## 自动同步（桌面端）

主力 Mac 为唯一编辑端。安装或更新脚本时在该机仓库运行以下命令。安装器需要三台 Mac 都已登录，有可用的 SSH 别名和已确认的主机密钥。

```sh
python3 scripts/install_loon_auto.py mac-mini-ts jeremy-mac-ts
```

主力机的用户级任务 `com.xavier.loon-sync` 登录时及每 90 秒读取一次活动桌面配置。最近 15 秒内刚修改的文件延后一轮。传输版本 2 的分流数据，通过 SSH 发送到两台设备的私有收件目录，在相同会话内让目标机检查并应用。仅支持 Desktop-Shared.lcf 及脚本生成的 Desktop-Sync 配置。接收端只替换允许的分流字段，检查引用、循环和配置回读。远程列表内容经 GitHub 独立更新。

升级前先暂停原任务并统一三台分流，首次运行要求版本 2 摘要相同。接收机自行修改后会显示 conflict，需人工核对，不能直接覆盖。远端关闭 Loon 时暂停变更。无变化不重启，有变化会短暂断开该设备的 Loon。切换前写入新配置选择，再重连并检查 Loon、Tailscale、工作域名和 Google HTTPS。失败后尝试回退，同一个失败版本冷却 30 分钟。源端离线或睡眠时不发布，接收机离线时下一轮补发。

```sh
cat ~/.local/share/loon-sync/status.json
launchctl print gui/$(id -u)/com.xavier.loon-sync
launchctl kickstart gui/$(id -u)/com.xavier.loon-sync
```

源端 delivered 表示接收成功，目标侧 status.json 的 current 或 applied 及相同摘要才是核对依据。retry 时检查目标状态、SSH、远端登录和应用权限。暂停使用 launchctl bootout gui/$(id -u)/com.xavier.loon-sync，重新加载使用 launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.xavier.loon-sync.plist。长期暂停需另行 disable，恢复前 enable。运行副本与收件目录均在 ~/.local/share/loon-sync，不提交到仓库。
