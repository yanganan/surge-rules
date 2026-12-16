# Loon 公共分流

维护 rules/custom 下的原始域名列表后，运行 `python3 scripts/loon_rules.py` 和
`python3 -m unittest discover -s tests`，将 rules/loon 的更新一并提交。
Loon 的远程规则按 direct-work、proxy-custom、direct-personal、proxy-media 排列，
分别选择直连、设备的默认代理、直连、设备的影音策略。保留本地优先规则。

输出仅做域名匹配，不承诺 Surge 的 extended-matching 语义。含 tnc 的复合 AND
规则仍由 Surge 使用，不展开成宽泛的域名规则。广告和第三方订阅沿用客户端原配置。

移动端保留内置组网。桌面端由独立 Tailscale 管理组网，避免在 Loon 的
bypass-tun 中加入组网地址段。订阅、证书、节点、完整配置和设备身份仅留在本地。
