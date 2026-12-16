# Loon 公共分流

维护 rules/custom 下的原始域名列表后，运行 `python3 scripts/loon_rules.py` 和
`python3 -m unittest discover -s tests`，将 rules/loon 的更新一并提交。
Loon 的远程规则按 direct-work、proxy-custom、direct-personal、proxy-media 排列，
分别选择直连、设备的默认代理、直连、设备的影音策略。保留本地优先规则。

输出仅做域名匹配，不承诺 Surge 的 extended-matching 语义。含 tnc 的复合 AND
规则仍由 Surge 使用，不展开成宽泛的域名规则。广告和第三方订阅沿用客户端原配置。

移动端保留内置组网。桌面端由独立 Tailscale 管理组网，避免在 Loon 的
bypass-tun 中加入组网地址段。订阅、证书、节点、完整配置和设备身份仅留在本地。

## 三台 Mac 同步

在主力 Mac 的活动桌面配置中维护本地 `[Rule]`，先从项目根目录预览。
目标机用已验证的 SSH 别名。传输内容仅含工具和分流段，使用目标机自己的
订阅、证书、插件、DNS 和四份远程列表。请勿把完整配置或私有规则提交到仓库。

```sh
python3 scripts/loon_sync.py --host mac-mini-ts --host jeremy-mac-ts
python3 scripts/loon_sync.py --stage --host mac-mini-ts --host jeremy-mac-ts
python3 scripts/loon_sync.py --apply --host mac-mini-ts --host jeremy-mac-ts
```

默认仅预览。stage 新建副本，apply 依次切换和短暂重启 Loon。
目标本地分流会被主力版本取代，旧文件保留。只切换远端可加 --remote-only。
切换时检查 Loon、Tailscale 和模型域名 HTTPS，失败尝试恢复上一个配置。
连接中断后先检查实际选中配置。再次预览应全部显示 changed False。
这项操作不改系统 DNS，也不重写远程规则的订阅地址。

如果从旧代理迁移后只有部分 HTTPS 失败，先比较 Wi-Fi 手动 DNS 和 DHCP 返回值。
确认手动项是过期的代理 DNS 后恢复自动获取，保留办公网解析能力。
不能仅凭虚拟 IP 判断故障。最终验证需包含已认证的模型请求。

## 自动同步（桌面端）

主力 Mac 为唯一编辑端。安装或更新脚本时在该机仓库运行以下命令。安装器需要三台 Mac 都已登录，有可用的 SSH 别名和已确认的主机密钥。

```sh
python3 scripts/install_loon_auto.py mac-mini-ts jeremy-mac-ts
```

主力机的用户级任务 `com.xavier.loon-sync` 登录时及每 90 秒读取一次活动桌面配置。最近 15 秒内刚修改的文件延后一轮。仅传输规范化的本地 Rule 段，通过 SSH 发送到两台设备的私有收件目录，在相同会话内让目标机检查并应用。仅支持 Desktop-Shared.lcf 及脚本生成的 Desktop-Sync 配置。保持四份公共列表，订阅、策略组、证书、插件、DNS 等仍各自维护。远程列表内容经 GitHub 独立更新。

第一次运行要求规则相同。接收机自行修改后会显示 conflict，需人工核对，不能直接覆盖。远端关闭 Loon 时暂停变更。无变化不重启，有变化会短暂断开该设备的 Loon。失败后尝试回退，同一个失败版本冷却 30 分钟。源端离线或睡眠时不发布，接收机离线时下一轮补发。

```sh
cat ~/.local/share/loon-sync/status.json
launchctl print gui/$(id -u)/com.xavier.loon-sync
launchctl kickstart gui/$(id -u)/com.xavier.loon-sync
```

源端 delivered 表示接收成功，目标侧 status.json 的 current 或 applied 及相同摘要才是核对依据。retry 时检查目标状态、SSH、远端登录和应用权限。暂停使用 launchctl bootout gui/$(id -u)/com.xavier.loon-sync，重新加载使用 launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.xavier.loon-sync.plist。长期暂停需另行 disable，恢复前 enable。运行副本与收件目录均在 ~/.local/share/loon-sync，不提交到仓库。
