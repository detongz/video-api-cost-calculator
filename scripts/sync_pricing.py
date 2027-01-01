#!/usr/bin/env python3
"""Sync live video model list prices from HopBase into data/video-pricing.json.

Also publishes the 2026-12-25 verified Seedance 2.6 / 2.6 Flash competitor market
benchmark (Replicate, HiAPI, BytePlus upstream anchor) under a separate top-level
`seedance_2_6_market_benchmark` key. Competitor offers are NEVER added to `models`,
so the calculator and CLI only emit HopBase-listed model IDs and endpoints.

Zero third-party dependencies (Python 3.8+ stdlib only).

Usage:
    python3 scripts/sync_pricing.py
    python3 scripts/sync_pricing.py --input /path/to/raw-pricing.json
    python3 scripts/sync_pricing.py --update-html
"""

import argparse
import datetime
import html
import json
import os
import pathlib
import re
import ssl
import sys
import urllib.request

PRICING_API_URL = "https://api.hop-base.com/api/v1/models/pricing"
CATALOG_PAGE_URL = "https://hop-base.com/pricing"

SEEDANCE_2_6_COMPETITOR_VERIFIED_AT = "2026-12-25"
PARTNER_URL = (
    "https://api.hop-base.com/login?tab=register&inv=d8cb8ays"
    "&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027"
)
SEEDANCE_2_6_TOKENS_PER_SEC_720P = 21600  # 1280 * 720 * 24 fps / 1024
TOP_UP_SHORT = "$10 (~$10.67 w/ card fee)"
TOP_UP_DETAIL = (
    "Calculator, benchmark, and snippet figures cover generation charges only and exclude deposits "
    "and card fees. In a Dec 23, 2026 card checkout preview, self-paid top-ups showed a $10 minimum "
    "deposit plus a $0.67 card fee ($10.67 charged for $10 credit). Amounts and other payment methods "
    "vary by account; sign in to the console to check the live top-up page before paying: "
    + PARTNER_URL
)

# Verified HopBase async video endpoints per platform (from https://hop-base.com/llms.txt)
PLATFORM_ENDPOINTS = {
    "seedance": {
        "submit": "POST https://api.hop-base.com/v1/video/generate",
        "poll": "GET https://api.hop-base.com/v1/video/tasks/{task_id}",
        "family": "ByteDance Seedance",
    },
    "kling": {
        "submit": "POST https://api.hop-base.com/v1/video/generate",
        "poll": "GET https://api.hop-base.com/v1/video/tasks/{task_id}",
        "family": "Kuaishou Kling",
    },
    "bailian": {
        "submit": "POST https://api.hop-base.com/api/v1/services/aigc/video-generation/video-synthesis",
        "poll": "GET https://api.hop-base.com/api/v1/tasks/{task_id}",
        "family": "Alibaba Wan / HappyHorse",
    },
    "minimax": {
        "submit": "POST https://api.hop-base.com/v1/video/generate",
        "poll": "GET https://api.hop-base.com/v1/video/tasks/{task_id}",
        "family": "MiniMax Hailuo",
    },
}

DEFAULT_TIER_PRIORITY = [
    "720p_no_ref",
    "720p_silent_noref",
    "720p",
    "768p",
    "1080p_no_ref",
    "1080p_silent_noref",
    "1080p_per_second",
    "1080p",
    "avatar_720p",
    "motion_control_720p",
    "720p_voice_noref",
    "lip_sync",
]


def pick_default_tier(rates):
    for key in DEFAULT_TIER_PRIORITY:
        if key in rates:
            return key
    return sorted(rates.keys())[0] if rates else ""


def default_ssl_context():
    if os.path.exists("/etc/ssl/cert.pem"):
        return ssl.create_default_context(cafile="/etc/ssl/cert.pem")
    return ssl.create_default_context()


def fetch_raw_pricing(url=PRICING_API_URL, timeout=20):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "video-api-cost-calculator/1.0 (+https://github.com/detongz/video-api-cost-calculator)",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=default_ssl_context()) as resp:
        return json.loads(resp.read().decode("utf-8"))


def is_seedance_2_6_text(text):
    low = (text or "").lower()
    if "seedance" not in low:
        return False
    compact = re.sub(r"[^a-z0-9]", "", low)
    return "2.6" in low or "2-6" in low or "2_6" in low or "seedance26" in compact


def inspect_hopbase_seedance_availability(raw_payload, checked_date):
    all_ids = set()
    seedance_ids = set()
    s26_items = {}
    platform_entries_total = 0
    for group in raw_payload.get("data", []):
        platform = group.get("platform", "")
        for item in group.get("models", []):
            platform_entries_total += 1
            mid = str(item.get("id") or "")
            name = str(item.get("name") or "")
            if mid:
                all_ids.add(mid)
            if "seedance" in (mid + " " + name).lower() and mid:
                seedance_ids.add(mid)
            if mid and item.get("category") == "video" and (is_seedance_2_6_text(mid) or is_seedance_2_6_text(name)):
                s26_items[mid] = {
                    "id": mid,
                    "name": name or mid,
                    "platform": item.get("platform", platform),
                    "price_unit": item.get("price_unit"),
                    "video_tokens": item.get("video_tokens") or {},
                    "category": item.get("category"),
                }

    listed = len(s26_items) > 0
    if listed:
        note = (
            "HopBase pricing API returned {n} Seedance 2.6-related model ID(s) on {d}: {ids}. "
            "Verify group access and reconcile usage.cost_usd with a small paid smoke test before relying on them."
        ).format(n=len(s26_items), d=checked_date, ids=", ".join(sorted(s26_items.keys())))
        short_label = "Seedance 2.6 IDs listed: {}".format(len(s26_items))
    else:
        note = (
            "HopBase currently lists 0 Seedance 2.6 / 2.6 Flash model IDs ({total} Seedance IDs total, all Seedance 2.0 / 2.5 "
            "or SR upscalers). HopBase sells Seedance 2.0 and 2.5 only — do NOT top up on HopBase expecting to call Seedance 2.6."
        ).format(total=len(seedance_ids))
        short_label = "HopBase: Seedance 2.0 / 2.5 only — 0 Seedance 2.6 IDs"

    return {
        "checked_at": checked_date,
        "source_api": PRICING_API_URL,
        "listed_on_hopbase": listed,
        "model_count": len(s26_items),
        "model_ids": sorted(s26_items.keys()),
        "models_detail": [s26_items[k] for k in sorted(s26_items.keys())],
        "seedance_family_model_count": len(seedance_ids),
        "seedance_family_model_ids": sorted(seedance_ids),
        "platform_entries_total": platform_entries_total,
        "unique_model_ids_total": len(all_ids),
        "note": note,
        "short_label": short_label,
    }


