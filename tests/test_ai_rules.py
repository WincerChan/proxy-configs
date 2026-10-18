from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AiRulesTests(unittest.TestCase):
    def test_ai_category_precedes_general_service_rules(self):
        providers = (ROOT / "src/clash/30-rule-providers.yaml").read_text()
        self.assertIn("/geosite/category-ai-!cn.mrs", providers)
        self.assertIn("  ai_domain:", providers)
        rules = (ROOT / "src/clash/40-rules.yaml").read_text()
        for provider in ["google_domain", "microsoft_domain", "github_domain"]:
            self.assertLess(rules.index("RULE-SET,ai_domain,"),
                            rules.index("RULE-SET," + provider + ","))
        remote = (ROOT / "src/quanx/50-filter-remote.conf").read_text()
        ai = next(line for line in remote.splitlines() if "force-policy=🤖 AI" in line)
        self.assertIn("category-ai-!cn.list", ai)
        self.assertIn("opt-parser=true", ai)
        self.assertIn("update-interval=86400", ai)
        for tag in ["Google", "Microsoft", "GitHub", "Global"]:
            self.assertLess(remote.index(ai), remote.index("tag=" + tag + ","))

    def test_claude_fallbacks_and_no_broad_ai_keywords(self):
        clash = (ROOT / "src/clash/40-rules.yaml").read_text()
        qx = (ROOT / "src/quanx/70-filter-local.conf").read_text()
        for domain in ["anthropic.com", "clau.de", "claude.ai", "claude.com",
                       "claude.dev", "claudeusercontent.com", "claudemcpclient.com", "claudemcpcontent.com"]:
            self.assertIn(f"DOMAIN-SUFFIX,{domain},🧠 Claude", clash)
            self.assertIn(f"host-suffix, {domain}, 🧠 Claude, via-interface=%TUN%", qx)
            self.assertNotIn(f"DOMAIN-SUFFIX,{domain},🤖 AI", clash)
            self.assertNotIn(f"host-suffix, {domain}, 🤖 AI", qx)
            self.assertLess(clash.index(f"DOMAIN-SUFFIX,{domain},🧠 Claude"),
                            clash.index("RULE-SET,ai_domain,"))
        self.assertFalse(any("DOMAIN-KEYWORD" in line and ("🤖 AI" in line or ",🧠 Claude" in line)
                             for line in clash.splitlines()))
        self.assertFalse(any("host-keyword" in line and ("🤖 AI" in line or ", 🧠 Claude" in line)
                             for line in qx.splitlines()))

    def test_claude_provider_precedes_combined_ai_provider(self):
        providers = (ROOT / "src/clash/30-rule-providers.yaml").read_text()
        self.assertIn("  claude_domain:", providers)
        self.assertIn("/geosite/anthropic.mrs", providers)
        rules = (ROOT / "src/clash/40-rules.yaml").read_text()
        self.assertLess(rules.index("RULE-SET,claude_domain,🧠 Claude"),
                        rules.index("RULE-SET,ai_domain,🤖 AI"))
        remote = (ROOT / "src/quanx/50-filter-remote.conf").read_text()
        claude = next(line for line in remote.splitlines() if "force-policy=🧠 Claude," in line)
        self.assertIn("/geosite/anthropic.list#type=domain-set", claude)
        self.assertIn("opt-parser=true", claude)
        self.assertIn("update-interval=86400", claude)
        self.assertLess(remote.index(claude), remote.index("category-ai-!cn.list"))
