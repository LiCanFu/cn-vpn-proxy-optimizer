# cn-vpn-proxy-optimizer

面向中国大陆不同城市（华东 / 华南 / 华北东北 / 内陆）与三大运营商（移动 / 电信 / 联通）用户的通用 **出海代理与多 VPN 协同调优 AI Agent Skill**。原生兼容 **Antigravity (AGY)**、**Claude Code**、**Codex** 等支持 `SKILL.md` 规范的 AI 编程与桌面助手。

---

## 核心特性与覆盖场景

- **场景 0：零基础客户端引导（未安装 Clash 系客户端时）**
  - 自动检测系统包管理器（macOS `Homebrew` / Windows `Winget`），优先推荐主力客户端 **Clash Verge Rev**，提供芯片架构选型、macOS Gatekeeper 已损坏修复命令、服务模式开启与多订阅集中导入指引。
- **场景 1：纯单 Clash 系客户端大陆极速调优**（支持 Clash Verge Rev、Mihomo Party、Sparkle、FlClash、Clash Nyanpasu、Stash）
  - **双栈 IPv6 实测自适应**：自动探测本机是否具备公网原生 IPv6（有则开启以解锁低倍率 `V6` 专线，无则自动关闭防止双栈等待卡顿）。
  - **四大海缆走廊自适应**：根据所在城市匹配最优低延迟亚太节点池（华东日港台 / 华南港台新 / 华北日韩港 / 内陆 BGP 专线优先）。
  - **防伪造严格状态码测速与廉价高丢包线排除**：全量测速启用 `https://cp.cloudflare.com/generate_204` + **`expected-status: "204"`** + `unified-delay: true`，防止半死节点返回 403/502/200 拦截页通过健康检查；自动剔除流量提示伪节点、默认排除 `>=4x` 高倍率节点，并在具备 `IEPL/专线/VLESS/V6` 时支持自动剔除高丢包公网「中转/直连」节点（根治 Telegram / SSH 长连接断流）。
  - **四关反「送中」纯净节点与 Google 账号防风控同区锁定**：不迷信节点名——内置隔离沙盒验真脚本 `scripts/verify_ai_nodes.py`（自动注入 `SAFE_PATHS` 适配 Mihomo `v1.19.9+` / `v1.19.35+`），对候选非受限区节点逐一实测：
    1. **OpenAI `200` 门禁**（`ios.chat.openai.com`）
    2. **Cloudflare 真实物理出口核验**（拦截挂羊头卖狗肉假地区）
    3. **Google GFE (`youtube.com/premium`) + Gate 3B Google Search (`www.google.com`) 双重反「送中」核验**（精准拦截 YouTube 尚未同步但 Google/CloudCode 已判 HK 的节点）
    4. **AGY `daily-cloudcode-pa` + Gemini 连续多轮零丢包稳定性压测**
    - 将 **海外 AI + Google 核心全家桶**（搜索 / Gmail / Chrome 同步 / Play / 账号鉴权）统一收口至 **`💎 纯净节点`**（支持锁定账号归属地单一国家防跨国飘移风控），同时将大流量 **YouTube** 独立划入 `📺 视频流媒体` 并默认走 **`⚡ 纯净自动极速`**，兼顾零送中、防封控与省流量。
- **通用增强：多订阅本地聚合容灾与固定 IP 防跳 IP 治理（与任意场景解耦）**
  - **多订阅本地聚合容灾**：检测到 2 份及以上订阅时，默认基于 Mihomo `proxy-providers` 本地合并（零第三方转换站泄露风险），提供 **「🛡️ 自动容灾（主力优先·省流量）」** 与 **「⚡ 极速混选（多机场谁快用谁）」** 一键切换。
  - **极简 5 卡片界面**：利用 Mihomo `hidden: true` 将全部分区测速与容灾零件隐藏在后台运行，界面仅保留 `🚀 日常出海`、`💎 纯净节点`、`📺 视频流媒体`、`📋 手动选节点`、`🛑 广告拦截` 5 个直白开关。
  - **固定 / 合租 IP 节点 2 阶零成本防跳 IP 与低 TCP 占用**：
    - *第一阶（零延迟损失、零额外流量）*：通过 `fixedPrimaryCleanProviders` 将固定主力从流媒体/全局/地区多组高频测速中自动隔离（仅保留为纯同区 2 级容灾 Tier 1，配合 `lazy: true` 与 `300~600s` 降频），并按网络与服务商规则配置合法 Mihomo `override.ip-version`（4G/5G 随身 Wi-Fi CGNAT 且服务端 IPv6 不计限制或常态可关时用 `ipv6-prefer`，固定宽带双栈计数时用 `ipv4`）；沙盒脚本支持 `--exclude-node-regex` 跳过已知固定节点避免重复压测。
    - *第二阶（终极锁恒定 1 IP，按需开启）*：若蜂窝 CGNAT IPv4 仍触发误报，可通过 `override.dialer-proxy`（小火箭 `relay`）经单一稳定 1x 节点中转，使目标服务端恒定只见 1 个来源 IP。
