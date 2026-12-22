---
name: cn-vpn-proxy-optimizer
description: >-
  Use this skill when a user in Mainland China wants to inspect, optimize, or troubleshoot
  Clash-family proxy clients (Clash Verge Rev, Mihomo Party, FlClash, Clash Nyanpasu, Stash),
  coexist with a corporate intranet VPN (OpenVPN, AnyConnect, EasyConnect/aTrust, WireGuard, FortiClient),
  coordinate multiple outbound VPN/proxy clients, or optimize routing for Antigravity (AGY),
  Claude, Cursor, and developer tools (with optional ProxyBridge/Proxifier only for closed VPN splits
  or legacy non-proxy-aware apps).
---

# Mainland China Clash & Multi-VPN Coexistence Optimizer (`cn-vpn-proxy-optimizer`)

This skill guides the agent through an automated, safe, 5-phase workflow to diagnose and optimize Clash/Mihomo-based proxy setups across Mainland China cities and ISPs—supporting standalone Clash, Clash + Corporate Intranet VPN, Clash + Secondary Outbound VPN, and native TUN-free Antigravity (`agy`) / AI IDE acceleration.

## Core Safety Guardrails

1. **Never leak secrets**: Never print or log subscription tokens, URLs, passwords, UUIDs, or `.ovpn` private keys in chat output. Redact tokens when displaying diffs.
2. **Persistence over raw edits**: Remote subscriptions auto-update and overwrite raw profile edits. Always write enhancements into the client's global override layer (e.g., Clash Verge Rev `profiles/Merge.yaml` + `profiles/Script.js` or Mihomo Party Override) unless generating a static override for Stash.
3. **Scope DNS changes**: Keep corporate DNS scoped to corporate domains. Before installing third-party DoH profiles, check `DNSSettings.SupplementalMatchDomains` to avoid redirecting all device DNS.
4. **Require explicit consent for corporate VPN downgrades**: Prefer scoped corporate DNS and fine-grained System Proxy. Switching to static macOS System Proxy or global Clash TUN requires explicit user consent.
5. **Zero-downtime atomic swap**: Never stop the user's running proxy in one turn and restart it in a later turn (doing so in Mainland China can sever the agent's own connection). Stage files, pre-validate offline with `mihomo -t`, and execute `quit -> backup/copy -> relaunch -> health-check -> auto-rollback on failure` inside a **single** self-contained shell script.

---

## 5-Phase Execution Workflow

### Phase 1: Automated Non-Invasive Environment Detection

Run the bundled zero-dependency detector script first:
[detect_env.py](./scripts/detect_env.py)

```bash
python3 <skill_dir>/scripts/detect_env.py
```

Analyze the JSON output before talking to the user:
- **OS, Active NICs & IPv6**: Check `network.has_global_ipv6` and `network.ipv6_isp_hint` (`CMCC` Mobile `2409::`, `CT` Telecom `240e::`, `CU` Unicom `2408::`). **Critical**: Only enable `ipv6: true` / `dns.ipv6: true` when `has_global_ipv6` is `true`; if `false`, force `ipv6: false` to prevent dual-stack Happy Eyeballs stalls!
- **Clash Clients & Subscriptions**: Check detected client (`Clash Verge Rev`, `Mihomo Party`, `FlClash`, etc.), `mixed_port`, `tun_enabled`, `proxy_guard`, and subscription node distribution (regions, pseudo-nodes, `>=4x` high-multiplier nodes).
- **Corporate / Secondary VPNs**: Check installed VPN apps (including `Tunnelblick`, `Viscosity`, `OpenVPN Connect`, `AnyConnect`, etc.), `network.vpn_tunnels` (`split-tunnel` vs `full-tunnel` default route hijack), and on macOS `network.macos_coexistence_diagnostics` (`scdynamicstore_storm_suspected`, `scdynamicstore_storm_signals`, `clash_unset_dns_recent_hits`, `wifi_daemon_cpu_pct`, `etc_resolver_domains`, `tunnelblick_configs` — client-agnostic detection of Corporate VPN + `Clash Verge Rev` DNS/`SCDynamicStore` rewrite storms).
- **AI Apps & Native System Proxy Support**: Check whether `Antigravity` (`agy`), `Claude`, or `Cursor` are installed, plus `apps.antigravity_version` and `apps.antigravity_native_sysproxy`. Antigravity **`v2.39.0+`** natively honors OS System Proxy (`TUN: false`) without needing ProxyBridge. If `antigravity_native_sysproxy` is `false` (`< 2.39.0`), remind the user to **update Antigravity** rather than installing ProxyBridge. If `ProxyBridge` is installed solely for AGY on a `v2.39.0+` setup, advise disabling its macOS Network Extension (`System Settings -> General -> Login Items & Extensions -> Network Extensions`) to avoid continuous background CPU/battery drain.

