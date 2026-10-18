import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

from test_build_release import ROOT, load_build_release
from test_quanx_policy import load_static_policies


SERVICE_HOSTS = {"cpa.itswincer.net": "⌨️ CPA", "ddddpool.uk": "⛓️ DDDD"}


def domain_match(kind, value, host):
    if kind == "DOMAIN":
        return host == value
    if kind == "DOMAIN-SUFFIX":
        return host == value or host.endswith("." + value)
    return False


class ServicePolicyTests(unittest.TestCase):
    def test_new_select_groups_are_independent_and_preserve_defaults(self):
        for prefix in ["src", "dist"]:
            clash_path = ROOT / ("src/clash/20-proxy-groups.yaml" if prefix == "src"
                                 else "dist/clash/clash-naixi-stable.yaml")
            qx_path = ROOT / ("src/quanx/20-policy.conf" if prefix == "src"
                              else "dist/quanx/quantumultx-naixi-stable.conf")
            groups = yaml.safe_load(clash_path.read_text())["proxy-groups"]
            policies = load_static_policies(qx_path)
            self.assertEqual(["land-jp"], policies["🤖 AI"])
            for name, default in [("🧠 Claude", "land-jp"), ("⌨️ CPA", "🇯🇵 日本自动"),
                                  ("⛓️ DDDD", "🇯🇵 日本自动")]:
                with self.subTest(prefix=prefix, name=name):
                    matching = [group for group in groups if group["name"] == name]
                    self.assertEqual(1, len(matching))
                    group = matching[0]
                    self.assertEqual("select", group["type"])
                    self.assertEqual(default, group["proxies"][0])
                    self.assertIn("🧭 节点选择", group["proxies"])
                    self.assertIn("DIRECT", group["proxies"])
                    self.assertNotIn("🤖 AI", group["proxies"])
                    self.assertEqual(group["proxies"],
                                     ["DIRECT" if p == "direct" else p for p in policies[name]])

    def test_custom_hosts_match_exactly_without_claiming_other_hosts(self):
        clash = yaml.safe_load((ROOT / "dist/clash/clash-naixi-stable.yaml").read_text())
        qx = (ROOT / "dist/quanx/quantumultx-naixi-stable.conf").read_text()
        for host, policy in SERVICE_HOSTS.items():
            with self.subTest(host=host):
                assigned = [rule for rule in clash["rules"] if rule.split(",")[-1] == policy]
                self.assertEqual([f"DOMAIN,{host},{policy}"], assigned)
                self.assertLess(clash["rules"].index(assigned[0]),
                                clash["rules"].index("RULE-SET,ai_domain,🤖 AI"))
                qx_assigned = [line for line in qx.splitlines()
                               if line.startswith("host") and line.endswith(", " + policy)]
                self.assertEqual([f"host, {host}, {policy}"], qx_assigned)

    def test_claude_wins_over_overlapping_ai_and_retains_local_fallback(self):
        clash = yaml.safe_load((ROOT / "dist/clash/clash-naixi-stable.yaml").read_text())
        claude_hosts = ["api.anthropic.com", "claude.ai", "platform.claude.com", "claude.dev",
                        "clau.de", "files.claudeusercontent.com", "claudemcpclient.com",
                        "claudemcpcontent.com", "servd-anthropic-website.b-cdn.net"]
        ai_hosts = ["chatgpt.com", "api.openai.com", "perplexity.ai", "gemini.google.com"]
        # Both providers contain Claude: the first matching rule must own the traffic.
        for remote_available in [True, False]:
            sets = {"ai_domain": set(claude_hosts + ai_hosts)}
            if remote_available:
                sets["claude_domain"] = set(claude_hosts)

            def route(host):
                for rule in clash["rules"]:
                    kind, *fields = rule.split(",")
                    if kind == "MATCH":
                        return fields[0]
                    value, target = fields[:2]
                    if (kind == "RULE-SET" and host in sets.get(value, set())
                            or domain_match(kind, value, host)):
                        return target

            for host in claude_hosts if remote_available else claude_hosts[:-1]:
                with self.subTest(remote_available=remote_available, host=host):
                    self.assertEqual("🧠 Claude", route(host))
            for host in ai_hosts:
                self.assertEqual("🤖 AI", route(host))
            for host, target in SERVICE_HOSTS.items():
                self.assertEqual(target, route(host))
                self.assertNotEqual(target, route("sub." + host))
                self.assertNotEqual(target, route(host + ".example"))

    def test_latch_exports_three_independent_policies_and_can_override_claude(self):
        build = load_build_release()
        document = yaml.safe_load((ROOT / "dist/latch/latch-naixi-stable.yaml").read_text())
        policies = {policy["name"]: policy for policy in document["policy-groups"]}
        self.assertEqual("land-jp", policies["🧠 Claude"]["target"])
        self.assertEqual(["claude_domain"], policies["🧠 Claude"]["rule-sets"])
        names = list(policies)
        self.assertLess(names.index("🧠 Claude"), names.index("🤖 AI"))
        provider = document["rule-providers"]["claude_domain"]
        self.assertEqual("domain", provider["behavior"])
        self.assertTrue(provider["url"].endswith("/geosite/anthropic.yaml"))
        for host, name in SERVICE_HOSTS.items():
            self.assertEqual("🇯🇵 日本自动", policies[name]["target"])
            self.assertEqual(["DOMAIN," + host], policies[name]["conditions"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "src", root / "src")
            profile = root / "src/latch/profile.json"
            settings = json.loads(profile.read_text())
            settings["policyTargets"].update({"🧠 Claude": "🇺🇸 美国自动", "⌨️ CPA": "DIRECT"})
            profile.write_text(json.dumps(settings))
            changed = {p["name"]: p for p in build.latch_document(root)["policy-groups"]}
            self.assertEqual("🇺🇸 美国自动", changed["🧠 Claude"]["target"])
            self.assertEqual("DIRECT", changed["⌨️ CPA"]["target"])
            self.assertEqual("🇯🇵 日本自动", changed["⛓️ DDDD"]["target"])
            self.assertEqual("land-jp", changed["🤖 AI"]["target"])