def build_seedance_2_6_benchmark(raw_payload, checked_date):
    availability = inspect_hopbase_seedance_availability(raw_payload, checked_date)

    hiapi_list_rate = 0.361
    rep_26_rate = 0.2527
    hiapi_list_markup_pct = round((hiapi_list_rate / rep_26_rate - 1) * 100, 2)
    hiapi_flash_list_rate = 0.0907
    rep_flash_rate = 0.1015
    hiapi_flash_list_diff_pct = round((hiapi_flash_list_rate / rep_flash_rate - 1) * 100, 2)

    offers = [
        {
            "id": "replicate-seedance-2-6",
            "provider": "Replicate",
            "provider_ja": "Replicate",
            "series": "Seedance 2.6",
            "series_key": "seedance-2.6",
            "model_ids": ["bytedance/seedance-2.6"],
            "status": "online",
            "role": "competitor_gateway",
            "price_unit": "second",
            "list_rate_display": "$0.2527/s",
            "list_rate_per_s_usd": 0.2527,
            "list_5s_usd": 1.2635,
            "list_15s_usd": 3.7905,
            "list_5s_display": "$1.2635",
            "list_15s_display": "$3.7905",
            "other_tiers": (
                "non_video_in 4K $1.22/s; video_in (video reference input) 720p $1.0584/s, 4K $5.08/s. "
                "No 1080p option on Replicate 2.6 (resolution enum: 720p, 4k)."
            ),
            "notes": (
                "Official model on Replicate, per output second (metric: video_output_duration_seconds), non_video_in tier. "
                "Duration 4–30s (or -1 smart duration, default 5). No public discount (current_description: null)."
            ),
            "source_url": "https://replicate.com/bytedance/seedance-2.6",
        },
        {
            "id": "hiapi-seedance-2-6",
            "provider": "HiAPI",
            "provider_ja": "HiAPI",
            "series": "Seedance 2.6",
            "series_key": "seedance-2.6",
            "model_ids": [
                "seedance-2.6/text-to-video",
                "seedance-2.6/image-to-video",
                "seedance-2.6/reference-to-video",
            ],
            "status": "online",
            "role": "competitor_gateway",
            "price_unit": "second",
            "list_rate_display": "$0.361/s",
            "list_rate_per_s_usd": 0.361,
            "list_5s_usd": 1.805,
            "list_15s_usd": 5.415,
            "list_5s_display": "$1.805",
            "list_15s_display": "$5.415",
            "source_url": "https://hiapi.ai/en/models/seedance-2.6-text-to-video",
        },
        {
            "id": "byteplus-seedance-2-6",
            "provider": "BytePlus ModelArk (official upstream anchor)",
            "provider_ja": "BytePlus 公式 upstream（基準アンカー）",
            "series": "Seedance 2.6",
            "series_key": "seedance-2.6",
            "model_ids": ["dreamina-seedance-2-6-261215"],
            "status": "online",
            "role": "upstream_anchor",
            "price_unit": "token",
            "list_rate_display": "$11.70/1M tok (= $0.25272/s @ 21,600 tok/s)",
            "list_rate_per_s_usd": 0.25272,
            "list_5s_usd": 1.2636,
            "list_15s_usd": 3.7908,
            "list_5s_display": "$1.2636 (official 5s example $1.264)",
            "list_15s_display": "$3.7908",
            "other_tiers": (
                "No video input list: 1080p $12.80/1M tok, 4K $5.20/1M tok (per-1M-token rate differs by resolution because "
                "token consumption scales with pixels). With video input list: 720p $7.00, 1080p $7.70, 4K $3.20 /1M tok."
            ),
            "notes": (
                "Upstream official USD token list anchor (not a reseller gateway). No video input = $11.70/1M tokens; "
                "official 5s example $1.264/video and $0.253/s cross-check the 21,600 tok/s formula. No list discount on standard 2.6."
            ),
            "source_url": "https://docs.byteplus.com/en/docs/modelark/model-pricing",
        },
        {
            "id": "replicate-seedance-2-6-flash",
            "provider": "Replicate",
            "provider_ja": "Replicate",
            "series": "Seedance 2.6 Flash",
            "series_key": "seedance-2.6-flash",
            "model_ids": ["bytedance/seedance-2.6-flash"],
            "status": "online",
            "role": "competitor_gateway",
            "price_unit": "second",
            "list_rate_display": "$0.1015/s",
            "list_rate_per_s_usd": 0.1015,
            "list_5s_usd": 0.5075,
            "list_15s_usd": 1.5225,
            "list_5s_display": "$0.5075",
            "list_15s_display": "$1.5225",
            "other_tiers": (
                "non_video_in 1080p $0.2041/s (no 4K tier); video_in 720p $0.4234/s, 1080p $0.8506/s. "
                "Resolution enum: 720p (default), 1080p."
            ),
            "notes": (
                "Official model on Replicate, non_video_in per output second; duration 4–30s (or -1). "
                "No public discount (current_description: null)."
            ),
            "source_url": "https://replicate.com/bytedance/seedance-2.6-flash",
        },
        {
            "id": "byteplus-seedance-2-6-flash",
            "provider": "BytePlus ModelArk (official upstream anchor)",
            "provider_ja": "BytePlus 公式 upstream（基準アンカー）",
            "series": "Seedance 2.6 Flash",
            "series_key": "seedance-2.6-flash",
            "model_ids": ["dreamina-seedance-2-6-flash-261215"],
            "status": "online",
            "role": "upstream_anchor",
            "price_unit": "token",
            "list_rate_display": "$4.70/1M tok (= $0.10152/s @ 21,600 tok/s)",
            "list_rate_per_s_usd": 0.10152,
            "list_5s_usd": 0.5076,
            "list_15s_usd": 1.5228,
            "list_5s_display": "$0.5076 (official 5s example $0.508)",
            "list_15s_display": "$1.5228",
            "source_url": "https://docs.byteplus.com/en/docs/modelark/model-pricing",
        },
        {
            "id": "hiapi-seedance-2-6-flash",
            "provider": "HiAPI",
            "provider_ja": "HiAPI",
            "series": "Seedance 2.6 Flash",
            "series_key": "seedance-2.6-flash",
            "model_ids": [
                "seedance-2.6-flash/text-to-video",
                "seedance-2.6-flash/image-to-video",
                "seedance-2.6-flash/reference-to-video",
            ],
            "status": "online",
            "role": "competitor_gateway",
            "price_unit": "second",
            "list_rate_display": "$0.0907/s",
            "list_rate_per_s_usd": hiapi_flash_list_rate,
            "list_5s_usd": round(hiapi_flash_list_rate * 5, 6),
            "list_15s_usd": round(hiapi_flash_list_rate * 15, 6),
            "list_5s_display": "$0.4535",
            "list_15s_display": "$1.3605",
            "source_url": "https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video",
        },
        {
            "id": "openrouter-seedance-2-6",
            "provider": "OpenRouter",
            "provider_ja": "OpenRouter",
            "series": "Seedance 2.6 & 2.6 Flash",
            "series_key": "both",
            "model_ids": [],
            "status": "not_listed",
            "role": "competitor_gateway",
            "price_unit": None,
            "list_rate_display": "N/A (0 Seedance models)",
            "list_rate_per_s_usd": None,
            "list_5s_usd": None,
            "list_15s_usd": None,
            "list_5s_display": "N/A",
            "list_15s_display": "N/A",
            "other_tiers": "N/A",
            "notes": (
                "GET https://openrouter.ai/api/v1/models returned 489 models on 2026-12-25; case-insensitive search of id and name "
                "for 'seedance' matched 0. Neither Seedance 2.6 nor 2.6 Flash is listed on OpenRouter."
            ),
            "source_url": "https://openrouter.ai/api/v1/models",
        },
    ]

    s26_priced = [
        o for o in offers if o["series_key"] == "seedance-2.6" and o["list_5s_usd"] is not None
    ]
    flash_priced = [
        o for o in offers if o["series_key"] == "seedance-2.6-flash" and o["list_5s_usd"] is not None
    ]
    s26_min_5s = min(o["list_5s_usd"] for o in s26_priced)
    s26_max_5s = max(o["list_5s_usd"] for o in s26_priced)
    s26_min_15s = min(o["list_15s_usd"] for o in s26_priced)
    s26_max_15s = max(o["list_15s_usd"] for o in s26_priced)

    flash_min_5s = min(o["list_5s_usd"] for o in flash_priced)
    flash_max_5s = max(o["list_5s_usd"] for o in flash_priced)
    flash_min_15s = min(o["list_15s_usd"] for o in flash_priced)
    flash_max_15s = max(o["list_15s_usd"] for o in flash_priced)

    summary = {
        "seedance_2_6_list_range_per_s_display": "$0.2527–$0.361/s",
        "seedance_2_6_list_range_5s_display": "${:.4f} – ${:.3f}".format(s26_min_5s, s26_max_5s),
        "seedance_2_6_list_range_15s_display": "${:.4f} – ${:.3f}".format(s26_min_15s, s26_max_15s),
        "seedance_2_6_flash_list_range_per_s_display": "$0.0907–$0.10152/s (720p equivalent)",
        "seedance_2_6_flash_list_range_5s_display": "${:.4f} – ${:.4f}".format(flash_min_5s, flash_max_5s),
        "seedance_2_6_flash_list_range_15s_display": "${:.4f} – ${:.4f}".format(flash_min_15s, flash_max_15s),
        "hiapi_list_markup_over_replicate_pct": hiapi_list_markup_pct,
        "hiapi_flash_list_diff_vs_replicate_pct": hiapi_flash_list_diff_pct,
    }

    hopbase_alternatives = []
    for mid in (
        "dreamina-seedance-2-5-260628",
        "dreamina-seedance-2-5-flash-261115",
        "dreamina-seedance-2-0-260128",
        "dreamina-seedance-2-0-fast-260128",
        "dreamina-seedance-2-0-mini-260615",
    ):
        for group in raw_payload.get("data", []):
            for item in group.get("models", []):
                if item.get("id") != mid:
                    continue
                vt = item.get("video_tokens") or {}
                rate = vt.get("720p_no_ref")
                if rate is None:
                    continue
                c5 = round(rate * 108000.0 / 1e6, 4)
                c15 = round(rate * 324000.0 / 1e6, 4)
                hopbase_alternatives.append(
                    {
                        "id": mid,
                        "name": item.get("name", mid),
                        "tier": "720p_no_ref",
                        "rate_per_1m_usd": rate,
                        "rate_display": "${:g}/1M tok".format(rate),
                        "cost_5s_usd": c5,
                        "cost_5s_display": "${:.4f}".format(c5),
                        "cost_15s_usd": c15,
                        "cost_15s_display": "${:.4f}".format(c15),
                    }
                )

    return {
        "benchmark_id": "seedance-2.6-market-" + SEEDANCE_2_6_COMPETITOR_VERIFIED_AT,
        "competitor_prices_verified_at": SEEDANCE_2_6_COMPETITOR_VERIFIED_AT,
        "currency": "USD",
        "scope": (
            "External competitor and BytePlus upstream list prices for Seedance 2.6 and Seedance 2.6 Flash. "
            "These entries are benchmarks ONLY, not HopBase models, and are never merged into `models`."
        ),
        "basis": {
            "scenario": "720p (1280x720), 24 fps, no video input, USD list prices.",
            "token_formula": "tokens = (input_video_seconds + output_seconds) * width * height * fps / 1024; with no input video: 1280*720*24/1024 = 21,600 tokens/s.",
            "tokens_per_second_720p": 21600,
            "tokens_5s_720p": 108000,
            "tokens_15s_720p": 324000,
            "rounding_note": "Per-second gateway rates are shown as published; BytePlus per-token costs are exact to 4+ decimals and cross-checked against official 5s examples ($1.264 and $0.508).",
        },
        "hopbase_availability": availability,
        "offers": offers,
        "summary": summary,
        "hopbase_currently_available_alternatives": hopbase_alternatives,
        "partner_cta": {
            "url": PARTNER_URL,
            "label": (
                "Open HopBase Console (verify 2.6 group access & smoke test first)" if availability["listed_on_hopbase"]
                else "Open HopBase Console (Seedance 2.5 / 2.0 available now — no 2.6 yet)"
            ),
            "disclosure": (
                "Partner / referral link (disclosed): the maintainer may earn a referral commission from HopBase at no extra "
                "cost to you; your list pricing is unchanged. Clean official pricing: https://hop-base.com/pricing. "
                "Clean link without referral code: https://api.hop-base.com/login"
            ),
            "top_up_short": TOP_UP_SHORT,
            "top_up_detail": TOP_UP_DETAIL,
        },
        "sources": [
            "https://replicate.com/bytedance/seedance-2.6",
            "https://replicate.com/bytedance/seedance-2.6-flash",
            "https://hiapi.ai/en/models/seedance-2.6-text-to-video",
            "https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video",
            "https://hiapi.ai/docs/models.json",
            "https://docs.byteplus.com/en/docs/modelark/model-pricing",
            "https://openrouter.ai/api/v1/models",
        ],
    }