---

### Phase 1.5: Bootstrap Onboarding (When No Clash Client Is Installed or Used)

If `detect_env.py` shows `clash_clients` is empty (`[]`) **and** the user confirms they do not currently have or use a Clash-family client (e.g., fresh machine, using only a proprietary single-airport app, or looking for a primary outbound client):

1. **Recommend `Clash Verge Rev` as the #1 Primary Outbound Client**:
   - Explain why `Clash Verge Rev` (built on the modern `Mihomo` core) is the gold-standard primary client: lightweight Rust/Tauri UI, native support for persistent global `Merge.yaml` + `Script.js` (survives subscription auto-updates), multi-subscription management in one place, built-in Service Mode (`mips` TUN stack on [Mihomo `v1.19.31+`](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.31), or `mixed` / `system` / `gvisor` on earlier `v1.18+` builds), and `Proxy Guard` for seamless corporate VPN coexistence.
2. **Guide Installation & Initial Setup** (see Section 0 of [scenarios-and-clients.md](./references/scenarios-and-clients.md)):
   - **macOS**: Offer `brew install --cask clash-verge-rev` (if `homebrew` is detected) or official `.dmg` (`aarch64` for Apple Silicon / `x64` for Intel from `https://www.clashverge.dev` or GitHub Releases), **plus** the mandatory Gatekeeper quarantine fix if blocked (`sudo xattr -rd com.apple.quarantine "/Applications/Clash Verge.app"`).
   - **Windows / Linux**: Offer `winget install ClashVergeRev.ClashVergeRev` / official installer.
   - **Import Subscription(s)**: Guide the user to open `Clash Verge Rev` -> **「订阅 (Profiles)」** -> paste their Clash/Universal subscription URL(s) and click **导入 (Import)** (if they have multiple subscriptions, import all of them into Clash Verge Rev rather than running multiple proprietary clients), and optionally click the shield icon next to **虚拟网卡模式** in **设置** to install **Service Mode (服务模式)**.
3. **Pause & Resume**:
   - Ask the user to reply once `Clash Verge Rev` is installed and at least one subscription is imported (or let you run `brew install --cask clash-verge-rev` for them first if they approve).
   - Once confirmed, re-run `detect_env.py` to verify the imported subscription(s) and seamlessly proceed to **Phase 2 -> Phase 5**!
   - *(Note: If `installed_clash_apps` already contains `Clash Verge.app` but `subscriptions` is empty, skip the download step and guide them straight to importing their subscription URL.)*

---

### Phase 2: Interactive Scenario & Requirement Confirmation

Present a concise 5–8 line summary of what Phase 1 detected, then ask the user (using `ask_question` or concise numbered prompts) ONLY for missing context:

1. **Confirm Scenario** (see [scenarios-and-clients.md](./references/scenarios-and-clients.md) for architecture rules):
   - **Scenario 1 — Pure Standalone Clash Outbound**: Single Clash client for Mainland China daily browsing, dev tools, and AI. (Ask whether they prefer **System Proxy** or full **TUN Mode**; note that Antigravity `v2.39.0+` works natively under System Proxy without TUN or ProxyBridge.)
   - **Scenario 2 — Clash + Secondary Outbound VPN/Proxy Client**:
     - *Mode 2A (Port/Config Merge — Recommended if secondary tool exposes local SOCKS5/HTTP/WireGuard)*: Inject the secondary outbound port into Mihomo `proxies` (optionally with `dialer-proxy`) so one Clash rule engine dispatches traffic cleanly.
     - *Mode 2B (Closed Commercial VPN App or Dual Proprietary Clients + ProxyBridge)*: Keep at most ONE global TUN (or bind Clash `interface-name: <physical_nic>` to avoid VPN-over-VPN tunneling) and route specific apps via [proxybridge-guide.md](./references/proxybridge-guide.md).
   - **Scenario 3 — Clash + Corporate Intranet VPN**:
     - Use **Layered Coexistence**: Clash in **System Proxy Mode (`TUN: false`)** + **Proxy Guard (`10s`)** + Corporate VPN in `utun` + **Three-Way DNS Isolation** (`"system"` isolated strictly to corporate & LAN domains, never used for public `cn`).
     - If `Antigravity` (`agy`) is installed: **No ProxyBridge is needed** on Antigravity `v2.39.0+` (it natively follows OS System Proxy while Clash stays in `TUN: false`). If Phase 1 detected an older AGY version (`< 2.39.0`), prompt the user to **update Antigravity** instead of introducing ProxyBridge; if an older ProxyBridge Network Extension is still active solely for AGY, recommend disabling/removing it to save battery.
2. **Multi-Subscription Aggregation & Failover (Universal Default — Independent of Scenario 1/2/3!)**:
   - **When >= 2 subscriptions are detected**: Automatically offer and build a local `proxy-providers` aggregated profile ([multi-sub-failover-template.yaml](./references/multi-sub-failover-template.yaml)) by default regardless of which scenario (1, 2, or 3) the user is in! Just confirm which subscription is **Primary** (e.g., monthly-reset quota) vs. **Backup** (e.g., non-expiring traffic pack), and provide default `🛡️ 自动容灾 (主力优先·省流量)` (`fallback`) + 1-click `⚡ 极速混选 (两家谁快用谁)` (`url-test`). Never use public online Subconverter websites (token leak risk).
   - **When only 1 subscription is detected**: Briefly ask in Phase 2 whether the user has any backup subscription URL they want to aggregate for automatic failover; if not, proceed with single-subscription optimization and inform them in Phase 5 that a 2nd subscription can be added for automatic failover anytime in the future.
3. **City / Geographic Corridor** (if not obvious):
   - `east` (华东：上海/江浙皖 — HK/JP/TW submarine cable priority)
   - `south` (华南：广深/珠三角/闽琼 — HK/TW/SG ultra-low latency priority)
   - `north` (华北/东北：京津/鲁/东三省 — JP/KR/HK balanced priority)
   - `inland` (华中/西南/西北：成渝/武/陕 — IEPL/IPLC dedicated relay strict priority over direct)
4. **Corporate VPN Details** *(only if Scenario 3 is selected)*:
   - Corporate VPN server hostname/IP (e.g., `vpn.company.com`, or inspect `.ovpn` / live `utun` routes if connected)
   - Dedicated internal/corporate domain suffixes (e.g., `company.com, company.corp`)
5. **High-Multiplier Node Policy**:
   - Confirm whether automatic `url-test` groups should exclude high-multiplier nodes (`>= 4x`, default: **Yes**, keeping them available in manual & AI select groups).

Wait for explicit user confirmation before modifying any system or client configuration.

---

### Phase 3: Full Snapshot Backup & Offline Pre-Flight Validation

1. **Create Timestamped Backup + Rollback Script**:
   - Back up all target config files (`verge.yaml`, `config.yaml`, `dns_config.yaml`, `profiles.yaml`, `Merge.yaml`, `Script.js`, and ProxyBridge `.plist` if touched) into a dedicated backup directory and generate an executable `rollback.sh`.
