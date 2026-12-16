// Parameterized Global Script.js Template (Minimalist 5-Card UI + Hidden Auto-Engine)
// Supports both Single-Subscription profiles and Multi-Subscription (proxy-providers) failover profiles!
// Compatibility Baseline: Mihomo (Clash.Meta) v1.18+ (verified through v1.19.35 / Clash Verge Rev v2.6.0).
// Not compatible with legacy EOL Clash Premium cores (< v1.18 lacks cache-algorithm/expected-status/direct-nameserver-follow-policy).

const USER_OPTIONS = {
  // Geographic corridor: "east" (华东沪苏浙) | "south" (华南广深闽) | "north" (华北东北) | "inland" (西南华中西北)
  corridor: "east",
  // Set true ONLY when detect_env.py confirms native global IPv6 on active NIC
  enableIPv6: true,
  // Exclude >= 4x high-multiplier nodes from automatic url-test / fallback groups
  excludeHighMultiplierInAuto: true,
  // Set true when your subscription(s) have ample IEPL/IPLC/专线/VLESS/V6 lines:
  // excludes public-internet "中转/直连" nodes from daily auto url-test groups so 75ms high-loss transit nodes
  // cannot hijack Telegram / SSH / long-lived connections (manual node list still retains all nodes).
  // Note: Only enable in multi-provider mode after verifying each provider in asiaProviders still has matching non-transit nodes.
  excludeCheapTransitInAuto: false,
  // Optional subset of provider names that contain Asia/corridor nodes (leave empty [] to use all providers).
  // Useful when aggregating a pure-US/EU fixed-IP subscription alongside Asia subscriptions to prevent empty-group errors.
  asiaProviders: [],
  // Optional dedicated/shared fixed-IP clean provider names (e.g. ["FixedUS"]).
  // Automatically isolated from redundant multi-group url-test probes (streaming/global/US-auto) to prevent
  // IP-hopping & TCP-limit alerts while remaining Tier 1 inside its pure-region failover group and manual list.
  fixedPrimaryCleanProviders: [],
  // Top 2 fastest verified non-US clean countries from scripts/verify_ai_nodes.py (paired with "US")
  cleanTopCountries: ["SG", "JP"],
  // Optional preferred fixed country for 💎 纯净节点 matching user's Google account ToS region (e.g. "US", "SG", "JP", or "" for auto failover first)
  preferredCleanRegion: "",
  // Exact whitelist regex of 4-gate verified clean nodes from scripts/verify_ai_nodes.py (preferred when populated)
  verifiedCleanWhitelistRegex: "",
  // Fallback negative regex of polluted ("送中") / fake / unstable nodes from scripts/verify_ai_nodes.py
  pollutedOrUnstableCleanRegex: "",
  // Optional per-country list of provider names that actually contain >=1 verified clean node in that country
  // Prevents Mihomo empty-group errors when one provider has 0 clean nodes in a given country, e.g. { SG: ["Sub2"], JP: ["Sub1", "Sub2"], US: ["Sub2"] }
  cleanProvidersByCountry: {},
  // Optional Scenario 3 Corporate VPN domains & gateway IPs (leave empty [] if Scenario 1/2)
  companyDomains: [], // e.g. ["corp-example.com", "internal.corp"]
  companyVpnGatewayHosts: [], // e.g. ["vpn.corp-example.com"]
  companyVpnGatewayCidrs: [], // e.g. ["203.0.113.10/32"]
  // Optional Scenario 2A extra local outbound proxies (e.g. secondary residential SOCKS5 port)
  extraLocalProxies: [], // e.g. [{ name: "🏠 第二出海通道", type: "socks5", server: "127.0.0.1", port: 12450, udp: true }]
};

const LATENCY_TEST_URL = "https://cp.cloudflare.com/generate_204";
// Real-time AI non-restricted region gate: HK/CN/blocked exits return 403, clean AI regions return 200
const AI_VERIFY_URL =
  "https://ios.chat.openai.com/public-api/mobile/server_status/v1";

const URL_TEST_LAZY = {
  type: "url-test",
  url: LATENCY_TEST_URL,
  "expected-status": "204",
  interval: 300,
  timeout: 4000,
  tolerance: 50,
  lazy: true,
  hidden: true,
};

const URL_TEST_EAGER = {
  ...URL_TEST_LAZY,
  lazy: false,
};

const URL_TEST_AI_STRICT = {
  type: "url-test",
  url: AI_VERIFY_URL,
  "expected-status": "200",
  interval: 180,
  timeout: 4500,
  tolerance: 50,
  lazy: true,
  hidden: true,
};

const URL_TEST_FIXED_PRIMARY = {
  type: "url-test",
  url: AI_VERIFY_URL,
  "expected-status": "200",
  interval: 300,
  timeout: 4500,
  tolerance: 50,
  lazy: true,
  hidden: true,
};

const FALLBACK_HIDDEN = {
  type: "fallback",
  url: LATENCY_TEST_URL,
  "expected-status": "204",
  interval: 180,
  timeout: 4000,
  lazy: false,
  hidden: true,
};

