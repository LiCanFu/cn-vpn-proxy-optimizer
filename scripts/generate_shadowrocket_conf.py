#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-dependency iOS Shadowrocket (.conf) Config Generator for cn-vpn-proxy-optimizer.
Converts Mainland China corridor optimization, encrypted pure-IP DoH,
4-Gate Anti-"送中" Clean Node verification results (from verify_ai_nodes.py),
Google Core Ecosystem anti-region-drift routing (💎 纯净节点),
YouTube clean-fast streaming (📺 视频流媒体 -> ⚡ 纯净自动极速),
optional multi-subscription failover regexes, and optional corporate domain bypass
into a lightweight, iOS 50MB-Jetsam-safe Shadowrocket .conf file (ready for AirDrop).
"""

import argparse
import json
import os
import re

CORRIDOR_REGEX = {
    "east": "香港|日本|台湾|新加坡|韩国|🇭🇰|🇯🇵|🇹🇼|🇸🇬|🇰🇷",
    "south": "香港|台湾|新加坡|🇭🇰|🇹🇼|🇸🇬",
    "north": "日本|韩国|香港|新加坡|🇯🇵|🇰🇷|🇭🇰|🇸🇬",
    "inland": "香港|新加坡|日本|台湾|🇭🇰|🇸🇬|🇯🇵|🇹🇼",
}

COUNTRY_META = {
    "SG": ("🇸🇬 新加坡", "新加坡|🇸🇬|狮城|Singapore"),
    "JP": ("🇯🇵 日本", "日本|🇯🇵|Japan"),
    "KR": ("🇰🇷 韩国", "韩国|🇰🇷|首尔|Korea"),
    "TW": ("🇹🇼 台湾", "台湾|🇹🇼|Taiwan"),
    "US": ("🇺🇸 美国", "美国|🇺🇸|美区|United States"),
    "GB": ("🇬🇧 英国", "英国|🇬🇧|United Kingdom"),
    "DE": ("🇩🇪 德国", "德国|🇩🇪|Germany"),
}

HIGH_MULT_EXCL = r"([4-9]|[1-9]\d+)\s*[xX倍]"
INFO_EXCL = r"剩余|流量|到期|重置|官网|套餐|过期|有效|网址|客服|通知|群组|频道|订阅|更新|测试|test"
RULE_CDN = "https://testingcf.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket"


def icu_escape_no_comma(text):
    """Escape regex metacharacters for iOS NSRegularExpression (ICU) without introducing commas."""
    return re.sub(r"([.\\+*?()|\[\]{}^$])", r"\\\1", text)


def assert_no_comma(pattern, label):
    if "," in pattern:
        raise ValueError(f"Shadowrocket policy-regex-filter for {label} must not contain commas: {pattern}")
    return pattern


def load_audit_whitelists(audit_json_path, exclude_primary_regex=""):
    """Load 4-gate verified clean nodes from verify_ai_nodes.py JSON output."""
    if not audit_json_path or not os.path.exists(audit_json_path):
        return None

    with open(audit_json_path, encoding="utf-8") as audit_file:
        data = json.load(audit_file)
    if isinstance(data, dict) and "clean_nodes" in data:
        clean = data["clean_nodes"]
        top2 = data.get("top_2_non_us_countries", [])
    elif isinstance(data, list):
        clean = [r for r in data if r.get("ok")]
        top2 = []
    else:
        return None

    if not clean:
        return None

    high_mult_re = re.compile(HIGH_MULT_EXCL, re.I)
    fixed_primary_re = re.compile(exclude_primary_regex, re.I) if exclude_primary_regex else None
    all_names = []
    auto_names = []
    auto_names_no_fixed = []
    by_country = {}
    by_country_auto = {}
    by_country_auto_no_fixed = {}

    for item in clean:
        raw = item.get("node") or item.get("raw") or ""
        cc = item.get("country") or item.get("exp") or ""
        if not raw:
            continue
        all_names.append(raw)
        is_high = bool(high_mult_re.search(raw))
        is_fixed = bool(fixed_primary_re and fixed_primary_re.search(raw))
        if not is_high:
            auto_names.append(raw)
            if not is_fixed:
                auto_names_no_fixed.append(raw)
        if cc:
            by_country.setdefault(cc, []).append(raw)
            if not is_high:
                by_country_auto.setdefault(cc, []).append(raw)
                if not is_fixed:
                    by_country_auto_no_fixed.setdefault(cc, []).append(raw)

    if not top2:
        ranked = sorted(
            [(cc, min((x.get("openai_delay_ms") or x.get("delay") or 9999) for x in clean if (x.get("country") or x.get("exp")) == cc))
             for cc in by_country if cc != "US"],
            key=lambda kv: kv[1],
        )
        top2 = [kv[0] for kv in ranked[:2]]

    def to_regex(names):
        dedup = list(dict.fromkeys(icu_escape_no_comma(n) for n in names))
        return "(?i)(" + "|".join(dedup) + ")"

    country_regexes = {}
    country_backup_regexes = {}
    for cc in list(dict.fromkeys(top2 + ["US"])):
        pool = by_country_auto.get(cc) or by_country.get(cc)
        if pool:
            country_regexes[cc] = to_regex(pool)
        bak_pool = by_country_auto_no_fixed.get(cc) or [
            n for n in by_country.get(cc, []) if not (fixed_primary_re and fixed_primary_re.search(n))
        ]
        if bak_pool:
            country_backup_regexes[cc] = to_regex(bak_pool)

    pool_auto = auto_names_no_fixed if auto_names_no_fixed else (auto_names if auto_names else all_names)
    return {
        "fixed_countries": [cc for cc, names in by_country.items()
                            if fixed_primary_re and any(fixed_primary_re.search(n) for n in names)],
        "top2": top2,
        "all_regex": to_regex(all_names),
        "auto_regex": to_regex(pool_auto),
        "country_regexes": country_regexes,
        "country_backup_regexes": country_backup_regexes,
        "clean_count": len(all_names),
    }


def generate_conf(
    corridor="east",
    ipv6=True,
    prefer_ipv6=False,
    block_quic=False,
    exclude_high_mult=True,
    exclude_cheap_transit=False,
    preferred_region="",
    preferred_primary_regex="",
    fixed_primary_interval=300,
    primary_sub_regex="",
    backup_sub_regex="",
    company_domains=None,
    audit_data=None,
):
    company_domains = [d.strip().lstrip(".") for d in (company_domains or []) if d.strip()]
    corridor_pat = CORRIDOR_REGEX.get(corridor, CORRIDOR_REGEX["east"])
    base_excl = f"{HIGH_MULT_EXCL}|{INFO_EXCL}" if exclude_high_mult else INFO_EXCL
    daily_excl = f"{base_excl}|中转|直连" if exclude_cheap_transit else base_excl

    all_asia_re = assert_no_comma(f"(?i)^(?!.*({daily_excl})).*({corridor_pat})", "All_Asia")
    hk_re = assert_no_comma(f"(?i)^(?!.*({daily_excl})).*(香港|🇭🇰|Hong Kong)", "HK")
    jp_re = assert_no_comma(f"(?i)^(?!.*({daily_excl})).*(日本|🇯🇵|Japan)", "JP")
    sg_re = assert_no_comma(f"(?i)^(?!.*({daily_excl})).*(新加坡|🇸🇬|狮城|Singapore)", "SG")
    pref_primary_clean = assert_no_comma(preferred_primary_regex.strip(), "Preferred_Primary") if preferred_primary_regex else ""
    us_non_fixed_excl = f"{base_excl}|{pref_primary_clean}" if pref_primary_clean else base_excl
    us_fallback_re = assert_no_comma(f"(?i)^(?!.*({us_non_fixed_excl})).*(美国|🇺🇸|美区|United States)", "US")

    has_dual_sub = bool(primary_sub_regex and backup_sub_regex)
    if has_dual_sub:
        pri_asia_re = assert_no_comma(
            f"(?i)^(?!.*({daily_excl}))(?=.*({primary_sub_regex})).*({corridor_pat})",
            "Primary_Asia",
        )
        bak_asia_re = assert_no_comma(
            f"(?i)^(?!.*({daily_excl}))(?=.*({backup_sub_regex})).*({corridor_pat})",
            "Backup_Asia",
        )

    if audit_data:
        clean_auto_re = assert_no_comma(audit_data["auto_regex"], "Clean_Auto")
        clean_all_re = assert_no_comma(audit_data["all_regex"], "Clean_All")
        clean_countries = list(audit_data["country_regexes"].keys())
        clean_country_res = audit_data["country_regexes"]
        clean_country_bak_res = audit_data.get("country_backup_regexes", {})
        us_auto_re = clean_country_bak_res.get("US") or clean_country_res.get("US", us_fallback_re)
        clean_comment = f"# 已内置四关反「送中」实测纯净节点白名单（共 {audit_data['clean_count']} 个节点，彻底拦截假地区/送中/丢包节点）"
    else:
        clean_auto_excl = f"{base_excl}|香港|🇭🇰|Hong Kong|中国|CN"
        if pref_primary_clean:
            clean_auto_excl = f"{clean_auto_excl}|{pref_primary_clean}"
        clean_auto_re = assert_no_comma(
            f"(?i)^(?!.*({clean_auto_excl})).*(新加坡|日本|韩国|台湾|美国|🇸🇬|🇯🇵|🇰🇷|🇹🇼|🇺🇸)",
            "Clean_Auto_Default",
        )
        clean_all_re = assert_no_comma(
            f"(?i)^(?!.*({INFO_EXCL}|香港|🇭🇰|Hong Kong|中国|CN)).*(新加坡|日本|韩国|台湾|美国|🇸🇬|🇯🇵|🇰🇷|🇹🇼|🇺🇸)",
            "Clean_All_Default",
        )
        clean_countries = ["SG", "JP", "US"]
        clean_country_res = {"SG": sg_re, "JP": jp_re, "US": us_fallback_re}
        clean_country_bak_res = {"US": us_fallback_re}
        us_auto_re = us_fallback_re
        clean_comment = "# 通用非受限区纯净筛选（建议运行 scripts/verify_ai_nodes.py 传入 --ai-audit-json 锁定实测纯净白名单）"

    proxy_groups = []
    if has_dual_sub:
        proxy_groups.append(
            "🚀 日常出海 = select, 🛡️ 自动容灾, ⚡ 极速混选, 🇭🇰 香港自动, 🇯🇵 日本自动, 🇸🇬 新加坡自动, 🇺🇸 美国自动, DIRECT"
        )
    else:
        proxy_groups.append(
            "🚀 日常出海 = select, ⚡ 自动优选, 🇭🇰 香港自动, 🇯🇵 日本自动, 🇸🇬 新加坡自动, 🇺🇸 美国自动, DIRECT"
        )

    clean_sub_names = ["⚡ 纯净自动极速"]
    clean_sub_defs = [
        f"⚡ 纯净自动极速 = url-test, interval=180, timeout=4, tolerance=50, url=https://ios.chat.openai.com/public-api/mobile/server_status/v1, policy-regex-filter={clean_auto_re}"
    ]
    preferred_group_name = ""
    for cc in clean_countries:
        label = COUNTRY_META.get(cc, (cc, cc))[0]
        gname = f"{label}纯净"
        clean_sub_names.append(gname)
        is_preferred = bool(preferred_region and cc.upper() == preferred_region.upper())
        if is_preferred:
            preferred_group_name = gname
        has_primary = is_preferred and pref_primary_clean and (
            not audit_data or cc in audit_data.get("fixed_countries", [])
        )
        if has_primary and (not audit_data or clean_country_bak_res.get(cc)):
            pri_name = f"{label}固定主力"
            bak_name = f"{label}备胎池"
            pri_re = pref_primary_clean if pref_primary_clean.startswith("(?") else f"(?i){pref_primary_clean}"
            bak_re = clean_country_bak_res.get(cc) or clean_country_res[cc]
            clean_sub_defs.append(
                f"{gname} = fallback, {pri_name}, {bak_name}, interval={fixed_primary_interval}, timeout=4, url=https://ios.chat.openai.com/public-api/mobile/server_status/v1"
            )
            clean_sub_defs.append(
                f"{pri_name} = url-test, interval={fixed_primary_interval}, timeout=4, tolerance=50, url=https://ios.chat.openai.com/public-api/mobile/server_status/v1, policy-regex-filter={pri_re}"
            )
            clean_sub_defs.append(
                f"{bak_name} = url-test, interval=180, timeout=4, tolerance=50, url=https://ios.chat.openai.com/public-api/mobile/server_status/v1, policy-regex-filter={bak_re}"
            )
        else:
            clean_sub_defs.append(
                f"{gname} = url-test, interval={fixed_primary_interval if has_primary else 180}, timeout=4, tolerance=50, url=https://ios.chat.openai.com/public-api/mobile/server_status/v1, policy-regex-filter={clean_country_res[cc]}"
            )

    # Put user's Google-account region first so Shadowrocket defaults to it immediately on import!
    if preferred_group_name and preferred_group_name in clean_sub_names:
        ordered_clean_entries = [preferred_group_name] + [x for x in clean_sub_names if x != preferred_group_name]
    else:
        ordered_clean_entries = clean_sub_names

    proxy_groups.append(
        f"💎 纯净节点 = select, {', '.join(ordered_clean_entries)}, 📋 纯净单节点"
    )
    proxy_groups.append(
        f"📺 视频流媒体 = select, ⚡ 纯净自动极速, {', '.join([x for x in clean_sub_names if x != '⚡ 纯净自动极速'])}, 🚀 日常出海, 🇭🇰 香港自动"
    )
    proxy_groups.append("🛑 广告拦截 = select, REJECT, DIRECT")

    proxy_groups.append("")
    proxy_groups.append("# === 以下为自动测速、主备容灾与纯净单节点池（一般无需手动切换） ===")
    proxy_groups.append(
        f"📋 纯净单节点 = select, policy-regex-filter={clean_all_re}"
    )
    if has_dual_sub:
        proxy_groups.append(
            "🛡️ 自动容灾 = fallback, 🟢 主力亚太自动, 🟡 备用亚太自动, interval=180, timeout=4, url=https://cp.cloudflare.com/generate_204"
        )
        proxy_groups.append(
            f"⚡ 极速混选 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={all_asia_re}"
        )
        proxy_groups.append(
            f"🟢 主力亚太自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={pri_asia_re}"
        )
        proxy_groups.append(
            f"🟡 备用亚太自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={bak_asia_re}"
        )
    else:
        proxy_groups.append(
            f"⚡ 自动优选 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={all_asia_re}"
        )

    proxy_groups.extend(clean_sub_defs)
    proxy_groups.extend(
        [
            f"🇭🇰 香港自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={hk_re}",
            f"🇯🇵 日本自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={jp_re}",
            f"🇸🇬 新加坡自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={sg_re}",
            f"🇺🇸 美国自动 = url-test, interval=300, timeout=4, tolerance=50, url=https://cp.cloudflare.com/generate_204, policy-regex-filter={us_auto_re}",
        ]
    )

    skip_items = [
        "192.168.0.0/16",
        "10.0.0.0/8",
        "172.16.0.0/12",
        "100.64.0.0/10",
        "127.0.0.1",
        "localhost",
        "*.local",
        "captive.apple.com",
        "*.crashlytics.com",
        "seed-sequoia.siri.apple.com",
        "sequoia.apple.com",
    ]
    for d in company_domains:
        skip_items.extend([f"*.{d}", d])

    company_rule_lines = []
    if company_domains:
        company_rule_lines.append("# 0. 企业内网域名直连")
        for d in company_domains:
            company_rule_lines.append(f"DOMAIN-SUFFIX,{d},DIRECT")
        company_rule_lines.append("")

    real_ip_items = [
        "*.lan",
        "*.local",
        "captive.apple.com",
        "localhost.ptlogin2.qq.com",
        "localhost.sec.qq.com",
        "localhost.work.weixin.qq.com",
        "*.msftconnecttest.com",
        "*.msftncsi.com",
    ]
    for d in company_domains:
        real_ip_items.append(f"*.{d}")

    general_extra = []
    if block_quic:
        general_extra.append("block-quic = all-proxy")

    conf_lines = [
        "# ======================================================================",
        "# Shadowrocket (小火箭) 大陆优化配置 — Generated by cn-vpn-proxy-optimizer",
        "# 特性：加密 DoH 防劫持 · 防伪造测速 · 轻量化防 iOS 50MB 内存查杀 · 纯净节点防 Google 账号风控",
        clean_comment,
        "# 使用方法：在 Shadowrocket「配置」页导入本文件并设为使用，首页保持你自己的节点订阅即可",
        "# ======================================================================",
        "",
        "[General]",
        "bypass-system = true",
        f"skip-proxy = {', '.join(skip_items)}",
        "tun-excluded-routes = 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.0.0.0/24, 192.168.0.0/16, 224.0.0.0/4, 255.255.255.255/32",
        "dns-server = https://223.5.5.5/dns-query, https://1.12.12.12/dns-query",
        "proxy-dns-server = https://223.5.5.5/dns-query, https://1.12.12.12/dns-query",
        "fallback-dns-server = 223.5.5.5, 119.29.29.29",
        f"always-real-ip = {', '.join(real_ip_items)}",
        f"ipv6 = {'true' if ipv6 else 'false'}",
        f"prefer-ipv6 = {'true' if (ipv6 and prefer_ipv6) else 'false'}",
        "private-ip-answer = true",
        "dns-direct-system = false",
        "dns-direct-fallback-proxy = true",
        "icmp-auto-reply = true",
        "always-reject-url-rewrite = false",
        "udp-policy-not-supported-behaviour = REJECT",
        *general_extra,
        "",
        "[Proxy Group]",
        *proxy_groups,
        "",
        "[Rule]",
        *company_rule_lines,
        "# 1. 局域网与系统基础服务直连",
        f"RULE-SET,{RULE_CDN}/Lan/Lan.list,DIRECT",
        "DOMAIN,captive.apple.com,DIRECT",
        "DOMAIN-SUFFIX,push.apple.com,DIRECT",
        "DOMAIN,testingcf.jsdelivr.net,DIRECT",
        "",
        "# 2. 国内 AI 与常用国内下载 CDN 直连",
        "DOMAIN-SUFFIX,deepseek.com,DIRECT",
        "DOMAIN-SUFFIX,moonshot.cn,DIRECT",
        "DOMAIN-SUFFIX,kimi.com,DIRECT",
        "DOMAIN-SUFFIX,doubao.com,DIRECT",
        "DOMAIN-SUFFIX,coze.cn,DIRECT",
        "DOMAIN-SUFFIX,qwen.ai,DIRECT",
        "DOMAIN-SUFFIX,tongyi.aliyun.com,DIRECT",
        "DOMAIN-SUFFIX,bigmodel.cn,DIRECT",
        "DOMAIN-SUFFIX,zhipuai.cn,DIRECT",
        "DOMAIN-SUFFIX,minimax.chat,DIRECT",
        "DOMAIN-SUFFIX,minimaxi.com,DIRECT",
        "DOMAIN-SUFFIX,siliconflow.cn,DIRECT",
        "DOMAIN-SUFFIX,volces.com,DIRECT",
        "DOMAIN,cn.bing.com,DIRECT",
        "DOMAIN-SUFFIX,bilivideo.com,DIRECT",
        "DOMAIN-SUFFIX,bilivideo.cn,DIRECT",
        f"RULE-SET,{RULE_CDN}/SteamCN/SteamCN.list,DIRECT",
        "",
        "# 3. 轻量广告拦截（仅 ~12KB，防止 iOS NetworkExtension 内存溢出）",
        f"RULE-SET,{RULE_CDN}/AdvertisingLite/AdvertisingLite.list,🛑 广告拦截",
        "",
        "# 4. 视频流媒体优先拦截（YouTube 默认走 ⚡ 纯净自动极速，反送中且不烧 3x 美区流量）",
        f"RULE-SET,{RULE_CDN}/YouTube/YouTube.list,📺 视频流媒体",
        f"RULE-SET,{RULE_CDN}/Netflix/Netflix.list,📺 视频流媒体",
        f"RULE-SET,{RULE_CDN}/Disney/Disney.list,📺 视频流媒体",
        f"RULE-SET,{RULE_CDN}/Spotify/Spotify.list,📺 视频流媒体",
        f"RULE-SET,{RULE_CDN}/TikTok/TikTok.list,📺 视频流媒体",
        "",
        "# 5. 💎 纯净节点（海外 AI + Google 核心全家桶同区锁定，防止 Google 账号归属地飘移与风控）",
        f"RULE-SET,{RULE_CDN}/OpenAI/OpenAI.list,💎 纯净节点",
        f"RULE-SET,{RULE_CDN}/Claude/Claude.list,💎 纯净节点",
        f"RULE-SET,{RULE_CDN}/Gemini/Gemini.list,💎 纯净节点",
        "DOMAIN-KEYWORD,cloudcode-pa,💎 纯净节点",
        "DOMAIN-KEYWORD,aicode,💎 纯净节点",
        "DOMAIN-KEYWORD,antigravity,💎 纯净节点",
        "DOMAIN-SUFFIX,chatgpt.com,💎 纯净节点",
        "DOMAIN-SUFFIX,oaistatic.com,💎 纯净节点",
        "DOMAIN-SUFFIX,oaiusercontent.com,💎 纯净节点",
        "DOMAIN-SUFFIX,sora.com,💎 纯净节点",
        "DOMAIN-SUFFIX,claude.ai,💎 纯净节点",
        "DOMAIN-SUFFIX,claude.com,💎 纯净节点",
        "DOMAIN-SUFFIX,anthropic.com,💎 纯净节点",
        "DOMAIN-SUFFIX,gemini.google.com,💎 纯净节点",
        "DOMAIN-SUFFIX,aistudio.google.com,💎 纯净节点",
        "DOMAIN-SUFFIX,generativelanguage.googleapis.com,💎 纯净节点",
        "DOMAIN-SUFFIX,notebooklm.google.com,💎 纯净节点",
        "DOMAIN-SUFFIX,notebooklm.google,💎 纯净节点",
        "DOMAIN-SUFFIX,labs.google,💎 纯净节点",
        "DOMAIN-SUFFIX,perplexity.ai,💎 纯净节点",
        "DOMAIN-SUFFIX,x.ai,💎 纯净节点",
        "DOMAIN-SUFFIX,grok.com,💎 纯净节点",
        "DOMAIN-SUFFIX,poe.com,💎 纯净节点",
        "DOMAIN-SUFFIX,cursor.com,💎 纯净节点",
        "DOMAIN-SUFFIX,cursor.sh,💎 纯净节点",
        "DOMAIN-SUFFIX,openrouter.ai,💎 纯净节点",
        "DOMAIN-SUFFIX,apple-relay.apple.com,💎 纯净节点",
        "DOMAIN-SUFFIX,apple-relay.cloudflare.com,💎 纯净节点",
        "DOMAIN-SUFFIX,apple-relay.fastly-edge.com,💎 纯净节点",
        "DOMAIN-SUFFIX,cp4.cloudflare.com,💎 纯净节点",
        "DOMAIN-SUFFIX,gspe1-ssl.ls.apple.com,💎 纯净节点",
        # Google 核心服务统一走 💎 纯净节点（不含已被上方拦截的 YouTube）
        f"RULE-SET,{RULE_CDN}/Google/Google.list,💎 纯净节点",
        "",
        "# 6. 其余常见海外服务 -> 🚀 日常出海",
        f"RULE-SET,{RULE_CDN}/GitHub/GitHub.list,🚀 日常出海",
        f"RULE-SET,{RULE_CDN}/Telegram/Telegram.list,🚀 日常出海",
        f"RULE-SET,{RULE_CDN}/Twitter/Twitter.list,🚀 日常出海",
        "",
        "# 7. Apple / Microsoft 国内 CDN 与国内网站直连（轻量 51KB 域名集 + 原生 GEOIP）",
        f"RULE-SET,{RULE_CDN}/Apple/Apple.list,DIRECT",
        f"RULE-SET,{RULE_CDN}/Microsoft/Microsoft.list,DIRECT",
        f"DOMAIN-SET,{RULE_CDN}/China/China_Domain.list,DIRECT",
        f"RULE-SET,{RULE_CDN}/China/China.list,DIRECT",
        "DOMAIN-SUFFIX,cn,DIRECT",
        "GEOIP,CN,DIRECT",
        "",
        "# 8. 海外兜底",
        "FINAL,🚀 日常出海",
        "",
        "[URL Rewrite]",
        "^https?://(www\\.)?g\\.cn https://www.google.com 302",
        "^https?://(www\\.)?google\\.cn https://www.google.com 302",
        "",
    ]
    return "\n".join(conf_lines)


def main():
    parser = argparse.ArgumentParser(
        description="Generate an iOS Shadowrocket (.conf) config from cn-vpn-proxy-optimizer settings and 4-gate clean-node audit results."
    )
    parser.add_argument("--corridor", choices=["east", "south", "north", "inland"], default="east")
    parser.add_argument("--no-ipv6", action="store_true", help="Disable IPv6 in Shadowrocket config")
    parser.add_argument("--prefer-ipv6", action="store_true", help="Prefer IPv6 for dual-stack servers (ideal on cellular/MiFi CGNAT when provider excludes IPv6 from IP limits; auto-falls back to IPv4)")
    parser.add_argument("--block-quic", action="store_true", help="Add block-quic = all-proxy to mitigate mobile UDP/HTTP3 throttling")
    parser.add_argument("--keep-high-mult", action="store_true", help="Do not exclude >=4x nodes in auto groups")
    parser.add_argument("--exclude-cheap-transit", action="store_true", help="Exclude cheap public-internet 中转/直连 nodes from daily Asia auto groups (recommended when IEPL/专线/VLESS lines exist)")
    parser.add_argument("--preferred-region", default="", help="Default country code for 💎 纯净节点 matching user's Google ToS country (e.g. US, SG, JP)")
    parser.add_argument("--preferred-primary-regex", default="", help="Optional ICU regex matching a fixed/dedicated primary node for --preferred-region (builds 2-tier Primary -> Backup fallback and excludes it from duplicate url-test pools)")
    parser.add_argument("--fixed-primary-interval", type=int, default=300, help="Health-check interval in seconds for --preferred-primary-regex groups (default: 300)")
    parser.add_argument("--primary-regex", default="", help="Distinctive ICU regex matching Primary subscription nodes (for dual-sub failover)")
    parser.add_argument("--backup-regex", default="", help="Distinctive ICU regex matching Backup subscription nodes (for dual-sub failover)")
    parser.add_argument("--company-domains", nargs="*", default=[], help="Optional corporate domains to bypass directly")
    parser.add_argument("--ai-audit-json", default="", help="Path to JSON output from scripts/verify_ai_nodes.py")
    parser.add_argument("--output", required=True, help="Output .conf file path")
    args = parser.parse_args()

    audit_data = load_audit_whitelists(args.ai_audit_json, exclude_primary_regex=args.preferred_primary_regex) if args.ai_audit_json else None
    conf_text = generate_conf(
        corridor=args.corridor,
        ipv6=not args.no_ipv6,
        prefer_ipv6=args.prefer_ipv6,
        block_quic=args.block_quic,
        exclude_high_mult=not args.keep_high_mult,
        exclude_cheap_transit=args.exclude_cheap_transit,
        preferred_region=args.preferred_region,
        preferred_primary_regex=args.preferred_primary_regex,
        fixed_primary_interval=args.fixed_primary_interval,
        primary_sub_regex=args.primary_regex,
        backup_sub_regex=args.backup_regex,
        company_domains=args.company_domains,
        audit_data=audit_data,
    )

    out_path = os.path.abspath(os.path.expanduser(args.output))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(conf_text)
    print(f"Generated Shadowrocket config: {out_path} ({len(conf_text)} bytes)")


if __name__ == "__main__":
    main()
