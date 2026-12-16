# Scenarios, Regional Corridors & Client Paths Reference

## 0. Zero-to-One Onboarding: Installing `Clash Verge Rev` (Preferred Primary Client)

When Phase 1 + user confirmation indicates no Clash-family client is installed or used, always recommend **`Clash Verge Rev`** as the primary outbound proxy client.

### Installation by OS
- **macOS**:
  - **Via Homebrew (fastest if installed)**:
    ```bash
    brew install --cask clash-verge-rev
    ```
  - **Via Official Package**: Download from `https://www.clashverge.dev/` or `https://github.com/clash-verge-rev/clash-verge-rev/releases`:
    - Apple Silicon (`M1/M2/M3/M4`, `arm64`): `Clash.Verge_*_aarch64.dmg`
    - Intel Mac (`x86_64`): `Clash.Verge_*_x64.dmg`
  - **macOS "App is damaged / 已损坏无法打开" Gatekeeper Fix**:
    ```bash
    sudo xattr -rd com.apple.quarantine "/Applications/Clash Verge.app"
    ```
- **Windows**:
  - **Via Winget**: `winget install ClashVergeRev.ClashVergeRev`
  - **Via Installer**: `Clash.Verge_*_x64-setup.exe` (or `arm64-setup.exe`)
- **Linux**:
  - Debian/Ubuntu `.deb`, Fedora/RHEL `.rpm`, or Arch AUR `yay -S clash-verge-rev-bin`.

### Initial Onboarding Checklist (Before Running Phase 3 Optimization)
1. **Launch `Clash Verge Rev` once** so it initializes its configuration directory (`verge.yaml`, `config.yaml`, `profiles/Merge.yaml`, `profiles/Script.js`).
2. **Install Service Mode (Recommended)**: Go to **设置 (Settings) -> 系统设置 -> 虚拟网卡模式** and click the **盾牌/扳手图标 (Service Mode)** to install `clash-verge-service` (authorizes core privileges cleanly).
3. **Import Subscription(s)**:
   - Copy the **Clash / Mihomo / 通用订阅链接** from the user's proxy provider dashboard (avoid proprietary single-vendor clients when a standard subscription URL is available—multiple providers can all be imported into Clash Verge Rev!).
   - In **订阅 (Profiles)**, paste the URL at the top input bar and click **导入 (Import)**.
   -*(Tip: If direct subscription download fails with `tls handshake eof` on Mainland China networks, toggle on existing proxy temporarily or try importing via mobile hotspot once; once imported, our Phase 3 rules ensure smooth future auto-updates.)*

---

## 1. Four Core Architecture Scenarios

### Scenario 1: Pure Standalone Clash Client (Mainland China Outbound)
- **When to use**: Home Mac/PC or personal laptop without corporate VPN requirements.
- **Recommended Mode**:
  - **Without AGY / CLI heavy needs**: System Proxy Mode (`enable_system_proxy: true`, `enable_tun_mode: false`). Lowest CPU overhead.
  - **With Antigravity (`agy` v2.39.0+), Claude, Cursor**: System Proxy Mode works natively out of the box (lowest CPU/battery overhead); enable Clash **TUN Mode** (`stack: mips` or `mixed`, `dns-hijack: [any:53, tcp://any:53]`) only if you also need transparent proxying for CLI tools that ignore `HTTP_PROXY`/OS System Proxy. If Antigravity is `< v2.39.0`, prompt the user to update Antigravity rather than installing ProxyBridge. **Do NOT run both Clash TUN and ProxyBridge simultaneously**.
- **DNS Policy**: Pure IP encrypted DoH (`https://223.5.5.5/dns-query`, `https://1.12.12.12/dns-query`) for `geosite:cn`, encrypted proxy DoH (`https://1.1.1.1/dns-query`, `https://8.8.8.8/dns-query`) for `geosite:geolocation-!cn,gfw`, `"system"` reserved only for `geosite:private` / `+.local` / `+.lan`.

---

### Scenario 2: Clash + Secondary Outbound VPN / Multi-Proxy Coexistence
Never allow two outbound VPNs to run global `TUN` simultaneously without explicit routing isolation, or traffic will tunnel VPN-inside-VPN. Distinguish two sub-modes:

#### Mode 2A: Secondary Outbound Exposes Local Port or Standard Protocol (Recommended)
- **Examples**: Secondary proprietary airport client listening on `127.0.0.1:12450`, residential SOCKS5 proxy on `127.0.0.1:10808`, or WireGuard config.
- **Solution**: Keep the secondary client in **Port-Only Mode** (disable its System Proxy & TUN). Inject it into Clash's `Script.js` under `config.proxies`:
  ```js
  config.proxies.push({
    name: "🏠 独立住宅/第二出海通道",
    type: "socks5", // or "http"
    server: "127.0.0.1",
    port: 12450,
    udp: true,
  });
  ```
  Then add `"🏠 独立住宅/第二出海通道"` to `🤖 AI 服务` or dedicated rules. If the secondary proxy is an overseas raw residential IP with high packet loss from China, add `"dialer-proxy": "⚡ 自动优选"` so Mihomo chains `Shanghai -> IEPL Relay -> Clean Overseas Residential IP` natively!