const FALLBACK_AI_STRICT = {
  type: "fallback",
  url: AI_VERIFY_URL,
  "expected-status": "200",
  interval: 180,
  timeout: 4500,
  lazy: true,
  hidden: true,
};

const FALLBACK_FIXED_PRIMARY = {
  type: "fallback",
  url: AI_VERIFY_URL,
  "expected-status": "200",
  interval: 300,
  timeout: 4500,
  lazy: true,
  hidden: true,
};

const INFO_NODE_REGEX =
  /剩余|流量|到期|重置|官网|建议|套餐|过期|有效|网址|客服|通知|群组|频道|订阅|更新|Traffic|Expire|Reset|Website|Notice|Status/i;
const HIGH_MULTIPLIER_REGEX = /([4-9]|[1-9]\d+)\s*[xX倍]/i;
const CHEAP_TRANSIT_REGEX = /中转|直连/i;
const TEST_NODE_REGEX = /测试|\btest\b/i;

const COUNTRY_META = {
  US: { label: "🇺🇸 美国", re2: "(?i)美国|🇺🇸|美区|United States|\\bUS\\b", js: /美国|🇺🇸|美区|United States|\bUS\b/i },
  SG: { label: "🇸🇬 新加坡", re2: "(?i)新加坡|🇸🇬|狮城|Singapore|\\bSG\\b", js: /新加坡|🇸🇬|狮城|Singapore|\bSG\b/i },
  JP: { label: "🇯🇵 日本", re2: "(?i)日本|🇯🇵|Japan|\\bJP\\b", js: /日本|🇯🇵|Japan|\bJP\b/i },
  KR: { label: "🇰🇷 韩国", re2: "(?i)韩国|🇰🇷|首尔|Korea|\\bKR\\b", js: /韩国|🇰🇷|首尔|Korea|\bKR\b/i },
  TW: { label: "🇹🇼 台湾", re2: "(?i)台湾|🇹🇼|Taiwan|\\bTW\\b", js: /台湾|🇹🇼|Taiwan|\bTW\b/i },
  HK: { label: "🇭🇰 香港", re2: "(?i)香港|🇭🇰|Hong Kong|\\bHK\\b", js: /香港|🇭🇰|Hong Kong|\bHK\b/i },
  GB: { label: "🇬🇧 英国", re2: "(?i)英国|🇬🇧|United Kingdom|\\b(UK|GB)\\b", js: /英国|🇬🇧|United Kingdom|\b(UK|GB)\b/i },
  DE: { label: "🇩🇪 德国", re2: "(?i)德国|🇩🇪|Germany|\\bDE\\b", js: /德国|🇩🇪|Germany|\bDE\b/i },
};

const AI_DEFAULT_NON_RESTRICTED_RE2 =
  "(?i)美国|新加坡|日本|韩国|台湾|英国|德国|🇺🇸|🇸🇬|🇯🇵|🇰🇷|🇹🇼|🇬🇧|🇩🇪|美区|狮城|首尔|United States|Singapore|Japan|Korea|Taiwan|\\b(US|SG|JP|KR|TW|GB|UK|DE)\\b";
const AI_DEFAULT_NON_RESTRICTED_JS =
  /美国|新加坡|日本|韩国|台湾|英国|德国|🇺🇸|🇸🇬|🇯🇵|🇰🇷|🇹🇼|🇬🇧|🇩🇪|美区|狮城|首尔|United States|Singapore|Japan|Korea|Taiwan|\b(US|SG|JP|KR|TW|GB|UK|DE)\b/i;

const CORRIDOR_PATTERNS = {
  east: /香港|日本|台湾|新加坡|韩国|🇭🇰|🇯🇵|🇹🇼|🇸🇬|🇰🇷|\b(HK|JP|TW|SG|KR)\b/i,
  south: /香港|台湾|新加坡|🇭🇰|🇹🇼|🇸🇬|\b(HK|TW|SG)\b/i,
  north: /日本|韩国|香港|新加坡|🇯🇵|🇰🇷|🇭🇰|🇸🇬|\b(JP|KR|HK|SG)\b/i,
  inland: /香港|新加坡|日本|台湾|🇭🇰|🇸🇬|🇯🇵|🇹🇼|\b(HK|SG|JP|TW)\b/i,
};

function nodeQualityRank(name) {
  if (/进阶\s*IEPL|IEPL|IPLC|专线|CN2|GIA|9929|V6|Vless/i.test(name)) return 0;
  if (/中转|直连/i.test(name)) return 2;
  return 1;
}

function sortByQuality(names) {
  return [...names].sort((a, b) => nodeQualityRank(a) - nodeQualityRank(b));
}

function unique(arr) {
  const seen = new Set();
  const out = [];
  for (const item of arr) {
    if (item && !seen.has(item)) {
      seen.add(item);
      out.push(item);
    }
  }
  return out;
}

