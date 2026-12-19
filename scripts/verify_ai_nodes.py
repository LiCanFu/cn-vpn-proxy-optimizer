#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-dependency Multi-Region AI & Anti-"送中" Node Verifier for cn-vpn-proxy-optimizer.
Runs an isolated temporary Mihomo instance (never touching live cache.db) and audits EVERY
candidate non-restricted AI node (US, SG, JP, KR, TW, EU, CA, AU...) across 4 real-world gates:
  1. OpenAI Region Gate (parallel): ios.chat.openai.com/public-api/mobile/server_status/v1 == 200
  2. Physical Exit Country: Cloudflare cdn-cgi/trace -> loc not restricted & matches node region
  3. Google GFE Anti-"送中" Gate: youtube.com/premium -> NOT "not available in your country"
     and INNERTUBE_CONTEXT_GL not in restricted set (catches CN-polluted IPs that Gemini public API misses!)
  4. AGY CloudCode + Gemini Consecutive Stability: N rounds against daily-cloudcode-pa.googleapis.com
     and generativelanguage.googleapis.com with zero location blocks and zero TLS/packet-loss drops.

Outputs JSON with:
  - clean_nodes, rejected_nodes
  - country_ranking & top_2_non_us_countries
  - per_country_clean_providers (prevents empty Mihomo provider groups when one sub has 0 clean nodes in a region)
  - verified_whitelist_regex & exclude_regex for Script.js
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

CHROME_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"
OPENAI_STATUS_URL = "https://ios.chat.openai.com/public-api/mobile/server_status/v1"
RESTRICTED_LOCS = {"CN", "HK", "MO", "RU", "BY", "IR", "KP", "SY", "CU"}

COUNTRY_RULES = [
    ("US", re.compile(r"美国|🇺🇸|美区|United States|\bUS\b", re.I)),
    ("SG", re.compile(r"新加坡|🇸🇬|狮城|Singapore|\bSG\b", re.I)),
    ("JP", re.compile(r"日本|🇯🇵|Japan|\bJP\b", re.I)),
    ("KR", re.compile(r"韩国|🇰🇷|首尔|Korea|\bKR\b", re.I)),
    ("TW", re.compile(r"台湾|🇹🇼|Taiwan|\bTW\b", re.I)),
    ("GB", re.compile(r"英国|🇬🇧|United Kingdom|\b(UK|GB)\b", re.I)),
    ("DE", re.compile(r"德国|🇩🇪|Germany|\bDE\b", re.I)),
    ("CA", re.compile(r"加拿大|🇨🇦|Canada|\bCA\b", re.I)),
    ("AU", re.compile(r"澳大利亚|澳洲|🇦🇺|Australia|\bAU\b", re.I)),
]


def find_mihomo_binary():
    candidates = [
        "/Applications/Clash Verge.app/Contents/MacOS/verge-mihomo",
        "/Applications/Clash Verge.app/Contents/MacOS/mihomo",
        "/Applications/Mihomo Party.app/Contents/Resources/sidecar/mihomo",
        "/opt/homebrew/bin/mihomo",
        "/usr/local/bin/mihomo",
    ]
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            return c
    return "mihomo"


def detect_expected_country(node_name):
    for code, rx in COUNTRY_RULES:
        if rx.search(node_name):
            return code
    return None


def curl_probe(proxy_url, url, max_time=5, method="GET", json_body=None, status_only=False, include_status=False):
    cmd = [
        "curl",
        "-x",
        proxy_url,
        "-sS",
        "-L",
        "--max-time",
        str(max_time),
        "-A",
        CHROME_UA,
        "-H",
        "Accept-Language: en-US,en;q=0.9",
    ]
    if status_only:
        cmd += ["-o", "/dev/null", "-w", "%{http_code}"]
    elif include_status:
        cmd += ["-w", "\n%{http_code}"]
    if method == "POST" and json_body is not None:
        cmd += ["-X", "POST", "-H", "Content-Type: application/json", "-d", json_body]
    cmd.append(url)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout


def classify_gate4_gemini(curl_code, http_code, body):
    if curl_code == 28:
        return "indeterminate", "gemini_timeout"
    if curl_code != 0:
        return "indeterminate", f"gemini_curl_exit_{curl_code}"
    if http_code == "404" or "NOT_FOUND" in body:
        return "indeterminate", "gemini_not_found"
    if http_code in ("400", "403"):
        if "User location is not supported" in body:
            return "location_blocked", "gemini_location_blocked"
        if "API_KEY_INVALID" in body or "API key not valid" in body:
            return "pass", ""
    safe_code = http_code if re.fullmatch(r"[0-9]{3}", http_code) else "unknown"
    return "indeterminate", f"gemini_unexpected_http_{safe_code}"