2. **4-Gate Multi-Country Clean Node & Anti-"送中" Verification (`verify_ai_nodes.py`)**:
   - **Every single item inside `💎 纯净节点` (global auto modes, regional pairs, and individual selectable nodes across all multipliers) MUST pass real 4-gate verification**—never rely on node-name regex alone, and never leave unverified shortcuts or Google-"送中" nodes inside `💎 纯净节点`.
   - **重新跑一次纯净节点检测 / 刷新白名单** 时，先自动刷新所有参与检测的订阅，无需用户手动更新。macOS Clash Verge 服务模式下，先确认当前生效配置和运行中 Mihomo 的 `-ext-ctl-unix` 路径。使用下列入口替代直接读取缓存的命令（需 Ruby、curl、Python 3，适用于 HTTPS YAML 订阅和名称前缀）。它会逐个 PUT 更新、GET 核对在线节点和独立下载的临时快照，再执行五轮检测。记录 stderr 中 Sub 编号映射。使用新文件保存 JSON，退出码非零或无通过节点时保留原配置。禁止展示订阅 URL。
     ```bash
     ruby <skill_dir>/scripts/refresh_and_verify.rb "<clash_config_dir>/clash-verge.yaml" "<active_mihomo_socket>" > "<new_private_audit.json>"
     ```
     其他客户端通过其更新接口刷新并核实新快照后再运行下方命令。刷新失败时自动排查重试，仍失败则说明原因，禁止静默回退旧缓存。用户明确指定离线快照时跳过在线刷新。
   - Run [verify_ai_nodes.py](./scripts/verify_ai_nodes.py) in its isolated temporary Mihomo sandbox (never touches live `cache.db`) against the user's subscription file(s) to audit **① OpenAI `200` + ② Cloudflare physical exit country + ③ Google GFE `youtube.com/premium` anti-"送中" (`unavail==False` & `INNERTUBE_CONTEXT_GL` not restricted—catches CN-polluted IPs that public Gemini API misses!) + ④ AGY `daily-cloudcode-pa.googleapis.com` & Gemini consecutive stability**:
     ```bash
     python3 <skill_dir>/scripts/verify_ai_nodes.py --data-dir "<clash_config_dir>" --profiles <sub1.yaml> [sub2.yaml ...]
     ```
   - Use `--gemini-model <model-id>` when the default model returns `NOT_FOUND`. Nodes reported as `gate4_indeterminate` stay out of the verified whitelist until a conclusive rerun.
   - Structure `💎 纯净节点` cleanly (covering **Overseas AI + Google Core Ecosystem** to prevent Google account region drift & risk control!):
     1. **Optional Preferred Account-Region Pin**: Ask the user what country their Google account is associated with on `policies.google.com/terms` (e.g. `US`, `SG`, `JP`); place that country's clean failover group first (`USER_OPTIONS.preferredCleanRegion`) to eliminate cross-country hopping and Google risk-control triggers.
     2. **2 Global Quick-Select Modes**: `🛡️ 纯净自动容灾 (主力优先)` (`fallback`) + `⚡ 纯净自动极速 (全场最快)` (`url-test`).
     3. **Regional Pairs (`容灾` + `极速`) for Top-2 Fastest Verified Non-Restricted Countries + US** (from `top_2_non_us_countries`, e.g., `🇸🇬 新加坡`, `🇯🇵 日本`, `🇺🇸 美国`), populating `cleanProvidersByCountry` so Mihomo never creates an empty provider group when one subscription has 0 clean nodes in a given country!
     4. **Verified Clean Individual Nodes** (`verified_whitelist_regex` / `exclude_regex`), keeping `AI_VERIFY_URL` (`https://ios.chat.openai.com/public-api/mobile/server_status/v1` with `"expected-status": "200"`) enabled for continuous real-time enforcement.
   - **YouTube / Streaming Separation**: Keep `GEOSITE,youtube` matched *before* `GEOSITE,google` and default `📺 视频流媒体` to **`⚡ 纯净自动极速 (全场最快)`** so high-bandwidth YouTube traffic avoids both "送中" HK relays AND expensive 3x US traffic packs.