# Public model pages specify duration and reference billing alongside the feed.
VIDEO_RULES = {
    "kling-v4-5-preview": (3, 45, "unsupported"),
    "happywan": (2, 45, "same_rate"),
    "MiniMax-H3-SelfHosted": (4, 15, "same_rate_ceil"),
    "MiniMax-H3": (4, 15, "same_rate"),
}


def normalize_video_catalog(raw_payload, fetched_date=None):
    if fetched_date is None:
        fetched_date = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    models = []
    for group in raw_payload.get("data", []):
        platform = group.get("platform", "unknown")
        endpoint_info = PLATFORM_ENDPOINTS.get(
            platform,
            {
                "submit": "POST https://api.hop-base.com/v1/video/generate",
                "poll": "GET https://api.hop-base.com/v1/video/tasks/{task_id}",
                "family": platform,
            },
        )
        for item in group.get("models", []):
            if item.get("category") != "video":
                continue
            rates = item.get("video_tokens") or {}
            mid = item["id"]
            details = {}
            if mid in VIDEO_RULES:
                low, high, reference = VIDEO_RULES[mid]
                details = dict(min_seconds=low, max_seconds=high, reference_video=reference,
                               docs="https://hop-base.com/en/docs/models/" + mid)
                # Use published model-page precision, including five decimals for Kling drafts.
                rates = {k: round(v, 5 if mid == "kling-v4-5-preview" and k.startswith("480p") else 4)
                         for k, v in rates.items()}
            elif "seedance-2-5-" in mid and item.get("price_unit") == "token":
                details = dict(min_seconds=4, max_seconds=30, docs="https://hop-base.com/en/docs/media/seedance")
            default = pick_default_tier(rates)
            if mid == "kling-v4-5-preview" and "1080p_audio_noref" in rates:
                default = "1080p_audio_noref"
            price_unit = item.get("price_unit", "second")
            billing_model = (
                "per_million_video_tokens" if price_unit == "token" else "per_second"
            )
            models.append(
                {
                    "id": item["id"],
                    "name": item.get("name", item["id"]),
                    "platform": platform,
                    "family": endpoint_info["family"],
                    "vendor": item.get("vendor", platform),
                    "series": item.get("series", ""),
                    "deployment": item.get("deployment", "managed"),
                    "price_unit": price_unit,
                    "billing_model": billing_model,
                    "default_tier": default,
                    **details,
                    "rates": {k: rates[k] for k in sorted(rates.keys())},
                    "submit_endpoint": endpoint_info["submit"],
                    "poll_endpoint": endpoint_info["poll"],
                }
            )

    # Sort predictably: Seedance -> Kling -> Alibaba Wan/HappyHorse -> MiniMax
    order = {"seedance": 0, "kling": 1, "bailian": 2, "minimax": 3}
    models.sort(key=lambda m: (order.get(m["platform"], 99), m["id"]))

    return {
        "schema_version": "1.0",
        "fetched_at": fetched_date,
        "currency": "USD",
        "source_api": PRICING_API_URL,
        "official_pricing_page": CATALOG_PAGE_URL,
        "notes": {
            "price_formula": "Actual charge = official list price × group multiplier",
            "enterprise": "https://hop-base.com/#contact",
            "precision": "Kling 4.5 Preview, HappyWan and H3 use official model-page precision. Billable video input is additional where applicable.",
            "price_verified_at": fetched_date,
            "per_second": "Exact official list price in USD per output second. List formula: duration_seconds * rate_per_second (charged = list_price × group_multiplier).",
            "per_million_video_tokens": (
                "Official list price in USD per 1,000,000 video tokens (Seedance). "
                "Exact formula: usage.completion_tokens / 1,000,000 * rate_per_1m_tokens. "
                "HopBase / ByteDance benchmark for 480p/720p standard clips is ~309,000 tokens per 15s (~20,600 tokens/s); "
                "1080p and 4K consume more tokens per second and have no fixed published per-second multiplier."
            ),
            "seedance_benchmark_tokens_per_15s_480p_720p": 309000,
            "seedance_2_6_benchmark_scope": (
                "seedance_2_6_market_benchmark holds external Replicate / HiAPI / BytePlus benchmark prices verified on "
                + SEEDANCE_2_6_COMPETITOR_VERIFIED_AT + ". They are NOT HopBase models and are excluded from `models` and `model_count`."
            ),
        },
        "external_benchmarks": {
            "muse-video-2.0": {
                "name": "Meta Muse Video 2.0", "hosted_on_hopbase": False,
                "resolution": "720p", "min_seconds": 4, "max_seconds": 30,
                "output_usd_per_second": 0.08, "input_usd_per_second": 0.08,
                "checked_at": "2027-01-01", "source": "https://dev.meta.ai/models/muse-video",
            }
        },
        "model_count": len(models),
        "models": models,
        "seedance_2_6_market_benchmark": build_seedance_2_6_benchmark(raw_payload, fetched_date),
    }