def audit_ai_nodes(
    mihomo_bin, source_data_dir, profile_paths, rounds=3, exclude_node_regex="",
    ip_version="dual", gemini_model=DEFAULT_GEMINI_MODEL,
):
    if rounds < 1:
        raise ValueError("rounds must be at least 1")
    gemini_url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(gemini_model, safe='')}:generateContent?key=AIzaSyDummyGeoAuditKey000"
    )
    iso_dir = tempfile.mkdtemp(prefix="mihomo_ai_audit_")
    clean_nodes = []
    rejected_nodes = []
    proc = None

    try:
        for fn in ("geoip.dat", "geosite.dat", "country.mmdb"):
            src = os.path.join(source_data_dir, fn)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(iso_dir, fn))

        providers_yaml = []
        prov_names = []
        ip_ver_line = f'\n      ip-version: "{ip_version}"' if ip_version and ip_version != "dual" else ""
        for idx, p in enumerate(profile_paths):
            pname = f"Sub{idx + 1}"
            prov_names.append(pname)
            abs_p = os.path.abspath(p)
            providers_yaml.append(
                f"""  {pname}:
    type: file
    path: "{abs_p}"
    override:
      additional-prefix: "[{pname}] "{ip_ver_line}"""
            )

        mixed_port = 17935
        ctrl_port = 19135
        use_list = ", ".join(prov_names)
        base_excl = r"(?i)剩余|流量|到期|重置|官网|套餐|过期|有效|网址|客服|通知|群组|频道|测试|\btest\b"
        if exclude_node_regex:
            # Escape double quotes for YAML double-quoted string
            safe_user_excl = exclude_node_regex.replace("\\", "\\\\").replace('"', '\\"')
            full_excl = base_excl.replace("\\", "\\\\") + "|" + safe_user_excl
        else:
            full_excl = base_excl.replace("\\", "\\\\")
        sandbox_ipv6 = "false" if ip_version == "ipv4" else "true"
        cfg_text = f"""mixed-port: {mixed_port}
mode: global
log-level: silent
ipv6: {sandbox_ipv6}
external-controller: 127.0.0.1:{ctrl_port}
dns:
  enable: true
  ipv6: {sandbox_ipv6}
  default-nameserver: [223.5.5.5, 119.29.29.29]
  nameserver: [https://223.5.5.5/dns-query, https://1.12.12.12/dns-query]
proxy-providers:
{chr(10).join(providers_yaml)}
proxy-groups:
  - name: AUDIT_AI
    type: select
    use: [{use_list}]
    filter: "(?i)美国|新加坡|日本|韩国|台湾|英国|德国|加拿大|澳洲|澳大利亚|🇺🇸|🇸🇬|🇯🇵|🇰🇷|🇹🇼|🇬🇧|🇩🇪|🇨🇦|🇦🇺|美区|狮城|首尔|United States|Singapore|Japan|Korea|Taiwan|\\\\b(US|SG|JP|KR|TW|GB|UK|DE|CA|AU)\\\\b"
    exclude-filter: "{full_excl}"
"""
        cfg_file = os.path.join(iso_dir, "audit.yaml")
        with open(cfg_file, "w", encoding="utf-8") as f:
            f.write(cfg_text)

        safe_dirs = list(dict.fromkeys([os.path.abspath(source_data_dir)] + [os.path.dirname(os.path.abspath(p)) for p in profile_paths]))
        env = os.environ.copy()
        existing_safe = env.get("SAFE_PATHS", "")
        env["SAFE_PATHS"] = os.pathsep.join([d for d in ([existing_safe] + safe_dirs) if d])
        proc = subprocess.Popen(
            [mihomo_bin, "-d", iso_dir, "-f", cfg_file],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )

        for _ in range(30):
            time.sleep(0.25)
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{ctrl_port}/version", timeout=1)
                break
            except Exception:
                pass

        with urllib.request.urlopen(f"http://127.0.0.1:{ctrl_port}/proxies/AUDIT_AI", timeout=3) as r:
            candidates = json.loads(r.read().decode()).get("all", [])

        # Gate 1: OpenAI Region Gate (2 passes to avoid single transient timeout)
        q_url = urllib.parse.quote(OPENAI_STATUS_URL, safe="")
        openai_ok = {}
        for _ in range(2):
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{ctrl_port}/group/AUDIT_AI/delay?url={q_url}&timeout=4500&expected=200",
                    timeout=12,
                ) as r:
                    d = json.loads(r.read().decode())
                    for k, v in d.items():
                        openai_ok[k] = min(openai_ok.get(k, 99999), v)
            except Exception:
                pass

        urllib.request.urlopen(
            urllib.request.Request(
                f"http://127.0.0.1:{ctrl_port}/proxies/GLOBAL",
                data=b'{"name":"AUDIT_AI"}',
                headers={"Content-Type": "application/json"},
                method="PUT",
            ),
            timeout=2,
        )

        proxy_url = f"http://127.0.0.1:{mixed_port}"

        for node in candidates:
            m_prov = re.match(r"^\[(Sub\d+)\]\s*(.+)$", node)
            prov = m_prov.group(1) if m_prov else "Sub1"
            raw_name = m_prov.group(2) if m_prov else node
            exp_cc = detect_expected_country(raw_name)

            if node not in openai_ok:
                rejected_nodes.append({"node": raw_name, "provider": prov, "reason": "gate1_openai_403_or_timeout"})
                continue

            urllib.request.urlopen(
                urllib.request.Request(
                    f"http://127.0.0.1:{ctrl_port}/proxies/AUDIT_AI",
                    data=json.dumps({"name": node}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="PUT",
                ),
                timeout=2,
            )

            # Gate 2: Cloudflare Physical Exit Country
            rc, cf_out = curl_probe(proxy_url, "https://www.cloudflare.com/cdn-cgi/trace", max_time=4)
            m_loc = re.search(r"^loc=([A-Z]{2})$", cf_out, re.M)
            cf_loc = m_loc.group(1) if (rc == 0 and m_loc) else "ERR"
            if cf_loc == "ERR" or cf_loc in RESTRICTED_LOCS or (exp_cc and cf_loc != exp_cc):
                rejected_nodes.append({
                    "node": raw_name,
                    "provider": prov,
                    "reason": f"gate2_cf_loc_mismatch_{cf_loc}_expected_{exp_cc}",
                })
                continue

            # Gate 3: Google GFE True Anti-"送中" Gate (YouTube Premium availability & GL)
            rc_yt, yt_html = curl_probe(proxy_url, "https://www.youtube.com/premium", max_time=6)
            if rc_yt != 0 or not yt_html:
                rejected_nodes.append({"node": raw_name, "provider": prov, "reason": "gate3_google_gfe_timeout"})
                continue
            unavail = ("not available in your country" in yt_html) or ("在您所在的国家/地区不可用" in yt_html)
            gls = re.findall(r'"INNERTUBE_CONTEXT_GL":"([A-Z]{2})"', yt_html)
            gfe_gl = gls[0] if gls else "UNKNOWN"
            if unavail or gfe_gl in RESTRICTED_LOCS:
                rejected_nodes.append({
                    "node": raw_name,
                    "provider": prov,
                    "reason": f"gate3_google_gfe_songzhong_unavail={unavail}_gl={gfe_gl}",
                })
                continue

            # Gate 3B: Google Search / Core anti-"送中" check (catches IPs where YouTube GFE hasn't synced yet but Google/CloudCode maps to HK)
            rc_gs, gs_html = curl_probe(proxy_url, "https://www.google.com/", max_time=5)
            if rc_gs != 0 or not gs_html:
                rejected_nodes.append({"node": raw_name, "provider": prov, "reason": "gate3b_google_search_timeout"})
                continue
            gs_low = gs_html.lower()
            if ("google.com.hk" in gs_low) or ('"gl":"hk"' in gs_low) or ("香港" in gs_html):
                rejected_nodes.append({
                    "node": raw_name,
                    "provider": prov,
                    "reason": "gate3b_google_search_hk_songzhong",
                })
                continue

            # Gate 4: AGY daily-cloudcode-pa + Gemini consecutive stability
            ok_rounds = 0
            loc_blocked = False
            indeterminate_details = set()
            for _ in range(rounds):
                rc_cc, cc_code = curl_probe(
                    proxy_url, "https://daily-cloudcode-pa.googleapis.com/", max_time=4, status_only=True
                )
                rc_gm, gm_out = curl_probe(
                    proxy_url,
                    gemini_url,
                    max_time=4,
                    method="POST",
                    json_body='{"contents":[{"parts":[{"text":"ping"}]}]}',
                    include_status=True,
                )
                gm_body, _, gm_code = gm_out.rpartition("\n")
                gm_status, detail = classify_gate4_gemini(rc_gm, gm_code, gm_body)
                if gm_status == "location_blocked":
                    loc_blocked = True
                    break
                if gm_status == "indeterminate":
                    indeterminate_details.add(detail)
                cc_pass = rc_cc == 0 and cc_code.strip() in ("200", "400", "401", "403", "404")
                if rc_cc != 0:
                    indeterminate_details.add("cloudcode_timeout" if rc_cc == 28 else f"cloudcode_curl_exit_{rc_cc}")
                elif not cc_pass:
                    indeterminate_details.add("cloudcode_unexpected_http")
                if cc_pass and gm_status == "pass":
                    ok_rounds += 1

            if loc_blocked:
                rejected_nodes.append({"node": raw_name, "provider": prov, "reason": "gate4_gemini_location_blocked"})
            elif indeterminate_details:
                rejected_nodes.append({
                    "node": raw_name,
                    "provider": prov,
                    "reason": "gate4_indeterminate",
                    "details": sorted(indeterminate_details),
                })
            else:
                clean_nodes.append({
                    "node": raw_name,
                    "provider": prov,
                    "country": cf_loc,
                    "gfe_gl": gfe_gl,
                    "openai_delay_ms": openai_ok[node],
                    "stability": f"{ok_rounds}/{rounds}",
                })

    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()
        shutil.rmtree(iso_dir, ignore_errors=True)

    # Summarize country rankings & per-provider availability
    by_country = {}
    for item in clean_nodes:
        cc = item["country"]
        by_country.setdefault(cc, []).append(item)

    country_ranking = []
    per_country_clean_providers = {}
    for cc, items in by_country.items():
        items_sorted = sorted(items, key=lambda x: x["openai_delay_ms"])
        provs = sorted(list({x["provider"] for x in items_sorted}))
        per_country_clean_providers[cc] = provs
        country_ranking.append({
            "country": cc,
            "fastest_ms": items_sorted[0]["openai_delay_ms"],
            "clean_count": len(items_sorted),
            "clean_providers": provs,
        })
    country_ranking.sort(key=lambda x: x["fastest_ms"])

    def re2_escape(s):
        return re.sub(r"([.\\+*?()|\[\]{}^$])", r"\\\1", s)

    top_2_non_us = [x["country"] for x in country_ranking if x["country"] != "US"][:2]
    clean_escaped = list(dict.fromkeys(re2_escape(x["node"]) for x in clean_nodes))
    bad_escaped = list(dict.fromkeys(re2_escape(x["node"]) for x in rejected_nodes))

    return {
        "clean_count": len(clean_nodes),
        "rejected_count": len(rejected_nodes),
        "top_2_non_us_countries": top_2_non_us,
        "country_ranking": country_ranking,
        "per_country_clean_providers": per_country_clean_providers,
        "clean_nodes": clean_nodes,
        "rejected_nodes": rejected_nodes,
        "verified_whitelist_regex": "|".join(clean_escaped) if clean_escaped else "",
        "exclude_regex": "|".join(bad_escaped) if bad_escaped else "",
    }


def main():
    parser = argparse.ArgumentParser(
        description="4-Gate Multi-Country AI & Anti-送中 Node Verifier (OpenAI 200 + CF Exit + Google GFE + CloudCode/Gemini Stability)."
    )
    parser.add_argument("--data-dir", required=True, help="Mihomo config directory containing geoip.dat/geosite.dat")
    parser.add_argument("--profiles", nargs="+", required=True, help="One or more subscription YAML files to audit")
    parser.add_argument("--rounds", type=int, default=3, help="Consecutive stability rounds per node (default: 3)")
    parser.add_argument(
        "--gemini-model", default=DEFAULT_GEMINI_MODEL,
        help="Gemini model ID for Gate 4 (default: %(default)s)",
    )
    parser.add_argument("--exclude-node-regex", default="", help="Optional RE2 regex to skip known dedicated/shared fixed-IP nodes (e.g. 'FixedUS|Dedicated') to avoid unnecessary probe traffic")
    parser.add_argument("--ip-version", choices=["dual", "ipv4", "ipv6", "ipv4-prefer", "ipv6-prefer"], default="dual", help="Optional Mihomo override.ip-version for sandbox probes (default: dual)")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be at least 1")

    mihomo_bin = find_mihomo_binary()
    report = audit_ai_nodes(
        mihomo_bin,
        args.data_dir,
        args.profiles,
        rounds=args.rounds,
        exclude_node_regex=args.exclude_node_regex,
        ip_version=args.ip_version,
        gemini_model=args.gemini_model,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