3. **Generate Configuration from Templates**:
   - Use [mihomo-script-template.js](./references/mihomo-script-template.js) and client guidelines in [scenarios-and-clients.md](./references/scenarios-and-clients.md).
   - Apply **Anti-Spoofing Test URL & Strict Status Gating**: Use `https://cp.cloudflare.com/generate_204` **with `"expected-status": "204"`** on all daily `url-test` / `fallback` / `proxy-providers` health checks (prevents half-dead nodes returning HTTP 403/502/200 splash pages from passing health checks) and `expected-status: "200"` on `ios.chat.openai.com` for clean-node groups, with `unified-delay: true`, `tolerance: 50`, and quality-first node sorting (`IEPL/IPLC/专线/CN2/9929/V6` before `中转/直连`).
   - **Exclude Cheap Transit/Direct Relays When Dedicated Lines Exist**: When the user's subscription(s) contain ample `IEPL`/`IPLC`/`专线`/`VLESS`/`V6` nodes across Asia, set `USER_OPTIONS.excludeCheapTransitInAuto = true` (and `--exclude-cheap-transit` for Shadowrocket) so low-ping but high-packet-loss public `中转`/`直连` nodes cannot hijack `url-test` and break long-lived sockets (Telegram, Discord, SSH). When aggregating a pure-US/EU fixed-IP subscription alongside Asia subscriptions, populate `USER_OPTIONS.asiaProviders` so Mihomo never creates empty Asia provider groups.
   - Route `💎 纯净节点` (including full Antigravity `PROCESS-NAME,language_server`, `DOMAIN-KEYWORD,cloudcode-pa`, `DOMAIN-KEYWORD,aicode`, `aiplatform.googleapis.com`, `oauth2.googleapis.com`, `accounts.google.com`, OpenAI, Claude/Anthropic, Google Gemini, Cursor, Perplexity, Grok, Copilot, Apple Intelligence, **and** `GEOSITE,google` / `GEOIP,google` excluding YouTube) strictly to the 4-gate verified `💎 纯净节点` group, while routing Chinese AI (`deepseek.com`, `kimi.com`, `doubao.com`, `qwen.ai`, `bigmodel.cn`, etc.) and Steam CN download CDNs to `DIRECT`.
   - If Mode 2B (closed commercial VPN app-level split) or a legacy non-proxy-aware app specifically requires per-app transparent proxying, verify or generate ProxyBridge config per [proxybridge-guide.md](./references/proxybridge-guide.md). Do **not** install ProxyBridge for Antigravity `v2.39.0+`.
4. **Offline Mihomo Core Pre-Flight (`mihomo -t`)**:
   - Simulate the merged output for every subscription and run `<mihomo_binary> -t -d <config_dir> -f <staged.yaml>`.
   - Fix any schema, loop, or geodata errors until `test is successful` with **0 errors and 0 warnings**.

---

### Phase 4: Atomic Apply & Multi-Dimensional Auto-Acceptance

1. **Atomic Reload**:
   - In a single script: gracefully quit the Clash client -> write validated config files -> relaunch -> poll `127.0.0.1:<mixed_port>` up to 12 seconds -> automatically trigger `rollback.sh` and relaunch if unreachable.
2. **Automated End-to-End Acceptance Matrix**:
   - **Domestic Direct & CDN**: `curl -x http://127.0.0.1:<port> https://www.baidu.com` & `https://www.taobao.com` -> HTTP `200`.
   - **Overseas Proxy**: `curl -x http://127.0.0.1:<port> https://cp.cloudflare.com/generate_204` & `https://api.github.com` -> HTTP `204` / `200`.
   - **AI Anti-Geo-Block (`🇺🇸 美国自动优选`)**: Test TLS + HTTP response on `https://api.openai.com`, `https://api.anthropic.com`, and `https://generativelanguage.googleapis.com`.
   - **Corporate VPN Coexistence** *(if Scenario 3)*:
     - Verify OS system proxy bypass list (`scutil --proxy` on macOS) contains all corporate domains.
     - If Corporate VPN is currently connected, run `route -n get 223.5.5.5` and `route -n get <proxy_server_ip>` to confirm external traffic stays on the physical NIC (`Split-Tunnel`) or warn & apply `interface-name` / `pull-filter ignore "redirect-gateway"` if `Full-Tunnel` is detected.
   - **AGY / Per-App Proxy Check** *(if applicable)*: Confirm `Antigravity` (`v2.39.0+`) routes `daily-cloudcode-pa.googleapis.com` directly through Clash's `💎 纯净节点` via OS System Proxy. (Only audit ProxyBridge if explicitly used for Mode 2B or non-proxy-aware apps.)