def format_usd_rate(val, unit):
    if unit == "token":
        return "${:.3f}/1M tok".format(val).rstrip("0").rstrip(".") if val % 1 else "${:.2f}/1M tok".format(val)
    return ("${:.5f}/s" if round(val, 5) == val and round(val, 4) != val else "${:.4f}/s").format(val)


def render_static_tbody(catalog):
    rows = []
    for m in catalog["models"]:
        unit_label = "Per 1M video tokens" if m["price_unit"] == "token" else "Per output second"
        rate_badges = " · ".join(
            "{}: {}".format(html.escape(k), html.escape(format_usd_rate(v, m["price_unit"])))
            for k, v in m["rates"].items()
        )
        rows.append(
            "          <tr data-model-id=\"{id}\" data-platform=\"{plat}\">\n"
            "            <td><code>{id}</code><div class=\"model-sub\">{name}</div></td>\n"
            "            <td>{family}</td>\n"
            "            <td><span class=\"unit-pill unit-{unit}\">{unit_label}</span></td>\n"
            "            <td class=\"rates-cell\">{rates}</td>\n"
            "            <td><button type=\"button\" class=\"btn-mini\" data-add-model=\"{id}\">+ Compare</button></td>\n"
            "          </tr>".format(
                id=html.escape(m["id"], quote=True),
                plat=html.escape(m["platform"], quote=True),
                name=html.escape(m["name"]),
                family=html.escape(m["family"]),
                unit=html.escape(m["price_unit"], quote=True),
                unit_label=html.escape(unit_label),
                rates=rate_badges,
            )
        )
    return "\n".join(rows)


def replace_marker_block(content, start_marker, end_marker, inner):
    pattern = r"({start}).*?({end})".format(start=re.escape(start_marker), end=re.escape(end_marker))
    replacement = start_marker + "\n" + inner.strip("\n") + "\n" + end_marker
    new_content, count = re.subn(pattern, lambda m: replacement, content, flags=re.S)
    if count != 1:
        raise RuntimeError("Expected exactly 1 marker block {} ... {}, found {}".format(start_marker, end_marker, count))
    return new_content


def fmt_md_usd(val, decimals=4):
    if val is None:
        return "N/A"
    s = ("{:." + str(decimals) + "f}").format(val).rstrip("0").rstrip(".")
    return "$" + s


def group_rates_text(rates, unit, max_groups=8):
    groups = []
    value_to_keys = {}
    for k in sorted(rates.keys()):
        v = rates[k]
        if v not in value_to_keys:
            value_to_keys[v] = []
            groups.append(v)
        value_to_keys[v].append(k)
    parts = []
    for v in groups[:max_groups]:
        keys = value_to_keys[v]
        key_label = "/".join(keys)
        parts.append("{}: {}".format(key_label, format_usd_rate(v, unit)))
    if len(groups) > max_groups:
        parts.append("+{} more tiers".format(len(groups) - max_groups))
    return " · ".join(parts)


