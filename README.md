# Surge 规则集与配置模板

将已有 Surge 配置中的节点改成订阅来源，并把普通规则拆成可从 GitHub 更新的规则集。
仓库只保存规则、脱敏模板、校验工具和维护记录。真实订阅地址、DMIT 定义及完整配置保存在本地。

## 当前使用方式

- 规则发布在 `codex/organize-surge` 分支。模板中的地址指向该分支，更新同一文件后客户端可按周期重新下载。
- `main` 仍保留初始版本，迁移审阅后再由主力 Mac 集成。集成时需统一把配置中的分支地址改成 `main`，并验证后再删除迁移分支。
- `rules/custom/` 为自定义分流，`rules/ads/` 为拦截规则；文件名的数字表示原配置中的规则起点。
- `rules/manifest.json` 记录每个集合的策略、扩展匹配边界和迁移条数。
- `templates/` 仅供参考。订阅地址使用 `example.invalid`，DMIT 使用本地 SOCKS5 占位，不能直接作为可用配置。

## 节点

真实配置通过 `订阅节点` 的 `policy-path` 导入订阅的 `[Proxy]` 内容，每 6 小时检查更新。
各地区策略组用 `include-other-group=订阅节点` 和原有地区表达式筛选。DMIT 独立保留，不加入订阅测速。
订阅内的公告、教学入口及直连占位不作为可用代理；当前 53 个订阅代理中筛得 48 个成员。
韩国没有可用节点，因此暂不生成未被规则引用的韩国分组。

直接读取完整订阅配置的 `[Proxy]` 需要 **Surge Mac 6.12+ / iOS 6.0+**。
旧版本请先升级；不要把完整订阅文件改名成代理列表后交给旧版解析器。
参见 [官方策略导入说明](https://manual.nssurge.com/policy-groups/policy-including.html)。

## 规则与优先级

本次迁移原有 3,536 条规则中的 3,515 条，生成 72 个集合；保留原有 12 个远程规则源。
本机进程、个人 IP 路由、GEOIP 和 FINAL 留在私密配置中。
全部条目展开后与原配置顺序和参数一致，198 条重复规则暂保留。

同一策略的连续规则才会合并。`extended-matching` 不同的规则会分开，因为集合内任一域名规则启用该参数，
会影响整个集合的域名匹配。`no-resolve` 保留在各成员行，不提升到整个集合。
因此文件数量比按策略简单合并更多，目的是保留原来的优先级和匹配边界。
参见 [官方规则集说明](https://manual.nssurge.com/rules/ruleset.html)。

## iOS Tailscale 与同步

iOS 入口增加 Surge 内置的 Tailscale 策略，并优先把 `100.64.0.0/10` 交给该策略。
在每台设备的 Surge 策略编辑器里分别完成交互登录；身份保存在各设备本地。
自动 MagicDNS 路由保持启用。先关闭独立 Tailscale VPN，再使用 Surge 入口测试 tailnet 内服务。
Mac 入口继续使用已有的系统 Tailscale 路径。
参见 [官方 Tailscale 说明](https://manual.nssurge.com/policies/tailscale.html)。

共享文件可以放在 Surge 的 iCloud 配置目录，Mac/iOS 分别选择自己的入口：

```text
Surge-Mac.conf           Mac 入口
Surge-iOS.conf           iPhone/iPad 入口
PrivateProxies.dconf     私密 DMIT 定义
Forwarding.dconf         共享订阅来源、策略组、规则引用
LocalFeatures.dconf      原有重写、脚本和 MITM 等本地功能
```

三个共享文件必须和两个入口放在同一目录，文件名保持不变。只导入单个入口而缺少依赖文件会失败。
不要把入口导入成不再引用原文件的独立副本后，期待它继续随 iCloud 更新。
配置文件同步、客户端重载、订阅刷新、规则集刷新是不同步骤；iCloud 文件到达不代表运行中的客户端已经应用。
修改后先确认另一设备看到新内容，再重载配置并核对实际分流。跨设备自动重载仍待实测。
参见 [官方配置分离说明](https://manual.nssurge.com/profile/format.html)。

## 维护与验证

编辑规则时保留集合在 `Forwarding.dconf` 中的引用位置；需要不同策略或不同扩展匹配语义时新建集合。
原文件内已有的上游引用继续由原作者维护，不把下载快照提交到本仓库。

```bash
python3 -m unittest discover -s tests -v
git diff --check
/Applications/Surge.app/Contents/Applications/surge-cli --check templates/Surge-Mac.example.conf
/Applications/Surge.app/Contents/Applications/surge-cli --check templates/Surge-iOS.example.conf
```

验收覆盖范围与设备端待办见 [迁移验收记录](docs/migration-validation.md)。
