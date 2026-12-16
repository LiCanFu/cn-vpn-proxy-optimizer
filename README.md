# cn-vpn-proxy-optimizer

面向中国大陆不同城市（华东 / 华南 / 华北东北 / 内陆）与三大运营商（移动 / 电信 / 联通）用户的通用 **出海代理与多 VPN 协同调优 AI Agent Skill**。原生兼容 **Antigravity (AGY)**、**Claude Code**、**Codex** 等支持 `SKILL.md` 规范的 AI 编程与桌面助手。

---

## 核心特性与覆盖场景

- **场景 0：零基础客户端引导（未安装 Clash 系客户端时）**
  - 自动检测系统包管理器（macOS `Homebrew` / Windows `Winget`），优先推荐主力客户端 **Clash Verge Rev**，提供芯片架构选型、macOS Gatekeeper 已损坏修复命令、服务模式开启与多订阅集中导入指引。
- **场景 1：纯单 Clash 系客户端大陆极速调优**（支持 Clash Verge Rev、Mihomo Party、Sparkle、FlClash、Clash Nyanpasu、Stash）
  - **双栈 IPv6 实测自适应**：自动探测本机是否具备公网原生 IPv6（有则开启以解锁低倍率 `V6` 专线，无则自动关闭防止双栈等待卡顿）。
  - **四大海缆走廊自适应**：根据所在城市匹配最优低延迟亚太节点池（华东日港台 / 华南港台新 / 华北日韩港 / 内陆 BGP 专线优先）。
  - **防伪造端到端测速与防烧流量保护**：采用 `https://cp.cloudflare.com/generate_204` 配合 `unified-delay: true` 防止中转入口伪造假 `204` 延迟；自动剔除流量提示伪节点，自动优选组默认排除 `>=4x` 高倍率节点。
  - **四关反「送中」纯净节点与 Google 账号防风控同区锁定**：不迷信节点名字标签——内置隔离沙盒检测脚本 `scripts/verify_ai_nodes.py`，对全部非受限区候选节点逐一实测 **① OpenAI `200` 门禁 + ② Cloudflare 真实物理出口核验 + ③ Google 内部 GFE（`youtube.com/premium`）真实反「送中」定位核验 + ④ AGY `daily-cloudcode-pa` 与 Gemini 连续多轮零丢包压测**，100% 剔除假地区与「送中」污染节点；将 **全部海外 AI + Google 核心全家桶**（搜索 / Gmail / Chrome 同步 / Play / 账号鉴权）统一收口至 **`💎 纯净节点`**（支持锁定与账号归属地一致的单一国家防跨国横跳风控），同时将大流量 **YouTube** 独立划入 `📺 视频流媒体` 并默认走 **`⚡ 纯净自动极速`**，兼顾零送中、防封控与省流量。
- **通用增强：多订阅本地聚合容灾（与任意使用场景解耦，默认提供）**
  - 若检测到 2 份及以上订阅链接，默认基于 Mihomo `proxy-providers` 本地合并（零第三方转换站泄露风险），提供 **「🛡️ 自动容灾（主力优先·省流量）」** 与 **「⚡ 极速混选（多机场谁快用谁）」** 一键切换；若当前只有 1 份订阅，会在优化前提问确认或在总结中告知后续随时可加。
  - **极简 5 卡片界面**：利用 Mihomo `hidden: true` 将全部分区测速与主备容灾零件隐藏在后台运行，界面仅保留 `🚀 日常出海`、`💎 纯净节点`、`📺 视频流媒体`、`📋 手动选节点`、`🛑 广告拦截` 5 个直白开关。
- **场景 2：Clash + 第二出海客户端协同**
  - 支持独立客户端本地端口纳管与链式代理前置加速（`dialer-proxy`），或封闭商业 VPN 场景下绑定物理网卡（`interface-name`）+ `ProxyBridge` 按进程分流，杜绝 VPN 套 VPN。
- **场景 3：Clash + 公司内网 VPN 无感双开**（OpenVPN / AnyConnect / EasyConnect / aTrust / FortiClient / WireGuard）
  - **不挑连接先后顺序**：系统代理 + `10s` 代理守护（Proxy Guard）+ 操作系统原生 Bypass 公司内网域名。
  - **三向 DNS 严格隔离**：`"system"` 仅限公司专属域名与私有局域网使用；国内公网 100% 锁死纯 IP 加密 DoH（`223.5.5.5` / `1.12.12.12`），对公司 DNS 零个人浏览记录泄露并锁死本地城市 CDN；海外 100% 走代理加密隧道。