def build_faq_items(catalog):
    base = [
        {
            "q": "How do you pass first and last frames to Kling 4.5 Preview on HopBase, and what do 5-second clips cost at list rates?",
            "a": "Pass both frames inside the images array with usage set to first_frame and last_frame (not top-level fields), and set resolution to 480p explicitly so it does not default to 1080p. At HopBase's January 2027 official USD list rates, one 5-second 480p draft ($0.05882/s) is about $0.29, three 5-second drafts total about $0.88, and one 5-second 1080p final cut ($0.2206/s) adds about $1.10 ($1.9853 across all four clips, native audio included).",
        },
        {
            "q": "How do you avoid duplicate billing when a Kling or video API request times out?",
            "a": "Save the top-level id returned on HTTP 202 immediately before waiting, then poll GET /v1/video/tasks/{task_id} until status reaches completed or failed. If a connection drops before an id arrives, check your task history first rather than blindly re-posting, and download finished videos within 24 hours while checking usage.cost_usd.",
        },
        {
            "q": "Why does a valid HopBase API key return 404 model_not_found?",
            "a": "Each HopBase API key only serves the model groups attached to it in the Console. Call GET https://api.hop-base.com/v1/models with your key first to inspect the exact enabled model IDs before sending inference requests.",
        },
        {
            "q": "How do you enable the full 1M context window for US-region DeepSeek and GLM (-us) in Claude Code?",
            "a": "Set ANTHROPIC_BASE_URL to https://api.hop-base.com (without /v1), keep the -us model suffix intact (such as deepseek-v4.1-flash-us or glm-5.3-us), and export CLAUDE_CODE_MAX_CONTEXT_TOKENS=1000000 so Claude Code does not compact at 200K tokens. Verify prompt cache reads via usage.cache_read_input_tokens.",
        },
        {
            "q": "Does HopBase provide an official MCP server for inspecting models, docs, and usage?",
            "a": "Yes. HopBase publishes the official read-only Streamable HTTP MCP server at https://api.hop-base.com/mcp (registry ID com.hop-base/mcp, source at https://github.com/HopBase-AI/hopbase-mcp) exposing six key-scoped tools: list_models, get_model_limits, search_docs, get_balance, get_key_info, and get_usage.",
        },
        {
            "q": "Why is Seedance 2.5 4K cheaper per million tokens than 720p?",
            "a": (
                "Seedance 2.5 bills per video token, not per second. A 4K clip emits far more tokens per second than 720p, "
                "so its per-1M-token rate is lower ($4.70 vs $10.70 no-ref on dreamina-seedance-2-5-260628). Always multiply "
                "by actual usage.completion_tokens or inspect usage.cost_usd."
            ),
        },
        {
            "q": "Why do Alibaba Wan 3.0 API calls return HTTP 404?",
            "a": (
                "Alibaba Wan 3.0 and HappyHorse 1.1 mirror DashScope's native paths "
                "(/api/v1/services/aigc/video-generation/video-synthesis and /api/v1/tasks/{task_id}). "
                "Set your base URL to https://api.hop-base.com without /v1."
            ),
        },
        {
            "q": "Does Kling 4.0 charge extra for generated audio?",
            "a": (
                "No. In the January 2027 catalog, kling-v4 and kling-v4-flash list identical USD per-second rates for "
                "audio and silent tiers ($0.1471/s at 720p and $0.2206/s at 1080p for kling-v4; $0.0882/s at 720p for kling-v4-flash)."
            ),
        },
    ]
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    if avail["listed_on_hopbase"]:
        hopbase_a = (
            "As of {d}, HopBase's live pricing API lists {n} Seedance 2.6-related model ID(s): {ids}. See the table in "
            "data/video-pricing.json for their official video_tokens rates and verify group access plus a small paid test before use."
        ).format(d=avail["checked_at"], n=avail["model_count"], ids=", ".join(avail["model_ids"]))
    else:
        hopbase_a = (
            "No. On {d}, HopBase's live pricing API listed 0 Seedance 2.6 or 2.6 Flash model IDs ({fam} Seedance IDs total: "
            "Seedance 2.0, 2.5, and SR upscalers). HopBase currently sells Seedance 2.5, 2.5 Flash, and 2.0 only — do not top up "
            "expecting to call 2.6 on HopBase. In the December 25 comparison, Replicate listed $0.2527/s for 720p no-video-in ($1.2635 per 5s) "
            "and $0.1015/s for 2.6 Flash ($0.5075 per 5s)."
        ).format(d=avail["checked_at"], fam=avail["seedance_family_model_count"])
    base.append({"q": "Does HopBase have Seedance 2.6 or Seedance 2.6 Flash?", "a": hopbase_a})
    return base


def render_faq_html(catalog):
    items = build_faq_items(catalog)
    blocks = []
    for it in items:
        blocks.append(
            "        <div>\n"
            '          <strong style="color:var(--text);">{}</strong>\n'
            '          <p style="margin:4px 0 0;">{}</p>\n'
            "        </div>".format(html.escape(it["q"]), html.escape(it["a"]))
        )
    return "\n".join(blocks)


def render_faq_jsonld(catalog):
    items = build_faq_items(catalog)
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": it["q"],
                "acceptedAnswer": {"@type": "Answer", "text": it["a"]},
            }
            for it in items
        ],
    }
    return '  <script type="application/ld+json">\n' + json.dumps(payload, indent=2, ensure_ascii=False) + "\n  </script>"


def render_seedance26_html(catalog, ja=False):
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    title = "外部の公開料金" if ja else "External list prices"
    note = avail["note"] if not ja else "HopBase の Seedance 2.6 登録件数は {} 件です。".format(avail["model_count"])
    lines = [
        f'<h2 class="section-title" id="seedance26-heading">Seedance 2.6 / 2.6 Flash · {title} ({SEEDANCE_2_6_COMPETITOR_VERIFIED_AT})</h2>',
        f'<p>{avail["checked_at"]} · {html.escape(note)}</p>',
        '<p>720p · 24 fps · ' + ('参照動画なし' if ja else 'No video input') + ' · 21,600 tokens/s</p>',
        '<div style="overflow:auto"><table><thead><tr><th>API</th><th>USD</th><th>5s</th><th>15s</th></tr></thead><tbody>',
    ]
    for o in bench["offers"]:
        if o["list_5s_usd"] is None:
            continue
        lines.append(
            '<tr><td><a href="{source_url}">{provider} · {series}</a><br><code>{model_ids[0]}</code></td>'
            '<td>{list_rate_display}</td><td>{list_5s_display}</td><td>{list_15s_display}</td></tr>'.format(**o)
        )
    lines.append('</tbody></table></div>')
    return "\n".join(lines)


def render_seedance26_ja_html(catalog):
    return '<section class="card" id="seedance26">\n' + render_seedance26_html(catalog, True) + '\n</section>'


