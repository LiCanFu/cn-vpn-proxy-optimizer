#!/usr/bin/env python3
"""
Zero-dependency environment detector for cn-vpn-proxy-optimizer.
Safely inspects OS, NICs, IPv6/ISP hints, Clash-family clients, Corporate VPNs,
AI IDEs (Antigravity/Claude/Cursor), and ProxyBridge/Proxifier without leaking secrets.
"""

import argparse
import glob
import json
import os
import platform
import plistlib
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


def run_cmd(cmd, timeout=4):
    try:
        res = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, shell=isinstance(cmd, str)
        )
        return res.stdout.strip()
    except Exception:
        return ""


def detect_network_macos():
    info = {
        "default_interfaces": [],
        "has_global_ipv6": False,
        "ipv6_prefixes": [],
        "ipv6_isp_hint": "unknown",
        "system_dns": [],
        "system_proxy": {},
        "vpn_tunnels": [],
    }
    rt = run_cmd(["netstat", "-rn", "-f", "inet"])
    for line in rt.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[0] == "default":
            info["default_interfaces"].append({"gateway": parts[1], "interface": parts[3]})

    # Check global IPv6 addresses
    ifc = run_cmd(["ifconfig"])
    v6s = re.findall(r"inet6\s+([23][0-9a-fA-F:]+)", ifc)
    prefixes = sorted({addr[:9] for addr in v6s})
    info["ipv6_prefixes"] = prefixes
    info["has_global_ipv6"] = len(v6s) > 0
    for addr in v6s:
        if addr.startswith("2409:"):
            info["ipv6_isp_hint"] = "China Mobile (CMCC)"
            break
        if addr.startswith("240e:"):
            info["ipv6_isp_hint"] = "China Telecom (CT)"
            break
        if addr.startswith("2408:"):
            info["ipv6_isp_hint"] = "China Unicom (CU)"
            break

    # System DNS
    dns_out = run_cmd(["scutil", "--dns"])
    m = re.findall(r"nameserver\[\d+\]\s*:\s*([^\s]+)", dns_out)
    info["system_dns"] = list(dict.fromkeys(m))[:6]

    # System Proxy
    prx = run_cmd(["scutil", "--proxy"])
    for k in ("HTTPEnable", "HTTPPort", "HTTPProxy", "SOCKSEnable", "SOCKSPort"):
        mk = re.search(rf"\b{k}\s*:\s*([^\n]+)", prx)
        if mk:
            info["system_proxy"][k] = mk.group(1).strip()

    # Check active utun routes & Split vs Full tunnel
    utun_routes = [l for l in rt.splitlines() if "utun" in l]
    if utun_routes:
        tunnels = {}
        for l in utun_routes:
            parts = l.split()
            if len(parts) >= 4:
                ut = parts[-1] if parts[-1].startswith("utun") else next((p for p in parts if p.startswith("utun")), "utun?")
                tunnels.setdefault(ut, {"route_count": 0, "hijacks_default": False, "sample_Subnets": []})
                tunnels[ut]["route_count"] += 1
                if parts[0] in ("default", "0/1", "0.0.0.0/1", "128.0/1", "128.0.0.0/1"):
                    tunnels[ut]["hijacks_default"] = True
                elif len(tunnels[ut]["sample_Subnets"]) < 8:
                    tunnels[ut]["sample_Subnets"].append(parts[0])
        for ut, meta in tunnels.items():
            # Probe whether public IP 223.5.5.5 routes over utun or physical NIC
            r223 = run_cmd(["route", "-n", "get", "223.5.5.5"])
            m_if = re.search(r"interface:\s*(\S+)", r223)
            pub_if = m_if.group(1) if m_if else ""
            mode = "full-tunnel" if (meta["hijacks_default"] or pub_if == ut) else "split-tunnel"
            info["vpn_tunnels"].append({
                "interface": ut,
                "mode": mode,
                "public_traffic_interface": pub_if,
                "route_count": meta["route_count"],
                "sample_subnets": meta["sample_Subnets"],
            })

    # macOS multi-VPN + Clash Verge Rev SCDynamicStore / DNS rewrite storm diagnostics (read-only)
    coex = {
        "scdynamicstore_storm_suspected": False,
        "scdynamicstore_storm_signals": [],
        "preferences_plist_mtime_age_sec": None,
        "ovpn_maclifecycle_recent_hits": 0,
        "clash_unset_dns_recent_hits": 0,
        "wifi_daemon_cpu_pct": {"airportd": 0.0, "WiFiAgent": 0.0},
        "etc_resolver_domains": [],
        "tunnelblick_configs": [],
        "duplicate_subnet_interfaces": [],
    }
    now_ts = time.time()
    plist_path = Path("/Library/Preferences/SystemConfiguration/preferences.plist")
    if plist_path.exists():
        try:
            coex["preferences_plist_mtime_age_sec"] = round(max(0.0, now_ts - plist_path.stat().st_mtime), 1)
        except Exception:
            pass

    ovpn_log = Path.home() / "Library/Application Support/OpenVPN Connect/log/ovpn.log"
    if ovpn_log.exists():
        try:
            if (now_ts - ovpn_log.stat().st_mtime) <= 180.0:
                with ovpn_log.open("rb") as f:
                    f.seek(0, os.SEEK_END)
                    size = f.tell()
                    f.seek(max(0, size - 8192))
                    tail_lines = f.read().decode("utf-8", errors="ignore").splitlines()[-30:]
                coex["ovpn_maclifecycle_recent_hits"] = sum(
                    1 for ln in tail_lines if "MacLifeCycle NET_IFACE" in ln
                )
        except Exception:
            pass

    clash_latest_log = (
        Path.home()
        / "Library/Application Support/io.github.clash-verge-rev.clash-verge-rev/logs/latest.log"
    )
    if clash_latest_log.exists():
        try:
            log_age = now_ts - clash_latest_log.stat().st_mtime
            if log_age <= 180.0:
                with clash_latest_log.open("rb") as f:
                    f.seek(0, os.SEEK_END)
                    size = f.tell()
                    f.seek(max(0, size - 16384))
                    tail_lines = f.read().decode("utf-8", errors="ignore").splitlines()[-80:]
                now_dt = datetime.now()
                hits = 0
                for ln in tail_lines:
                    if "unset system dns successfully" not in ln:
                        continue
                    m_ts = re.match(r"^\[(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})", ln)
                    if m_ts:
                        try:
                            dt = datetime.strptime(m_ts.group(1), "%Y-%m-%d %H:%M:%S")
                            if abs((now_dt - dt).total_seconds()) <= 120.0:
                                hits += 1
                        except Exception:
                            pass
                    elif log_age <= 120.0:
                        hits += 1
                coex["clash_unset_dns_recent_hits"] = hits
        except Exception:
            pass

    ps_out = run_cmd(["ps", "-eo", "pcpu,comm"])
    for ln in ps_out.splitlines():
        parts = ln.strip().split(None, 1)
        if len(parts) != 2:
            continue
        try:
            cpu_val = float(parts[0])
        except ValueError:
            continue
        comm = parts[1]
        if comm.endswith("/airportd") or comm == "airportd":
            coex["wifi_daemon_cpu_pct"]["airportd"] = round(
                coex["wifi_daemon_cpu_pct"]["airportd"] + cpu_val, 1
            )
        elif comm.endswith("/WiFiAgent") or comm == "WiFiAgent":
            coex["wifi_daemon_cpu_pct"]["WiFiAgent"] = round(
                coex["wifi_daemon_cpu_pct"]["WiFiAgent"] + cpu_val, 1
            )

    resolver_dir = Path("/etc/resolver")
    if resolver_dir.exists() and resolver_dir.is_dir():
        try:
            coex["etc_resolver_domains"] = sorted(
                p.name for p in resolver_dir.iterdir() if p.is_file() and not p.name.startswith(".")
            )
        except Exception:
            pass

    tb_dir = Path.home() / "Library/Application Support/Tunnelblick/Configurations"
    if tb_dir.exists() and tb_dir.is_dir():
        tb_prefs = {}
        tb_plist = Path.home() / "Library/Preferences/net.tunnelblick.tunnelblick.plist"
        if tb_plist.exists():
            try:
                tb_prefs = plistlib.loads(tb_plist.read_bytes())
            except Exception:
                tb_prefs = {}
        try:
            for tblk in sorted(tb_dir.glob("*.tblk")):
                ovpn_cfg = tblk / "Contents/Resources/config.ovpn"
                ignore_dns = False
                has_comp_lzo = False
                if ovpn_cfg.exists():
                    try:
                        cfg_txt = ovpn_cfg.read_text(encoding="utf-8", errors="ignore")
                        ignore_dns = bool(
                            re.search(
                                r'^\s*pull-filter\s+ignore\s+["\']?dhcp-option\s+DNS["\']?',
                                cfg_txt,
                                flags=re.M | re.I,
                            )
                        )
                        has_comp_lzo = bool(re.search(r"^\s*comp-lzo\b", cfg_txt, flags=re.M | re.I))
                    except Exception:
                        pass
                use_dns_val = tb_prefs.get(f"{tblk.stem}useDNS")
                coex["tunnelblick_configs"].append({
                    "name": tblk.stem,
                    "ignore_dhcp_dns_directive": ignore_dns,
                    "use_dns_pref": use_dns_val if isinstance(use_dns_val, int) else None,
                    "deprecated_comp_lzo": has_comp_lzo,
                })
        except Exception:
            pass

    # Detect multiple active en* interfaces sharing the same /24 subnet
    subnet_map = {}
    cur_if = None
    for line in ifc.splitlines():
        m_if = re.match(r"^(en\d+):", line)
        if m_if:
            cur_if = m_if.group(1)
        elif cur_if:
            m_ip = re.search(r"\binet\s+(\d+\.\d+\.\d+)\.(\d+)\b", line)
            if m_ip:
                prefix = f"{m_ip.group(1)}.0/24"
                subnet_map.setdefault(prefix, []).append(f"{cur_if}:{m_ip.group(1)}.{m_ip.group(2)}")
    for prefix, members in subnet_map.items():
        if len(members) > 1:
            coex["duplicate_subnet_interfaces"].append({"subnet": prefix, "interfaces": members})

    signals = []
    plist_fresh = (
        coex["preferences_plist_mtime_age_sec"] is not None
        and coex["preferences_plist_mtime_age_sec"] <= 10.0
    )
    if plist_fresh:
        signals.append("preferences_plist_fresh_write")
    if coex["ovpn_maclifecycle_recent_hits"] >= 10:
        signals.append("ovpn_maclifecycle_spam")
    if coex["clash_unset_dns_recent_hits"] >= 5:
        signals.append("clash_unset_dns_spam")
    wifi_cpu_sum = (
        coex["wifi_daemon_cpu_pct"]["airportd"] + coex["wifi_daemon_cpu_pct"]["WiFiAgent"]
    )
    if info["vpn_tunnels"] and wifi_cpu_sum >= 15.0:
        signals.append("wifi_daemon_high_cpu")

    if (
        (
            plist_fresh
            and (
                "ovpn_maclifecycle_spam" in signals
                or "clash_unset_dns_spam" in signals
                or "wifi_daemon_high_cpu" in signals
            )
        )
        or coex["clash_unset_dns_recent_hits"] >= 10
    ):
        coex["scdynamicstore_storm_suspected"] = True
    coex["scdynamicstore_storm_signals"] = signals
    info["macos_coexistence_diagnostics"] = coex
    return info