function buildDnsConfig() {
  const domesticDoH = [
    "https://223.5.5.5/dns-query",
    "https://1.12.12.12/dns-query",
  ];
  const foreignDoH = [
    "https://1.1.1.1/dns-query",
    "https://8.8.8.8/dns-query",
  ];

  const companyFakeIpFilter = USER_OPTIONS.companyDomains.map((d) => `+.${d}`);
  const companyDnsPolicy = {};
  for (const d of USER_OPTIONS.companyDomains) {
    companyDnsPolicy[`+.${d}`] = ["system"];
  }

  const defaultNs = USER_OPTIONS.enableIPv6
    ? ["223.5.5.5", "119.29.29.29", "2400:3200::1"]
    : ["223.5.5.5", "119.29.29.29"];

  return {
    enable: true,
    ipv6: USER_OPTIONS.enableIPv6,
    "cache-algorithm": "arc",
    "prefer-h3": false,
    "use-hosts": true,
    "use-system-hosts": true,
    "respect-rules": true,
    "enhanced-mode": "fake-ip",
    "fake-ip-range": "198.18.0.1/16",
    ...(USER_OPTIONS.enableIPv6
      ? { "fake-ip-range6": "fdfe:dcba:9876::1/64" }
      : {}),
    "fake-ip-filter-mode": "blacklist",
    "fake-ip-filter": [
      ...companyFakeIpFilter,
      "geosite:private",
      "geosite:cn",
      "geosite:connectivity-check",
      "+.lan",
      "+.local",
      "+.arpa",
      "+.home.arpa",
      "time.*.com",
      "time.*.gov",
      "time.*.edu.cn",
      "time.*.apple.com",
      "ntp.*.com",
      "+.pool.ntp.org",
      "localhost.ptlogin2.qq.com",
      "localhost.sec.qq.com",
      "localhost.work.weixin.qq.com",
      "+.msftconnecttest.com",
      "+.msftncsi.com",
      "dns.msftncsi.com",
      "captive.apple.com",
      "+.stun.*.*",
      "+.stun.*.*.*",
      "stun.*.*",
      "stun.*.*.*",
      "+.mcdn.bilivideo.cn",
      "+.market.xiaomi.com",
    ],
    "default-nameserver": defaultNs,
    "proxy-server-nameserver": [
      "https://223.5.5.5/dns-query",
      "https://1.12.12.12/dns-query",
      "223.5.5.5",
      "119.29.29.29",
    ],
    "direct-nameserver": domesticDoH,
    "direct-nameserver-follow-policy": true,
    nameserver: domesticDoH,
    fallback: foreignDoH,
    "fallback-filter": {
      geoip: true,
      "geoip-code": "CN",
      ipcidr: ["240.0.0.0/4", "0.0.0.0/32", "127.0.0.1/32"],
      domain: [
        "+.google.com",
        "+.googleapis.com",
        "+.youtube.com",
        "+.openai.com",
        "+.chatgpt.com",
        "+.anthropic.com",
        "+.claude.ai",
        "+.github.com",
      ],
    },
    "nameserver-policy": {
      ...companyDnsPolicy,
      "geosite:private": ["system"],
      "+.local": ["system"],
      "+.lan": ["system"],
      "+.home.arpa": ["system"],
      "geosite:cn,apple-cn,steam@cn,microsoft@cn,category-games@cn":
        domesticDoH,
      "geosite:geolocation-!cn,gfw,openai,anthropic,google-gemini,category-ai-!cn,google,youtube,github,telegram":
        foreignDoH,
    },
  };
}