- **Antigravity (AGY) 免 TUN 原生系统代理适配与版本检查**
  - 自动检测 `Antigravity` 版本：`v2.39.0+` 已原生支持 macOS / Windows 系统代理，无需开启 TUN 也无需安装高耗电的 `ProxyBridge` 网络扩展；若检测到旧版本（`< 2.39.0`）则自动提示升级；若此前仅因 AGY 安装了 `ProxyBridge`，也会引导安全关闭并卸载以省电。
- **iOS 小火箭（Shadowrocket）一键导出（移动端同步）**
  - 内置 `scripts/generate_shadowrocket_conf.py`，可将桌面端实测筛出的**四关反「送中」AI 节点白名单**、地域走廊分流、加密 DoH、防 iOS 50MB 内存查杀的轻量化规则集以及多订阅主备容灾一键导出为 `.conf` 文件，AirDrop 到 iPhone 即可使用。

---

## 快速安装

克隆仓库并执行一键安装脚本（自动识别并安装到本机已有的 Antigravity、Claude Code、Codex 技能目录）：

```bash
git clone https://github.com/qybgh/cn-vpn-proxy-optimizer.git
cd cn-vpn-proxy-optimizer
bash install.sh
```

安装完成后，在 Antigravity / Claude Code / Codex 对话中直接输入：

> 帮我检查并优化当前电脑的 Clash 与 VPN 分流配置

---

## 执行工作流（5 阶段安全闭环）

1. **Phase 1 — 零侵入自动环境体检**：运行零第三方依赖的 `scripts/detect_env.py`（自动脱敏，绝不输出任何订阅链接、Token 或密钥），采集网卡、IPv6、已装代理客户端、企业 VPN 路由模式（Split/Full-Tunnel）及 AGY/ProxyBridge 状态。
2. **Phase 1.5 / Phase 2 — 引导或交互确认**：未装客户端则引导安装 `Clash Verge Rev`；已装则向用户确认使用场景、所在城市区域及可选的公司内网域名后缀。
3. **Phase 3 — 全量备份与离线预检**：生成时间戳快照备份与回滚脚本，并在写入前调用 `mihomo -t` 完成离线零报错语法与规则库预检。
4. **Phase 4 — 原子热切换与多维自动验收**：单脚本完成平滑重载（内置超时自动回滚保护），自动实测国内直连、海外代理、AI 接口连通性以及企业 VPN 外网零串流验证。
5. **Phase 5 — 总结报告与日常排障速查**：输出调优前后对比、改动文件清单及 `url-test` 手动固定（`fixed`）解锁等实用贴士。

---

## 目录结构

```text
cn-vpn-proxy-optimizer/
├── SKILL.md                             # Agent 核心工作流指令
├── install.sh                           # 跨 Agent 一键安装脚本 (AGY / Claude Code / Codex)
├── scripts/
│   ├── detect_env.py                    # 跨平台零依赖环境自动检测脚本 (macOS / Windows / Linux)
│   ├── verify_ai_nodes.py               # 隔离沙盒四关反「送中」多国区 AI 节点验真脚本
│   └── generate_shadowrocket_conf.py    # iOS 小火箭 (Shadowrocket) 轻量 .conf 配置导出脚本
├── references/
│   ├── mihomo-script-template.js        # 参数化 Mihomo 全局扩展脚本模板 (单订阅 + 多订阅通用)
│   ├── multi-sub-failover-template.yaml # 多订阅本地聚合容灾配置模板 (proxy-providers)
│   ├── proxybridge-guide.md             # 可选：封闭 VPN/非系统代理应用的 ProxyBridge 分流参考
│   ├── scenarios-and-clients.md         # 场景架构矩阵、四大地域走廊与多客户端路径参考
│   └── shadowrocket-guide.md            # iOS 小火箭导入步骤与 50MB 内存安全规范
└── LICENSE
```

## License

MIT

## 社区认可

本项目积极参与并认可 [LINUX DO](https://linux.do) 社区。