def detect_network_generic():
    info = {"has_global_ipv6": False, "ipv6_isp_hint": "unknown"}
    sysname = platform.system()
    out = run_cmd("ip -6 addr" if sysname == "Linux" else "ipconfig")
    v6s = re.findall(r"\b(240[89e]:[0-9a-fA-F:]+)", out)
    if v6s:
        info["has_global_ipv6"] = True
        if v6s[0].startswith("2409:"):
            info["ipv6_isp_hint"] = "China Mobile (CMCC)"
        elif v6s[0].startswith("240e:"):
            info["ipv6_isp_hint"] = "China Telecom (CT)"
        elif v6s[0].startswith("2408:"):
            info["ipv6_isp_hint"] = "China Unicom (CU)"
    return info


def summarize_profile_text(yaml_path):
    """Lightweight regex-based summary without requiring PyYAML or exposing secrets."""
    try:
        txt = Path(yaml_path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    names = re.findall(r'-\s*\{[^}]*?\bname:\s*["\']?([^"\',}\n]+)', txt)
    if not names:
        names = re.findall(r'^\s*-\s*name:\s*["\']?([^"\'\n]+)', txt, flags=re.M)
    # Filter out group names if proxy-groups section is matched
    proxies_block = txt.split("proxy-groups:")[0] if "proxy-groups:" in txt else txt
    pnames = re.findall(r'-\s*\{[^}]*?\bname:\s*["\']?([^"\',}\n]+)', proxies_block)
    if not pnames:
        pnames = re.findall(r'^\s*-\s*name:\s*["\']?([^"\'\n]+)', proxies_block, flags=re.M)
    pnames = [n.strip() for n in pnames if n.strip()]

    info_re = re.compile(r"剩余|流量|到期|重置|官网|建议|套餐|Traffic|Expire|Reset", re.I)
    high_re = re.compile(r"([4-9]|[1-9]\d+)\s*[xX倍]", re.I)
    regions = {
        "HK": len([n for n in pnames if re.search(r"香港|🇭🇰|\bHK\b", n, re.I)]),
        "JP": len([n for n in pnames if re.search(r"日本|🇯🇵|\bJP\b", n, re.I)]),
        "TW": len([n for n in pnames if re.search(r"台湾|🇹🇼|\bTW\b", n, re.I)]),
        "SG": len([n for n in pnames if re.search(r"新加坡|🇸🇬|狮城|\bSG\b", n, re.I)]),
        "US": len([n for n in pnames if re.search(r"美国|🇺🇸|\bUS\b", n, re.I)]),
        "KR": len([n for n in pnames if re.search(r"韩国|🇰🇷|\bKR\b", n, re.I)]),
    }
    return {
        "file": os.path.basename(yaml_path),
        "total_entries": len(pnames),
        "info_pseudo_nodes": len([n for n in pnames if info_re.search(n)]),
        "high_multiplier_nodes": len([n for n in pnames if high_re.search(n)]),
        "regions": regions,
    }


def detect_clash_clients():
    home = Path.home()
    sysname = platform.system()
    if sysname == "Darwin":
        base = home / "Library" / "Application Support"
        candidates = [
            ("Clash Verge Rev", base / "io.github.clash-verge-rev.clash-verge-rev"),
            ("Mihomo Party", base / "mihomo-party"),
            ("Sparkle", base / "sparkle"),
            ("FlClash", base / "com.follow.clash"),
            ("Clash Nyanpasu", base / "clash-nyanpasu"),
            ("Stash", base / "ws.stash.app.mac"),
        ]
    elif sysname == "Windows":
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        candidates = [
            ("Clash Verge Rev", appdata / "io.github.clash-verge-rev.clash-verge-rev"),
            ("Mihomo Party", appdata / "mihomo-party"),
            ("Sparkle", appdata / "sparkle"),
            ("FlClash", appdata / "com.follow.clash"),
            ("Clash Nyanpasu", appdata / "clash-nyanpasu"),
        ]
    else:
        candidates = [
            ("Clash Verge Rev", home / ".local/share/io.github.clash-verge-rev.clash-verge-rev"),
            ("Mihomo Party", home / ".config/mihomo-party"),
            ("FlClash", home / ".local/share/com.follow.clash"),
        ]

    found = []
    for name, path in candidates:
        if path.exists():
            item = {"client": name, "config_dir": str(path), "settings": {}, "subscriptions": []}
            verge_f = path / "verge.yaml"
            cfg_f = path / "config.yaml"
            if verge_f.exists():
                vt = verge_f.read_text(encoding="utf-8", errors="ignore")
                for key in (
                    "enable_tun_mode",
                    "enable_system_proxy",
                    "enable_proxy_guard",
                    "proxy_guard_duration",
                    "enable_dns_settings",
                    "verge_mixed_port",
                    "default_latency_test",
                ):
                    m = re.search(rf"^{key}:\s*(.*)$", vt, flags=re.M)
                    if m:
                        item["settings"][key] = m.group(1).strip()
            if cfg_f.exists():
                ct = cfg_f.read_text(encoding="utf-8", errors="ignore")
                for key in ("mixed-port", "ipv6", "mode", "unified-delay"):
                    m = re.search(rf"^{key}:\s*(.*)$", ct, flags=re.M)
                    if m:
                        item["settings"][key] = m.group(1).strip()
            prof_dir = path / "profiles"
            if prof_dir.exists():
                for yf in sorted(prof_dir.glob("*.yaml")):
                    if yf.name == "Merge.yaml" or yf.stat().st_size < 1500:
                        continue
                    s = summarize_profile_text(yf)
                    if s and s["total_entries"] > 0:
                        item["subscriptions"].append(s)
            found.append(item)
    return found


def _version_tuple(ver_str):
    nums = [int(x) for x in re.findall(r"\d+", ver_str or "")]
    return tuple(nums[:3]) if nums else ()


def detect_apps_and_proxybridge():
    result = {
        "installed_clash_apps": [],
        "package_managers": [],
        "corporate_vpn_apps": [],
        "ai_and_dev_apps": [],
        "antigravity_version": None,
        "antigravity_native_sysproxy": None,
        "per_app_proxy_tools": [],
        "proxybridge_config": None,
    }
    sysname = platform.system()
    if sysname == "Darwin":
        if Path("/opt/homebrew/bin/brew").exists() or Path("/usr/local/bin/brew").exists():
            result["package_managers"].append("homebrew")
        apps = [p.name for p in Path("/Applications").glob("*") if p.exists()]
        clash_kw = ("clash", "mihomo", "sparkle", "stash", "nyanpasu")
        vpn_kw = ("openvpn", "tunnelblick", "viscosity", "wireguard", "cisco", "anyconnect", "secure client", "forti", "globalprotect", "easyconnect", "atrust", "tailscale", "zerotier", "secoclient", "zscaler", "lark", "dingtalk")
        ai_kw = ("antigravity", "claude", "cursor", "windsurf", "codex")
        pb_kw = ("proxybridge", "proxifier")
        for a in sorted(apps):
            al = a.lower()
            if any(k in al for k in clash_kw):
                result["installed_clash_apps"].append(a)
            if any(k in al for k in vpn_kw):
                result["corporate_vpn_apps"].append(a)
            if any(k in al for k in ai_kw):
                result["ai_and_dev_apps"].append(a)
            if any(k in al for k in pb_kw):
                result["per_app_proxy_tools"].append(a)

        agy_plist = Path("/Applications/Antigravity.app/Contents/Info.plist")
        if agy_plist.exists():
            try:
                ver = plistlib.loads(agy_plist.read_bytes()).get("CFBundleShortVersionString")
                if ver:
                    result["antigravity_version"] = str(ver)
                    result["antigravity_native_sysproxy"] = _version_tuple(str(ver)) >= (2, 39, 0)
            except Exception:
                pass

        pb_plist = Path.home() / "Library/Containers/com.interceptsuite.ProxyBridge/Data/Library/Preferences/com.interceptsuite.ProxyBridge.plist"
        if pb_plist.exists():
            try:
                d = plistlib.loads(pb_plist.read_bytes())
                raw_cfg = d.get("proxyConfigs", b"[]")
                cfgs = json.loads(raw_cfg.decode("utf-8")) if isinstance(raw_cfg, bytes) else []
                rules = d.get("proxyRules", [])
                result["proxybridge_config"] = {
                    "active_profile": d.get("activeProfile"),
                    "proxies": cfgs,
                    "rule_names": [r.get("name") for r in rules if isinstance(r, dict)],
                }
            except Exception as e:
                result["proxybridge_config"] = {"error": str(e)}
    elif sysname == "Windows":
        if run_cmd("where winget"):
            result["package_managers"].append("winget")
    return result


def main():
    parser = argparse.ArgumentParser(description="Detect the local proxy and VPN environment and print a JSON report.")
    parser.parse_args()
    sysname = platform.system()
    report = {
        "os": {
            "system": sysname,
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "network": detect_network_macos() if sysname == "Darwin" else detect_network_generic(),
        "clash_clients": detect_clash_clients(),
        "apps": detect_apps_and_proxybridge(),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
