#!/usr/bin/env python3
"""Offline unit, mock, snippet, and link tests for video-api-cost-calculator.

Zero third-party dependencies (Python 3.8+ stdlib; uses Node if available for JS tests).
Run: python3 scripts/test_calculator.py
"""

import ast
import contextlib
import io
import html
import json
import os
import pathlib
import py_compile
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from html.parser import HTMLParser
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import sync_pricing  # noqa: E402
import video_cost  # noqa: E402

BACKUP_URL = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays"
EXPECTED_PARTNER_URL = BACKUP_URL + "&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027"

COMPETITOR_MODEL_IDS = {
    "bytedance/seedance-2.6",
    "bytedance/seedance-2.6-flash",
    "seedance-2.6/text-to-video",
    "seedance-2.6/image-to-video",
    "seedance-2.6/reference-to-video",
    "seedance-2.6-flash/text-to-video",
    "seedance-2.6-flash/image-to-video",
    "seedance-2.6-flash/reference-to-video",
    "dreamina-seedance-2-6-261215",
    "dreamina-seedance-2-6-flash-261215",
}


class PageInspector(HTMLParser):
    def __init__(self):
        super(PageInspector, self).__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()
        self.h1_count = 0
        self.h2_count = 0
        self.add_model_buttons = []
        self.canonical = None
        self.html_lang = None
        self.ld_json_blobs = []
        self.visible_chunks = []
        self._skip_depth = 0
        self._in_ld_json = False
        self._ld_buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "a":
            self.links.append(a)
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "h2":
            self.h2_count += 1
        if "id" in a:
            self.ids.add(a["id"])
        if "data-add-model" in a:
            self.add_model_buttons.append(a["data-add-model"])
        if tag in ("script", "style"):
            self._skip_depth += 1
            if tag == "script" and a.get("type") == "application/ld+json":
                self._in_ld_json = True
                self._ld_buf = []

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1
            if tag == "script" and self._in_ld_json:
                self.ld_json_blobs.append("".join(self._ld_buf))
                self._in_ld_json = False

    def handle_data(self, data):
        if self._in_ld_json:
            self._ld_buf.append(data)
        if self._skip_depth == 0 and data.strip():
            self.visible_chunks.append(data)


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class TagBalance(HTMLParser):
    def __init__(self):
        super(TagBalance, self).__init__()
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(("extra_close", tag, self.getpos()))
            return
        open_tag, pos = self.stack.pop()
        if open_tag != tag:
            self.errors.append(("mismatch", open_tag, pos, tag, self.getpos()))


class CalculatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog_path = REPO_ROOT / "data" / "video-pricing.json"
        cls.catalog = json.loads(cls.catalog_path.read_text(encoding="utf-8"))
        cls.models = cls.catalog["models"]
        cls.by_id = {m["id"]: m for m in cls.models}
        cls.bench = cls.catalog["seedance_2_6_market_benchmark"]
        cls.index_html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
        cls.ja_html = (REPO_ROOT / "ja" / "index.html").read_text(encoding="utf-8")

    def test_usable_clip_pricing_and_durations(self):
        expected = {
            "kling-v4-5-preview": (3, 45, {"480p_audio_noref": 0.05882, "1080p_audio_noref": 0.2206}),
            "happywan": (2, 45, {"480p": 0.0441, "720p": 0.0882, "1080p": 0.1765}),
            "MiniMax-H3-SelfHosted": (4, 15, {"480p": 0.0437, "1080p": 0.0735}),
            "MiniMax-H3": (4, 15, {"768p": 0.08, "2k": 0.13}),
            "dreamina-seedance-2-5-260628": (4, 30, {"720p_with_ref": 6.4, "1080p_with_ref": 7}),
        }
        self.assertEqual(self.by_id["kling-v4-5-preview"]["default_tier"], "1080p_audio_noref")
        for mid, (low, high, rates) in expected.items():
            m = self.by_id[mid]
            self.assertEqual((m["min_seconds"], m["max_seconds"]), (low, high))
            for tier, value in rates.items():
                self.assertEqual(m["rates"][tier], value)
        self.assertNotIn("muse-video-2.0", self.by_id)
        self.assertFalse(self.catalog["external_benchmarks"]["muse-video-2.0"]["hosted_on_hopbase"])

    def test_usable_clip_math_and_savings(self):
        r = video_cost.usable_clip(self.catalog)
        self.assertEqual(r["blind_1080p_usd"], 4.412)
        self.assertEqual(r["two_stage_usd"], 1.9853)
        self.assertEqual(r["savings_usd"], 2.4267)
        self.assertEqual(r["savings_pct"], 55.0)
        self.assertEqual(r["external_benchmarks"]["economy_usd"], 0.5)
        r = video_cost.usable_clip(self.catalog, drafts=0, finals=2, reference_seconds=5)
        self.assertEqual(r["savings_usd"], 0)
        self.assertEqual(r["two_stage_usd"], 2.206)  # Kling output only
        self.assertEqual(r["external_benchmarks"]["meta_muse_720p_usd"], 1.6)
        self.assertEqual(r["minimax_h3_usd"], {"768p": 1.6, "2k": 2.6})

    def test_reference_input_on_every_attempt(self):
        r = video_cost.usable_clip(self.catalog, "MiniMax-H3-SelfHosted", reference_seconds=5,
                                   economy_input_rate="0.08")
        self.assertEqual(r["blind_1080p_usd"], 2.94)
        self.assertEqual(r["two_stage_usd"], 2.046)
        self.assertEqual(r["external_benchmarks"]["economy_usd"], 4.5)
        self.assertEqual(r["external_benchmarks"]["meta_muse_720p_usd"], 3.2)
        r = video_cost.usable_clip(self.catalog, "happywan", seconds=2, reference_seconds=2, finals=2)
        self.assertEqual(r["two_stage_usd"], 1.9412)
        self.assertIsNone(r["external_benchmarks"]["meta_muse_720p_usd"])
        self.assertIsNone(r["minimax_h3_usd"]["768p"])

    def test_usable_cli_json_and_validation(self):
        cmd = [sys.executable, str(REPO_ROOT / "video_cost.py"), "--usable-clip"]
        self.assertIn(EXPECTED_PARTNER_URL, subprocess.check_output(cmd, text=True))
        result = subprocess.check_output(cmd + ["--json", "--route", "happywan", "--finals", "2",
                                                "--reference-seconds", "2", "--economy-rate", "0.025"], text=True)
        self.assertEqual(json.loads(result), video_cost.usable_clip(
            self.catalog, "happywan", finals=2, reference_seconds=2, economy_rate="0.025"))
        for flags in [["--drafts", "-1"], ["--seconds", "2"], ["--seconds", "46"], ["--finals", "0"],
                      ["--reference-seconds", "-1"], ["--route", "MiniMax-H3-SelfHosted", "--seconds", "16"],
                      ["--economy-rate", "nan"], ["--economy-input-rate", "-1"], ["--economy-retakes", "3.5"]]:
            proc = subprocess.run(cmd + flags, text=True, capture_output=True)
            self.assertEqual(proc.returncode, 2, flags)
            self.assertNotIn("Traceback", proc.stderr)

    def test_embedded_json_and_node_check(self):
        for page in (self.index_html, self.ja_html):
            self.assertNotRegex(page, r"<script[^>]+src=")
            for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", page, re.S):
                if "json" in attrs:
                    payload = json.loads(body)
                    if "embedded-pricing-data" in attrs:
                        self.assertEqual(payload, self.catalog)
                    if "usable-data" in attrs:
                        self.assertEqual(payload["meta"], self.catalog["external_benchmarks"]["muse-video-2.0"])
                        for key, value in payload["models"].items():
                            self.assertEqual(value, self.by_id[key])
                else:
                    subprocess.run(["node", "--check"], input=body, text=True, check=True)

    def _run_usable_page(self, page, search=""):
        harness = r"""
const fs = require('fs'), vm = require('vm');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
let change, ready;
const links = data.hrefs.map(href => ({href}));
const fields = {
  "usable-data": {textContent: data.catalog},
  "uc-inputs": {querySelectorAll: () => [], addEventListener: (_, callback) => {change = callback;}}
};
const el = id => fields[id] || (fields[id] = {});
const document = {
  documentElement: {lang: data.lang}, getElementById: el,
  addEventListener(type, callback) { if (type === "DOMContentLoaded") ready = callback; },
  querySelectorAll(selector) { return selector === "a[href]" ? links : []; }
};
const window = {location: {search: data.search}};
const result = [];
for (const route of data.routes) {
  for (const reference of [0, 5]) {
    const params = {route, reference, seconds:5, drafts:3, finals:2, rate:0.01, retakes:9, "input-rate":0.08};
    for (const [key, value] of Object.entries(params)) el('uc-' + key).value = value;
    if (change) change();
    else {
      vm.runInNewContext(data.script, {document, window, URL, URLSearchParams});
      window.location.search = "?utm_campaign=stale";
      if (ready) ready();
    }
    result.push(["blind","routed","economy","save","meta","h3"].map(k => el("uc-"+k).textContent));
  }
}
process.stdout.write(JSON.stringify({rows: result, hrefs: links.map(link => link.href)}));
"""
        inspector = PageInspector()
        inspector.feed(page)
        hrefs = [a["href"] for a in inspector.links if "href" in a]
        data = dict(lang=inspector.html_lang, routes=video_cost.ROUTES, search=search, hrefs=hrefs,
                    catalog=re.search(r'id="usable-data">(.*?)</script>', page, re.S)[1],
                    script=re.search(r'id="usable-script">(.*?)</script>', page, re.S)[1])
        return hrefs, self._run_node_with_input(harness, json.dumps(data))

    def _check_signup_links(self, search, expected):
        for page in (self.index_html, self.ja_html):
            before, result = self._run_usable_page(page, search)
            section = re.search(r'<section id="usable-clip".*?</section>', page, re.S)[0]
            self.assertIn('href="' + EXPECTED_PARTNER_URL + '"', section)
            self.assertIn('id="uc-backup" href="' + BACKUP_URL + '"', section)
            self.assertEqual(before.count(BACKUP_URL), 1)
            self.assertEqual(result["hrefs"], [expected if h == EXPECTED_PARTNER_URL else h for h in before])

    def test_signup_defaults(self):
        self._check_signup_links("", EXPECTED_PARTNER_URL)

    def test_signup_creator_tags(self):
        self._check_signup_links("?utm_source=ig_reels&utm_campaign=marceljedidi",
                                 BACKUP_URL + "&utm_source=ig_reels&utm_medium=calculator&utm_campaign=marceljedidi")
        self._check_signup_links("?utm_medium=creator&utm_content=Reel-1.a",
                                 EXPECTED_PARTNER_URL.replace("calculator", "creator") + "&utm_content=Reel-1.a")

    def test_signup_locked_destination(self):
        self._check_signup_links("?inv=other&inv=&tab=login&utm_source=x&utm_campaign=a%26inv%3Dbad&redirect=evil",
                                 EXPECTED_PARTNER_URL.replace("github", "x"))

    def test_signup_invalid_tags(self):
        self._check_signup_links("?utm_source=&utm_medium=bad+value&utm_campaign=%3Cx%3E&utm_content=" + "a" * 65,
                                 EXPECTED_PARTNER_URL)
        self._check_signup_links("?utm_content=" + "a" * 64, EXPECTED_PARTNER_URL + "&utm_content=" + "a" * 64)

    def test_usable_js_matches_python(self):
        for page in (self.index_html, self.ja_html):
            _, result = self._run_usable_page(page)
            rows = result["rows"]
            for route in video_cost.ROUTES:
                for ref in (0, 5):
                    r = video_cost.usable_clip(self.catalog, route, finals=2, reference_seconds=ref,
                                               economy_input_rate=0.08)
                    blind, staged, economy, save, meta, h3 = rows.pop(0)
                    self.assertEqual(float(blind[1:]), r["blind_1080p_usd"])
                    self.assertEqual(float(staged[1:]), r["two_stage_usd"])
                    self.assertEqual(float(economy[1:]), r["external_benchmarks"]["economy_usd"])
                    self.assertIn(f"({r['savings_pct']:.2f}%)", save)
                    self.assertEqual(float(meta.split("$")[-1]), r["external_benchmarks"]["meta_muse_720p_usd"])
                    self.assertEqual(float(h3.split("$")[-1]), r["minimax_h3_usd"]["2k"])

    def test_01_py_compile(self):
        with tempfile.TemporaryDirectory() as td:
            for rel in ("video_cost.py", "scripts/sync_pricing.py", "scripts/test_calculator.py"):
                src = str(REPO_ROOT / rel)
                cfile = os.path.join(td, rel.replace("/", "_") + ".pyc")
                py_compile.compile(src, cfile=cfile, doraise=True)

    def test_02_models_purity_and_2_6_isolation(self):
        self.assertEqual(self.catalog["model_count"], len(self.models))
        self.assertEqual(len(self.by_id), len(self.models), "model IDs must be unique")
        self.assertEqual(self.catalog["model_count"], 39)
        self.assertEqual(len([m for m in self.models if m["platform"] == "seedance"]), 12)

        for m in self.models:
            self.assertTrue(m["id"])
            self.assertNotIn(m["id"], COMPETITOR_MODEL_IDS)
            self.assertFalse(sync_pricing.is_seedance_2_6_text(m["id"]), "HopBase has 0 Seedance 2.6 IDs on 2026-12-24")
            self.assertIn(m["default_tier"], m["rates"])
            self.assertTrue(m["rates"], "every model needs non-empty rates")
            self.assertTrue(m["submit_endpoint"].startswith("POST https://api.hop-base.com/"))
            self.assertIn("{task_id}", m["poll_endpoint"])

        avail = self.bench["hopbase_availability"]
        self.assertFalse(avail["listed_on_hopbase"])
        self.assertEqual(avail["model_count"], 0)
        self.assertEqual(avail["model_ids"], [])
        self.assertEqual(avail["seedance_family_model_count"], 12)
        self.assertEqual(avail["platform_entries_total"], 192)
        self.assertEqual(avail["unique_model_ids_total"], 179)

    def test_03_benchmark_exact_facts(self):
        self.assertEqual(self.catalog["fetched_at"], "2027-01-01")
        self.assertEqual(self.bench["competitor_prices_verified_at"], "2026-12-25")
        k45 = self.by_id["kling-v4-5-preview"]["rates"]
        self.assertAlmostEqual(k45["1080p_silent_noref"], 0.2206, places=12)
        self.assertAlmostEqual(k45["480p_silent_noref"], 0.05882, places=12)
        s25_rates = self.by_id["dreamina-seedance-2-5-260628"]["rates"]
        self.assertEqual(s25_rates["720p_no_ref"], 10.7)
        self.assertEqual(s25_rates["1080p_no_ref"], 11.7)
        offers = {o["id"]: o for o in self.bench["offers"]}
        self.assertEqual(len(offers), 7)

        rep = offers["replicate-seedance-2-6"]
        self.assertEqual(rep["list_rate_per_s_usd"], 0.2527)
        self.assertEqual(rep["list_5s_usd"], 1.2635)
        self.assertEqual(rep["list_15s_usd"], 3.7905)
        self.assertTrue(all("promo" not in o for o in offers.values()))
        self.assertIn("No 1080p", rep["other_tiers"])

        hi = offers["hiapi-seedance-2-6"]
        self.assertEqual(hi["status"], "online")
        self.assertEqual(hi["list_rate_per_s_usd"], 0.361)
        self.assertAlmostEqual(hi["list_5s_usd"], hi["list_rate_per_s_usd"] * 5, places=9)
        self.assertAlmostEqual(hi["list_15s_usd"], hi["list_rate_per_s_usd"] * 15, places=9)
        bp = offers["byteplus-seedance-2-6"]
        self.assertEqual(bp["list_rate_per_s_usd"], 0.25272)
        self.assertAlmostEqual(bp["list_5s_usd"], 11.70 * 108000 / 1e6, places=9)
        self.assertAlmostEqual(bp["list_15s_usd"], 11.70 * 324000 / 1e6, places=9)
        self.assertEqual(bp["role"], "upstream_anchor")

        repf = offers["replicate-seedance-2-6-flash"]
        self.assertEqual(repf["list_rate_per_s_usd"], 0.1015)
        self.assertEqual(repf["list_5s_usd"], 0.5075)
        self.assertEqual(repf["list_15s_usd"], 1.5225)

        bpf = offers["byteplus-seedance-2-6-flash"]
        self.assertAlmostEqual(bpf["list_5s_usd"], 4.70 * 108000 / 1e6, places=9)
        hif = offers["hiapi-seedance-2-6-flash"]
        self.assertEqual(hif["status"], "online")
        self.assertEqual(hif["list_rate_per_s_usd"], 0.0907)
        self.assertEqual(hif["list_5s_usd"], 0.4535)
        self.assertEqual(hif["list_15s_usd"], 1.3605)
        self.assertAlmostEqual(self.bench["summary"]["hiapi_flash_list_diff_vs_replicate_pct"], -10.64, places=2)

        ort = offers["openrouter-seedance-2-6"]
        self.assertEqual(ort["status"], "not_listed")

        self.assertAlmostEqual(self.bench["summary"]["hiapi_list_markup_over_replicate_pct"], 42.86, places=2)

        self.assertEqual(self.bench["partner_cta"]["url"], EXPECTED_PARTNER_URL)
        self.assertEqual(self.bench["partner_cta"]["top_up_short"], "$10 (~$10.67 w/ card fee)")

    def test_04_generator_sync_and_idempotency(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "ja").mkdir()
            (root / "data").mkdir()
            for rel in ("index.html", "README.md", "llms.txt", "ja/index.html"):
                shutil.copyfile(str(REPO_ROOT / rel), str(root / rel))

            sync_pricing.update_index_html(root / "index.html", self.catalog)
            sync_pricing.update_markdown_docs(root, self.catalog)
            sync_pricing.update_ja_html(root / "ja" / "index.html", self.catalog)

            snap1 = {}
            for rel in ("index.html", "README.md", "llms.txt", "ja/index.html"):
                got = (root / rel).read_bytes()
                committed = (REPO_ROOT / rel).read_bytes()
                self.assertEqual(got, committed, "{} differs from repo generator output".format(rel))
                snap1[rel] = got

            sync_pricing.update_index_html(root / "index.html", self.catalog)
            sync_pricing.update_markdown_docs(root, self.catalog)
            sync_pricing.update_ja_html(root / "ja" / "index.html", self.catalog)
            for rel in ("index.html", "README.md", "llms.txt", "ja/index.html"):
                self.assertEqual((root / rel).read_bytes(), snap1[rel], "{} not idempotent".format(rel))

    def test_05_mock_sync_and_future_listed_branch(self):
        # Self-contained mock payload built from committed catalog + synthetic chat platform group
        raw_live = {"data": []}
        by_plat = {}
        for m in self.models:
            by_plat.setdefault(m["platform"], []).append(
                {
                    "id": m["id"],
                    "name": m["name"],
                    "category": "video",
                    "price_unit": m["price_unit"],
                    "video_tokens": dict(m["rates"]),
                    "vendor": m["vendor"],
                    "series": m["series"],
                    "deployment": m["deployment"],
                }
            )
        for plat, items in by_plat.items():
            raw_live["data"].append({"platform": plat, "models": items})
        raw_live["data"].append({
            "platform": "claude",
            "models": [{"id": "claude-sonnet-5-5", "name": "Claude Sonnet", "category": "chat", "price_unit": "token"}],
        })

        seedance_grp = next(g for g in raw_live["data"] if g.get("platform") == "seedance")
        before_models_n = len(sync_pricing.normalize_video_catalog(raw_live, fetched_date="2026-12-24")["models"])

        future_item = {
            "id": "dreamina-seedance-2-6-261215",
            "name": "Seedance 2.6 (Overseas)",
            "category": "video",
            "price_unit": "token",
            "video_tokens": {"720p_no_ref": 11.7, "1080p_no_ref": 12.8},
            "vendor": "bytedance",
        }
        chat_item = {
            "id": "some-seedance-2.6-nonvideo-chat",
            "name": "Non-video decoy",
            "category": "chat",
            "price_unit": "token",
            "video_tokens": {},
        }
        seedance_grp["models"].append(future_item)
        seedance_grp["models"].append(chat_item)

        cat_future = sync_pricing.normalize_video_catalog(raw_live, fetched_date="2026-12-25")
        self.assertEqual(len(cat_future["models"]), before_models_n + 1, "only video items added to models")
        self.assertNotIn(chat_item["id"], {m["id"] for m in cat_future["models"]})
        avail_f = cat_future["seedance_2_6_market_benchmark"]["hopbase_availability"]
        self.assertTrue(avail_f["listed_on_hopbase"])
        self.assertEqual(avail_f["model_ids"], ["dreamina-seedance-2-6-261215"])
        self.assertIn("dreamina-seedance-2-6-261215", avail_f["note"])
        self.assertNotIn("do NOT top up", avail_f["note"])
        # Competitor offer list is still strictly external, no HopBase ID injected into offers
        all_offer_mids = [mid for o in cat_future["seedance_2_6_market_benchmark"]["offers"] for mid in o["model_ids"]]
        self.assertNotIn("doubao-seedance-2-5-260628-a", all_offer_mids)
        self.assertIn("bytedance/seedance-2.6", all_offer_mids)

        html_f = sync_pricing.render_seedance26_html(cat_future)
        self.assertIn("dreamina-seedance-2-6-261215", html_f)
        self.assertIn("1 Seedance 2.6-related model ID(s)", html_f)
        md_f = sync_pricing.render_seedance26_markdown(cat_future)
        self.assertIn("HopBase availability update (2026-12-25)", md_f)
        ja_f = sync_pricing.render_seedance26_ja_html(cat_future)
        self.assertIn("登録件数は 1 件", ja_f)
        faq_f = sync_pricing.build_faq_items(cat_future)
        self.assertIn("lists 1 Seedance 2.6-related model ID(s)", faq_f[-1]["a"])

        # CLI --input writes catalog without network
        with tempfile.TemporaryDirectory() as td:
            inp = pathlib.Path(td) / "raw.json"
            out = pathlib.Path(td) / "out.json"
            inp.write_text(json.dumps(raw_live), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "sync_pricing.py"), "--input", str(inp), "--output", str(out), "--date", "2026-12-24"],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            written = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(written["model_count"], before_models_n + 1)

    def test_lip_sync_billing_floor(self):
        lip = next(m for m in self.models if m["id"] == "kling-lip-sync")
        for seconds in (1, 4, 5, 6):
            quote = video_cost.estimate_model(lip, seconds=seconds, clips=2)
            self.assertAlmostEqual(quote["monthly_usd"], 2 * max(seconds, 5) * quote["official_rate_usd"], places=4)
            self.assertEqual("minimum" in quote["formula"], seconds < 5)

    def test_06_video_cost_cli_and_math(self):
        for m in self.models:
            r = video_cost.estimate_model(m, seconds=5, clips=100)
            self.assertEqual(r["id"], m["id"])
            if m["price_unit"] == "second":
                self.assertEqual(r["basis"], "exact_per_second")
                self.assertAlmostEqual(r["per_clip_usd"], round(5 * m["rates"][r["tier"]], 6), places=6)
            else:
                self.assertAlmostEqual(r["per_clip_usd"], round((5 * video_cost.SEEDANCE_BENCHMARK_TOK_PER_SEC_480_720 / 1e6) * m["rates"][r["tier"]], 6), places=5)

        s25 = self.by_id["dreamina-seedance-2-5-260628"]
        r1080 = video_cost.estimate_model(s25, seconds=10, clips=10, tier_override="1080p_no_ref")
        self.assertIsNone(r1080["per_clip_usd"], "1080p token model must NOT fabricate a per-second multiplier")
        self.assertIsNone(r1080["monthly_usd"])
        rcustom = video_cost.estimate_model(s25, seconds=10, clips=10, tier_override="1080p_no_ref", custom_tokens=450000)
        self.assertAlmostEqual(rcustom["per_clip_usd"], 0.45 * 11.7, places=6)
        self.assertEqual(rcustom["basis"], "exact_custom_tokens")

        cmds = [
            ([], 0),
            (["--json"], 0),
            (["--list", "--vendor", "seedance"], 0),
            (["--models", "does-not-exist-xyz"], 1),
            (["--models", "kling-v4-5-preview", "--tier", "480p", "--seconds", "5", "--json"], 0),
            (["--market-seedance26"], 0),
            (["--market-seedance26", "--json"], 0),
        ]
        for extra, expected_rc in cmds:
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "video_cost.py")] + extra,
                cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(proc.returncode, expected_rc, "{} -> {}".format(extra, proc.stderr))
            if extra == ["--json"]:
                data = json.loads(proc.stdout)
                self.assertEqual(len(data["results"]), 4)
            elif extra == ["--list", "--vendor", "seedance"]:
                self.assertIn("12 models", proc.stdout)
                self.assertNotIn("2-6", proc.stdout)
            elif extra == ["--market-seedance26"]:
                for needle in ("$0.2527/s", "$0.1015/s", "2027-01-01", "0 Seedance 2.6", EXPECTED_PARTNER_URL, "$10 (~$10.67 w/ card fee)"):
                    self.assertIn(needle, proc.stdout)
            elif extra == ["--market-seedance26", "--json"]:
                data = json.loads(proc.stdout)
                self.assertEqual(data["hopbase_availability"]["model_count"], 0)

        # Ensure video_cost load_catalog(live=False) never mixes competitors into by_id
        cat = video_cost.load_catalog(live=False)
        self.assertEqual(len({m["id"] for m in cat["models"]}), 39)

    def test_07_js_full_app_boot_and_deeplink_filter(self):
        # Extract the main application IIFE script (the last non-JSON inline <script>)
        scripts = re.findall(r"<script>\s*(.*?)\s*</script>", self.index_html, flags=re.S)
        self.assertTrue(scripts, "inline app script not found")
        app_js = scripts[-1]
        self.assertIn("(function () {", app_js)

        harness = r"""
const fs = require('fs');
const vm = require('vm');
const appJs = fs.readFileSync(0, 'utf8');
const catalog = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));

function runBoot(search, probe, jump) {
  const els = {};
  const replaced = [];
  const listeners = {};
  function mkEl(id) {
    return {
      id: id, innerHTML: '', textContent: '', value: '', disabled: false,
      style: {},
      classList: { toggle: function(){}, add: function(){}, remove: function(){} },
      addEventListener: function(type, fn){ listeners[id + ':' + type] = fn; },
      getAttribute: function(){ return null; },
      setAttribute: function(){},
      hasAttribute: function(){ return false; },
      closest: function(){ return null; },
      scrollIntoView: function(){}
    };
  }
  const document = {
    getElementById: function(id) {
      if (!els[id]) els[id] = mkEl(id);
      return els[id];
    },
    querySelectorAll: function(){ return []; },
    createElement: function(tag){ return mkEl(tag); },
    body: { appendChild: function(){}, removeChild: function(){} }
  };
  els['embedded-pricing-data'] = mkEl('embedded-pricing-data');
  els['embedded-pricing-data'].textContent = JSON.stringify(catalog);
  const windowObj = {
    location: { protocol: 'file:', search: search || '', pathname: '/video-api-cost-calculator/', href: 'https://detongz.github.io/video-api-cost-calculator/' + (search || '') },
    history: { replaceState: function(a, b, u){ replaced.push(u); } }
  };
  const sandbox = {
    window: windowObj,
    document: document,
    navigator: {},
    URLSearchParams: URLSearchParams,
    console: console,
    setTimeout: function(){ return 0; },
    isNaN: isNaN,
    parseFloat: parseFloat,
    parseInt: parseInt,
    Number: Number,
    Math: Math,
    JSON: JSON
  };
  if (jump) {
    windowObj.location.hash = jump.hash;
    windowObj.getComputedStyle = () => ({ scrollMarginTop: jump.margin + 'px' });
    const target = document.getElementById(jump.hash.slice(1));
    target.getBoundingClientRect = () => ({top: jump.before + (els['slots-grid'] ? jump.shift : 0)});
    target.scrollIntoView = () => { jump.scrolled = true; };
  }
  vm.runInNewContext(appJs, sandbox, { timeout: 5000 });
  const approval = [els['approved-result'].textContent];
  function edit(id, value, event) {
    els[id].value = value;
    listeners[id + ':' + event].call(els[id], {target: els[id]});
    approval.push(els['approved-result'].textContent);
  }
  if (probe) return probe(els, listeners, edit, replaced);
  edit('approved-count', '2', 'input');
  edit('approved-count', '3', 'input');
  edit('cost-source', 'bill', 'change');
  edit('approved-count', '2', 'input');
  for (const amount of ['0', '-1', '1e3', '6.4321']) edit('settled-net', amount, 'input');
  edit('approved-count', '0', 'input');
  const zeroDetail = els['approved-detail'].textContent;
  edit('approved-count', '1.5', 'input');
  edit('approved-count', '1', 'input');
  edit('clips-input', '8', 'input');
  edit('cost-source', 'estimate', 'change');
  edit('cost-source', 'bill', 'change');
  edit('settled-net', '', 'input');
  return {
    approval: approval, zeroDetail: zeroDetail,
    badge: els['snapshot-badge'].textContent,
    sync: els['sync-status'].textContent,
    slotsHtml: els['slots-grid'].innerHTML,
    chartHtml: els['chart-list'].innerHTML,
    snippet: els['snippet-code'].textContent,
    replacedLast: replaced.length ? replaced[replaced.length - 1] : null
  };
}

const defaultRun = runBoot('');
const evilSearch = '?models=bytedance/seedance-2.6,seedance-2.6/text-to-video,dreamina-seedance-2-5-260628&sec=5&clips=10';
const evilRun = runBoot(evilSearch);
const two = runBoot('?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=2');
const noTokens = runBoot('?models=dreamina-seedance-2-5-260628&tiers=1080p_no_ref&sec=5&clips=2');
const multi = runBoot('', function(els, listeners, edit, urls) {
  const input = (id, v) => edit(id, v, 'input');
  const choose = (id, v) => edit(id, v, 'change');
  const amount = () => els['settled-net'].value;
  const outcome = () => els['approved-result'].textContent;
  const check = () => [amount(), els['approved-count'].value, outcome()];
  function fill() { input('approved-count', '1'); input('settled-net', '2.2079'); }
  function remove(i) {
    listeners['slots-grid:click']({target:{ closest: () => ({ getAttribute: () => String(i) }) }});
  }
  function changeSlot(attr, value) {
    listeners['slots-grid:change']({target:{hasAttribute: key => key === attr, getAttribute: () => '0', value}});
  }
  const report = {};
  choose('approved-model', '1');
  choose('cost-source', 'bill');
  fill();
  remove(0);
  report.retained = [els['approved-model'].value, els['source-detail'].textContent, outcome()];
  choose('approved-model', '1');
  report.newModel = check();
  fill();
  choose('cost-source', 'estimate');
  choose('cost-source', 'bill');
  report.returned = check();
  fill();
  remove(1);
  report.removed = [amount(), els['approved-model'].value, outcome(), els['settled-net'].disabled];
  choose('approved-model', '0');
  fill();
  changeSlot('data-slot-model', 'dreamina-seedance-2-5-260628');
  report.editedModel = check();
  fill();
  changeSlot('data-slot-tier', '720p_with_ref');
  report.editedTier = check();
  fill();
  input('duration-input', '5');
  report.editedSeconds = check();
  fill();
  input('clips-input', '2');
  report.editedCount = check();
  choose('cost-source', 'estimate');
  changeSlot('data-slot-tier', '720p_no_ref');
  input('approved-count', '1');
  input('tokens-input', '108000');
  report.custom = [els['source-detail'].textContent, outcome()];
  input('duration-input', '15');
  report.changedDuration = [els['tokens-input'].value, outcome(), urls[urls.length - 1]];
  input('tokens-input', '108000');
  listeners['duration-pills:click']({target:{closest: () => ({getAttribute: () => '5'})}});
  report.changedPill = [els['tokens-input'].value, outcome()];
  report.private = urls.every(url => !/2\.2079|approved|settled-net/.test(url));
  return report;
});
const budgetRun = runBoot('?models=dreamina-seedance-2-5-260628,dreamina-seedance-2-5-260628,kling-lip-sync&tiers=720p_no_ref,1080p_no_ref,lip_sync&sec=5&clips=5', (els, listeners, edit, urls) => {
  const read = () => [els['budget-result'].textContent, els['budget-detail'].textContent];
  const amount = value => { edit('budget-usd', value, 'input'); return read(); };
  const select = value => edit('approved-model', value, 'change');
  const r = {base: read(), exact: amount('5.5105'), under: amount('5.51049999'),
    zero: amount('0'), invalid: ['-1','1e3','2x30','2.000000009',''].map(amount)};
  amount('8.7654321');
  const question = els['rate-draft'].href;
  edit('cost-source', 'bill', 'change');
  edit('settled-net', '3.456789', 'input');
  edit('approved-count', '3', 'input');
  r.hidden = els['budget-check'].hidden && !els['bill-note'].hidden;
  r.question = question;
  r.same = question === els['rate-draft'].href;
  edit('cost-source','estimate','change');
  select('1');
  r.noTokens = read();
  edit('tokens-input','100000','input');
  r.custom = read();
  r.updatedQuestion = els['rate-draft'].href;
  r.private = urls.every(s => !/budget|8\.7654321|3\.456789/.test(s));
  select('2');
  edit('duration-input','4','input');
  r.lip = amount('1');
  listeners['btn-reset:click']();
  r.reset = els['budget-usd'].value;
  return r;
});
const overage = runBoot('?example=overage35', (els, listeners, edit, urls) => {
  const panel = els['overage-example'];
  const r = {budget: els['budget-usd'].value, shown: !panel.hidden,
    totals: ['take-base','take-two','take-three'].map(id => els[id].textContent),
    share: urls[urls.length - 1]};
  edit('budget-usd','22.7809','input');
  r.customHidden = panel.hidden;
  edit('budget-usd','35','input');
  edit('cost-source','bill','change');
  r.billHidden = panel.hidden;
  edit('cost-source','estimate','change');
  edit('tokens-input','100000','input');
  r.editHidden = panel.hidden;
  r.editedUrl = urls[urls.length - 1];
  listeners['btn-reset:click']();
  r.reset = els['budget-usd'].value;
  return r;
});
const jumps = [
  {hash:'#approved-cost', margin:150, before:150.02, shift:351},
  {hash:'#results-next-step', margin:12, before:12, shift:867},
  {hash:'#approved-cost', margin:150, before:-100, shift:351},
  {hash:'#approved-cost', margin:150, before:150, shift:0},
  {hash:'#catalog', margin:12, before:12, shift:400}
].map(jump => runBoot('', () => Boolean(jump.scrolled), jump));
process.stdout.write(JSON.stringify({ defaultRun, evilRun, two, noTokens, multi, budgetRun, overage, jumps }));
"""
        out = self._run_node_with_input(harness, app_js)
        self.assertEqual(out["jumps"], [True, True, False, False, False])
        d = out["defaultRun"]
        self.assertIn("39 Video Models", d["badge"])
        self.assertIn("2027-01-01", d["badge"])
        for mid in ("dreamina-seedance-2-5-260628", "dreamina-seedance-2-0-260128", "kling-v4", "wan3.0-video"):
            self.assertIn(mid, d["slotsHtml"])
        self.assertEqual(d["chartHtml"].count('class="chart-row"'), 4)
        self.assertIn('"model":"dreamina-seedance-2-5-260628"', d["snippet"])

        e = out["evilRun"]
        self.assertNotIn("bytedance/seedance-2.6", e["slotsHtml"])
        self.assertNotIn("seedance-2.6/text-to-video", e["slotsHtml"])
        self.assertIn("dreamina-seedance-2-5-260628", e["slotsHtml"])
        self.assertIsNotNone(e["replacedLast"])
        params = dict(kv.split("=", 1) for kv in e["replacedLast"].split("?", 1)[1].split("&") if "=" in kv)
        from urllib.parse import unquote_plus
        self.assertEqual(unquote_plus(params["models"]), "dreamina-seedance-2-5-260628")
        self.assertEqual(out["noTokens"]["approval"][0], "Waiting for tokens")
        self.assertEqual(out["two"]["approval"], [
            "$2.2042 per shot", "$1.1021 per shot", "Check shot count",
            "Pending", "Pending", "$0.00 per shot", "Check USD", "Check USD",
            "$3.21605 per shot", "No approved shots", "Check shot count",
            "$6.4321 per shot", "Pending", "$2.93893333 per shot",
            "Pending", "Pending",
        ])
        self.assertIn("$6.4321", out["two"]["zeroDetail"])
        self.assertNotIn("6.4321", out["two"]["replacedLast"])
        self.assertNotIn("approved", out["two"]["replacedLast"])
        b = out["budgetRun"]
        ex = out["overage"]
        self.assertEqual((ex["budget"], ex["reset"]), ("35", "10"))
        self.assertTrue(all(ex[k] for k in ("shown", "customHidden", "billHidden", "editHidden")))
        self.assertIn("example=overage35", ex["share"])
        self.assertNotRegex(ex["editedUrl"], r"overage35|22\.7809")
        price = next(m for m in self.catalog["models"] if m["id"] == "dreamina-seedance-2-5-260628")["rates"]["1080p_no_ref"]
        for line, n in zip(ex["totals"], (10, 12, 13)):
            self.assertIn(f"{n} takes · ${n * price * 0.243:.2f}", line)
        self.assertEqual(b["base"][0], "About 9 paid takes")
        self.assertIn("Room for 4 retakes", b["base"][1])
        self.assertIn("No room for a full retake", b["exact"][1])
        self.assertIn("Over budget by $0.00000001", b["under"][1])
        self.assertEqual(b["zero"][0], "About 0 paid takes")
        self.assertEqual([x[0] for x in b["invalid"]], ["Check USD"] * 4 + ["Enter a budget"])
        self.assertTrue(b["hidden"] and b["private"] and b["same"])
        self.assertEqual(b["noTokens"][0], "Waiting for tokens")
        self.assertEqual(b["custom"][0], "About 7 paid takes")
        self.assertEqual(b["lip"][0], "About 13 paid takes")
        self.assertEqual(b["reset"], "10")
        for field, tier in [("question", "720p_no_ref"), ("updatedQuestion", "1080p_no_ref")]:
            self.assertTrue(b[field].startswith("https://github.com/detongz/video-api-cost-calculator/issues/new?"))
            self.assertIn(tier, b[field])
            self.assertNotRegex(b[field], r"8\.7654321|3\.456789|d8cb8ays|100000|utm_|tokens=")
        scope = out["multi"]
        self.assertEqual(scope["retained"][0], "0")
        self.assertIn("dreamina-seedance-2-0-260128", scope["retained"][1])
        self.assertEqual(scope["retained"][2], "$2.2079 per shot")
        self.assertEqual(scope["removed"], ["", "", "Choose a model", True])
        for change in ("newModel", "returned", "editedModel", "editedTier", "editedSeconds", "editedCount"):
            self.assertEqual(scope[change], ["", "", "Pending"], change)
        self.assertIn("108,000 custom tokens per take", scope["custom"][0])
        self.assertEqual(scope["custom"][1], "$2.3112 per shot")
        self.assertEqual(scope["changedDuration"][:2], ["", "$6.6126 per shot"])
        self.assertNotIn("tokens=", scope["changedDuration"][2])
        self.assertEqual(scope["changedPill"], ["", "$2.2042 per shot"])
        self.assertTrue(scope["private"])
        self.assertIn("<code>usage.cost</code> reports the same charge in CNY", self.index_html)

    def _run_node_with_input(self, harness, stdin_text):
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin, "node binary not found")
        proc = subprocess.run(
            [node_bin, "-e", harness, str(self.catalog_path)],
            input=stdin_text, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, "node harness failed:\n" + proc.stderr)
        return json.loads(proc.stdout)

    def test_08_all_js_snippets_compile_and_mock_execute(self):
        scripts = re.findall(r"<script>\s*(.*?)\s*</script>", self.index_html, flags=re.S)
        app_js = scripts[-1]
        start = app_js.index("function formatRateNumber(")
        end = app_js.index("function renderSnippet()")
        pure_js = app_js[start:end]

        harness = r"""
const fs = require('fs');
const vm = require('vm');
const pureJs = fs.readFileSync(0, 'utf8');
const catalog = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const state = { sec: 5, clips: 100, customTokens: null };
const SEEDANCE_BENCHMARK_TOK_PER_SEC = 309000 / 15;
const sandbox = {
  state: state,
  SEEDANCE_BENCHMARK_TOK_PER_SEC: SEEDANCE_BENCHMARK_TOK_PER_SEC,
  window: { location: { pathname: '/', search: '' }, history: { replaceState: function(){} } },
  document: {},
  URLSearchParams: URLSearchParams
};
vm.createContext(sandbox);
vm.runInContext(pureJs, sandbox, { timeout: 5000 });

const cases = [];
let checkedEstimates = 0;
for (const m of catalog.models) {
  const tiersToTest = [m.default_tier];
  for (const pref of ['720p_no_ref', '1080p_no_ref', '4k_no_ref', '1080p']) {
    if (m.rates[pref] !== undefined && tiersToTest.indexOf(pref) === -1) tiersToTest.push(pref);
  }
  for (const tier of tiersToTest) {
    state.sec = 5; state.customTokens = null;
    const est5 = sandbox.estimateSlot(m, tier);
    state.sec = 15;
    const est15 = sandbox.estimateSlot(m, tier);
    state.customTokens = 108000;
    const estCustom = sandbox.estimateSlot(m, tier);
    checkedEstimates += 3;
    for (const e of [est5, est15, estCustom]) {
      if (e.monthly !== null && (!isFinite(e.monthly) || e.monthly <= 0 || isNaN(e.perClip))) {
        throw new Error('Bad estimate for ' + m.id + ' ' + tier);
      }
    }
    cases.push({
      modelId: m.id,
      platform: m.platform,
      priceUnit: m.price_unit,
      tier: tier,
      py: sandbox.buildSnippet(m, tier, 'python'),
      curl: sandbox.buildSnippet(m, tier, 'curl'),
      expectedSubmit: m.submit_endpoint.replace('POST ', ''),
      expectedPollPrefix: m.poll_endpoint.replace('GET ', '').split('{task_id}')[0]
    });
  }
}
process.stdout.write(JSON.stringify({ cases: cases, checkedEstimates: checkedEstimates }));
"""
        result = self._run_node_with_input(harness, pure_js)
        cases = result["cases"]
        self.assertGreaterEqual(result["checkedEstimates"], 3 * len(self.models))
        self.assertGreaterEqual(len(cases), len(self.models))

        hopbase_ids = set(self.by_id.keys())
        for c in cases:
            self.assertIn(c["modelId"], hopbase_ids)
            self.assertNotIn(c["modelId"], COMPETITOR_MODEL_IDS)
            self.assertNotIn("seedance-2.6", c["modelId"])
            # Python syntax compile + AST PAYLOAD check
            tree = compile(c["py"], "<snippet:{}:{}>".format(c["modelId"], c["tier"]), "exec", ast.PyCF_ONLY_AST)
            self.assertIsInstance(tree, ast.Module)

            # Mock-execute snippet with urllib.request.urlopen patched and sockets disabled
            calls = []
            fake_task_id = "task_mock_" + str(len(calls) + 12345)
            is_bailian = c["platform"] == "bailian"

            class FakeResp(object):
                def __init__(self, payload):
                    self._b = json.dumps(payload).encode("utf-8")
                def __enter__(self):
                    return self
                def __exit__(self, exc_type, exc, tb):
                    return False
                def read(self):
                    return self._b

            poll_count = {"n": 0}

            def fake_urlopen(req, timeout=None, _calls=calls, _pc=poll_count, _bail=is_bailian):
                url = req.get_full_url()
                body = req.data
                _calls.append((url, body))
                if body is not None:
                    if _bail:
                        return FakeResp({"output": {"task_id": "mock_bailian_task_1"}})
                    # Variant shapes to exercise child() fallback in snippets
                    return FakeResp({"task": None, "id": "mock_top_task_2"})
                _pc["n"] += 1
                if _bail:
                    status = "PENDING" if _pc["n"] == 1 else "SUCCEEDED"
                    return FakeResp({"output": {"task_status": status}, "usage": {"cost_usd": 0.12}})
                if _pc["n"] == 1:
                    return FakeResp({"task": {"status": "processing"}})
                return FakeResp({"task": {"status": "completed"}, "status": "completed", "usage": {"cost_usd": 0.34}})

            env = {"HOPBASE_API_KEY": "sk-unit-test-mock-not-a-real-key"}
            with mock.patch.object(urllib.request, "urlopen", side_effect=fake_urlopen), \
                 mock.patch.object(time, "sleep", return_value=None), \
                 mock.patch.dict(os.environ, env, clear=False), \
                 mock.patch.object(socket.socket, "connect", side_effect=AssertionError("real network forbidden")), \
                 mock.patch.object(socket, "create_connection", side_effect=AssertionError("real network forbidden")):
                ns = {"__name__": "__snippet_unit_test__"}
                with contextlib.redirect_stdout(io.StringIO()):
                    exec(compile(c["py"], "<mock_exec>", "exec"), ns)
                self.assertIn("task_id", ns, "snippet did not define task_id")
                self.assertEqual(ns["task_id"], "mock_bailian_task_1" if is_bailian else "mock_top_task_2")

            posts = [u for (u, b) in calls if b is not None]
            gets = [u for (u, b) in calls if b is None]
            self.assertEqual(len(posts), 1, "must submit exactly once")
            self.assertEqual(posts[0], c["expectedSubmit"])
            self.assertTrue(gets, "must poll at least once")
            self.assertTrue(all(u.startswith(c["expectedPollPrefix"]) for u in gets), "poll URL mismatch: {}".format(gets))
            body_bytes = [b for (u, b) in calls if b is not None][0]
            payload = json.loads(body_bytes.decode("utf-8"))
            self.assertEqual(payload["model"], c["modelId"])
            self.assertGreaterEqual(payload.get("duration", 4), 4)

            # cURL snippet sanity: single-quoted JSON body is valid JSON and model matches
            m_json = re.search(r"-d '(\{.*\})'", c["curl"])
            self.assertIsNotNone(m_json, "curl snippet missing -d JSON body")
            cpayload = json.loads(m_json.group(1))
            self.assertEqual(cpayload["model"], c["modelId"])
            self.assertIn(c["expectedSubmit"], c["curl"])

    def test_09_links_cta_jsonld_and_nojs(self):
        deliverables = ["index.html", "ja/index.html", "README.md", "llms.txt", "data/video-pricing.json"]
        for rel in deliverables:
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertEqual(txt.count("hop-base.com/?inv="), 0, rel)
            self.assertEqual(txt.count("//login"), 0, rel)
            self.assertIn("utm_campaign=usable_clip_2027", txt, rel)
            self.assertNotIn("20% off", txt)
            for url in re.findall(r'https://api\.hop-base\.com/login\?[^\s"<>)]+', html.unescape(txt)):
                if rel.endswith(".html") and url == BACKUP_URL:
                    continue
                self.assertEqual(url, EXPECTED_PARTNER_URL, rel)
        # Raw full URL in text formats & JSON
        for rel in ("README.md", "llms.txt", "data/video-pricing.json"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(EXPECTED_PARTNER_URL, txt, rel)

        for rel, html_text, base_dir, expected_lang in (
            ("index.html", self.index_html, REPO_ROOT, "en"),
            ("ja/index.html", self.ja_html, REPO_ROOT / "ja", "ja"),
        ):
            p = PageInspector()
            p.feed(html_text)
            tb = TagBalance()
            tb.feed(html_text)
            self.assertEqual(tb.errors, [], "tag mismatch in {}".format(rel))
            self.assertEqual(tb.stack, [], "unclosed tags in {}: {}".format(rel, tb.stack))
            self.assertEqual(p.html_lang, expected_lang)
            self.assertEqual(p.h1_count, 1)
            self.assertGreaterEqual(p.h2_count, 3)
            if rel == "index.html":
                self.assertEqual(p.canonical, "https://detongz.github.io/video-api-cost-calculator/")
                self.assertEqual(len(p.add_model_buttons), len(self.models))
                self.assertEqual(set(p.add_model_buttons), set(self.by_id.keys()))
                for blob in p.ld_json_blobs:
                    obj = json.loads(blob)
                    self.assertIn(obj.get("@type"), ("WebApplication", "FAQPage"))
                    if obj.get("@type") == "FAQPage":
                        faq_entities = obj["mainEntity"]
                        self.assertEqual(len(faq_entities), 9)

                # Visible FAQ items match FAQPage JSON-LD verbatim (modulo whitespace/entities)
                m_faq = re.search(r'<section id="faq".*?</section>', html_text, flags=re.S)
                self.assertIsNotNone(m_faq)
                faq_html = m_faq.group(0)
                vis_qs = [norm_ws(html.unescape(x)) for x in re.findall(r'<strong[^>]*>(.*?)</strong>', faq_html, flags=re.S)]
                vis_as = [norm_ws(html.unescape(x)) for x in re.findall(r'<p[^>]*>(.*?)</p>', faq_html, flags=re.S)]
                self.assertEqual(len(vis_qs), len(faq_entities))
                self.assertEqual(len(vis_as), len(faq_entities))
                for q, a, ent in zip(vis_qs, vis_as, faq_entities):
                    self.assertEqual(q, norm_ws(ent["name"]))
                    self.assertEqual(a, norm_ws(ent["acceptedAnswer"]["text"]))

            # Check links & anchors & sponsored rel
            partner_hrefs = 0
            for a in p.links:
                href = a.get("href") or ""
                rel_attr = a.get("rel") or ""
                if "inv=d8cb8ays" in href:
                    partner_hrefs += 1
                    self.assertIn("sponsored", rel_attr.split())
                    self.assertIn("noopener", rel_attr.split())
                if href.startswith("#"):
                    self.assertIn(href[1:], p.ids, "missing anchor {} in {}".format(href, rel))
                elif href and not href.startswith(("http://", "https://", "mailto:", "?")):
                    target = (base_dir / href.split("#", 1)[0]).resolve()
                    self.assertTrue(target.exists(), "broken local link {} in {}".format(href, rel))
            self.assertGreaterEqual(partner_hrefs, 2)
            campaign_hrefs = [a for a in p.links if a.get("href") == EXPECTED_PARTNER_URL]
            self.assertGreaterEqual(len(campaign_hrefs), 1, "exact campaign URL missing from <a href> in {}".format(rel))

            visible_text = norm_ws(html.unescape(" ".join(p.visible_chunks)))
            if rel == "index.html":
                for needle in (
                    "Seedance 2.6", "Seedance 2.6 Flash", "bytedance/seedance-2.6", "$0.2527/s",
                    "$0.361/s", "$0.1015/s", "$1.2635", "$1.805", "$0.0907/s",
                    "Partner disclosure", "0 Seedance 2.6", "Cost per Usable Clip",
                    "External benchmark (not hosted on HopBase)", "Meta Muse Video 2.0",
                ):
                    self.assertIn(needle, visible_text, "no-JS visible text missing {}".format(needle))
            else:
                for needle in ("2027-01-01", "$0.2527", "$0.0907/s", "採用動画1本", "Meta Muse Video 2.0"):
                    self.assertIn(needle, visible_text)

        # README & llms FAQ / link basics
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("### Does HopBase have Seedance 2.6 or Seedance 2.6 Flash?", readme)
        self.assertIn("--usable-clip", readme)
        for rel in ("README.md", "llms.txt"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", txt):
                url = m.group(1)
                if not url.startswith(("http", "#")):
                    self.assertTrue((REPO_ROOT / url.split("#", 1)[0]).exists(), "broken md link {} in {}".format(url, rel))

    def test_10_first_touch_cannot_override_signup_campaign(self):
        scripts = re.findall(r"<script>\s*(.*?)\s*</script>", self.index_html, flags=re.S)
        app_js = scripts[-1]

        static_hrefs = [
            html.unescape(m.group(1))
            for m in re.finditer(r'<a\b[^>]*\bhref="([^"]+)"', self.index_html)
        ]
        inv_hrefs = [h for h in static_hrefs if "api.hop-base.com/login" in h and "inv=" in h]
        plain_login_hrefs = [h for h in static_hrefs if h == "https://api.hop-base.com/login"]
        self.assertGreaterEqual(len(inv_hrefs), 3)
        self.assertGreaterEqual(len(plain_login_hrefs), 1)

        harness = r"""
const fs = require('fs');
const vm = require('vm');
const appJs = fs.readFileSync(0, 'utf8');
const catalog = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const initialHrefs = JSON.parse(process.argv[2]);

function makeStorage(initialData, throwOnWrite) {
  const data = Object.assign({}, initialData || {});
  const counters = { get: 0, set: 0 };
  return {
    counters: counters,
    data: data,
    getItem: function(k) { counters.get++; return Object.prototype.hasOwnProperty.call(data, k) ? data[k] : null; },
    setItem: function(k, v) {
      if (throwOnWrite) throw new Error('SecurityError: storage blocked');
      counters.set++;
      data[k] = String(v);
    }
  };
}

function bootOnce(search, storage) {
  let replacedUrl;
  const els = {};
  const listeners = {};
  const copied = [];
  const anchors = initialHrefs.map(function(h) {
    return {
      attrs: { href: h },
      getAttribute: function(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
      setAttribute: function(k, v) { this.attrs[k] = String(v); }
    };
  });
  function mkEl(id) {
    return {
      id: id, innerHTML: '', textContent: '', value: '', disabled: false,
      style: {},
      classList: { toggle: function(){}, add: function(){}, remove: function(){} },
      addEventListener: function(type, fn) { listeners[id + ':' + type] = fn; },
      getAttribute: function(){ return null; },
      setAttribute: function(){},
      hasAttribute: function(){ return false; },
      closest: function(){ return null; },
      scrollIntoView: function(){},
      select: function(){}
    };
  }
  const document = {
    getElementById: function(id) {
      if (!els[id]) els[id] = mkEl(id);
      return els[id];
    },
    querySelectorAll: function(sel) {
      if (sel === 'a[href*="api.hop-base.com/login"]') return anchors;
      return [];
    },
    createElement: function(tag){ return mkEl('created-' + tag); },
    execCommand: function(){ return false; },
    body: { appendChild: function(){}, removeChild: function(){} }
  };
  els['embedded-pricing-data'] = mkEl('embedded-pricing-data');
  els['embedded-pricing-data'].textContent = JSON.stringify(catalog);

  const windowObj = {
    location: { protocol: 'file:', search: search || '', pathname: '/video-api-cost-calculator/', href: 'https://detongz.github.io/video-api-cost-calculator/' + (search || '') },
    history: { replaceState: (_, __, url) => { replacedUrl = url; } },
    localStorage: storage
  };
  const sandbox = {
    window: windowObj,
    document: document,
    navigator: { clipboard: { writeText: function(t) { copied.push(t); return Promise.resolve(); } } },
    URLSearchParams: URLSearchParams,
    console: console,
    setTimeout: function(){ return 0; },
    isNaN: isNaN,
    parseFloat: parseFloat,
    parseInt: parseInt,
    Number: Number,
    Math: Math,
    JSON: JSON
  };
  vm.runInNewContext(appJs, sandbox, { timeout: 5000 });

  if (listeners['btn-copy-models-check:click']) {
    const btnEl = els['btn-copy-models-check'];
    listeners['btn-copy-models-check:click'].call(btnEl);
  }

  const invFinal = [];
  const nonInvFinal = [];
  for (const a of anchors) {
    const h = a.getAttribute('href');
    if ((a.attrs._orig || initialHrefs[anchors.indexOf(a)]).indexOf('inv=') !== -1) invFinal.push(h);
    else nonInvFinal.push(h);
  }
  return new Promise(function(resolve) {
    Promise.resolve().then(function() {
      resolve({
        storedRaw: storage.data['first_touch'],
        setCount: storage.counters.set,
        invFinal: invFinal,
        nonInvFinal: nonInvFinal,
        copied: copied,
        modelsCmdText: els['models-check-cmd'].textContent,
        replacedUrl
      });
    });
  });
}

(async function() {
  const results = {};
  const sharedStorage = makeStorage(null, false);
  results.visit1 = await bootOnce('?utm_source=x&utm_medium=cpc&utm_campaign=s26&utm_content=ad1&idea=ideaA&hook=hookB&models=dreamina-seedance-2-5-260628&sec=5', sharedStorage);
  results.visit2 = await bootOnce('?utm_source=second_visit&idea=other', sharedStorage);
  results.noParams = await bootOnce('', makeStorage(null, false));
  results.partial = await bootOnce('?hook=h-only', makeStorage(null, false));
  results.blockedStorage = await bootOnce('?utm_source=private', makeStorage(null, true));
  process.stdout.write(JSON.stringify(results));
})().catch(function(e) { console.error(e && e.stack || e); process.exit(1); });
"""
        out = self._run_node_with_input_json_arg(harness, app_js, static_hrefs)

        for visit in out.values():
            self.assertEqual(visit["invFinal"], inv_hrefs)

        v1 = out["visit1"]
        self.assertEqual(v1["setCount"], 1, "first_touch must be written exactly once")
        t1 = json.loads(v1["storedRaw"])
        expected1 = {
            "utm_source": "x", "utm_medium": "cpc", "utm_campaign": "s26",
            "utm_content": "ad1", "idea": "ideaA", "hook": "hookB",
        }
        for k, val in expected1.items():
            self.assertEqual(t1[k], val)
        self.assertEqual(len(v1["invFinal"]), len(inv_hrefs))
        self.assertIn("https://api.hop-base.com/login", v1["nonInvFinal"], "clean non-inv login link must stay untouched")
        self.assertEqual(v1["copied"], ["curl -sS https://api.hop-base.com/v1/models -H \"Authorization: Bearer $HOPBASE_API_KEY\""])
        self.assertIn("https://api.hop-base.com/v1/models", v1["modelsCmdText"])
        self.assertNotIn("/video/generate", v1["modelsCmdText"])

        v2 = out["visit2"]
        self.assertIn("utm_source=second_visit", v2["replacedUrl"])
        self.assertNotIn("utm_campaign=", v2["replacedUrl"])
        self.assertEqual(v2["setCount"], 1, "returning visit must NOT call setItem again (total writes across both visits stays 1)")
        t2 = json.loads(v2["storedRaw"])
        self.assertEqual(t2, t1, "first_touch stored object changed on second visit")
        self.assertIsNone(out["blockedStorage"].get("storedRaw"))
        self.assertEqual(json.loads(out["partial"]["storedRaw"])["hook"], "h-only")

    def _run_node_with_input_json_arg(self, harness, stdin_text, arg_json):
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin, "node binary not found")
        proc = subprocess.run(
            [node_bin, "-e", harness, str(self.catalog_path), json.dumps(arg_json)],
            input=stdin_text, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, "node harness failed:\n" + proc.stderr)
        return json.loads(proc.stdout)

    def test_11_pricing_formula_and_preflight_funnel_visible(self):
        self.assertIn("first_touch", self.index_html)
        self.assertIn("localStorage", self.index_html)
        self.assertIn('FIRST_TOUCH_STORAGE_KEY = "first_touch"', self.index_html)
        self.assertNotIn("applyFirstTouchToCtas", self.ja_html)

        for rel, html_text in (("index.html", self.index_html), ("ja/index.html", self.ja_html)):
            p = PageInspector()
            p.feed(html_text)
            for a in p.links:
                href = a.get("href") or ""
                if "inv=" in href:
                    self.assertTrue(
                        href.startswith("https://api.hop-base.com/login?tab=register&inv=d8cb8ays"),
                        "partner link must use console /login?tab=register&inv= URL in {}: {}".format(rel, href),
                    )
                    self.assertIn("sponsored", (a.get("rel") or "").split())
                    self.assertIn("noopener", (a.get("rel") or "").split())

        p = PageInspector()
        p.feed(self.index_html)
        visible_text = norm_ws(html.unescape(" ".join(p.visible_chunks)))
        for needle in (
            "2026-12-25",
            "list_price × group_multiplier",
            "HopBase currently serves Seedance 2.0/2.5; Seedance 2.6 market benchmark shown for comparison",
            "一键复制 0 计费 GET /v1/models 自检命令",
            "视频请求超时后，先查原任务再决定是否重提",
            "若两次提交都被受理并成功完成，两个任务分别计费",
            "共享账号上即使只有一条相似记录，也要核实归属",
            "Cost per approved shot",
            "Actual charge = official list price × group multiplier",
        ):
            self.assertIn(needle, visible_text, "visible no-JS text missing: " + needle)
        self.assertNotIn("盲重试=2×扣费", visible_text)

        self.assertIn('id="pricing-formula-note"', self.index_html)
        self.assertIn('id="results-next-step"', self.index_html)
        self.assertIn("utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027", self.index_html)
        self.assertIn('rel="noopener noreferrer" referrerpolicy="no-referrer"', self.index_html)
        self.assertIn('id="btn-copy-models-check"', self.index_html)
        self.assertIn('id="models-check-cmd"', self.index_html)
        self.assertLess(self.index_html.index('id="slots-grid"'), self.index_html.index('id="results-next-step"'))
        self.assertLess(self.index_html.index('id="results-next-step"'), self.index_html.index('id="catalog"'))

        cmd = "curl -sS https://api.hop-base.com/v1/models -H \"Authorization: Bearer $HOPBASE_API_KEY\""
        self.assertIn(cmd, self.index_html)
        self.assertNotIn("//login", self.index_html)
        self.assertNotIn("hop-base.com/" + "?inv=", self.index_html)
        self.assertIn("On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", self.index_html)
        self.assertIn("「Create account」でメールアドレスと6桁の確認コードを入力します。利用規約を読み、同意する場合はチェックを入れて「Next」を選びます。", self.ja_html)
        self.assertIn("On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", (REPO_ROOT / "README.md").read_text(encoding="utf-8"))
    def test_12_clean_login_and_no_recharge_links(self):
        from urllib.parse import parse_qs, urlsplit

        deliverables = ("index.html", "ja/index.html", "README.md", "llms.txt", "data/video-pricing.json")
        for rel in deliverables:
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("recharge", txt.lower(), rel + " must not contain any recharge direct-link or promo copy")
            self.assertNotIn("payment-epay", txt.lower(), rel + " must not contain payment-epay URLs")
            for m in re.finditer(r"https://api\.hop-base\.com/login(?![?/\w])", txt):
                ctx = txt[max(0, m.start() - 80):m.start()].lower()
                self.assertIn(
                    "clean link without referral code", ctx,
                    rel + ": bare /login must be the explicitly labeled disclosure fallback only",
                )

        sync_src = (REPO_ROOT / "scripts" / "sync_pricing.py").read_text(encoding="utf-8")
        self.assertNotIn("payment-epay", sync_src.lower())
        self.assertNotIn("recharge", sync_src.lower())

        for rel, html_text in (("index.html", self.index_html), ("ja/index.html", self.ja_html)):
            for tag_name in ("header", "footer"):
                m_block = re.search(r"<{0}\b.*?</{0}>".format(tag_name), html_text, flags=re.S)
                self.assertIsNotNone(m_block, "{} missing <{}>".format(rel, tag_name))
                for raw_href in re.findall(r'href="([^"]+)"', m_block.group(0)):
                    href = html.unescape(raw_href)
                    if "hop-base" in href:
                        self.assertTrue(
                            href.startswith("https://api.hop-base.com/login?tab=register&inv=d8cb8ays"),
                            "{} <{}> quick link must go straight to inv console login: {}".format(rel, tag_name, href),
                        )
                        self.assertIn("utm_", href)

            bare_count = 0
            cta_link_count = 0
            for m in re.finditer(r"<a\b[^>]*>", html_text):
                tag = m.group(0)
                hm = re.search(r'href="([^"]*)"', tag)
                href = html.unescape(hm.group(1)) if hm else ""
                rm = re.search(r'\brel="([^"]*)"', tag)
                rel_attr = (rm.group(1) if rm else "").split()
                cm = re.search(r'\bclass="([^"]*)"', tag)
                classes = (cm.group(1) if cm else "").split()

                if "api.hop-base.com/login" in href:
                    if href == "https://api.hop-base.com/login":
                        bare_count += 1
                        self.assertNotIn("sponsored", rel_attr, "clean fallback link must not be sponsored")
                        ctx = html_text[max(0, m.start() - 120):m.start()].lower()
                        self.assertIn("clean link without referral code", ctx)
                    elif 'id="uc-backup"' in tag:
                        self.assertEqual(href, BACKUP_URL)
                    else:
                        cta_link_count += 1
                        self.assertTrue(
                            href.startswith("https://api.hop-base.com/login?tab=register&inv=d8cb8ays"),
                            "CTA login link must keep tab=register and inv params: " + href,
                        )
                        qs = {k: v[0] for k, v in parse_qs(urlsplit(href).query).items()}
                        self.assertEqual(qs.get("inv"), "d8cb8ays")
                        self.assertEqual(qs.get("tab"), "register")
                        self.assertTrue(qs.get("utm_source"), "static CTA missing utm_source")
                        self.assertTrue(qs.get("utm_medium"), "static CTA missing utm_medium")
                        self.assertTrue(qs.get("utm_campaign"), "static CTA missing utm_campaign")
                        self.assertIn("sponsored", rel_attr)
                        self.assertIn("noopener", rel_attr)

                if "btn" in " ".join(classes) and href.startswith("http"):
                    self.assertTrue(
                        href.startswith("https://api.hop-base.com/login?tab=register&inv=d8cb8ays"),
                        "external button must point straight to inv login: " + href,
                    )

            self.assertEqual(bare_count, 1, rel + " should have exactly one labeled clean fallback link and no other bare /login")
            self.assertGreaterEqual(cta_link_count, 2)


    def test_13_nano_banana_3_batch_calculator(self):
        section = self.index_html.split('id="nano-banana-3-batch"', 1)[1].split('id="deepseek-peak-clock"', 1)[0]
        for needle in (
            'id="nb3-count"', 'id="nb3-tier"', 'id="nb3-total"', 'id="nb3-curl-code"',
            "$0.0336", "$0.0504", "$0.1134", "4 个必 400 参数", "all-or-nothing",
            "mask", 'background: "transparent"', "stream: true", "n ≤ 10", "n ≤ 5", "n ≤ 2",
            "On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", EXPECTED_PARTNER_URL, "usage.cost_usd",
        ):
            self.assertIn(needle, section)
        self.assertEqual(re.findall(r"<script[^>]+src=", self.index_html), [])
        for tag in re.findall(r"<a\b[^>]*>", section):
            if "api.hop-base.com/login" in tag:
                self.assertIn('href="' + EXPECTED_PARTNER_URL + '"', tag)
                self.assertIn("sponsored", tag)
                self.assertIn("noopener", tag)

        scripts = re.findall(r"<script>\s*(.*?)\s*</script>", self.index_html, flags=re.S)
        app_js = scripts[-1]
        harness = r"""
const fs = require('fs');
const vm = require('vm');
const appJs = fs.readFileSync(0, 'utf8');
const catalog = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));

const els = {};
const listeners = {};
function mkEl(id) {
  return {
    id: id, innerHTML: '', textContent: '', value: '', disabled: false,
    style: {},
    classList: { toggle: function(){}, add: function(){}, remove: function(){} },
    addEventListener: function(type, fn) { listeners[id + ':' + type] = fn; (this._fns = this._fns || {})[type] = fn; },
    getAttribute: function(k) { return this.attrs && this.attrs[k] !== undefined ? this.attrs[k] : null; },
    setAttribute: function(){},
    hasAttribute: function(){ return false; },
    closest: function(){ return null; },
    scrollIntoView: function(){}
  };
}
const presetBtns = [1, 10, 25, 100, 1000].map(function(v) {
  const el = mkEl('preset-' + v);
  el.attrs = { 'data-nb3-preset': String(v) };
  return el;
});
const anchors = [];
const document = {
  getElementById: function(id) { if (!els[id]) els[id] = mkEl(id); return els[id]; },
  querySelectorAll: function(sel) {
    if (sel === 'a[href*="api.hop-base.com/login"]') return anchors;
    if (sel === '[data-nb3-preset]') return presetBtns;
    return [];
  },
  createElement: function(tag) { return mkEl(tag); },
  body: { appendChild: function(){}, removeChild: function(){} }
};
els['embedded-pricing-data'] = mkEl('embedded-pricing-data');
els['embedded-pricing-data'].textContent = JSON.stringify(catalog);
const windowObj = {
  location: { protocol: 'file:', search: '', pathname: '/video-api-cost-calculator/', href: 'https://detongz.github.io/video-api-cost-calculator/' },
  history: { replaceState: function(){} }
};
const sandbox = {
  window: windowObj, document: document, navigator: {}, URLSearchParams: URLSearchParams,
  console: console, setTimeout: function(){ return 0; }, isNaN: isNaN, isFinite: isFinite,
  parseFloat: parseFloat, parseInt: parseInt, Number: Number, Math: Math, JSON: JSON
};
vm.runInNewContext(appJs, sandbox, { timeout: 5000 });
const api = windowObj.CostCalcMicroTools;
const pure = {
  defaultCase: api.computeNanoBananaBatch(25, '1K'),
  k2Case: api.computeNanoBananaBatch(7, '2K'),
  k4Case: api.computeNanoBananaBatch(5, '4K'),
  maxCase: api.computeNanoBananaBatch(1000, '1K'),
  zeroClamp: api.computeNanoBananaBatch(0, '1K'),
  negClamp: api.computeNanoBananaBatch(-5, '1K'),
  overClamp: api.computeNanoBananaBatch(5000, '4K'),
  badTier: api.computeNanoBananaBatch('abc', '8K'),
  curl4k: api.buildNb3Curl('4K', 999)
};
els['nb3-count'].value = '37';
els['nb3-tier'].value = '2K';
listeners['nb3-count:input']();
const afterInput = {
  total: els['nb3-total'].textContent,
  curl: els['nb3-curl-code'].textContent,
  plan: els['nb3-plan-text'].textContent
};
presetBtns[4]._fns.click();
afterInput.afterPresetTotal = els['nb3-total'].textContent;
afterInput.afterPresetCount = els['nb3-count'].value;
process.stdout.write(JSON.stringify({ pure: pure, afterInput: afterInput }));
"""
        out = self._run_node_with_input(harness, app_js)
        p = out["pure"]
        self.assertAlmostEqual(p["defaultCase"]["totalUsd"], 25 * 0.0336, places=9)
        self.assertEqual(p["defaultCase"]["maxN"], 10)
        self.assertEqual(p["defaultCase"]["batchCount"], 3)
        self.assertEqual(p["defaultCase"]["batchPlanText"], "10 + 10 + 5")
        self.assertEqual(p["defaultCase"]["recommendedN"], 10)
        self.assertAlmostEqual(p["k2Case"]["totalUsd"], 7 * 0.0504, places=9)
        self.assertEqual(p["k2Case"]["maxN"], 5)
        self.assertEqual(p["k2Case"]["batchPlanText"], "5 + 2")
        self.assertAlmostEqual(p["k4Case"]["totalUsd"], 5 * 0.1134, places=9)
        self.assertEqual(p["k4Case"]["maxN"], 2)
        self.assertEqual(p["k4Case"]["batchPlanText"], "2 + 2 + 1")
        self.assertEqual(p["maxCase"]["batchCount"], 100)
        self.assertAlmostEqual(p["maxCase"]["totalUsd"], 33.6, places=9)
        self.assertEqual(p["zeroClamp"]["count"], 1)
        self.assertEqual(p["negClamp"]["count"], 1)
        self.assertEqual(p["overClamp"]["count"], 1000)
        self.assertEqual(p["overClamp"]["maxN"], 2)
        self.assertEqual(p["overClamp"]["batchCount"], 500)
        self.assertEqual(p["badTier"]["tier"], "1K")
        self.assertIn('"size":"4K"', p["curl4k"])
        self.assertIn('"n":2', p["curl4k"])
        for bad_field in ('"mask"', '"background"', '"stream"'):
            self.assertNotIn(bad_field, p["curl4k"])

        ai = out["afterInput"]
        self.assertEqual(ai["total"], "$1.8648")
        self.assertIn('"size":"2K"', ai["curl"])
        self.assertIn('"n":5', ai["curl"])
        self.assertIn("8 requests", ai["plan"])
        self.assertEqual(ai["afterPresetCount"], "1000")
        self.assertEqual(ai["afterPresetTotal"], "$50.4000")

    def test_14_deepseek_peak_offpeak_clock(self):
        section = self.index_html.split('id="deepseek-peak-clock"', 1)[1].split('id="catalog"', 1)[0]
        for needle in (
            'id="ds-status-label"', 'id="ds-utc8-now"', 'id="ds-next-switch"',
            "PEAK 1x", "OFF-PEAK 0.5x", "官方公开时段政策", "not an exclusive HopBase promotion",
            "09:00–12:00", "14:00–18:00", "DeepSeek 官方公开时段政策",
            "On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", EXPECTED_PARTNER_URL, "usage.cost_usd",
        ):
            self.assertIn(needle, section)
        for tag in re.findall(r"<a\b[^>]*>", section):
            if "api.hop-base.com/login" in tag:
                self.assertIn('href="' + EXPECTED_PARTNER_URL + '"', tag)
                self.assertIn("sponsored", tag)
                self.assertIn("noopener", tag)

        from datetime import datetime, timedelta, timezone
        tz = timezone(timedelta(hours=8))

        def ms(y, m, d, hh, mm, ss=0):
            return int(datetime(y, m, d, hh, mm, ss, tzinfo=tz).timestamp() * 1000)

        # 2026-12-21 is Monday; 2026-12-26 Saturday; 2026-12-27 Sunday
        self.assertEqual(datetime(2026, 12, 21).weekday(), 0)
        cases = [
            {"name": "mon_before_peak", "ms": ms(2026, 12, 21, 8, 59, 59), "peak": False, "next_in": 1},
            {"name": "mon_peak_start", "ms": ms(2026, 12, 21, 9, 0, 0), "peak": True, "next_in": 3 * 3600},
            {"name": "mon_morning_end", "ms": ms(2026, 12, 21, 11, 59, 59), "peak": True, "next_in": 1},
            {"name": "mon_lunch_start", "ms": ms(2026, 12, 21, 12, 0, 0), "peak": False, "next_in": 2 * 3600},
            {"name": "mon_lunch_end", "ms": ms(2026, 12, 21, 13, 59, 59), "peak": False, "next_in": 1},
            {"name": "mon_pm_start", "ms": ms(2026, 12, 21, 14, 0, 0), "peak": True, "next_in": 4 * 3600},
            {"name": "mon_pm_end", "ms": ms(2026, 12, 21, 17, 59, 59), "peak": True, "next_in": 1},
            {"name": "mon_evening", "ms": ms(2026, 12, 21, 18, 0, 0), "peak": False, "next_in": 15 * 3600},
            {"name": "sat_morning", "ms": ms(2026, 12, 26, 10, 0, 0), "peak": False, "next_in": 47 * 3600},
            {"name": "sun_late", "ms": ms(2026, 12, 27, 23, 59, 59), "peak": False, "next_in": 9 * 3600 + 1},
        ]
        scripts = re.findall(r"<script>\s*(.*?)\s*</script>", self.index_html, flags=re.S)
        app_js = scripts[-1]
        harness = r"""
const fs = require('fs');
const vm = require('vm');
const appJs = fs.readFileSync(0, 'utf8');
const catalog = JSON.parse(fs.readFileSync(process.argv[1], 'utf8'));
const cases = JSON.parse(process.argv[2]);
function mkEl(id) {
  return {
    id: id, innerHTML: '', textContent: '', value: '', disabled: false, style: {},
    classList: { toggle: function(){}, add: function(){}, remove: function(){} },
    addEventListener: function(){}, getAttribute: function(){ return null; },
    setAttribute: function(){}, hasAttribute: function(){ return false; },
    closest: function(){ return null; }, scrollIntoView: function(){}
  };
}
const els = {};
const document = {
  getElementById: function(id) { if (!els[id]) els[id] = mkEl(id); return els[id]; },
  querySelectorAll: function(){ return []; },
  createElement: function(tag) { return mkEl(tag); },
  body: { appendChild: function(){}, removeChild: function(){} }
};
els['embedded-pricing-data'] = mkEl('embedded-pricing-data');
els['embedded-pricing-data'].textContent = JSON.stringify(catalog);
const windowObj = {
  location: { protocol: 'file:', search: '', pathname: '/', href: 'https://detongz.github.io/video-api-cost-calculator/' },
  history: { replaceState: function(){} }
};
const sandbox = {
  window: windowObj, document: document, navigator: {}, URLSearchParams: URLSearchParams,
  console: console, setTimeout: function(){ return 0; }, isNaN: isNaN, isFinite: isFinite,
  parseFloat: parseFloat, parseInt: parseInt, Number: Number, Math: Math, JSON: JSON
};
vm.runInNewContext(appJs, sandbox, { timeout: 5000 });
const api = windowObj.CostCalcMicroTools;
const out = cases.map(function(c) { return api.getDeepSeekWindow(c.ms); });
process.stdout.write(JSON.stringify({
  windows: out,
  bootLabel: els['ds-status-label'].textContent,
  bootUtc8: els['ds-utc8-now'].textContent
}));
"""
        proc = subprocess.run(
            [shutil.which("node"), "-e", harness, str(self.catalog_path), json.dumps(cases)],
            input=app_js, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        res = json.loads(proc.stdout)
        self.assertIn(res["bootLabel"], ("PEAK 1x", "OFF-PEAK 0.5x"))
        self.assertIn("UTC+8", res["bootUtc8"])
        for c, w in zip(cases, res["windows"]):
            self.assertEqual(w["isPeak"], c["peak"], c["name"])
            self.assertEqual(w["label"], "PEAK 1x" if c["peak"] else "OFF-PEAK 0.5x", c["name"])
            self.assertEqual(w["multiplier"], 1 if c["peak"] else 0.5, c["name"])
            self.assertEqual(w["nextSwitchInSec"], c["next_in"], c["name"])
            expected_out = 1.1764705882352942 if c["peak"] else 0.5882352941176471
            self.assertAlmostEqual(w["rates"]["output"], expected_out, places=12)
            self.assertIn("UTC+8", w["utc8Text"])

    def test_15_seo_geo_files_and_jsonld_valid(self):
        import xml.etree.ElementTree as ET
        from urllib.parse import parse_qs, urlsplit

        site = "https://detongz.github.io/video-api-cost-calculator/"
        robots = (REPO_ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: " + site + "sitemap.xml", robots)
        groups = {}
        disallows = {}
        cur_uas = []
        for raw in robots.splitlines() + [""]:
            line = raw.strip()
            if not line or line.startswith("#"):
                if not line and not cur_uas:
                    pass
                if not line:
                    cur_uas = []
                continue
            key, _, val = line.partition(":")
            key = key.strip().lower()
            val = val.strip()
            if key == "user-agent":
                cur_uas.append(val)
                groups.setdefault(val, set())
                disallows.setdefault(val, set())
            elif key == "allow":
                for ua in cur_uas:
                    groups.setdefault(ua, set()).add(val)
            elif key == "disallow":
                for ua in cur_uas:
                    disallows.setdefault(ua, set()).add(val)
        for bot in ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot"):
            self.assertIn("/", groups.get(bot, set()), bot + " must be explicitly allowed")
            self.assertNotIn("/", disallows.get(bot, set()), bot + " must not be disallowed")

        root = ET.fromstring((REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        entries = root.findall("sm:url", ns)
        locs = [u.find("sm:loc", ns).text for u in entries]
        self.assertEqual(set(locs), {site, site + "ja/"})
        for u in entries:
            self.assertEqual(u.find("sm:lastmod", ns).text, "2027-01-01")

        llms = (REPO_ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(site, llms)
        self.assertIn("Seedance 2.6", llms)
        self.assertIn("Veo", llms)
        self.assertIn(EXPECTED_PARTNER_URL, llms)
        self.assertIn("clean link without referral code", llms.lower())
        self.assertNotIn("//login", llms)
        self.assertNotIn("hop-base.com/?inv=", llms)
        self.assertNotIn("recharge", llms.lower())
        login_urls = re.findall(r"https://api\.hop-base\.com/login[^\s)\"']*", llms)
        self.assertGreaterEqual(len(login_urls), 2)
        for u in login_urls:
            parsed = urlsplit(u.rstrip(";,."))
            if parsed.query:
                qs = parse_qs(parsed.query)
                self.assertEqual(qs.get("tab"), ["register"])
                self.assertEqual(qs.get("inv"), ["d8cb8ays"])

        html_text = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
        head = html_text.split("<head>", 1)[1].split("</head>", 1)[0]
        self.assertIn('<link rel="canonical" href="' + site + '">', head)
        for pat in (
            r'<meta name="description" content="([^"]+)">',
            r'<meta property="og:title" content="([^"]+)">',
            r'<meta property="og:description" content="([^"]+)">',
        ):
            m = re.search(pat, head)
            self.assertIsNotNone(m, pat)
            self.assertTrue(m.group(1).strip())
        ld_types = []
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_text, flags=re.S):
            obj = json.loads(blob)
            if obj.get("@type") == "WebApplication":
                ld_types.append(obj)
        self.assertEqual(len(ld_types), 1)
        self.assertEqual(ld_types[0]["url"], site)
        self.assertTrue(ld_types[0]["name"])
        self.assertTrue(ld_types[0]["description"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CalculatorTests)
    runner = unittest.TextTestRunner(verbosity=2)
    res = runner.run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)