#### Mode 2B: Closed Commercial VPN App (ExpressVPN / NordVPN / Astrill) or App-Level Split
- **Case i — Clash is primary, secondary port only for specific apps (e.g., AGY -> Port A, Browser -> Clash Port B)**:
  - Disable TUN on both; Clash manages System Proxy; **ProxyBridge** routes target process globs (`Antigravity*`, `Claude*`, etc.) to the desired local SOCKS5 port (`sendDomain: true`).
- **Case ii — Closed Commercial VPN forces Global TUN (`0.0.0.0/1` hijacked)**:
  - Bind Clash directly to the physical NIC in `Merge.yaml`:
    ```yaml
    interface-name: en0 # (or active Wi-Fi/Ethernet interface from detect_env.py)
    ```
    This prevents Clash's own proxy server connections from entering the commercial VPN's `utun`. Then use **ProxyBridge** to steer specific apps into Clash's `127.0.0.1:<mixed_port>`.

---

### Scenario 3: Clash + Corporate Intranet VPN (OpenVPN, AnyConnect, EasyConnect/aTrust, FortiClient, WireGuard)
- **Golden Architecture**:
  1. **Clash**: System Proxy Mode (`TUN: false`), **Proxy Guard enabled (`10s` interval)** so connection order between Corporate VPN and Clash never matters.
  2. **OS System Proxy Bypass (`ExceptionsList`)**: Add `*.corp-domain.com, corp-domain.com` + RFC1918 + `100.64.0.0/10` directly to OS system proxy bypass so browsers/IM connect natively via OS `utun` with zero Clash DNS caching lag when VPN connects/disconnects mid-day.
  3. **Three-Way DNS Isolation inside Clash**:
     - Corporate domains (`+.corp.com`) + `geosite:private` + `+.local` / `+.lan` -> `["system"]` (with `direct-nameserver-follow-policy: true`).
     - Mainland China public (`geosite:cn`, `direct-nameserver`) -> **ONLY** `https://223.5.5.5/dns-query` & `https://1.12.12.12/dns-query` (**NEVER `"system"`** — prevents leaking personal domestic browsing logs to Corporate IT DNS and prevents non-local HQ CDN hijacking!).
     - Overseas & AI -> Encrypted proxy tunnel + `https://1.1.1.1/dns-query` / `https://8.8.8.8/dns-query`.
  4. **Full-Tunnel Corporate VPN Contingency**:
     - If Phase 1/4 detects Corporate VPN pushes `0.0.0.0/1` (`redirect-gateway def1` Full-Tunnel), offer either:
       - Adding `pull-filter ignore "redirect-gateway"` + explicit internal `route` lines to `.ovpn` (requires OpenVPN 2.x / **Tunnelblick**; **OpenVPN Connect 3.x** ignores `pull-filter`), OR
       - Setting `interface-name: <physical_nic>` in Clash `Merge.yaml` while relying on OS System Proxy Bypass + ProxyBridge `DIRECT` rules for corporate subnets/domains!
  5. **macOS Corporate VPN + `Clash Verge Rev` DNS / `SCDynamicStore` Storm Prevention**:
     - When a corporate VPN client (classically `OpenVPN Connect`, or any VPN client that pushes global DNS into volatile `Setup:/.../DNS`) runs alongside `Clash Verge Rev` (`enable_system_proxy: true`), `sysproxy-rs`'s `State:/Network/Global/IPv4` `SCPreferencesApplyChanges()` hook can enter a ~1–2s loop (`unset system dns successfully`, `MacLifeCycle NET_IFACE`, `airportd`/`WiFiAgent` 10–30% CPU) even when `enable_proxy_guard: false`.
     - **Tier 1 (Preferred — Keep Fine-Grained System Proxy)**: Disable global DNS mutation on the VPN client (for OpenVPN, use an OpenVPN 2.x client such as **Tunnelblick**, **Viscosity**, or **Homebrew `openvpn` CLI** with `pull-filter ignore "dhcp-option DNS"` + `useDNS = 0`) and route corporate domains via native macOS `/etc/resolver/<corp-domain>` (`nameserver <vpn_dns>`).
     - **Tier 2 (Degraded Last-Resort Fallbacks — Require Explicit User Consent)**: Only when enterprise policy locks down the VPN client and prevents disabling DNS push, present the trade-offs and obtain explicit user approval before switching to either static macOS Wi-Fi proxy (`enable_system_proxy: false` in Clash) or global Clash TUN (`enable_tun_mode: true` with `tun.route-exclude-address` covering all corporate subnets).
  6. **Antigravity (`agy`) Coexistence**:
     - Antigravity **`v2.39.0+`** natively respects macOS/Windows System Proxy (`TUN: false`), so **no ProxyBridge is needed**. If `detect_env.py` reports an older Antigravity version (`< 2.39.0`), prompt the user to update Antigravity. If ProxyBridge was previously installed solely for AGY, advise disabling its macOS Network Extension to eliminate continuous background CPU/battery drain.

