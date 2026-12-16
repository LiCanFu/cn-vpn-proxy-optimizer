# ProxyBridge Integration Guide (Optional — Mode 2B / Legacy Non-Proxy-Aware Apps)

## When ProxyBridge Is Needed vs. Not Needed

> **Important (Antigravity `v2.39.0+` Update):** Modern Antigravity (`v2.39.0+`) natively honors macOS/Windows OS System Proxy without TUN. **Do NOT install ProxyBridge for Antigravity** — its macOS `NETransparentProxyProvider` system extension consumes continuous background CPU/battery (`2%–6%`). If a user has Antigravity `< v2.39.0`, prompt them to **update Antigravity** instead. If they previously installed ProxyBridge solely for AGY, guide them to disable it under **System Settings -> General -> Login Items & Extensions -> Network Extensions** and drag `/Applications/ProxyBridge.app` to Trash.

1. **Needed (Narrow Edge Cases Only)**:
   - **Scenario 2B (App-Level Multi-Proxy Split)**: Browser uses Clash (`7897`), while a specific desktop app must route directly to a secondary outbound client's local SOCKS5 port (e.g. `12450`).
   - **Legacy / Non-Proxy-Aware Apps in Scenario 3 (`TUN: false`)**: Desktop/CLI binaries that ignore both OS System Proxy and `HTTP_PROXY`/`HTTPS_PROXY` and lack an in-app SOCKS5 setting.
2. **NOT Needed**:
   - **Antigravity (`agy`) `v2.39.0+` in Scenario 1 or Scenario 3**: Works natively via OS System Proxy with zero extra overhead.
   - **Scenario 1 with Clash TUN Mode enabled**: Clash TUN already captures all processes system-wide. Disable ProxyBridge to avoid double interception.

---

## Importable `.pbprofile` Template (`agy-clash.pbprofile`)

Replace `7897` with the detected Clash `mixed-port`, and append any corporate domains (e.g. `;*.corp-example.com;*.internal.corp`) to Rule #1 `targetHosts`:

```json
{
  "name": "clash-agy",
  "trafficLoggingEnabled": true,
  "closeToMenuBar": true,
  "runAtStartup": true,
  "dnsEnabled": true,
  "defaultProxyId": "11111111-1111-4111-8111-000000007897",
  "proxyConfigs": [
    {
      "id": "11111111-1111-4111-8111-000000007897",
      "name": "clash",
      "type": "socks5",
      "host": "127.0.0.1",
      "port": 7897,
      "sendDomain": true
    }
  ],
  "proxyRules": [
    {
      "localId": "33333333-3333-4333-8333-000000000001",
      "name": "Bypass Local, LAN & Corporate Intranet",
      "processNames": "*",
      "targetHosts": "127.0.0.0-127.255.255.255;::1;localhost;10.0.0.0-10.255.255.255;172.16.0.0-172.31.255.255;192.168.0.0-192.168.255.255;100.64.0.0-100.127.255.255;fe80:*",
      "targetPorts": "*",
      "protocol": "BOTH",
      "action": "DIRECT",
      "enabled": true
    },
    {
      "localId": "33333333-3333-4333-8333-000000000002",
      "name": "Antigravity App",
      "processNames": "/Applications/Antigravity.app/*;com.google.antigravity*;language_server*;agy-desktop-*",
      "targetHosts": "*",
      "targetPorts": "*",
      "protocol": "BOTH",
      "action": "DEFAULT",
      "enabled": true
    },
    {
      "localId": "33333333-3333-4333-8333-000000000003",
      "name": "Antigravity IDE",
      "processNames": "/Applications/Antigravity IDE.app/*;com.google.antigravity-ide*",
      "targetHosts": "*",
      "targetPorts": "*",
      "protocol": "BOTH",
      "action": "DEFAULT",
      "enabled": true
    }
  ]
}
```

## Key ProxyBridge Audit Points

- **`sendDomain: true`** is mandatory so Clash receives the original hostname (`cloudcode-pa.googleapis.com`, `api.anthropic.com`, or internal GitLab domain) rather than a locally resolved/polluted IP.
- **`protocol: "BOTH"`** on Rule #1 (`Bypass Local, LAN & Corporate Intranet`) ensures both TCP and UDP local/intranet traffic bypass cleanly.
- Include `100.64.0.0-100.127.255.255` (CGNAT / Tailscale / ZeroTrust VPN virtual range) in `targetHosts` alongside RFC1918 ranges.
