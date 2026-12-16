# iOS Shadowrocket (小火箭) Companion Export Guide

When a user has completed Clash/Mihomo optimization on desktop and wants to bring their **4-Gate Anti-"送中" AI Whitelist**, **Mainland China corridor routing**, **encrypted pure-IP DoH**, and **optional dual-subscription failover** to their iPhone/iPad running **Shadowrocket**, generate a tailored `.conf` file using `scripts/generate_shadowrocket_conf.py`.

## Key iOS Shadowrocket Architecture Notes

1. **iOS 50MB NetworkExtension RAM Ceiling (Jetsam Safety)**:
   - Never use multi-megabyte `ChinaMax_Domain.list` (~1.5MB) or full `Advertising.list` inside Shadowrocket, or iOS will randomly OOM-kill the VPN tunnel in the background.
   - The bundled generator strictly uses compact lists via the Mainland-friendly `testingcf.jsdelivr.net` mirror: `China/China_Domain.list` (`DOMAIN-SET`, ~51KB) + `China/China.list` (`RULE-SET`, ~2KB) + native `GEOIP,CN,DIRECT` + `AdvertisingLite.list` (~12KB).
2. **`DOMAIN-SET` vs. `RULE-SET`**:
   - Files ending in `_Domain.list` (dot-prefixed bare domains) MUST use `DOMAIN-SET,<url>,POLICY`; standard rule lists (`DOMAIN-SUFFIX,...`) use `RULE-SET,<url>,POLICY`.
3. **ICU Regex (`NSRegularExpression`) & Zero-Comma Constraint**:
   - Shadowrocket uses `policy-regex-filter=` with no separate `exclude-filter=`; high-multiplier (`>=4x`) and pseudo-info nodes are excluded via ICU negative lookahead `(?!...)`.
   - Because Shadowrocket separates group parameters with commas `,`, regex patterns inside `policy-regex-filter=` must **never contain literal commas**.
4. **Dual-Subscription Failover on iOS**:
   - If the user imports 2 subscriptions into Shadowrocket with distinct naming styles (e.g., `|` vs `【...】`, or vendor prefixes), pass `--primary-regex` and `--backup-regex` to build a `🛡️ 自动容灾 = fallback, 🟢 主力亚太自动, 🟡 备用亚太自动` chain plus 1-tap `⚡ 极速混选`.

## Generating the `.conf` File

```bash
python3 <skill_dir>/scripts/generate_shadowrocket_conf.py \
  --corridor east \
  --prefer-ipv6 \
  --exclude-cheap-transit \
  --preferred-region US \
  --preferred-primary-regex "FixedUS-NodePrefix" \
  --fixed-primary-interval 300 \
  --ai-audit-json /path/to/verify_ai_nodes_output.json \
  --primary-regex "\\|" \
  --backup-regex "【亚洲】" \
  --output ~/Desktop/shadowrocket-optimized.conf
```

- `--exclude-cheap-transit` (optional, recommended when subscriptions include ample IEPL/专线/VLESS/V6 lines) excludes public-internet `中转|直连` nodes from daily Asia auto groups to prevent high-loss relays from breaking Telegram / long-lived sockets.
- `--preferred-region US` (optional) places `🇺🇸 美国纯净` first in `💎 纯净节点` so Shadowrocket automatically matches the user's Google account region upon import without manual switching.
- `--preferred-primary-regex` (optional, paired with `--preferred-region`) upgrades the preferred clean country group from `url-test` into a pure-region 2-tier `fallback` chain (`固定主力` -> `备胎池`, never mixing other countries) **and automatically excludes the fixed primary node from `备胎池`, `⚡ 纯净自动极速` (YouTube/Streaming), and `🇺🇸 美国自动`** so only 1 group probes it (reducing background IP/TCP pings by >75% and protecting annual fixed-IP quotas).
- `--fixed-primary-interval 300` (optional, default `300`) sets a relaxed probe interval for the fixed primary `fallback` + `固定主力` group.
- `--prefer-ipv6` (optional) sets `prefer-ipv6 = true` (when `ipv6 = true`), preferring IPv6 for dual-stack servers on 4G/5G/MiFi CGNAT networks (useful when a provider excludes IPv6 from client IP limits while automatically falling back to IPv4 if IPv6 is unavailable or turned off).
- `--block-quic` (optional, off by default) adds `block-quic = all-proxy` to mitigate mobile carrier UDP/HTTP3 throttling.
- **Modern Directives & Backward Compatibility (`Shadowrocket v2.2.20+` through 2026 releases)**: Outputs `proxy-dns-server` (pure-IP domestic DoH) and `always-real-ip` (LAN/captive/QQ/corporate domains), while deliberately avoiding `v2.2.65+`-only `DOMAIN-WILDCARD` and unsupported Mihomo keys (`expected-status` / `hidden`) so both older and latest Shadowrocket builds parse cleanly.
- `📺 视频流媒体` defaults to `⚡ 纯净自动极速` so YouTube stays completely off "送中" relays without burning expensive 3x US traffic packs or fixed-IP quotas.

## iPhone Import Steps (Zero Third-Party Servers)

1. Ensure your subscription URL(s) are already imported on Shadowrocket's **Home (首页)** tab.
2. **AirDrop** the generated `.conf` file from Mac to iPhone (or save it to iCloud Drive -> Files app).
3. Tap the `.conf` file on iPhone -> Share -> **Open in Shadowrocket (拷贝到 Shadowrocket)**.
4. In Shadowrocket's **Config (配置)** tab -> tap the newly imported `.conf` under **Local Files (本地文件)** -> tap **Use Config (使用配置)**.
5. Verify in **Settings (设置) -> Latency Test (延迟测试方法)** that `CONNECT` or `GET` is enabled, and confirm **Global Routing (全局路由)** on the Home tab is set to **Config (配置)**.