def render_seedance26_markdown(catalog, compact=False):
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    lines = [
        "## Seedance 2.6 / 2.6 Flash external list prices ({} snapshot)".format(SEEDANCE_2_6_COMPETITOR_VERIFIED_AT),
        "",
        "HopBase availability update ({checked_at}) · {note}".format(**avail),
        "",
        "720p, 24 fps, no reference video, 21,600 tokens/s.",
        "",
        "| Provider | API | USD list | 5s | 15s |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for o in bench["offers"]:
        if o["list_5s_usd"] is not None:
            lines.append("| [{provider}]({source_url}) | {series} | {list_rate_display} | {list_5s_display} | {list_15s_display} |".format(**o))
    return "\n".join(lines)


def render_llms_rates(catalog):
    lines = []
    for m in catalog["models"]:
        lines.append("- `{}` ({}): {}".format(m["id"], m["price_unit"], group_rates_text(m["rates"], m["price_unit"], max_groups=8)))
    return "\n".join(lines)


def build_readme_catalog_table(catalog):
    out = [
        "| Model ID | Family | Billing Unit | Live Official Tier Rates (USD) | Est. 10s @ Default Tier | Endpoint Path (Gotcha) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for m in catalog["models"]:
        unit = "Per 1M video tokens" if m["price_unit"] == "token" else "Per output second"
        if m["id"].endswith("-sr"):
            unit = "**Per output second** (SR upscaler)"
        rates_cell = "`" + group_rates_text(m["rates"], m["price_unit"], max_groups=4) + "`"
        tier = m["default_tier"]
        rate = m["rates"][tier]
        if m["price_unit"] == "second":
            est_cell = "`${:.4f}` @ `{}` *(exact)*".format(10 * rate, tier)
        elif tier.startswith("480p") or tier.startswith("720p"):
            est_cell = "`~${:.2f}` no-ref @ `{}` *".format(10 * (309000.0 / 15.0) / 1e6 * rate, tier)
        else:
            est_cell = "`pass --tokens` @ `{}`".format(tier)
        ep = m["submit_endpoint"].replace("POST https://api.hop-base.com", "")
        if m["platform"] == "bailian":
            ep_cell = "`" + ep + "` **(no `/v1` base)**"
        else:
            ep_cell = "`" + ep + "`"
        out.append(
            "| `{}` | {} | {} | {} | {} | {} |".format(m["id"], m["family"], unit, rates_cell, est_cell, ep_cell)
        )
    return "\n".join(out)


def render_readme_intro(catalog):
    n = catalog["model_count"]
    return (
        "**Out of credits? [Check a $35 budget for ten 1080p takes]"
        "(https://detongz.github.io/video-api-cost-calculator/?example=overage35#approved-cost).** "
        "Compare the cost of two extra takes with three. This five-second Seedance 2.5 example assumes "
        "243,000 video tokens per take, no reference input and a 1× rate. Replace the estimate with "
        "your own token usage. No account needed to calculate.\n\n"
        "[Plan five takes on a $10 budget](https://detongz.github.io/video-api-cost-calculator/"
        "?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=5#approved-cost) "
        "and see how many retakes fit. Compare **{n} HopBase video models** at USD list rates, "
        "then use your settled bill to calculate what each approved shot cost."
    ).format(n=n)


def _sub_count(pattern, repl, text, label, flags=0):
    new_text, n = re.subn(pattern, repl, text, flags=flags)
    if n != 1:
        raise RuntimeError("Expected 1 replacement for {}, got {}".format(label, n))
    return new_text


def embed_usable(content, catalog):
    routes = {m["id"]: m for m in catalog["models"] if m["id"] in VIDEO_RULES}
    payload = {"models": routes, "meta": catalog["external_benchmarks"]["muse-video-2.0"]}
    script = pathlib.Path(__file__).with_name("usable.js").read_text(encoding="utf-8")
    block = '<script type="application/json" id="usable-data">' + json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c") + '</script>'
    block += '\n<script id="usable-script">\n' + script + '</script>'
    return replace_marker_block(content, "<!-- USABLE:START -->", "<!-- USABLE:END -->", block)


def update_index_html(index_path, catalog):
    content = pathlib.Path(index_path).read_text(encoding="utf-8")

    json_payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    content, count_json = re.subn(
        r"(<!-- EMBEDDED_PRICING_JSON:START -->\s*<script id=\"embedded-pricing-data\" type=\"application/json\">).*?(</script>\s*<!-- EMBEDDED_PRICING_JSON:END -->)",
        lambda match: match.group(1) + json_payload + match.group(2),
        content,
        flags=re.S,
    )

    tbody_html = "\n" + render_static_tbody(catalog) + "\n        "
    content, count_rows = re.subn(
        r"(<!-- STATIC_CATALOG_ROWS:START -->).*?(<!-- STATIC_CATALOG_ROWS:END -->)",
        lambda match: match.group(1) + tbody_html + match.group(2),
        content,
        flags=re.S,
    )

    if count_json != 1 or count_rows != 1:
        raise RuntimeError(
            "Expected markers in index.html not found (json={}, rows={})".format(count_json, count_rows)
        )

    bench = catalog["seedance_2_6_market_benchmark"]
    n = catalog["model_count"]
    fetched = catalog["fetched_at"]
    avail = bench["hopbase_availability"]

    content = replace_marker_block(content, "<!-- SEEDANCE26_SECTION:START -->", "<!-- SEEDANCE26_SECTION:END -->", render_seedance26_html(catalog))
    content = replace_marker_block(content, "<!-- FAQ_ITEMS:START -->", "<!-- FAQ_ITEMS:END -->", render_faq_html(catalog))
    content = replace_marker_block(content, "<!-- FAQ_JSONLD:START -->", "<!-- FAQ_JSONLD:END -->", render_faq_jsonld(catalog))

    content = _sub_count(
        r"<title>[^\n]*</title>",
        "<title>AI Video API Cost per Usable Clip | 480p Draft to 1080p Final</title>",
        content,
        "title",
    )
    content = _sub_count(
        r'<meta name="description" content="[^"]*">',
        '<meta name="description" content="Compare 480p drafts with 1080p retakes, reference input fees and cost per usable clip. Explore {} HopBase video APIs at USD list prices.">'.format(n),
        content,
        "meta description",
    )
    content = _sub_count(
        r'<meta property="og:title" content="[^"]*">',
        '<meta property="og:title" content="Cost per Usable Clip | 480p Drafts → 1080p Finals">',
        content,
        "og:title",
    )
    content = _sub_count(
        r'<meta property="og:description" content="[^"]*">',
        '<meta property="og:description" content="Compare 480p drafts and 1080p retakes, including video input fees. {} HopBase video APIs at USD list prices, plus external benchmarks.">'.format(n),
        content,
        "og:description",
    )
    content = _sub_count(
        r'"description": "Interactive cost calculator comparing official USD list prices[^"]*"',
        '"description": "Interactive cost calculator comparing official USD list prices across {} HopBase video APIs. Estimate cost per usable clip, reference video charges and savings from 480p drafts before 1080p finals."'.format(n),
        content,
        "WebApplication JSON-LD description",
    )

    content = _sub_count(r'id="snapshot-badge">[^<]*</span>', 'id="snapshot-badge">● Verified {} · {} Video Models</span>'.format(fetched, n), content, "snapshot badge")
    if 'href="#seedance-2-6-market"' not in content:
        content = _sub_count(r'<a href="#calculator">Calculator</a>', '<a href="#calculator">Calculator</a>\n        <a href="#seedance-2-6-market">Seedance 2.6 Prices</a>', content, "nav seedance26 link")
    content = _sub_count(r'<a href="#catalog">\d+-Model Catalog</a>', '<a href="#catalog">{}-Model Catalog</a>'.format(n), content, "nav catalog count")
    content = _sub_count(
        r'(<a class="btn-cta-sm" )href="[^"]*"([^>]*>)[^<]*</a>',
        r'\1href="{}"\2{}</a>'.format(PARTNER_URL, "Try HopBase · referral link ↗"),
        content,
        "nav CTA",
    )
    content = _sub_count(r'<span class="badge">Seedance 2\.5 / 2\.0[^<]*</span>', '<span class="badge">Seedance 2.5 / 2.0 on HopBase (no 2.6)</span>', content, "hero seedance badge")
    content = _sub_count(r'across <strong>\d+ live video generation models</strong>', 'across <strong>{} live video generation models</strong>'.format(n), content, "hero model count")
    content = _sub_count(r'Data source: data/video-pricing\.json \([^)]*\)', 'Data source: data/video-pricing.json ({})'.format(fetched), content, "sync status date")
    content = _sub_count(r'Complete Official Video API Catalog \(\d+ Models\)', 'Complete Official Video API Catalog ({} Models)'.format(n), content, "catalog heading")
    content = _sub_count(r'id="catalog-count">\d+ shown<', 'id="catalog-count">{} shown<'.format(n), content, "catalog badge count")
    content = _sub_count(r'placeholder="Search[^"]*wan3\.0[^"]*"', 'placeholder="Search {} models, e.g. kling-v4, seedance, wan3.0..."'.format(n), content, "search placeholder")

    plat_counts = {}
    for m in catalog["models"]:
        plat_counts[m["platform"]] = plat_counts.get(m["platform"], 0) + 1
    for fam_key, label in (("all", "All"), ("seedance", "Seedance"), ("kling", "Kling"), ("bailian", "Wan / HappyHorse"), ("minimax", "MiniMax Hailuo")):
        cnt = n if fam_key == "all" else plat_counts.get(fam_key, 0)
        content = _sub_count(
            r'(<button type="button" class="pill[^"]*" data-family="{}">){} \(\d+\)(</button>)'.format(fam_key, label),
            r'\g<1>{} ({}){}'.format(label, cnt, "</button>"),
            content,
            "family filter {}".format(fam_key),
        )

    content = _sub_count(r'<section id="faq" class="panel" aria-label="Frequently Asked Questions">\s*<h2 class="section-title"><span>FAQ &amp; Billing Gotchas</span><span class="badge">Verified \d{4}-\d{2}-\d{2}</span></h2>',
                         '<section id="faq" class="panel" aria-label="Frequently Asked Questions">\n      <h2 class="section-title"><span>FAQ &amp; Billing Gotchas</span><span class="badge">Verified {}</span></h2>'.format(fetched),
                         content, "FAQ date badge")
    content = _sub_count(r'<section id="catalog" class="panel" aria-label="Complete \d+-model video API pricing catalog">',
                         '<section id="catalog" class="panel" aria-label="Complete {}-model video API pricing catalog">'.format(n),
                         content, "catalog aria-label")
    content = _sub_count(r'<!-- Full \d+-model static \+ filterable catalog -->', '<!-- Full {}-model static + filterable catalog -->'.format(n), content, "catalog comment")

    note_html = (
        '<p class="control-hint" id="hero-availability-note" style="margin-top:8px;">'
        "<strong>Seedance 2.6 check (" + fetched + "):</strong> " + html.escape(avail["note"]) +
        ' See <a href="#seedance-2-6-market">Seedance 2.6 &amp; 2.6 Flash market comparison ↓</a>.</p>'
    )
    if 'id="hero-availability-note"' not in content:
        content = _sub_count(
            r'</section>\n\n    <!-- Workload Controls -->',
            "      " + note_html + "\n    </section>\n\n    <!-- Workload Controls -->",
            content,
            "hero availability note",
        )
    else:
        content = _sub_count(
            r'[ \t]*<p class="control-hint" id="hero-availability-note".*?</p>',
            "      " + note_html,
            content,
            "hero availability note refresh",
        )

    content = embed_usable(content, catalog)
    pathlib.Path(index_path).write_text(content, encoding="utf-8")


def update_markdown_docs(repo_root, catalog):
    repo_root = pathlib.Path(repo_root)
    bench = catalog["seedance_2_6_market_benchmark"]
    n = catalog["model_count"]
    fetched = catalog["fetched_at"]
    per_sec = sum(1 for m in catalog["models"] if m["price_unit"] == "second")
    per_tok = sum(1 for m in catalog["models"] if m["price_unit"] == "token")
    s26_cnt = bench["hopbase_availability"]["model_count"]

    readme_path = repo_root / "README.md"
    r = readme_path.read_text(encoding="utf-8")
    r = _sub_count(
        r"(# AI Video API Cost Calculator\n\n).*?(\n\n\*\*Live Calculator)",
        lambda m: m.group(1) + render_readme_intro(catalog) + m.group(2),
        r,
        "README intro",
        flags=re.S,
    )
    r = _sub_count(
        r"Synced directly from `GET https://api\.hop-base\.com/api/v1/models/pricing` on .*?All figures are unmodified official USD list prices\.",
        "Synced directly from `GET https://api.hop-base.com/api/v1/models/pricing` on **`{}`** ({} HopBase video models: {} per-second, {} per-1M-video-tokens; Seedance 2.6 IDs on HopBase: **{}**). All figures are unmodified official USD list prices.".format(fetched, n, per_sec, per_tok, s26_cnt),
        r,
        "README sync line",
        flags=re.S,
    )
    r = replace_marker_block(r, "<!-- README_CATALOG_TABLE:START -->", "<!-- README_CATALOG_TABLE:END -->", build_readme_catalog_table(catalog))
    r = _sub_count(r"Full \d+-model dataset", "Full {}-model dataset".format(n), r, "README dataset count")
    r = _sub_count(r"\*\*Per-second models\*\* \(\d+ models:", "**Per-second models** ({} models:".format(per_sec), r, "README per-sec count")
    r = _sub_count(r"\*\*Video-token models\*\* \(\d+ models:", "**Video-token models** ({} models:".format(per_tok), r, "README token count")
    r = _sub_count(r"100% live-verified official list prices \(`\d{4}-\d{2}-\d{2}`\)", "100% live-verified official list prices (`{}`)".format(fetched), r, "README highlight date")
    r = _sub_count(r"read all \d+(?: HopBase)? models and billing rules[^\n]*\.", "read all {} HopBase models and billing rules cleanly, plus a static no-JS Seedance 2.6 market benchmark.".format(n), r, "README SEO bullet")
    r = _sub_count(r"# List all \d+(?: HopBase)? video models", "# List all {} HopBase video models".format(n), r, "README CLI list comment")
    r = _sub_count(r"Among the \d+ per-second models in the `\d{4}-\d{2}-\d{2}` live catalog", "Among the {} per-second models in the `{}` live catalog".format(per_sec, fetched), r, "README cheapest FAQ count")
    r = _sub_count(r"In the live `\d{4}-\d{2}-\d{2}` catalog, `kling-v4`", "In the live `{}` catalog, `kling-v4`".format(fetched), r, "README Kling FAQ date")
    r = replace_marker_block(r, "<!-- SEEDANCE26:START -->", "<!-- SEEDANCE26:END -->", render_seedance26_markdown(catalog, compact=False))

    r = _sub_count(
        r"python3 scripts/sync_pricing\.py --update-html\n(?:#[^\n]*\n)*(?:\n#[^\n]*\npython3 scripts/test_calculator\.py\n)?```",
        "python3 scripts/sync_pricing.py --update-html\n"
        "# ^ Regenerates data/video-pricing.json AND marked generated blocks in index.html, ja/index.html, README.md, llms.txt\n\n"
        "# Run offline unit / mock / link / snippet tests\n"
        "python3 scripts/test_calculator.py\n"
        "```",
        r,
        "README sync/test commands",
    )
    r = _sub_count(
        r"(# Output JSON for CI / FinOps pipelines \(or add --live to query the API directly\)\npython3 video_cost\.py --json\n)(?:\n#[^\n]*\npython3 video_cost\.py --market-seedance26\n)?",
        r"\1\n# Print the verified " + SEEDANCE_2_6_COMPETITOR_VERIFIED_AT + r" Seedance 2.6 / 2.6 Flash market benchmark (never queried as a HopBase model)" + "\n" + r"python3 video_cost.py --market-seedance26\n",
        r,
        "README CLI market example",
    )

    readme_path.write_text(r, encoding="utf-8")

    llms_path = repo_root / "llms.txt"
    l = llms_path.read_text(encoding="utf-8")
    l = _sub_count(
        r"> Zero-dependency web calculator and Python 3 CLI comparing[^\n]*",
        "> Zero-dependency web calculator and Python 3 CLI comparing live official USD list prices across {} HopBase AI video generation APIs (ByteDance Seedance 2.5/2.0 — no Seedance 2.6 on HopBase, Kuaishou Kling 4.5/4.0/3.0/2.6/Avatar/Lip Sync, Alibaba Wan 3.0/HappyHorse 1.1, MiniMax Hailuo H3), plus a separate verified {} Seedance 2.6 / 2.6 Flash competitor market benchmark.".format(n, SEEDANCE_2_6_COMPETITOR_VERIFIED_AT),
        l,
        "llms summary",
    )
    l = _sub_count(
        r"- Last Verified Snapshot: [^\n]*",
        "- Last Verified Snapshot: {} ({} HopBase video models; {} per-second, {} per-1M-video-tokens; Seedance 2.6 IDs on HopBase: {})".format(fetched, n, per_sec, per_tok, s26_cnt),
        l,
        "llms snapshot",
    )
    l = _sub_count(r"Per-second models \(\d+ models:", "Per-second models ({} models:".format(per_sec), l, "llms per-sec count")
    l = _sub_count(r"Video-token models \(\d+ models:", "Video-token models ({} models:".format(per_tok), l, "llms token count")
    l = _sub_count(
        r"## (?:December 2026 )?(?:Key|HopBase) Official USD List Rates \(Verified \d{4}-\d{2}-\d{2}\)",
        "## HopBase Official USD List Rates (Verified {})".format(fetched),
        l,
        "llms rates heading",
    )
    l = replace_marker_block(l, "<!-- LLMS_RATES:START -->", "<!-- LLMS_RATES:END -->", render_llms_rates(catalog))
    l = replace_marker_block(l, "<!-- SEEDANCE26:START -->", "<!-- SEEDANCE26:END -->", render_seedance26_markdown(catalog, compact=True))

    # Ensure Disclosure mentions campaign link alongside existing links and top-up notice
    disc_marker = "<!-- SEEDANCE26_DISCLOSURE:START -->"
    if disc_marker in l:
        l = replace_marker_block(l, "<!-- SEEDANCE26_DISCLOSURE:START -->", "<!-- SEEDANCE26_DISCLOSURE:END -->", render_llms_disclosure(catalog))
    llms_path.write_text(l, encoding="utf-8")


def render_llms_disclosure(catalog):
    return "\n".join([
        "## Disclosure",
        "",
        "HopBase USD list prices come from the public pricing API and model docs. External benchmarks are separate.",
        "HopBase partner link (the maintainer may earn a commission at no extra cost to you) " + PARTNER_URL,
        "Top-up vs. generation cost (minimum deposit " + TOP_UP_SHORT + "): " + TOP_UP_DETAIL,
    ])


def update_ja_html(ja_path, catalog):
    content = pathlib.Path(ja_path).read_text(encoding="utf-8")
    content = replace_marker_block(content, "<!-- SEEDANCE26_JA:START -->", "<!-- SEEDANCE26_JA:END -->", render_seedance26_ja_html(catalog))
    content = embed_usable(content, catalog)
    pathlib.Path(ja_path).write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Sync live HopBase video API pricing.")
    parser.add_argument(
        "--input",
        help="Optional path to an already-downloaded raw pricing JSON file.",
    )
    parser.add_argument(
        "--output",
        default="data/video-pricing.json",
        help="Output path for normalized JSON (default: data/video-pricing.json).",
    )
    parser.add_argument(
        "--date",
        help="Override fetched_at YYYY-MM-DD date string (default: UTC today).",
    )
    parser.add_argument(
        "--update-html",
        action="store_true",
        help="Also regenerate marked blocks in index.html, ja/index.html, README.md, and llms.txt.",
    )
    args = parser.parse_args()

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    output_path = pathlib.Path(args.output)
    if not output_path.is_absolute():
        output_path = repo_root / output_path

    if args.input:
        raw = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))
    else:
        raw = fetch_raw_pricing()

    catalog = normalize_video_catalog(raw, fetched_date=args.date)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        "Wrote {} HopBase video models (fetched_at={}) to {}".format(
            catalog["model_count"], catalog["fetched_at"], output_path
        )
    )
    print(
        "Seedance 2.6 market benchmark: {} HopBase 2.6 IDs on HopBase; competitor prices verified {}".format(
            catalog["seedance_2_6_market_benchmark"]["hopbase_availability"]["model_count"],
            catalog["seedance_2_6_market_benchmark"]["competitor_prices_verified_at"],
        )
    )

    if args.update_html:
        update_index_html(repo_root / "index.html", catalog)
        print("Updated generated blocks in {}".format(repo_root / "index.html"))
        update_markdown_docs(repo_root, catalog)
        print("Updated generated blocks in README.md and llms.txt")
        ja_path = repo_root / "ja" / "index.html"
        if ja_path.exists():
            update_ja_html(ja_path, catalog)
            print("Updated generated blocks in {}".format(ja_path))


if __name__ == "__main__":
    sys.exit(main())