- **场景 2：Clash + 第二出海客户端协同**
  - 支持独立客户端本地端口纳管与链式代理前置加速（`dialer-proxy`），或封闭商业 VPN 场景下绑定物理网卡（`interface-name`）+ `ProxyBridge` 按进程分流，杜绝 VPN 套 VPN。
- **场景 3：Clash + 公司内网 VPN 无感双开 & macOS DNS 风暴治理**（OpenVPN / Tunnelblick / Viscosity / AnyConnect / EasyConnect / aTrust / FortiClient / WireGuard）
  - **不挑连接先后顺序**：系统代理 + `10s` 代理守护（Proxy Guard）+ 操作系统原生 Bypass 公司内网域名。
  - **三向 DNS 严格隔离**：`"system"` 仅限公司专属域名与私有局域网使用；国内公网 100% 锁死纯 IP 加密 DoH（`223.5.5.5` / `1.12.12.12`），对公司 DNS 零个人浏览记录泄露并锁死本地城市 CDN；海外 100% 走代理加密隧道。
  - **macOS `SCDynamicStore` DNS 写风暴通用诊断与分级治理**：`detect_env.py` 自动以客户端无关方式识别企业 VPN 与 `Clash Verge Rev`（`sysproxy-rs`）之间的 DNS 互刷死循环（`preferences.plist` 高频改写、`unset system dns successfully` 刷屏、`airportd`/`WiFiAgent` 高 CPU、同子网双活网卡及 Tunnelblick 配置审计）；严格遵循 **Tier 1 优先**（保留细粒度 System Proxy + OpenVPN 2.x 禁用 DNS 推送 + 原生 `/etc/resolver/<corp-domain>`），**Tier 2 降级兜底**（静态系统代理 / 全局 TUN）绝不未经用户明确同意擅自切换。
- **Antigravity (AGY) 免 TUN 原生系统代理适配与版本检查**
  - 自动检测 `Antigravity` 版本：`v2.39.0+` 原生遵循 macOS / Windows 系统代理，无需开启 TUN 也无需安装高耗电的 `ProxyBridge` 网络扩展；`< 2.39.0` 自动提示升级；若此前仅因 AGY 安装了 `ProxyBridge`，引导安全关闭其 Network Extension 以省电。
- **iOS 小火箭（Shadowrocket）伴侣配置一键导出**
  - 内置 `scripts/generate_shadowrocket_conf.py`，导出严格遵守 iOS 50MB NetworkExtension Jetsam 内存上限的轻量化 `.conf`（AirDrop 即用）：包含四关反「送中」白名单、地域走廊分流、纯 IP DoH、`proxy-dns-server`、`always-real-ip`、多订阅主备容灾、固定主力测速自动去重降频（`--preferred-primary-regex` + `--fixed-primary-interval`），以及可选 `--prefer-ipv6` 与 `--block-quic`。

---

## 快速安装

克隆仓库并执行一键安装脚本（自动识别本机已有的 Antigravity、Claude Code、Codex 技能目录，内置同源防误删保护）：

```bash
git clone https://github.com/qybgh/cn-vpn-proxy-optimizer.git
cd cn-vpn-proxy-optimizer

# 普通用户：拷贝安装（默认）
bash install.sh

# 开发者 / 维护者：软链安装（SSOT 模式，修改本仓库即时生效）
bash install.sh --link
```

---

## 使用说明与日常维护

安装完成后，在 Antigravity / Claude Code / Codex 对话中直接用自然语言触发即可：

- **首次全面体检与调优**：
  > 帮我检查并优化当前电脑的 Clash 与 VPN 分流配置
- **导出或更新 iPhone 小火箭配置**：
  > 帮我根据当前纯净节点结果导出一份 iPhone Shadowrocket 配置
- **排查具体故障**（Telegram 断流、企业 VPN 导致 `airportd` 高 CPU、固定 IP 提示跳 IP、ECH 直连等）：
  > 我连公司 VPN 后 Clash 导致 Wi-Fi 进程 CPU 很高，帮我排查一下