function buildRules() {
  const companyRules = [
    ...USER_OPTIONS.companyVpnGatewayHosts.map((h) => `DOMAIN,${h},DIRECT`),
    ...USER_OPTIONS.companyVpnGatewayCidrs.map(
      (c) => `IP-CIDR,${c},DIRECT,no-resolve`
    ),
    ...USER_OPTIONS.companyDomains.map((d) => `DOMAIN-SUFFIX,${d},DIRECT`),
  ];

  return [
    ...companyRules,
    "GEOSITE,private,DIRECT",
    "GEOIP,private,DIRECT,no-resolve",
    "DOMAIN-SUFFIX,local,DIRECT",
    "DOMAIN-SUFFIX,lan,DIRECT",
    "DOMAIN,localhost.ptlogin2.qq.com,DIRECT",
    "DOMAIN,localhost.sec.qq.com,DIRECT",
    "DOMAIN,localhost.work.weixin.qq.com,DIRECT",
    "DOMAIN,captive.apple.com,DIRECT",
    "DOMAIN-SUFFIX,push.apple.com,DIRECT",

    "IP-CIDR,223.5.5.5/32,DIRECT,no-resolve",
    "IP-CIDR,223.6.6.6/32,DIRECT,no-resolve",
    "IP-CIDR,119.29.29.29/32,DIRECT,no-resolve",
    "IP-CIDR,1.12.12.12/32,DIRECT,no-resolve",
    "IP-CIDR,120.53.53.53/32,DIRECT,no-resolve",
    "IP-CIDR,1.1.1.1/32,🚀 日常出海,no-resolve",
    "IP-CIDR,1.0.0.1/32,🚀 日常出海,no-resolve",
    "IP-CIDR,8.8.8.8/32,🚀 日常出海,no-resolve",
    "IP-CIDR,8.8.4.4/32,🚀 日常出海,no-resolve",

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
    "DOMAIN-SUFFIX,steamcontent.com,DIRECT",
    "DOMAIN-SUFFIX,steamserver.net,DIRECT",
    "DOMAIN-SUFFIX,dl.steam.clngaa.com,DIRECT",
    "DOMAIN-SUFFIX,st.dl.bscstorage.net,DIRECT",
    "DOMAIN-SUFFIX,st.dl.eccdnx.com,DIRECT",
    "DOMAIN-SUFFIX,st.dl.pinyuncloud.com,DIRECT",
    "DOMAIN,safebrowsing.googleapis.com,DIRECT",
    "DOMAIN,safebrowsing.urlsec.qq.com,DIRECT",
    "DOMAIN,testingcf.jsdelivr.net,DIRECT",

    "GEOSITE,category-ads-all,🛑 广告拦截",

    // Video Streaming -> 📺 视频流媒体 (placed BEFORE Google Core so YouTube uses ⚡ 纯净自动极速 without burning 3x US quota)
    "GEOSITE,youtube,📺 视频流媒体",
    "GEOSITE,netflix,📺 视频流媒体",
    "GEOIP,netflix,📺 视频流媒体,no-resolve",
    "GEOSITE,disney,📺 视频流媒体",
    "GEOSITE,spotify,📺 视频流媒体",
    "GEOSITE,tiktok,📺 视频流媒体",

    // Overseas AI + Google Core Ecosystem -> 💎 纯净节点 (4-Gate verified non-restricted & anti-"送中" pool)
    "PROCESS-NAME,language_server,💎 纯净节点",
    "PROCESS-NAME,Antigravity,💎 纯净节点",
    "PROCESS-NAME,Antigravity Helper,💎 纯净节点",
    "DOMAIN-KEYWORD,cloudcode-pa,💎 纯净节点",
    "DOMAIN-KEYWORD,aicode,💎 纯净节点",
    "DOMAIN-KEYWORD,antigravity,💎 纯净节点",
    "DOMAIN-SUFFIX,aiplatform.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,ai.google.dev,💎 纯净节点",
    "DOMAIN-SUFFIX,alkalimakersuiteapplets.pa.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,oauth2.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,oauth2.mtls.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,accounts.google.com,💎 纯净节点",
    "GEOSITE,openai,💎 纯净节点",
    "GEOSITE,anthropic,💎 纯净节点",
    "GEOSITE,google-gemini,💎 纯净节点",
    "GEOSITE,category-ai-!cn,💎 纯净节点",
    "DOMAIN-SUFFIX,chatgpt.com,💎 纯净节点",
    "DOMAIN-SUFFIX,oaistatic.com,💎 纯净节点",
    "DOMAIN-SUFFIX,oaiusercontent.com,💎 纯净节点",
    "DOMAIN-SUFFIX,sora.com,💎 纯净节点",
    "DOMAIN-SUFFIX,claude.ai,💎 纯净节点",
    "DOMAIN-SUFFIX,claude.com,💎 纯净节点",
    "DOMAIN-SUFFIX,claudeusercontent.com,💎 纯净节点",
    "DOMAIN-SUFFIX,anthropic.com,💎 纯净节点",
    "DOMAIN-SUFFIX,gemini.google.com,💎 纯净节点",
    "DOMAIN-SUFFIX,aistudio.google.com,💎 纯净节点",
    "DOMAIN-SUFFIX,generativelanguage.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,alkalimakersuite-pa.clients6.google.com,💎 纯净节点",
    "DOMAIN-SUFFIX,deepmind.com,💎 纯净节点",
    "DOMAIN-SUFFIX,deepmind.google,💎 纯净节点",
    "DOMAIN-SUFFIX,notebooklm.google.com,💎 纯净节点",
    "DOMAIN-SUFFIX,notebooklm.google,💎 纯净节点",
    "DOMAIN-SUFFIX,labs.google,💎 纯净节点",
    "DOMAIN-SUFFIX,antigravity.google,💎 纯净节点",
    "DOMAIN-SUFFIX,cloudcode-pa.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,daily-cloudcode-pa.sandbox.googleapis.com,💎 纯净节点",
    "DOMAIN-SUFFIX,cursor.sh,💎 纯净节点",
    "DOMAIN-SUFFIX,cursor.com,💎 纯净节点",
    "DOMAIN-SUFFIX,cursor-cdn.com,💎 纯净节点",
    "DOMAIN-SUFFIX,windsurf.com,💎 纯净节点",
    "DOMAIN-SUFFIX,codeium.com,💎 纯净节点",
    "DOMAIN-SUFFIX,perplexity.ai,💎 纯净节点",
    "DOMAIN-SUFFIX,x.ai,💎 纯净节点",
    "DOMAIN-SUFFIX,grok.com,💎 纯净节点",
    "DOMAIN-SUFFIX,githubcopilot.com,💎 纯净节点",
    "DOMAIN-SUFFIX,copilot.microsoft.com,💎 纯净节点",
    "DOMAIN-SUFFIX,poe.com,💎 纯净节点",
    "DOMAIN-SUFFIX,mistral.ai,💎 纯净节点",
    "DOMAIN-SUFFIX,groq.com,💎 纯净节点",
    "DOMAIN-SUFFIX,huggingface.co,💎 纯净节点",
    "DOMAIN-SUFFIX,hf.co,💎 纯净节点",
    "DOMAIN-SUFFIX,openrouter.ai,💎 纯净节点",
    "DOMAIN-SUFFIX,apple-relay.apple.com,💎 纯净节点",
    "DOMAIN-SUFFIX,apple-relay.cloudflare.com,💎 纯净节点",
    "DOMAIN-SUFFIX,apple-relay.fastly-edge.com,💎 纯净节点",
    "DOMAIN-SUFFIX,cp4.cloudflare.com,💎 纯净节点",
    "DOMAIN-SUFFIX,gspe1-ssl.ls.apple.com,💎 纯净节点",
    // Google Core Ecosystem -> 💎 纯净节点 (prevents Google account region drift & risk control)
    "GEOSITE,google,💎 纯净节点",
    "GEOIP,google,💎 纯净节点,no-resolve",

    // General Overseas -> 🚀 日常出海
    "GEOSITE,github,🚀 日常出海",
    "GEOSITE,telegram,🚀 日常出海",
    "GEOIP,telegram,🚀 日常出海,no-resolve",
    "GEOSITE,twitter,🚀 日常出海",
    "GEOSITE,x,🚀 日常出海",
    "GEOIP,twitter,🚀 日常出海,no-resolve",
    "GEOIP,facebook,🚀 日常出海,no-resolve",

    "GEOSITE,apple-cn,DIRECT",
    "GEOSITE,icloud,DIRECT",
    "GEOSITE,apple,DIRECT",
    "GEOSITE,microsoft@cn,DIRECT",
    "GEOSITE,microsoft,DIRECT",
    "GEOSITE,steam@cn,DIRECT",
    "GEOSITE,category-games@cn,DIRECT",
    "GEOSITE,steam,🚀 日常出海",

    "GEOSITE,cn,DIRECT",
    "GEOSITE,tld-cn,DIRECT",
    "DOMAIN-SUFFIX,cn,DIRECT",
    "GEOSITE,gfw,🚀 日常出海",
    "GEOSITE,geolocation-!cn,🚀 日常出海",
    "GEOIP,cn,DIRECT",
    "MATCH,🚀 日常出海",
  ];
}