---

### Phase 5: Structured Summary & User Guide

Deliver a clear, concise summary covering:
1. **Before vs. After Diagnostics & Real Measured Latencies** (Domestic, Regional Optimal, US AI Optimal, Corporate Intranet).
2. **Modified Files & One-Command Rollback Path**.
3. **Practical Daily Usage Guide**:
   - Connection order freedom (thanks to Proxy Guard `10s` + OS native domain bypass).
   - **`url-test` Pinning Gotcha**: Warn the user that manually clicking a specific node inside an automatic `url-test` group (`⚡ 自动优选` / `🇺🇸 美国自动优选`) sets Mihomo's `fixed` lock and pauses auto-switching until unpinned in the Proxies tab, and explain the difference between UI single-node delay refresh vs. group `interval` re-election + `tolerance: 50ms` hysteresis.
   - **On-Demand Clean-Node Re-Verification (Manual Skill Trigger)**: Explicitly tell the user that while Mihomo/Shadowrocket perform lightweight real-time OpenAI `200` gating automatically, the **deep 4-Gate Anti-"送中" audit (`verify_ai_nodes.py`: Cloudflare exit + Google GFE YouTube Premium + Google Search anti-HK + CloudCode/Gemini stability) is NOT scheduled automatically in the background**—whenever subscriptions add/rename nodes or Google/AI starts misbehaving, manually invoke this skill (e.g. "帮我重新跑一次纯净节点检测并刷新配置") to refresh the whitelist and re-export the iOS Shadowrocket `.conf` if used.
   - **Optional Mobile Companion Export (iOS Shadowrocket)**: Inform the user that their verified 4-gate AI whitelist, corridor routing, encrypted DoH, and dual-subscription failover can also be exported to an iOS-RAM-safe Shadowrocket `.conf` via [generate_shadowrocket_conf.py](./scripts/generate_shadowrocket_conf.py) (see [shadowrocket-guide.md](./references/shadowrocket-guide.md)) for instant AirDrop import.

---

## Common Production Pitfalls & Troubleshooting Playbooks

When any symptom or condition below applies, read the matching section of [troubleshooting.md](./references/troubleshooting.md) before changing configuration.

| Section | When to read |
| --- | --- |
| 1. Long-lived apps | Telegram, Discord, or SSH disconnects or stalls at QR login. |
| 2. Scoped DoH + ECH | Installing a third-party DoH profile or troubleshooting a direct-access ECH failure. |
| 3. Corporate VPN rewrite storm | macOS shows repeated DNS rewrites, high `airportd` / `WiFiAgent` CPU, or `scdynamicstore_storm_suspected`. |
| 4. Fixed/shared-IP alerts | The provider reports frequent client IP changes or excessive TCP connections. |

---

## Core Version & Backward Compatibility Baseline
- **Mihomo (Clash.Meta)**: Minimum **`v1.18+`** (verified through **`v1.19.35`** / `Clash Verge Rev v2.6.0`). Modern directives (`cache-algorithm: arc`, `geosite-matcher: succinct`, `direct-nameserver-follow-policy`, `expected-status`, `override.ip-version`) are supported on `v1.18+` and `SAFE_PATHS` (`v1.19.9+`) is safely ignored on older builds; legacy EOL Clash Premium cores are unsupported. Because `Script.js` leaves individual `proxies` intact, all latest core protocols (AnyTLS, Mieru, Snell v6, XHTTP, hybrid post-quantum TLS) pass through natively.
- **iOS Shadowrocket**: Compatible with **`v2.2.20+` through 2026 releases** (`proxy-dns-server`, `always-real-ip`, `prefer-ipv6`, optional `block-quic`); deliberately omits `v2.2.65+`-only `DOMAIN-WILDCARD` and Mihomo-only group keys (`expected-status`, `hidden`) to preserve full backward compatibility.