> [!IMPORTANT]
> **关于「四关纯净节点检测」的触发方式（必读）**：
> - 客户端日常运行时，策略组会自动执行轻量级实时 **OpenAI `200` 状态门禁**，用于快速剔除临时宕机或被 OpenAI 拦截的节点；
> - 但**深度四关反「送中」验真（`scripts/verify_ai_nodes.py`：Cloudflare 物理出口 + Google GFE YouTube Premium + Google Search 反 HK + AGY/Gemini 多轮压测）不会在后台自动定时运行**，需要你**按需手动通过本 Skill 触发**（例如对 AI Agent 说：“*帮我重新跑一次纯净节点检测并刷新桌面端和 iPhone 配置*”）。
> - **建议触发时机**：机场批量新增/改名节点、Google 搜索/Gemini 出现地区飘移或偶发风控提示、或距上次全量审计超过 1~2 个月时，手动复检一次即可；如果持有已知固定/合租 IP 节点，可配合 `--exclude-node-regex` 跳过重复压测。

---

## 版本兼容性基线

| 组件 | 最低要求 | 已实机验证版本 | 兼容性说明 |
| :--- | :--- | :--- | :--- |
| **Clash / Mihomo 内核** | **`Mihomo (Clash.Meta) v1.18+`** | `Mihomo v1.19.35` / `Clash Verge Rev v2.6.0` | 使用 `cache-algorithm: arc`、`geosite-matcher: succinct`、`direct-nameserver-follow-policy`、`expected-status`、`override.ip-version`；`SAFE_PATHS`（`v1.19.9+`）在旧版会被安全忽略。不重写单节点 `proxies`，天然透传 AnyTLS / Mieru / Snell v6 / XHTTP / 后量子 TLS 等最新协议。**不支持已停更的老 Clash Premium 内核**。 |
| **iOS Shadowrocket** | **`v2.2.20+`** | 2026 最新版 | 支持 `proxy-dns-server`、`always-real-ip`、`prefer-ipv6` 及可选 `block-quic`；刻意不使用 `v2.2.65+` 专有的 `DOMAIN-WILDCARD` 与 Mihomo 专有键，全系列向后兼容。 |
| **Python 脚本运行环境** | **Python 3.8+** | Python 3.9 ~ 3.13 | `detect_env.py` / `verify_ai_nodes.py` / `generate_shadowrocket_conf.py` 全部**零第三方依赖**（仅用标准库）。 |

---

## 执行工作流（5 阶段安全闭环）

1. **Phase 1 — 零侵入自动环境体检**：运行零依赖 `scripts/detect_env.py`（自动脱敏，绝不输出任何订阅链接、Token 或密钥），采集网卡、IPv6、代理客户端、企业 VPN 路由模式、macOS `SCDynamicStore` 风暴信号及 AGY/ProxyBridge 状态。
2. **Phase 1.5 / Phase 2 — 引导或交互确认**：未装客户端则引导安装 `Clash Verge Rev`；已装则确认使用场景、地理走廊、多订阅主备及可选企业内网域名。
3. **Phase 3 — 全量备份、四关验真与离线预检**：生成时间戳快照备份与一键 `rollback.sh`，按需运行 `verify_ai_nodes.py` 沙盒审计，并在写入前通过 `mihomo -t` 完成离线零报错预检。
4. **Phase 4 — 原子热切换与多维自动验收**：单脚本完成平滑重载（超时自动回滚），自动实测国内直连、海外代理、AI/Google 接口以及企业 VPN 零串流验证。
5. **Phase 5 — 总结报告与日常维护指南**：输出调优前后对比、一键回滚路径、`url-test` 手动固定解锁提示、手动复检纯净节点时机及可选 iOS 小火箭配置导出。

---

## 目录结构

```text
cn-vpn-proxy-optimizer/
├── SKILL.md                             # Agent 核心工作流指令与生产排障手册
├── AGENTS.md                            # 本地开发 SSOT 唯一真源约束
├── install.sh                           # 跨 Agent 安装脚本（支持默认拷贝与 --link 软链及同源保护）
├── scripts/
│   ├── detect_env.py                    # 跨平台零依赖环境体检与 macOS DNS 风暴诊断脚本
│   ├── verify_ai_nodes.py               # 隔离沙盒四关反「送中」多国区 AI 节点验真脚本（按需手动触发）
│   └── generate_shadowrocket_conf.py    # iOS 小火箭 (Shadowrocket) 轻量 .conf 配置导出脚本
├── references/
│   ├── mihomo-script-template.js        # 参数化 Mihomo 全局扩展脚本模板（单/多订阅 + 固定主力隔离）
│   ├── multi-sub-failover-template.yaml # 多订阅本地聚合容灾模板（含固定 IP ip-version / dialer-proxy 范例）
│   ├── proxybridge-guide.md             # 可选：封闭 VPN / 非系统代理应用的 ProxyBridge 分流参考
│   ├── scenarios-and-clients.md         # 场景架构矩阵、四大地域走廊与多客户端路径参考
│   └── shadowrocket-guide.md            # iOS 小火箭导入步骤、去重降频与 50MB 内存安全规范
└── LICENSE
```

## License

MIT

## 社区认可

本项目积极参与并认可 [LINUX DO](https://linux.do) 社区。
