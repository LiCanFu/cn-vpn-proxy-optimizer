<div align="center">

# 🌐 cn-vpn-proxy-optimizer

**面向中国大陆用户的 Clash / Mihomo、企业内网 VPN 与 iOS 小火箭全栈调优 AI Agent Skill**

*Production-grade Mainland China proxy, multi-VPN coexistence, 4-gate anti-geo-drift AI node auditing & iOS Shadowrocket companion Skill for Antigravity (AGY), Claude Code & Codex.*

[![GitHub Stars](https://img.shields.io/github/stars/qybgh/cn-vpn-proxy-optimizer?style=flat-square&logo=github&color=f59e0b)](https://github.com/qybgh/cn-vpn-proxy-optimizer/stargazers)
[![Last Commit](https://img.shields.io/github/last-commit/qybgh/cn-vpn-proxy-optimizer?style=flat-square&color=10b981)](https://github.com/qybgh/cn-vpn-proxy-optimizer/commits/main)
[![License: MIT](https://img.shields.io/github/license/qybgh/cn-vpn-proxy-optimizer?style=flat-square&color=3b82f6)](./LICENSE)
[![Mihomo](https://img.shields.io/badge/Mihomo-v1.18%2B%20(v1.19.35)-6366f1?style=flat-square)](https://github.com/MetaCubeX/mihomo)
[![Shadowrocket](https://img.shields.io/badge/Shadowrocket-v2.2.20%2B-0ea5e9?style=flat-square&logo=apple&logoColor=white)](./references/shadowrocket-guide.md)
[![Agent Skills](https://img.shields.io/badge/Agents-AGY%20%7C%20Claude%20Code%20%7C%20Codex-8b5cf6?style=flat-square)](./SKILL.md)
[![Zero Dependencies](https://img.shields.io/badge/Python-3.8%2B%20Zero--Deps-22c55e?style=flat-square&logo=python&logoColor=white)](./scripts/detect_env.py)

[痛点对比](#-为什么需要它) · [架构全景](#-架构全景) · [核心能力](#-核心能力矩阵) · [快速安装](#-快速安装) · [日常使用](#-使用说明与日常维护) · [兼容基线](#-版本兼容性基线) · [FAQ](#-常见问题-faq)

</div>

---

## 🎯 为什么需要它？

中国大陆开发者日常使用出海代理与 AI 工具时，往往不是「连不上」，而是反复踩进隐蔽的工程暗坑。本 Skill 让 AI Agent 按 **5 阶段安全闭环（只读体检 → 交互确认 → 离线预检 → 原子热切换 → 多维验收）** 一次性帮你把底层架构理顺：

| 常见痛点 | 传统手动折腾的坑 | 本 Skill 自动化解法 |
| :--- | :--- | :--- |
| **订阅更新覆盖配置** | 直接改订阅 YAML，第二天自动更新全部还原 | 写入全局覆写层（`Merge.yaml` + `Script.js` / `override`），订阅更新零丢失 |
| **AI 403 / Google「送中」** | 只看节点名里的 🇺🇸/🇯🇵，结果出口被 Google 判成 HK 导致 Gemini/AGY 报错 | 隔离沙盒 **4 关真机实测**（含 YouTube GFE + Google Search 反 HK），100% 剔除污染节点 |
| **开公司 VPN 后断网或风扇狂转** | Clash TUN 与企业 VPN `utun` 抢路由；macOS 上 OpenVPN 触发 `SCDynamicStore` 写风暴致 `airportd` 高 CPU | System Proxy + 10s 守护 + 三向 DNS 隔离 + **客户端无关 DNS 风暴检测与分级治理** |
| **Telegram / SSH 频繁断流** | 低延迟公网「中转/直连」丢包率高达 50%+，劫持 `url-test` | `expected-status: "204"` 防伪造门禁 + 可选剔除廉价中转，优先 `IEPL/专线/VLESS/V6` |
| **固定 / 合租 IP 提示频繁跳 IP** | 4G/5G 随身 Wi-Fi CGNAT + 双栈竞速 + 多个 60~180s 测速组同时轰炸 | **2 阶零成本治理**：弹性 `ip-version` + 固定主力隔离降频 + 可选 `dialer-proxy` 恒定 1 IP |
| **iPhone 小火箭闪退或配置难同步** | 照搬大体积规则集触碰 iOS 50MB Jetsam 内存红线被杀后台 | 一键导出 50MB 安全轻量 `.conf`（内置四关纯净白名单与主备容灾），AirDrop 即用 |

---

## 🗺️ 架构全景

```mermaid
flowchart LR
    P1["Phase 1\n只读脱敏体检\ndetect_env.py"] --> P2["Phase 2\n场景与走廊确认\n单订阅 / 多订阅 / 企业VPN"]
    P2 --> P3["Phase 3\n快照备份 + 4关沙盒验真\nverify_ai_nodes.py + mihomo -t"]
    P3 --> P4["Phase 4\n原子热切换\n超时自动回滚 + 4维实测"]
    P4 --> P5["Phase 5\n结构化报告\n+ iOS 小火箭 .conf 导出"]

    P4 -.-> DESK["桌面端 Clash / Mihomo\n5 卡片极简 UI + 三向 DNS 隔离\n+ 企业 VPN 零冲突共存"]
    P5 -.-> IOS["移动端 iPhone Shadowrocket\n50MB Jetsam 安全轻量配置\nAirDrop 一键导入"]
```

---

## ✨ 核心能力矩阵

### 1. 地域走廊自适应 & 现代 Mihomo 调优
- **零基础装机引导（场景 0）**：未安装代理客户端时自动检测 `Homebrew` / `Winget`，引导安装主力客户端 **Clash Verge Rev**（含芯片选型、macOS Gatekeeper 已损坏修复与服务模式配置）。
- **多客户端支持**：全面适配 **Clash Verge Rev**、**Mihomo Party**、**Sparkle**、**FlClash**、**Clash Nyanpasu** 与 **Stash**（静态 `.stoverride`）。
- **四大海缆走廊 + 原生 IPv6 自适应**：按华东 / 华南 / 华北东北 / 内陆自动匹配低延迟亚太池；实测具备原生公网 IPv6 时才开启双栈，无 IPv6 自动关闭防止 Happy Eyeballs 卡顿。
- **防伪造严格测速**：采用 `https://cp.cloudflare.com/generate_204` + **`expected-status: "204"`** + `unified-delay: true`，自动过滤流量信息伪节点、默认排除 `>=4x` 高倍率节点，并支持排除高丢包公网「中转/直连」线路。

### 2. 四关反「送中」纯净节点 & Google 账号防风控
复检时 Skill 会自动更新订阅。macOS Clash Verge 服务模式使用 [刷新与检测入口](./scripts/refresh_and_verify.rb)（需 Ruby 和 curl），核对在线节点与新下载快照后再检测。刷新失败时保留原配置。直接运行底层 Python 脚本只检测传入的文件。

内置独立沙盒审计脚本 [`scripts/verify_ai_nodes.py`](./scripts/verify_ai_nodes.py)（不污染运行中的 `cache.db`，自动注入 `SAFE_PATHS` 适配 Mihomo `v1.19.9+` / `v1.19.35+`）：
1. **Gate 1 — OpenAI 地区门禁**：`ios.chat.openai.com` 严格校验 HTTP `200`；
2. **Gate 2 — 真实物理出口核验**：Cloudflare `cdn-cgi/trace` 核验出口国别与节点标签一致；
3. **Gate 3 & 3B — Google 双重反「送中」**：同时校验 `youtube.com/premium`（GFE）与 `www.google.com`（拦截 YouTube 未同步但 Google Search / CloudCode 已判 HK 的节点）；
4. **Gate 4 — AGY & Gemini 连续压测**：多轮探测 `daily-cloudcode-pa.googleapis.com` 与 Gemini API，零地区封锁、零 TLS 丢包。

> **分流策略**：海外 AI + Google 核心全家桶（搜索 / Gmail / Chrome 同步 / Play / 账号鉴权）统一锁定至 **`💎 纯净节点`**（支持绑定账号归属地单一国家防跨国风控）；高带宽 **YouTube** 独立走 `📺 视频流媒体 -> ⚡ 纯净自动极速`，零送中且不烧高倍率或固定 IP 额度。

### 3. 多订阅本地聚合容灾 & 固定/合租 IP 防跳 IP 治理
- **本地 `proxy-providers` 聚合**（零第三方在线转换站泄露风险）：默认提供 **「🛡️ 自动容灾（主力优先·省流量）」** 与 **「⚡ 极速混选」** 一键切换，配合 `hidden: true` 呈现极简 **5 卡片 UI**（`🚀 日常出海` / `💎 纯净节点` / `📺 视频流媒体` / `📋 手动选节点` / `🛑 广告拦截`）。
- **固定 / 合租 IP 2 阶零成本防跳 IP 与低 TCP 占用**：
  - **第一阶（无损）**：通过 `fixedPrimaryCleanProviders` 将固定主力从流媒体/全局/地区测速组隔离（仅保留为纯同区 2 级容灾 Tier 1，`lazy: true` + `300~600s`），按网络形态选择合法 Mihomo `override.ip-version`（随身 Wi-Fi/蜂窝 CGNAT 且服务端 IPv6 不计数或可关时用 `ipv6-prefer`，固定宽带双栈计数时用 `ipv4`）；沙盒支持 `--exclude-node-regex` 跳过已知固定节点。
  - **第二阶（终极锁恒定 1 IP，按需）**：若蜂窝 CGNAT IPv4 仍触发误报，可通过 `override.dialer-proxy`（小火箭 `relay`）经单一稳定 1x 节点中转，使服务端恒定只见 1 个来源 IP。

### 4. 企业内网 VPN 零冲突共存 & macOS DNS 风暴治理
- **全系企业 VPN 兼容**：OpenVPN、Tunnelblick、Viscosity、AnyConnect、EasyConnect / aTrust、FortiClient、WireGuard。
- **不挑先后顺序 + 三向 DNS 隔离**：System Proxy + `10s` Proxy Guard + OS 原生 Bypass；`"system"` 仅限企业域与私网，国内公网 100% 锁死纯 IP 加密 DoH（`223.5.5.5` / `1.12.12.12`），绝不向公司 DNS 泄露个人访问记录。
- **macOS `SCDynamicStore` 写风暴诊断与分级治理**：自动识别企业 VPN 与 `Clash Verge Rev`（`sysproxy-rs`）间的 DNS 互刷循环（`preferences.plist` 高频改写、`unset system dns successfully` 刷屏、`airportd`/`WiFiAgent` 高 CPU、双活同子网网卡与 Tunnelblick 配置审计）；严格坚持 **Tier 1 优先**（保留 System Proxy + OpenVPN 2.x 禁用 DNS 推送 + `/etc/resolver`），**Tier 2 降级方案**（静态系统代理 / 全局 TUN）需经用户显式授权。
- **Antigravity (AGY) 免 TUN 适配**：自动检查 AGY 版本，`v2.39.0+` 原生遵循系统代理，无需 TUN 或高耗电的 `ProxyBridge` 扩展。

### 5. iOS 小火箭（Shadowrocket）伴侣配置一键导出
通过 [`scripts/generate_shadowrocket_conf.py`](./scripts/generate_shadowrocket_conf.py) 一键生成严格遵守 **iOS 50MB NetworkExtension Jetsam 内存红线** 的 `.conf`：
- 轻量 `China_Domain.list`（~51KB）+ `AdvertisingLite.list`（~12KB）+ 原生 `GEOIP,CN`；
- 内置纯 IP DoH、`proxy-dns-server`、`always-real-ip`、四关纯净白名单、双订阅容灾、固定主力测速自动去重降频（`--preferred-primary-regex` + `--fixed-primary-interval`），以及可选 `--prefer-ipv6` 与 `--block-quic`。

---

## 🚀 快速安装

克隆仓库并运行一键安装脚本（自动识别本机已安装的 **Antigravity**、**Claude Code**、**Codex** 技能目录，内置同源防误删保护）：

```bash
git clone https://github.com/qybgh/cn-vpn-proxy-optimizer.git
cd cn-vpn-proxy-optimizer

# 普通用户：拷贝安装（默认）
bash install.sh

# 开发者 / 维护者：软链安装（SSOT 模式，修改本仓库即时生效）
bash install.sh --link
# 通用 Agent 目录：软链安装到 ~/.agents/skills
bash install.sh --agents --link
```

省略 `--link` 时使用拷贝模式。软链安装遇到已有实体目录时会先创建同级带时间戳的备份，建链失败时会自动尝试恢复。

---

## 💬 使用说明与日常维护

安装完成后，在 Antigravity / Claude Code / Codex 中直接用自然语言调用即可：

```text
# 1. 首次全面体检与分流调优
帮我检查并优化当前电脑的 Clash 与 VPN 分流配置

# 2. 导出 / 更新 iPhone 小火箭伴侣配置
帮我根据当前纯净节点结果导出一份 iPhone Shadowrocket 配置

# 3. 按需重新跑四关纯净节点检测（机场换节点 / Google 地区异常时）
帮我重新跑一次纯净节点检测并刷新桌面端和 iPhone 配置

# 4. 专项排障（企业 VPN 风暴 / Telegram 断流 / 固定 IP 跳 IP）
我连公司 VPN 后 Clash 导致 airportd CPU 很高，帮我排查一下
```

> [!IMPORTANT]
> **关于「四关纯净节点检测」的触发机制（必读）**
> - **日常自动保护**：策略组运行时会自动执行轻量级实时 **OpenAI `200` 门禁**，快速剔除临时宕机或被 OpenAI 拦截的节点；
> - **深度四关检测需按需手动触发**：包含 Cloudflare 出口 + Google GFE YouTube Premium + Google Search 反 HK + AGY/Gemini 多轮压测的**深度验真脚本（`verify_ai_nodes.py`）不会在后台定时自动运行**，需要你按需手动通过本 Skill 触发复检；
> - **建议复检时机**：机场批量新增/改名节点、Google 搜索/Gemini 出现地区飘移或风控提示、或距上次全量审计超过 1~2 个月时，让 Agent 重跑一次并刷新配置即可（持有固定/合租 IP 节点时可传 `--exclude-node-regex` 跳过重复压测）。

---

## 🧩 版本兼容性基线

| 组件 | 最低要求 | 已实机验证版本 | 兼容性与协议说明 |
| :--- | :--- | :--- | :--- |
| **Clash / Mihomo 内核** | **`Mihomo v1.18+`** | `Mihomo v1.19.35` / `Clash Verge Rev v2.6.0` | 启用 `cache-algorithm: arc`、`geosite-matcher: succinct`、`direct-nameserver-follow-policy`、`expected-status`、`override.ip-version`；`SAFE_PATHS`（`v1.19.9+`）在旧版安全忽略。不改写单节点 `proxies`，原生透传 AnyTLS / Mieru / Snell v6 / XHTTP / 后量子 TLS。**不支持已停更的老 Clash Premium 内核**。mips TUN stack 需 Mihomo v1.19.31+。 |
| **iOS Shadowrocket** | **`v2.2.20+`** | 2026 最新版 | 支持 `proxy-dns-server`、`always-real-ip`、`prefer-ipv6` 与可选 `block-quic`；刻意规避 `v2.2.65+` 专有 `DOMAIN-WILDCARD` 及 Mihomo 专有键，全系列向下兼容。 |
| **Python 运行环境** | **Python 3.8+** | Python 3.9 ~ 3.13 | `detect_env.py` / `verify_ai_nodes.py` / `generate_shadowrocket_conf.py` 全部**零第三方依赖**（纯标准库）。 |

---

## 📂 目录结构

<details>
<summary>点击展开完整仓库结构</summary>

```text
cn-vpn-proxy-optimizer/
├── SKILL.md                             # Agent 核心工作流指令与排障索引（详细排障见 references/troubleshooting.md）
├── AGENTS.md                            # 本地开发 SSOT 唯一真源约束
├── install.sh                           # 跨 Agent 安装脚本（支持默认拷贝与 --link 软链及同源保护）
├── scripts/
│   ├── detect_env.py                    # 跨平台零依赖环境体检与 macOS DNS 风暴诊断脚本
│   ├── refresh_and_verify.rb            # macOS Clash Verge 服务模式订阅刷新、一致性核对与五轮纯净节点检测入口
│   ├── verify_ai_nodes.py               # 隔离沙盒四关反「送中」多国区 AI 节点验真脚本（按需手动触发；Gate 4 支持 --gemini-model 自定义探测模型，无法判定时标记 gate4_indeterminate）
│   └── generate_shadowrocket_conf.py    # iOS 小火箭 (Shadowrocket) 轻量 .conf 配置导出脚本
├── references/
│   ├── mihomo-script-template.js        # 参数化 Mihomo 全局扩展脚本模板（单/多订阅 + 固定主力隔离）
│   ├── multi-sub-failover-template.yaml # 多订阅本地聚合容灾模板（含固定 IP ip-version / dialer-proxy 范例）
│   ├── proxybridge-guide.md             # 可选：封闭 VPN / 非系统代理应用的 ProxyBridge 分流参考
│   ├── scenarios-and-clients.md         # 场景架构矩阵、四大地域走廊与多客户端路径参考
│   ├── troubleshooting.md              # 四大生产排障 Playbook（长连接断流、DoH+ECH、DNS 风暴、固定 IP 防跳）
│   └── shadowrocket-guide.md            # iOS 小火箭导入步骤、去重降频与 50MB 内存安全规范
├── tests/
│   ├── test_offline_guardrails.py       # 离线护栏回归测试（安装备份回滚、同源保护、Gate 4 分类、相对链接）
│   └── test_refresh.py                  # 订阅刷新前置校验与 Shadowrocket 固定主力/备胎池拆分回归测试
└── LICENSE
```

</details>

---

## ❓ 常见问题 (FAQ)

<details>
<summary><b>1. 运行这个 Skill 会不会泄露我的订阅链接、Token 或公司 VPN 密钥？</b></summary>

不会。`SKILL.md` 将「绝不打印/记录订阅 URL、Token、UUID、密码与 `.ovpn` 私钥」列为最高安全红线；`detect_env.py` 全程本地只读运行并自动脱敏，多订阅聚合采用 Mihomo 本地 `proxy-providers`，绝不经过任何第三方在线订阅转换站。
</details>

<details>
<summary><b>2. 改坏配置导致在大陆断网怎么办？</b></summary>

Phase 3 会先创建时间戳快照备份与一键 `rollback.sh`，并强制通过 `mihomo -t` 离线零报错校验；Phase 4 采用单脚本原子热切换，若重载后代理端口未在超时内恢复，脚本会自动回滚并重启客户端。
</details>

<details>
<summary><b>3. 为什么四关纯净节点检测不做成自动定时任务？</b></summary>

四关深度验真会对订阅内全部候选节点逐一发起 Cloudflare / YouTube GFE / Google Search / Gemini / CloudCode 实测请求，频繁自动后台运行会消耗订阅流量、增加固定 IP 节点连接频次且容易触发上游风控。日常由轻量 OpenAI `200` 门禁守护，节点大变或出现飘移时手动用 Skill 触发一次复检是更安全省流量的工程实践。
</details>

<details>
<summary><b>4. 支持哪些 AI Agent 工具？</b></summary>

原生兼容 **Antigravity (AGY)**、**Claude Code**、**Codex** 以及任何遵循 `SKILL.md` 规范的 AI 编程 / 桌面代理助手。
</details>

---

## ⭐ 支持与社区

如果这个 Skill 帮你省下了折腾分流规则、排查企业 VPN 冲突或筛选纯净节点的时间，欢迎给仓库点一个 ⭐ **Star**，或通过 [Issues](https://github.com/qybgh/cn-vpn-proxy-optimizer/issues) 分享你的城市、运营商与客户端组合，帮助我们持续打磨通用性！

- **社区认可**：本项目积极参与并认可 [![LINUX DO](https://img.shields.io/badge/Community-LINUX%20DO-1e293b?style=flat-square)](https://linux.do) 社区。
- **开源协议**：[MIT License](./LICENSE)

<div align="center">
  <a href="https://www.star-history.com/#qybgh/cn-vpn-proxy-optimizer&Date">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/image?repos=qybgh/cn-vpn-proxy-optimizer&type=date&theme=dark" />
      <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/image?repos=qybgh/cn-vpn-proxy-optimizer&type=date" />
      <img alt="Star History Chart" src="https://api.star-history.com/image?repos=qybgh/cn-vpn-proxy-optimizer&type=date" width="640" />
    </picture>
  </a>
</div>