function buildMultiProviderGroups(providerNames) {
  const baseExclude = USER_OPTIONS.excludeHighMultiplierInAuto
    ? "([4-9]|[1-9]\\d+)\\s*[xX倍]|测试|\\btest\\b"
    : "测试|\\btest\\b";
  const RE2_AUTO_EXCLUDE = `(?i)${baseExclude}`;
  const RE2_DAILY_EXCLUDE = USER_OPTIONS.excludeCheapTransitInAuto
    ? `(?i)${baseExclude}|中转|直连`
    : RE2_AUTO_EXCLUDE;

  const pickActiveProviders = (orderedAllowed) => {
    if (!Array.isArray(orderedAllowed) || orderedAllowed.length === 0) {
      return providerNames;
    }
    const matched = orderedAllowed.filter((p) => providerNames.includes(p));
    return matched.length > 0 ? matched : providerNames;
  };

  const asiaProvs = pickActiveProviders(USER_OPTIONS.asiaProviders);

  const hasWhitelist = Boolean(USER_OPTIONS.verifiedCleanWhitelistRegex);
  const RE2_CLEAN_GLOBAL_FILTER = hasWhitelist
    ? `(?i)(${USER_OPTIONS.verifiedCleanWhitelistRegex})`
    : AI_DEFAULT_NON_RESTRICTED_RE2;
  const RE2_CLEAN_AUTO_EXCLUDE = USER_OPTIONS.pollutedOrUnstableCleanRegex
    ? `(?i)${baseExclude}|${USER_OPTIONS.pollutedOrUnstableCleanRegex}`
    : RE2_AUTO_EXCLUDE;
  const RE2_CLEAN_MANUAL_EXCLUDE = USER_OPTIONS.pollutedOrUnstableCleanRegex
    ? `(?i)测试|\\btest\\b|${USER_OPTIONS.pollutedOrUnstableCleanRegex}`
    : "(?i)测试|\\btest\\b";

  const corridorMap = {
    east: "(?i)香港|日本|台湾|新加坡|韩国|🇭🇰|🇯🇵|🇹🇼|🇸🇬|🇰🇷|\\b(HK|JP|TW|SG|KR)\\b",
    south: "(?i)香港|台湾|新加坡|🇭🇰|🇹🇼|🇸🇬|\\b(HK|TW|SG)\\b",
    north: "(?i)日本|韩国|香港|新加坡|🇯🇵|🇰🇷|🇭🇰|🇸🇬|\\b(JP|KR|HK|SG)\\b",
    inland: "(?i)香港|新加坡|日本|台湾|🇭🇰|🇸🇬|🇯🇵|🇹🇼|\\b(HK|SG|JP|TW)\\b",
  };
  const RE2_CORRIDOR = corridorMap[USER_OPTIONS.corridor] || corridorMap.east;

  const asiaChain = [];
  const cleanGlobalChain = [];
  const hiddenInternalGroups = [];

  const globalCleanProvs = pickActiveProviders(
    USER_OPTIONS.cleanProvidersByCountry.ALL
  );
  const fixedPrimarySet = new Set(USER_OPTIONS.fixedPrimaryCleanProviders || []);
  const filterOutFixedPrimary = (provs) => {
    const rest = provs.filter((p) => !fixedPrimarySet.has(p));
    return rest.length > 0 ? rest : provs;
  };
  const poolCleanProvs = filterOutFixedPrimary(globalCleanProvs);

  asiaProvs.forEach((prov, idx) => {
    const isPrimary = idx === 0;
    const asiaId = `_内部_${prov}_日常亚太`;
    asiaChain.push(asiaId);
    hiddenInternalGroups.push({
      name: asiaId,
      ...(isPrimary ? URL_TEST_EAGER : URL_TEST_LAZY),
      use: [prov],
      filter: RE2_CORRIDOR,
      "exclude-filter": RE2_DAILY_EXCLUDE,
    });
  });

  poolCleanProvs.forEach((prov) => {
    const cleanAllId = `_内部_${prov}_纯净全区`;
    cleanGlobalChain.push(cleanAllId);
    hiddenInternalGroups.push({
      name: cleanAllId,
      ...URL_TEST_AI_STRICT,
      use: [prov],
      filter: RE2_CLEAN_GLOBAL_FILTER,
      "exclude-filter": RE2_CLEAN_AUTO_EXCLUDE,
    });
  });

  // Build regional clean pairs (容灾 + 极速) for Top-2 fastest verified non-US countries + US
  const cleanCountries = unique([...USER_OPTIONS.cleanTopCountries.slice(0, 2), "US"]);
  const cleanRegionalQuickNames = [];
  const cleanRegionalGroups = [];
  let preferredFailoverName = null;

  for (const cc of cleanCountries) {
    const meta = COUNTRY_META[cc];
    if (!meta) continue;
    const validProvs =
      USER_OPTIONS.cleanProvidersByCountry[cc] || providerNames;
    if (!validProvs || validProvs.length === 0) continue;

    const ccChain = [];
    const hasFixedInCc = validProvs.some((p) => fixedPrimarySet.has(p));
    for (const prov of validProvs) {
      const gid = `_内部_${prov}_纯净_${cc}`;
      ccChain.push(gid);
      hiddenInternalGroups.push({
        name: gid,
        ...(fixedPrimarySet.has(prov) ? URL_TEST_FIXED_PRIMARY : URL_TEST_AI_STRICT),
        use: [prov],
        filter: meta.re2,
        "exclude-filter": RE2_CLEAN_AUTO_EXCLUDE,
      });
    }

    const failoverName = `${meta.label}纯净容灾`;
    const fastName = `${meta.label}纯净极速`;
    if (
      USER_OPTIONS.preferredCleanRegion &&
      USER_OPTIONS.preferredCleanRegion.toUpperCase() === cc
    ) {
      preferredFailoverName = failoverName;
    }
    cleanRegionalQuickNames.push(failoverName, fastName);
    cleanRegionalGroups.push(
      {
        name: failoverName,
        ...(hasFixedInCc ? FALLBACK_FIXED_PRIMARY : FALLBACK_AI_STRICT),
        proxies: ccChain,
      },
      {
        name: fastName,
        ...URL_TEST_AI_STRICT,
        use: filterOutFixedPrimary(validProvs),
        filter: meta.re2,
        "exclude-filter": RE2_CLEAN_AUTO_EXCLUDE,
      }
    );
  }

  const regionShortcuts = [
    "🇭🇰 香港自动",
    "🇯🇵 日本自动",
    "🇹🇼 台湾自动",
    "🇸🇬 新加坡自动",
    "🇺🇸 美国自动",
  ];

  const cleanGroupOrder = unique([
    preferredFailoverName,
    "🛡️ 纯净自动容灾 (主力优先)",
    "⚡ 纯净自动极速 (全场最快)",
    ...cleanRegionalQuickNames,
  ]);

  return [
    // ========== 5 Minimalist Visible UI Cards ==========
    {
      name: "🚀 日常出海",
      type: "select",
      proxies: [
        "🛡️ 自动容灾 (主力优先·省流量)",
        "⚡ 极速混选 (多机场谁快用谁)",
        ...regionShortcuts,
        "📋 手动选节点",
        "DIRECT",
      ],
    },
    // 💎 纯净节点: AI + Google Core Ecosystem (anti-region-drift & anti-"送中")
    {
      name: "💎 纯净节点",
      type: "select",
      proxies: cleanGroupOrder,
      use: globalCleanProvs,
      filter: RE2_CLEAN_GLOBAL_FILTER,
      "exclude-filter": RE2_CLEAN_MANUAL_EXCLUDE,
    },
    // 📺 视频流媒体: defaults to ⚡ 纯净自动极速 (fast 1x non-"送中" nodes, avoids burning 3x US quota)
    {
      name: "📺 视频流媒体",
      type: "select",
      proxies: [
        "⚡ 纯净自动极速 (全场最快)",
        "💎 纯净节点",
        "🚀 日常出海",
        ...regionShortcuts,
        "📋 手动选节点",
      ],
    },
    {
      name: "📋 手动选节点",
      type: "select",
      use: providerNames,
    },
    {
      name: "🛑 广告拦截",
      type: "select",
      proxies: ["REJECT", "DIRECT"],
    },

    // ========== Hidden Automatic Engine Groups ==========
    {
      name: "🛡️ 自动容灾 (主力优先·省流量)",
      ...FALLBACK_HIDDEN,
      proxies: asiaChain,
    },
    {
      name: "⚡ 极速混选 (多机场谁快用谁)",
      ...URL_TEST_LAZY,
      use: asiaProvs,
      filter: RE2_CORRIDOR,
      "exclude-filter": RE2_DAILY_EXCLUDE,
    },
    {
      name: "🛡️ 纯净自动容灾 (主力优先)",
      ...FALLBACK_AI_STRICT,
      proxies: cleanGlobalChain,
    },
    {
      name: "⚡ 纯净自动极速 (全场最快)",
      ...URL_TEST_AI_STRICT,
      use: poolCleanProvs,
      filter: RE2_CLEAN_GLOBAL_FILTER,
      "exclude-filter": RE2_CLEAN_AUTO_EXCLUDE,
    },
    ...cleanRegionalGroups,
    { name: "🇭🇰 香港自动", ...URL_TEST_LAZY, use: asiaProvs, filter: COUNTRY_META.HK.re2, "exclude-filter": RE2_DAILY_EXCLUDE },
    { name: "🇯🇵 日本自动", ...URL_TEST_LAZY, use: asiaProvs, filter: COUNTRY_META.JP.re2, "exclude-filter": RE2_DAILY_EXCLUDE },
    { name: "🇹🇼 台湾自动", ...URL_TEST_LAZY, use: asiaProvs, filter: COUNTRY_META.TW.re2, "exclude-filter": RE2_DAILY_EXCLUDE },
    { name: "🇸🇬 新加坡自动", ...URL_TEST_LAZY, use: asiaProvs, filter: COUNTRY_META.SG.re2, "exclude-filter": RE2_DAILY_EXCLUDE },
    {
      name: "🇺🇸 美国自动",
      ...URL_TEST_AI_STRICT,
      use: filterOutFixedPrimary(USER_OPTIONS.cleanProvidersByCountry.US || providerNames),
      filter: COUNTRY_META.US.re2,
      "exclude-filter": RE2_CLEAN_AUTO_EXCLUDE,
    },
    ...hiddenInternalGroups,
  ];
}