---

## 2. Mainland China Geographic Corridors & ISP Matrix

| Corridor | Representative Cities/Provinces | Optimal Low-Latency Pool (`SH_OPTIMAL_ASIA` replacement) | Regional Notes |
| :--- | :--- | :--- | :--- |
| **`east` (华东走廊)** | 上海、江苏、浙江、安徽 | `JP / HK / TW / SG / KR` | 上海为中日/跨太平洋海缆核心登陆站，**日本（JP）与台湾（TW）延迟常与香港持平甚至更优**，且日/台无 AI 封锁。 |
| **`south` (华南走廊)** | 广州、深圳、珠三角、福建、广西、海南 | `HK / TW / SG / JP` | 毗邻深港陆缆与厦金/海峡光缆，**香港（10~35ms）与新加坡极快**；日常浏览优先港新，AI 走美/新/台。 |
| **`north` (华北/东北走廊)** | 北京、天津、山东、河北、东三省 | `JP / KR / HK / SG` | 邻近青岛/威海日韩海缆，**日本与韩国专线延迟往往显著低于绕行华南的香港节点**。 |
| **`inland` (内陆走廊)** | 成都、重庆、武汉、西安、长沙、郑州 | `HK / SG / JP / TW` (严格优先 `IEPL/IPLC/专线`) | 内陆直连海外国际出口跳数多、晚高峰易丢包，排序权重必须强优先带国内 BGP 入口的 `IEPL/IPLC/专线`。 |

### ISP Specifics
- **China Mobile (中国移动, IPv6 `2409::/32`)**: Strong native IPv6 coverage (`V6` 1x nodes often ultra-fast), aggressive SNI inspection on plain HTTP/unencrypted DNS -> **must** use pure-IP HTTPS DoH (`223.5.5.5`, `1.12.12.12`) and `https://cp.cloudflare.com/generate_204`.
- **China Telecom (中国电信, IPv6 `240e::/32`)**: Standard 163 backbone congests heavily at night; prioritize `CN2 / GIA / IEPL / IPLC / 专线` over `直连`.
- **China Unicom (中国联通, IPv6 `2408::/32`)**: `9929 / CUVIP / IEPL` perform best, especially toward Japan, Korea, and US West Coast.

---

## 3. Supported Clash-Family Client Paths

| Client | macOS Config Directory | Windows Config Directory | Linux Config Directory | Global Persistent Override Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **Clash Verge Rev** | `~/Library/Application Support/io.github.clash-verge-rev.clash-verge-rev/` | `%APPDATA%\io.github.clash-verge-rev.clash-verge-rev\` | `~/.local/share/io.github.clash-verge-rev.clash-verge-rev/` | `profiles/Merge.yaml` + `profiles/Script.js` + `verge.yaml` |
| **Mihomo Party** | `~/Library/Application Support/mihomo-party/` | `%APPDATA%\mihomo-party\` | `~/.config/mihomo-party/` | `override/` JS & YAML overrides enabled in `override.yaml` |
| **Sparkle** | `~/Library/Application Support/sparkle/` | `%APPDATA%\sparkle\` | `~/.config/sparkle/` | `override/` JS & YAML overrides |
| **FlClash** | `~/Library/Application Support/com.follow.clash/` | `%APPDATA%\com.follow.clash\` | `~/.local/share/com.follow.clash/` | Script override in app config |
| **Clash Nyanpasu** | `~/Library/Application Support/clash-nyanpasu/` | `%APPDATA%\clash-nyanpasu\` | `~/.local/share/clash-nyanpasu/` | Global Merge / JavaScript Chain |
| **Stash** *(macOS/iOS)* | `~/Library/Application Support/ws.stash.app.mac/` | N/A | N/A | Static `.stoverride` YAML (no JS `main()` runtime) |

> **Compatibility Baseline**: Templates target **Mihomo (Clash.Meta) `v1.18+`** (verified on `v1.19.35` / `Clash Verge Rev v2.6.0`, including `SAFE_PATHS` for `v1.19.9+` and `override.ip-version` enum `dual | ipv4 | ipv6 | ipv4-prefer | ipv6-prefer`). Legacy EOL Clash Premium cores are not supported. Shadowrocket exports maintain full **`v2.2.20+`** backward compatibility by avoiding `DOMAIN-WILDCARD` and Mihomo-only keys.