function main(config, profileName) {
  if (!config) return config;

  const providerObj = config["proxy-providers"];
  if (
    providerObj &&
    typeof providerObj === "object" &&
    Object.keys(providerObj).length > 0
  ) {
    config.ipv6 = USER_OPTIONS.enableIPv6;
    config.dns = buildDnsConfig();
    config["proxy-groups"] = buildMultiProviderGroups(Object.keys(providerObj));
    config.rules = buildRules();
    return config;
  }

  if (!Array.isArray(config.proxies)) return config;
  if (USER_OPTIONS.extraLocalProxies.length > 0) {
    config.proxies.push(...USER_OPTIONS.extraLocalProxies);
  }
  if (config.proxies.length === 0) return config;

  const allRealNames = config.proxies
    .map((p) => (p && typeof p.name === "string" ? p.name : ""))
    .filter((n) => n && !INFO_NODE_REGEX.test(n));
  if (allRealNames.length === 0) return config;

  const isAutoCandidate = (name) =>
    (!USER_OPTIONS.excludeHighMultiplierInAuto ||
      !HIGH_MULTIPLIER_REGEX.test(name)) &&
    !TEST_NODE_REGEX.test(name);

  const pickRegionAuto = (regex) => {
    const matched = allRealNames.filter((n) => regex.test(n));
    const normal = matched.filter(isAutoCandidate);
    const pool = normal.length > 0 ? normal : matched;
    if (USER_OPTIONS.excludeCheapTransitInAuto) {
      const noCheap = pool.filter((n) => !CHEAP_TRANSIT_REGEX.test(n));
      if (noCheap.length > 0) return sortByQuality(noCheap);
    }
    return sortByQuality(pool);
  };

  const whiteRe = USER_OPTIONS.verifiedCleanWhitelistRegex
    ? new RegExp(USER_OPTIONS.verifiedCleanWhitelistRegex, "i")
    : null;
  const badCleanRe = USER_OPTIONS.pollutedOrUnstableCleanRegex
    ? new RegExp(USER_OPTIONS.pollutedOrUnstableCleanRegex, "i")
    : null;

  const isCleanNode = (n) => {
    if (TEST_NODE_REGEX.test(n)) return false;
    if (whiteRe) return whiteRe.test(n);
    return AI_DEFAULT_NON_RESTRICTED_JS.test(n) && (!badCleanRe || !badCleanRe.test(n));
  };

  const cleanAll = sortByQuality(allRealNames.filter(isCleanNode));
  const cleanAutoRaw = cleanAll.filter(isAutoCandidate);
  const cleanAuto = cleanAutoRaw.length > 0 ? cleanAutoRaw : cleanAll;

  const singleCleanQuickGroups = [];
  const singleCleanQuickNames = [];
  if (cleanAuto.length > 0) {
    singleCleanQuickGroups.push({
      name: "⚡ 纯净自动极速",
      ...URL_TEST_AI_STRICT,
      proxies: cleanAuto,
    });
    singleCleanQuickNames.push("⚡ 纯净自动极速");
  }

  const cleanCountries = unique([...USER_OPTIONS.cleanTopCountries.slice(0, 2), "US"]);
  let singlePreferredGroup = null;
  for (const cc of cleanCountries) {
    const meta = COUNTRY_META[cc];
    if (!meta) continue;
    const ccNodes = cleanAuto.filter((n) => meta.js.test(n));
    const fallbackCcNodes = ccNodes.length > 0 ? ccNodes : cleanAll.filter((n) => meta.js.test(n));
    if (fallbackCcNodes.length > 0) {
      const gname = `${meta.label}纯净极速`;
      singleCleanQuickGroups.push({
        name: gname,
        ...URL_TEST_AI_STRICT,
        proxies: fallbackCcNodes,
      });
      singleCleanQuickNames.push(gname);
      if (
        USER_OPTIONS.preferredCleanRegion &&
        USER_OPTIONS.preferredCleanRegion.toUpperCase() === cc
      ) {
        singlePreferredGroup = gname;
      }
    }
  }

  const hkAuto = pickRegionAuto(COUNTRY_META.HK.js);
  const jpAuto = pickRegionAuto(COUNTRY_META.JP.js);
  const twAuto = pickRegionAuto(COUNTRY_META.TW.js);
  const sgAuto = pickRegionAuto(COUNTRY_META.SG.js);
  const usCleanPool = cleanAuto.filter((n) => COUNTRY_META.US.js.test(n));
  const usAuto = usCleanPool.length > 0 ? usCleanPool : pickRegionAuto(COUNTRY_META.US.js);

  const corridorRegex =
    CORRIDOR_PATTERNS[USER_OPTIONS.corridor] || CORRIDOR_PATTERNS.east;
  const corridorPool = pickRegionAuto(corridorRegex);
  const generalAutoPool =
    corridorPool.length > 0
      ? corridorPool
      : sortByQuality(
          allRealNames.filter(isAutoCandidate).length > 0
            ? allRealNames.filter(isAutoCandidate)
            : allRealNames
        );

  const regionGroups = [];
  const regionNames = [];
  const addRegionGroup = (name, nodes, isStrict) => {
    if (nodes.length > 0) {
      regionGroups.push({
        name,
        ...(isStrict ? URL_TEST_AI_STRICT : URL_TEST_LAZY),
        proxies: nodes,
      });
      regionNames.push(name);
    }
  };

  addRegionGroup("🇭🇰 香港自动", hkAuto, false);
  addRegionGroup("🇯🇵 日本自动", jpAuto, false);
  addRegionGroup("🇹🇼 台湾自动", twAuto, false);
  addRegionGroup("🇸🇬 新加坡自动", sgAuto, false);
  addRegionGroup("🇺🇸 美国自动", usAuto, true);

  const extraNames = USER_OPTIONS.extraLocalProxies.map((p) => p.name);

  config.ipv6 = USER_OPTIONS.enableIPv6;
  config.dns = buildDnsConfig();
  config["proxy-groups"] = [
    {
      name: "🚀 日常出海",
      type: "select",
      proxies: unique([
        "⚡ 自动优选",
        ...regionNames,
        ...extraNames,
        "📋 手动选节点",
        "DIRECT",
      ]),
    },
    {
      name: "💎 纯净节点",
      type: "select",
      proxies: unique([
        ...extraNames,
        singlePreferredGroup,
        ...singleCleanQuickNames,
        ...cleanAll,
      ]),
    },
    {
      name: "📺 视频流媒体",
      type: "select",
      proxies: unique([
        singleCleanQuickNames.includes("⚡ 纯净自动极速") ? "⚡ 纯净自动极速" : null,
        "💎 纯净节点",
        "🚀 日常出海",
        ...regionNames,
        "📋 手动选节点",
      ]),
    },
    {
      name: "📋 手动选节点",
      type: "select",
      proxies: allRealNames,
    },
    {
      name: "🛑 广告拦截",
      type: "select",
      proxies: ["REJECT", "DIRECT"],
    },
    {
      name: "⚡ 自动优选",
      ...URL_TEST_EAGER,
      proxies: generalAutoPool,
    },
    ...singleCleanQuickGroups,
    ...regionGroups,
  ];
  config.rules = buildRules();
  return config;
}
