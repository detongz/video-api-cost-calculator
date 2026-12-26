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
SEEDANCE_2_6_PROMO_EXPIRES_UTC = "2026-12-26T04:13:24Z"
SEEDANCE_2_6_FLASH_PROMO_EXPIRES_UTC = "2026-12-31T15:37:21Z"
SEEDANCE_2_6_PARTNER_URL = (
    "https://api.hop-base.com/login?tab=register&inv=d8cb8ays"
    "&utm_source=github&utm_medium=tool&utm_campaign=video_api_cost_calc_seedance26"
)
SEEDANCE_2_6_TOKENS_PER_SEC_720P = 21600  # 1280 * 720 * 24 fps / 1024
TOP_UP_SHORT = "$10 (~$10.67 w/ card fee)"
TOP_UP_DETAIL = (
    "Calculator, benchmark, and snippet figures cover generation charges only and exclude deposits "
    "and card fees. In a Dec 23, 2026 card checkout preview, self-paid top-ups showed a $10 minimum "
    "deposit plus a $0.67 card fee ($10.67 charged for $10 credit). Amounts and other payment methods "
    "vary by account; sign in to the console to check the live top-up page before paying: "
    + SEEDANCE_2_6_PARTNER_URL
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
    hiapi_promo_rate = 0.2888
    rep_26_rate = 0.2527
    hiapi_list_markup_pct = round((hiapi_list_rate / rep_26_rate - 1) * 100, 2)
    hiapi_promo_markup_pct = round((hiapi_promo_rate / rep_26_rate - 1) * 100, 2)
    hiapi_flash_list_rate = 0.0907
    hiapi_flash_promo_rate = round(hiapi_flash_list_rate * 0.8, 5)
    rep_flash_rate = 0.1015
    hiapi_flash_list_diff_pct = round((hiapi_flash_list_rate / rep_flash_rate - 1) * 100, 2)
    hiapi_flash_promo_diff_pct = round((hiapi_flash_promo_rate / rep_flash_rate - 1) * 100, 2)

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
            "promo": None,
            "other_tiers": (
                "non_video_in 4K $1.22/s; video_in (video reference input) 720p $1.0584/s, 4K $5.08/s. "
                "No 1080p option on Replicate 2.6 (resolution enum: 720p, 4k)."
            ),
            "notes": (
                "Official model on Replicate, per output second (metric: video_output_duration_seconds), non_video_in tier. "
                "Duration 4–30s (or -1 smart duration, default 5). No public discount (current_description: null)."
            ),
            "source_url": "https://replicate.com/bytedance/seedance-2.6",
            "promo_url": None,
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
            "promo": {
                "label": "20% off (Seedance 2.6 New Model Launch)",
                "rate_display": "$0.2888/s",
                "rate_per_s_usd": 0.2888,
                "cost_5s_usd": 1.444,
                "cost_15s_usd": 4.332,
                "cost_5s_display": "$1.444",
                "cost_15s_display": "$4.332",
                "expires_at_utc": SEEDANCE_2_6_PROMO_EXPIRES_UTC,
                "starts_at_utc": "2026-12-19T04:13:24Z",
                "expiry_display": "Expires 2026-12-26T04:13:24Z (2026-12-26 12:13:24 BJT / UTC+8)",
                "window_text": (
                    "2026-12-19T04:13:24Z to 2026-12-26T04:13:24Z (<time> tags 2026-12-19T04:13:24.000Z / "
                    "2026-12-26T04:13:24.000Z); promo page range text 'Dec 19, 2026 - Dec 26, 2026'. Beijing cutoff: 2026-12-26 12:13:24 (UTC+8)."
                ),
                "scope_note": "Covers seedance-2.6 t2v / i2v / r2v only — Flash has its own separate 20% off promo.",
            },
            "other_tiers": (
                "List 1080p $0.8888/s, 4K $1.4442/s; 20% off 1080p $0.71104/s, 4K $1.15536/s. "
                "All 3 routes online in models.json (pricing.from = 0.361 USD/s; $1 = 2,000 credits)."
            ),
            "notes": (
                "List is +{lp}% above Replicate list; even after 20% off, $0.2888/s is still +{pp}% above Replicate's "
                "$0.2527/s list (+$0.1805 per 5s, +$0.5415 per 15s). reference-to-video also bills input reference video "
                "seconds (output + reference duration, <=30s cap); no-reference comparison uses t2v rate."
            ).format(lp=hiapi_list_markup_pct, pp=hiapi_promo_markup_pct),
            "source_url": "https://hiapi.ai/en/models/seedance-2.6-text-to-video",
            "promo_url": "https://hiapi.ai/en/promotions/seedance-2-6-launch",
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
            "promo": None,
            "other_tiers": (
                "No video input list: 1080p $12.80/1M tok, 4K $5.20/1M tok (per-1M-token rate differs by resolution because "
                "token consumption scales with pixels). With video input list: 720p $7.00, 1080p $7.70, 4K $3.20 /1M tok."
            ),
            "notes": (
                "Upstream official USD token list anchor (not a reseller gateway). No video input = $11.70/1M tokens; "
                "official 5s example $1.264/video and $0.253/s cross-check the 21,600 tok/s formula. No list discount on standard 2.6."
            ),
            "source_url": "https://docs.byteplus.com/en/docs/modelark/model-pricing",
            "promo_url": None,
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
            "promo": None,
            "other_tiers": (
                "non_video_in 1080p $0.2041/s (no 4K tier); video_in 720p $0.4234/s, 1080p $0.8506/s. "
                "Resolution enum: 720p (default), 1080p."
            ),
            "notes": (
                "Official model on Replicate, non_video_in per output second; duration 4–30s (or -1). "
                "No public discount (current_description: null)."
            ),
            "source_url": "https://replicate.com/bytedance/seedance-2.6-flash",
            "promo_url": None,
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
            "promo": {
                "label": "Limited-time 20% off (BytePlus upstream only)",
                "rate_display": "$3.76/1M tok (= $0.081216/s)",
                "rate_per_s_usd": 0.081216,
                "cost_5s_usd": 0.40608,
                "cost_15s_usd": 1.21824,
                "cost_5s_display": "$0.40608",
                "cost_15s_display": "$1.21824",
                "expires_at_utc": None,
                "starts_at_utc": None,
                "expiry_display": "Enterprise ends 2027-01-31 24:00 UTC+8; Individual ends 2027-01-14 24:00 UTC+8",
                "window_text": (
                    "UTC+8: enterprise users 2026-12-22 21:00 to 2027-01-31 24:00; individual users 2026-12-22 21:00 to "
                    "2027-01-14 24:00. Page lists 'Original price $4.70 Limited-time 20% off' ($4.70 x 0.8 = $3.76)."
                ),
                "scope_note": "BytePlus ModelArk upstream promo only (not HiAPI and not HopBase).",
            },
            "other_tiers": (
                "No video input list (original price): 480p $5.20, 1080p $4.20 /1M tok (20% off $4.16 and $3.36); "
                "with video input list: 480p $3.20, 720p $2.80, 1080p $2.50 /1M tok."
            ),
            "notes": (
                "Upstream official list anchor. List 720p is $4.70/1M tok (official 5s example $0.508/video, $0.102/s); "
                "20% off brings 720p to $3.76/1M tok. Upstream promo prices are NOT available via HopBase or HiAPI."
            ),
            "source_url": "https://docs.byteplus.com/en/docs/modelark/model-pricing",
            "promo_url": None,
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
            "promo": {
                "label": "20% off (Seedance 2.6 Flash Launch)",
                "rate_display": "$0.07256/s",
                "rate_per_s_usd": hiapi_flash_promo_rate,
                "cost_5s_usd": round(hiapi_flash_promo_rate * 5, 6),
                "cost_15s_usd": round(hiapi_flash_promo_rate * 15, 6),
                "cost_5s_display": "$0.3628",
                "cost_15s_display": "$1.0884",
                "expires_at_utc": SEEDANCE_2_6_FLASH_PROMO_EXPIRES_UTC,
                "starts_at_utc": "2026-12-24T15:37:21Z",
                "expiry_display": "Expires 2026-12-31T15:37:21Z (2026-12-31 23:37:21 BJT / UTC+8)",
                "window_text": (
                    "2026-12-24T15:37:21Z to 2026-12-31T15:37:21Z (<time> tags 2026-12-24T15:37:21.000Z / "
                    "2026-12-31T15:37:21.000Z; promo page range text 'Dec 24, 2026 - Dec 31, 2026'). "
                    "Beijing cutoff: 2026-12-31 23:37:21 (UTC+8)."
                ),
                "scope_note": "Covers all 3 HiAPI Seedance 2.6 Flash routes (t2v / i2v / r2v) at 20% off; separate from the standard 2.6 promo.",
            },
            "other_tiers": (
                "List 480p $0.0577/s, 1080p $0.1962/s; 20% off 480p $0.04616/s, 1080p $0.15696/s. "
                "r2v with reference video URLs list $0.0352/$0.059/$0.117 (20% off $0.02816/$0.0472/$0.0936). "
                "models.json pricing.from ($0.0577 t2v/i2v, $0.0352 r2v) is the starting tier, not 720p."
            ),
            "notes": (
                "NEW vs 2026-12-24 baseline: all 3 Flash routes moved from coming_soon to online (native 1080p, 4–30s; "
                "-1 auto duration at 720p only; changelog 2026-12-24T15:34:42Z). Even list $0.0907/s is 10.64% below Replicate "
                "Flash $0.1015/s; with 20% off, $0.07256/s is 28.51% below Replicate list (5s saves $0.1447, 15s saves $0.4341); "
                "1080p promo $0.15696/s is 23.10% below Replicate 1080p $0.2041/s."
            ),
            "source_url": "https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video",
            "promo_url": "https://hiapi.ai/en/promotions/seedance-2-6-flash-launch",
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
            "promo": None,
            "other_tiers": "N/A",
            "notes": (
                "GET https://openrouter.ai/api/v1/models returned 489 models on 2026-12-25; case-insensitive search of id and name "
                "for 'seedance' matched 0. Neither Seedance 2.6 nor 2.6 Flash is listed on OpenRouter."
            ),
            "source_url": "https://openrouter.ai/api/v1/models",
            "promo_url": None,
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
        "seedance_2_6_effective_lowest_note": (
            "For standard Seedance 2.6, even counting limited-time promos as current out-of-pocket price, the lowest 5s 720p price "
            "is still Replicate's $1.2635 list (HiAPI promo $1.444 is higher)."
        ),
        "seedance_2_6_flash_list_range_per_s_display": "$0.0907–$0.10152/s (720p equivalent)",
        "seedance_2_6_flash_list_range_5s_display": "${:.4f} – ${:.4f}".format(flash_min_5s, flash_max_5s),
        "seedance_2_6_flash_list_range_15s_display": "${:.4f} – ${:.4f}".format(flash_min_15s, flash_max_15s),
        "hiapi_list_markup_over_replicate_pct": hiapi_list_markup_pct,
        "hiapi_promo_markup_over_replicate_pct": hiapi_promo_markup_pct,
        "hiapi_flash_list_diff_vs_replicate_pct": hiapi_flash_list_diff_pct,
        "hiapi_flash_promo_diff_vs_replicate_pct": hiapi_flash_promo_diff_pct,
        "key_takeaways": [
            "Standard Seedance 2.6: HiAPI 20% off ($0.361/s -> $0.2888/s) is still 14.29% pricier than Replicate list ($0.2527/s); expires 2026-12-26T04:13:24Z (2026-12-26 12:13 BJT).",
            "HiAPI Seedance 2.6 Flash is NEWLY online (was coming_soon on 12/24): 720p list $0.0907/s is already 10.64% below Replicate Flash $0.1015/s, and its separate 20% off promo ($0.07256/s) is 28.51% below Replicate until 2026-12-31T15:37:21Z (2026-12-31 23:37 BJT).",
            "HopBase serves Seedance 2.0 / 2.5 only (0 Seedance 2.6 IDs); OpenRouter has 0 Seedance models (0 of 489); BytePlus upstream promos are not available on HopBase or HiAPI.",
        ],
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
            "scenario": "720p (1280x720, 16:9), 24 fps, no video reference input (non_video_in / t2v), USD list prices before group multipliers; promos listed separately.",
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
            "url": SEEDANCE_2_6_PARTNER_URL,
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
            "https://hiapi.ai/en/promotions/seedance-2-6-launch",
            "https://hiapi.ai/en/promotions/seedance-2-6-flash-launch",
            "https://hiapi.ai/en/models/seedance-2.6-text-to-video",
            "https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video",
            "https://hiapi.ai/docs/models.json",
            "https://docs.byteplus.com/en/docs/modelark/model-pricing",
            "https://openrouter.ai/api/v1/models",
        ],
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
                    "default_tier": pick_default_tier(rates),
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
            "price_formula": "list_price × group_multiplier (calculator displays list_price at group_multiplier = 1.0; actual group discount is shown in the signed-in Model Plaza)",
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
        "model_count": len(models),
        "models": models,
        "seedance_2_6_market_benchmark": build_seedance_2_6_benchmark(raw_payload, fetched_date),
    }


def format_usd_rate(val, unit):
    if unit == "token":
        return "${:.3f}/1M tok".format(val).rstrip("0").rstrip(".") if val % 1 else "${:.2f}/1M tok".format(val)
    return "${:.4f}/s".format(val)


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
                "No. In the December 2026 live catalog, kling-v4 and kling-v4-flash list identical USD per-second rates for "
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
            "expecting to call 2.6 on HopBase. For Seedance 2.6 today, Replicate lists $0.2527/s for 720p no-video-in ($1.2635 per 5s) "
            "and $0.1015/s for 2.6 Flash ($0.5075 per 5s)."
        ).format(d=avail["checked_at"], fam=avail["seedance_family_model_count"])
    hiapi_a = (
        "For standard Seedance 2.6, No: HiAPI's 20% off promo lowers 720p from $0.361/s list to $0.2888/s (5s $1.805 to $1.444, "
        "15s $5.415 to $4.332), which is still 14.29% more expensive than Replicate's $0.2527/s list price ($1.2635 per 5s). "
        "It expires at 2026-12-26T04:13:24Z (2026-12-26 12:13:24 Beijing time, UTC+8). However, HiAPI Seedance 2.6 Flash is now "
        "online (it was coming_soon on 12/24) with its own separate 20% off promo: 720p drops from $0.0907/s list to $0.07256/s, "
        "which is 28.51% cheaper than Replicate Flash's $0.1015/s list, ending 2026-12-31T15:37:21Z."
    )
    base.append({"q": "Does HopBase have Seedance 2.6 or Seedance 2.6 Flash?", "a": hopbase_a})
    base.append({"q": "Is HiAPI's 20% off Seedance 2.6 promo cheaper than Replicate, and when does it end?", "a": hiapi_a})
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


def render_seedance26_html(catalog):
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    basis = bench["basis"]
    cta = bench["partner_cta"]
    e = html.escape

    verified_d = bench["competitor_prices_verified_at"]
    out = []
    out.append('      <h2 class="section-title">')
    out.append(
        "        <span>Seedance 2.6 &amp; 2.6 Flash API Pricing — Verified {}</span>".format(
            e(verified_d)
        )
    )
    out.append('        <span class="badge badge-live">Replicate · HiAPI · BytePlus</span>')
    out.append("      </h2>")
    out.append(
        '      <p class="control-hint" style="margin:0 0 12px;"><strong>HopBase currently serves Seedance 2.0/2.5; Seedance 2.6 market benchmark shown for comparison</strong>. '
        "Competitor rows below are external offers, never HopBase model IDs.</p>"
    )

    out.append('      <div class="disclosure" style="border-color:rgba(251,191,36,0.45);background:rgba(251,191,36,0.08);margin-bottom:14px;">')
    out.append(
        '        <p style="margin:0 0 6px;"><strong style="color:var(--amber);">HopBase availability (live API checked {}): {}</strong></p>'.format(
            e(avail["checked_at"]), e(avail["note"])
        )
    )
    if not avail["listed_on_hopbase"]:
        out.append(
            '        <p style="margin:0;">On HopBase today you can run <strong>Seedance 2.5, Seedance 2.5 Flash, and Seedance 2.0</strong> '
            '(plus `-sr` AI upscaling); if you need <strong>Seedance 2.6 or 2.6 Flash right now</strong>, use the external providers in the '
            'table below. Also note OpenRouter has <strong>0 Seedance models</strong> across its 489 listed models (checked {}).</p>'.format(
                e(verified_d)
            )
        )
    else:
        out.append(
            '        <p style="margin:0;">HopBase now returns Seedance 2.6 ID(s): <code>{}</code> — confirm your API key group includes them '
            'and reconcile <code>usage.cost_usd</code> on a small paid test. OpenRouter had <strong>0 Seedance models</strong> on {}.</p>'.format(
                e(", ".join(avail["model_ids"])), e(verified_d)
            )
        )
    out.append("      </div>")

    out.append('      <div class="disclosure" style="margin-bottom:14px;">')
    out.append(
        '        <p style="margin:0 0 6px;"><strong>HiAPI 20% OFF window (standard Seedance 2.6):</strong> Seedance 2.6 promo ends '
        '<code>2026-12-26T04:13:24Z</code> (<strong>2026-12-26 12:13:24 Beijing time / UTC+8</strong>; <code>&lt;time&gt;</code> tag '
        '<code>2026-12-26T04:13:24.000Z</code>, range text <code>Dec 19, 2026 - Dec 26, 2026</code>). Window: '
        '<code>2026-12-19T04:13:24Z</code> → <code>2026-12-26T04:13:24Z</code>.</p>'
    )
    out.append(
        '        <p style="margin:0;">HiAPI 20% off cuts its own list from <code>$0.361/s</code> to <code>$0.2888/s</code> '
        '(5s <code>$1.805</code> → <code>$1.444</code>), but that discounted rate is <strong>still 14.29% more expensive than '
        "Replicate's $0.2527/s list</strong> (5s $1.2635). Re-checked {}: covers standard 2.6 text/image/reference-to-video only. ".format(
            e(verified_d)
        )
        + '<a href="https://hiapi.ai/en/promotions/seedance-2-6-launch" target="_blank" rel="noopener">HiAPI 2.6 promo page</a>.</p>'
    )
    out.append("      </div>")

    out.append('      <div class="disclosure" style="border-color:rgba(52,211,153,0.45);background:rgba(52,211,153,0.08);margin-bottom:14px;">')
    out.append(
        '        <p style="margin:0 0 6px;"><strong style="color:var(--green,#34d399);">NEW on {}: HiAPI Seedance 2.6 Flash is now <code>online</code> (was <code>coming_soon</code> on 12/24) with its own 20% OFF promo.</strong> '
        'All 3 Flash routes (t2v / i2v / r2v) support native 1080p and 4–30s; Flash promo ends '
        '<code>2026-12-31T15:37:21Z</code> (<strong>2026-12-31 23:37:21 Beijing time / UTC+8</strong>; window <code>2026-12-24T15:37:21Z</code> → <code>2026-12-31T15:37:21Z</code>).</p>'.format(
            e(verified_d)
        )
    )
    out.append(
        '        <p style="margin:0;">Unlike standard 2.6, HiAPI Flash is <strong>cheaper than Replicate</strong>: 720p list <code>$0.0907/s</code> is already '
        '<strong>10.64% below</strong> Replicate\'s <code>$0.1015/s</code>, and 20% off brings it to <code>$0.07256/s</code> (5s <code>$0.3628</code> vs <code>$0.5075</code>, '
        '15s <code>$1.0884</code> vs <code>$1.5225</code>) — <strong>28.51% below Replicate list</strong>. 1080p promo <code>$0.15696/s</code> is <strong>23.10% below</strong> '
        'Replicate 1080p <code>$0.2041/s</code>. Note <code>pricing.from</code> (<code>$0.0577</code>) is the 480p starting rate, not 720p. '
        '<a href="https://hiapi.ai/en/promotions/seedance-2-6-flash-launch" target="_blank" rel="noopener">HiAPI Flash promo terms</a>.</p>'
    )
    out.append("      </div>")

    out.append('      <div class="table-wrap" style="margin-bottom:12px;">')
    out.append("        <table>")
    out.append(
        "          <thead><tr>"
        "<th>Provider / Series</th><th>Model ID(s)</th><th>Status</th>"
        "<th>720p No-Video-In List Rate</th><th>5s List</th><th>15s List</th>"
        "<th>Promo &amp; Discounted Price</th><th>Details &amp; Source</th>"
        "</tr></thead>"
    )
    out.append("          <tbody>")
    for o in bench["offers"]:
        mids = "<br>".join("<code>{}</code>".format(e(m)) for m in o["model_ids"]) or "<code>N/A</code>"
        if o["status"] == "online":
            status_html = '<span class="unit-pill unit-second">online</span>'
        elif o["status"] == "coming_soon":
            status_html = '<span class="unit-pill unit-token">coming_soon</span>'
        else:
            status_html = '<span class="badge">not listed</span>'
        if o["role"] == "upstream_anchor":
            status_html += '<div class="model-sub">Upstream official anchor (not a reseller)</div>'

        if o["promo"]:
            p = o["promo"]
            promo_html = (
                "<strong>{}</strong>: <code>{}</code><br>5s <code>{}</code> · 15s <code>{}</code>"
                '<div class="model-sub">{}</div><div class="model-sub">{}</div>'
            ).format(
                e(p["label"]),
                e(p["rate_display"]),
                e(p["cost_5s_display"]),
                e(p["cost_15s_display"]),
                e(p["expiry_display"]),
                e(p["scope_note"]),
            )
            if p.get("expires_at_utc"):
                promo_html = promo_html.replace(
                    e(p["expires_at_utc"]), "<code>{}</code>".format(e(p["expires_at_utc"])), 1
                )
        else:
            promo_html = "None (list price)"

        source_links = '<a href="{}" target="_blank" rel="noopener">Source</a>'.format(e(o["source_url"], quote=True))
        if o.get("promo_url"):
            source_links += ' · <a href="{}" target="_blank" rel="noopener">Promo terms</a>'.format(
                e(o["promo_url"], quote=True)
            )

        out.append('            <tr data-benchmark-id="{}">'.format(e(o["id"], quote=True)))
        out.append("              <td><strong>{}</strong><div class=\"model-sub\">{}</div></td>".format(e(o["provider"]), e(o["series"])))
        out.append("              <td>{}</td>".format(mids))
        out.append("              <td>{}</td>".format(status_html))
        out.append("              <td><code>{}</code></td>".format(e(o["list_rate_display"])))
        out.append("              <td><code>{}</code></td>".format(e(o["list_5s_display"])))
        out.append("              <td><code>{}</code></td>".format(e(o["list_15s_display"])))
        out.append("              <td class=\"rates-cell\">{}</td>".format(promo_html))
        out.append(
            "              <td><div class=\"model-sub\">{}</div><div class=\"model-sub\" style=\"margin-top:4px;\">{}</div>{}</td>".format(
                e(o["other_tiers"]), e(o["notes"]), source_links
            )
        )
        out.append("            </tr>")
    out.append("          </tbody>")
    out.append("        </table>")
    out.append("      </div>")

    out.append('      <p class="control-hint" style="margin-bottom:14px;">')
    out.append(
        "        <strong>Comparable 5s / 15s basis:</strong> BytePlus official formula "
        "<code>tokens = (input_video_s + output_s) × W × H × fps ÷ 1024</code>. With no input video at "
        "<code>1280×720</code> and <code>24 fps</code>: <code>1280×720×24/1024 = 21,600 tokens/s</code> → "
        "<strong>5s = 108,000 tokens</strong>, <strong>15s = 324,000 tokens</strong>. "
        "Cross-checked: <code>108,000 × $11.70/1M = $1.2636</code> (BytePlus official 5s example $1.264) and "
        "<code>$0.25272/s</code> (Replicate publishes $0.2527/s); Flash <code>$4.70/1M</code> → <code>$0.5076</code> "
        "(official example $0.508). List prices exclude account-specific group multipliers. Note: Replicate's main "
        "calculator cards above use HopBase's ~309k/15s 480p/720p benchmark for HopBase models; this external table uses "
        "the exact 21,600 tok/s 2.6 benchmark so per-token and per-second quotes reconcile to the cent."
    )
    out.append("      </p>")

    alts = bench["hopbase_currently_available_alternatives"]
    if alts:
        out.append("      <h3 style=\"margin:14px 0 8px;font-size:0.98rem;\">What HopBase <em>does</em> sell today: Seedance 2.5 / 2.0 (not 2.6)</h3>")
        out.append('      <div class="table-wrap" style="margin-bottom:14px;">')
        out.append("        <table>")
        out.append(
            "          <thead><tr><th>HopBase Model ID</th><th>720p No-Ref Official Rate</th>"
            "<th>5s @ 108,000 tok</th><th>15s @ 324,000 tok</th><th>Calculator</th></tr></thead>"
        )
        out.append("          <tbody>")
        for a in alts:
            deep = "?models={}&tiers=720p_no_ref&sec=5&clips=100".format(a["id"])
            out.append(
                '            <tr><td><code>{}</code></td><td><code>{}</code> (720p_no_ref)</td>'
                "<td><code>{}</code></td><td><code>{}</code></td>"
                '<td><a href="{}">Load at 5s ↑</a></td></tr>'.format(
                    e(a["id"]), e(a["rate_display"]), e(a["cost_5s_display"]), e(a["cost_15s_display"]), e(deep, quote=True)
                )
            )
        out.append("          </tbody>")
        out.append("        </table>")
        out.append("      </div>")
        out.append(
            '      <p style="margin:0 0 14px;"><a class="btn btn-primary" '
            'href="?models=dreamina-seedance-2-5-260628,dreamina-seedance-2-5-flash-261115,dreamina-seedance-2-0-260128,kling-v4'
            '&amp;tiers=720p_no_ref,720p_no_ref,720p_no_ref,720p_silent_noref&amp;sec=5&amp;clips=100">'
            "Compare HopBase Seedance 2.5 / 2.5 Flash / 2.0 + Kling 4.0 at 5s ↑</a></p>"
        )

    out.append('      <div class="disclosure" style="margin-bottom:0;">')
    out.append(
        '        <p style="margin:0 0 8px;"><a class="btn btn-primary" href="{}" target="_blank" rel="sponsored noopener">{} ↗</a></p>'.format(
            e(cta["url"], quote=True), e(cta["label"])
        )
    )
    out.append('        <p style="margin:0 0 8px;font-size:0.85rem;">On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.</p>')
    hopbase_26_status_txt = (
        "Seedance 2.6 IDs are now listed on HopBase (check group access first)."
        if avail["listed_on_hopbase"]
        else "HopBase has no Seedance 2.6 / 2.6 Flash right now (only 2.5 / 2.5 Flash / 2.0)."
    )
    out.append(
        '        <p style="margin:0 0 8px;"><strong>Before you top up:</strong> {} Minimum top-up: <strong>{}</strong> — in a Dec 23, 2026 card checkout preview, '
        "$10 credit showed a $0.67 card fee ($10.67 charged total). Amounts and other payment methods vary by account; "
        'sign in to your console via the button above to check the live top-up page before paying.</p>'.format(
            e(hopbase_26_status_txt), e(TOP_UP_SHORT)
        )
    )
    out.append(
        '        <p style="margin:0;"><strong>Partner disclosure:</strong> {}</p>'.format(e(cta["disclosure"]))
    )
    out.append("      </div>")
    return "\n".join(out)


def render_seedance26_ja_html(catalog):
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    cta = bench["partner_cta"]
    verified_d = bench["competitor_prices_verified_at"]
    e = html.escape

    out = []
    out.append('  <section class="card" id="seedance26" aria-labelledby="seedance26-heading">')
    out.append('    <h2 id="seedance26-heading">5.5 Seedance 2.6 / 2.6 Flash 料金相場（{} 実測）</h2>'.format(e(verified_d)))
    out.append('    <div class="callout {}">'.format("info" if avail["listed_on_hopbase"] else "warn"))
    if not avail["listed_on_hopbase"]:
        out.append(
            "      <p><strong>重要：HopBase で Seedance 2.6 / 2.6 Flash はまだ販売されていません（0 件）。</strong>"
            "{} 時点の公開 pricing API では、Seedance 系は 2.0 / 2.5（および SR 超分）のみ計 {} ID、2.6 系は <strong>0 ID</strong> です。"
            "<strong>2.6 が使えると思って HopBase にチャージしないでください。</strong>HopBase で今すぐ使えるのは Seedance 2.5 / 2.5 Flash / 2.0 です。</p>".format(
                e(avail["checked_at"]), e(str(avail["seedance_family_model_count"]))
            )
        )
    else:
        out.append(
            "      <p><strong>HopBase に 2.6 系 ID が追加されました：</strong>{} 時点の公開 pricing API で <code>{}</code> が確認されています。"
            "ご利用のキーのグループに含まれるか <code>GET /v1/models</code> で確認し、少額テストで <code>usage.cost_usd</code> を照合してからご利用ください。</p>".format(
                e(avail["checked_at"]), e(", ".join(avail["model_ids"]))
            )
        )
    out.append("    </div>")
    out.append(
        "    <p>{} に各社公開ページ・公開 JSON を <code>curl</code> で実測した <strong>720p・動画参照なし（no video input）・公式リスト価格（USD）</strong>の比較です。"
        "換算基準：BytePlus 公式式より <code>1280×720×24fps÷1024 = 21,600 tokens/s</code>（5 秒 = 108,000 tokens、15 秒 = 324,000 tokens）。</p>".format(
            e(verified_d)
        )
    )
    out.append('    <div class="table-scroll">')
    out.append("      <table>")
    out.append(
        "        <thead><tr><th>提供元 / シリーズ</th><th>モデル ID</th><th>状態</th>"
        "<th>720p リスト単価</th><th>5 秒リスト</th><th>15 秒リスト</th><th>割引・備考</th></tr></thead>"
    )
    out.append("        <tbody>")
    for o in bench["offers"]:
        mids = "<br>".join("<code>{}</code>".format(e(m)) for m in o["model_ids"]) or "<code>N/A</code>"
        status_ja = {"online": "online（提供中）", "coming_soon": "coming_soon（未公開・価格なし）", "not_listed": "未掲載"}[o["status"]]
        if o["promo"]:
            p = o["promo"]
            promo_ja = "<strong>{}</strong>：{}（5秒 {} / 15秒 {}）<br>{}".format(
                e(p["label"]), e(p["rate_display"]), e(p["cost_5s_display"]), e(p["cost_15s_display"]), e(p["expiry_display"])
            )
        else:
            promo_ja = "公開割引なし"
        note_short = {
            "replicate-seedance-2-6": "1080p なし（720p / 4K のみ）。video_in は 720p $1.0584/s。",
            "hiapi-seedance-2-6": "リストは Replicate より +42.86% 高く、20% off 後も +14.29% 高い（12/26 12:13 BJT 終了）。",
            "byteplus-seedance-2-6": "upstream 公式トークン建て基準値（再販ゲートウェイではない）。5 秒公式例 $1.264。",
            "replicate-seedance-2-6-flash": "720p / 1080p（4K なし）。1080p は $0.2041/s。",
            "byteplus-seedance-2-6-flash": "upstream のみ 20% off（HiAPI・HopBase の価格ではない）。5 秒公式例 $0.508。",
            "hiapi-seedance-2-6-flash": "NEW: 3 ルート全て online・ネイティブ 1080p 対応。独自 20% off で 720p $0.07256/s（Replicate $0.1015/s より 28.51% 安い）。",
            "openrouter-seedance-2-6": "全 489 モデル中 Seedance は 0 件（2.6 / 2.6 Flash とも未掲載）。",
        }[o["id"]]
        src = '<br><a href="{}" target="_blank" rel="noopener">出典リンク</a>'.format(e(o["source_url"], quote=True))
        out.append(
            "          <tr><td><strong>{}</strong><br>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td style=\"white-space:normal;\">{}{}</td></tr>".format(
                e(o["provider_ja"]), e(o["series"]), mids, e(status_ja), e(o["list_rate_display"]),
                e(o["list_5s_display"]), e(o["list_15s_display"]), promo_ja + "<br>" + e(note_short), src
            )
        )
    out.append("        </tbody>")
    out.append("      </table>")
    out.append("    </div>")
    out.append('    <div class="callout info">')
    out.append(
        "      <p><strong>標準 Seedance 2.6 の HiAPI 20% off 期限：</strong><code>2026-12-26T04:13:24Z</code> まで"
        "（<strong>北京時間 2026-12-26 12:13:24 / 日本時間 12/26 13:13:24 JST</strong>）。"
        "折後 720p は <code>$0.2888/s</code>（5 秒 $1.444）ですが、Replicate リスト <code>$0.2527/s</code>（5 秒 $1.2635）よりまだ <strong>14.29% 高い</strong>点に注意してください。</p>"
        "<p><strong>2.6 Flash は別プロモ（NEW・提供開始済み）：</strong>720p リスト <code>$0.0907/s</code>（Replicate <code>$0.1015/s</code> より 10.64% 安い）が 20% off で <code>$0.07256/s</code>（Replicate より <strong>28.51% 安い</strong>）。"
        "期限は <code>2026-12-31T15:37:21Z</code>（<strong>北京時間 12/31 23:37:21 / 日本時間 2027-01-01 00:37:21 JST</strong>）までです。</p>"
    )
    out.append("    </div>")
    out.append("    <p>")
    out.append(
        '      <a class="cta-btn" href="{}" target="_blank" rel="sponsored noopener">{} ↗</a>'.format(
            e(cta["url"], quote=True), e("HopBase コンソールを開く（2.6 ID 確認済み・グループ要確認）" if avail["listed_on_hopbase"] else "HopBase コンソールを開く（利用可能は Seedance 2.5 / 2.0、2.6 は未提供）")
        )
    )
    out.append("    </p>")
    out.append('    <p class="note">「Create account」でメールアドレスと6桁の確認コードを入力します。利用規約を読み、同意する場合はチェックを入れて「Next」を選びます。</p>')
    out.append(
        "    <p class=\"note\"><strong>最低チャージ額と手数料：</strong>生成料金とは別に、残高が不足する場合のカード自己入金は "
        "<strong>{short}</strong>（10 ドル残高に対し手数料 0.67 ドルで 10.67 ドル請求、2026-12-23 カード決済プレビュー時点）と表示されました。"
        "金額はアカウントや支払い方法により異なります。生成見積もりだけで最低入金額・手数料が不要になるわけではありません。</p>".format(short=e(TOP_UP_SHORT))
    )
    out.append('    <div class="disclosure">')
    out.append(
        "      <strong>紹介リンク・利益関係の開示：</strong>上のボタンはパートナー紹介リンク（<code>inv=d8cb8ays</code>）です。"
        "ご利用者の料金は変わりませんが、運営者に紹介報酬が支払われる場合があります。紹介コードなしのリンクはページ下部の開示欄をご覧ください。"
        "公式料金ページ: "
        '<a href="https://hop-base.com/pricing" rel="noopener">https://hop-base.com/pricing</a>。'
    )
    out.append("    </div>")
    out.append("  </section>")
    return "\n".join(out)


def build_offer_range_strings(bench):
    s = bench["summary"]
    return s


def render_seedance26_markdown(catalog, compact=False):
    bench = catalog["seedance_2_6_market_benchmark"]
    avail = bench["hopbase_availability"]
    summary = bench["summary"]
    cta = bench["partner_cta"]
    lines = []
    json_link = "https://detongz.github.io/video-api-cost-calculator/data/video-pricing.json" if compact else "data/video-pricing.json"

    lines.append("## Seedance 2.6 & 2.6 Flash API Pricing — Verified Market Benchmark ({})".format(bench["competitor_prices_verified_at"]))
    lines.append("")
    lines.append(
        "> **HopBase availability (re-checked via `GET https://api.hop-base.com/api/v1/models/pricing` on {d}): "
        "0 Seedance 2.6 / 2.6 Flash model IDs.** HopBase currently sells **Seedance 2.0, 2.5, and 2.5 Flash** only "
        "({fam} Seedance IDs including 2 SR upscalers; {tot} unique model IDs overall). **Do NOT top up on HopBase expecting "
        "to call Seedance 2.6** — for 2.6 today use Replicate or HiAPI below. `seedance_2_6_market_benchmark` in "
        "[`data/video-pricing.json`]({jl}) stores this benchmark separately from `models` so neither the "
        "calculator nor the CLI ever emits a 2.6 call against HopBase.".format(
            d=avail["checked_at"], fam=avail["seedance_family_model_count"], tot=avail["unique_model_ids_total"], jl=json_link
        )
    )
    if avail["listed_on_hopbase"]:
        lines[-1] = (
            "> **HopBase availability update ({d}):** HopBase pricing API now returns {n} Seedance 2.6-related ID(s): "
            "`{ids}`. Confirm group access and reconcile `usage.cost_usd` on a small paid test before relying on them."
        ).format(d=avail["checked_at"], n=avail["model_count"], ids="`, `".join(avail["model_ids"]))

    lines.append("")
    lines.append(
        "**Comparable basis (5s / 15s, 720p, no video reference input):** BytePlus official formula "
        "`tokens = (input_video_s + output_s) × W × H × fps ÷ 1024` with `1280×720` at `24 fps` gives "
        "**21,600 tokens/s** (`5s = 108,000` tokens, `15s = 324,000` tokens). Cross-checked against BytePlus official "
        "5s examples (`$1.264` for 2.6, `$0.508` for 2.6 Flash) and Replicate published per-second prices. All figures are "
        "official USD list prices before group multipliers; limited-time promos are shown in their own column."
    )
    lines.append("")
    lines.append("| Provider / Series | Model ID(s) | Status | 720p No-Video-In List Rate | 5s List | 15s List | Promo & Discounted Price | Notes & Source |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for o in bench["offers"]:
        mids = "<br>".join("`" + m + "`" for m in o["model_ids"]) or "N/A"
        status = o["status"] + (" *(upstream anchor)*" if o["role"] == "upstream_anchor" else "")
        if o["promo"]:
            p = o["promo"]
            promo_cell = "**{}**: `{}` (5s `{}`, 15s `{}`) — {}".format(
                p["label"], p["rate_display"], p["cost_5s_display"], p["cost_15s_display"], p["expiry_display"]
            )
        else:
            promo_cell = "None"
        src = "[Source]({})".format(o["source_url"])
        if o.get("promo_url"):
            src += " · [Promo terms]({})".format(o["promo_url"])
        short_note = o["other_tiers"] if compact else "{} {}".format(o["other_tiers"], o["notes"])
        lines.append(
            "| {} ({}) | {} | {} | `{}` | {} | {} | {} | {} {} |".format(
                o["provider"], o["series"], mids, status, o["list_rate_display"],
                o["list_5s_display"], o["list_15s_display"], promo_cell, short_note, src
            )
        )

    lines.append("")
    lines.append("### HiAPI 20% Off Windows vs. Replicate (2026-12-25 Promo Check)")
    lines.append("")
    lines.append("- **Standard 2.6 exact expiry:** `{}` = **2026-12-26 12:13:24 Beijing time (UTC+8)** (HiAPI `<time>` tag `2026-12-26T04:13:24.000Z`; range text `Dec 19, 2026 - Dec 26, 2026`; window `2026-12-19T04:13:24Z` to `2026-12-26T04:13:24Z`).".format(SEEDANCE_2_6_PROMO_EXPIRES_UTC))
    lines.append("- **Standard 2.6 list price:** HiAPI 720p `$0.361/s` (5s `$1.805`, 15s `$5.415`) is **+42.86%** above Replicate `non_video_in` `$0.2527/s` (5s `$1.2635`, 15s `$3.7905`).")
    lines.append("- **Standard 2.6 20% off price:** HiAPI 720p `$0.2888/s` (5s `$1.444`, 15s `$4.332`) is **still +14.29% above Replicate list** (`+$0.1805`/5s, `+$0.5415`/15s).")
    lines.append("- **2.6 competitor list-price range (excl. promos):** **`$0.2527–$0.361/s`**, **5s `$1.2635–$1.805`**, **15s `$3.7905–$5.415`**. Including standard promos, the lowest 5s 2.6 price is still Replicate's `$1.2635` (HiAPI standard promo `$1.444` is higher).")
    lines.append("- **Scope & billing gotchas:** Standard 2.6 promo covers `seedance-2.6` text/image/reference-to-video only. Standard `reference-to-video` bills `output duration + total reference video duration` (capped at 30s); Replicate 2.6 has **no 1080p tier** (`720p` or `4k` only, unlike HiAPI/BytePlus).")
    lines.append("- **NEW — 2.6 Flash on HiAPI (was `coming_soon` on 12/24, now `online`):** All 3 HiAPI Flash routes are live with native 1080p and 4–30s, under a **separate 20% off launch promo** ending **`2026-12-31T15:37:21Z`** (**2026-12-31 23:37:21 BJT**, `<time>` `2026-12-31T15:37:21.000Z`).")
    lines.append("- **2.6 Flash price war flip:** Replicate `bytedance/seedance-2.6-flash` is **`$0.1015/s`** at 720p `non_video_in` (5s **`$0.5075`**, 15s **`$1.5225`**, no public discount; 1080p `$0.2041/s`). HiAPI Flash 720p **list `$0.0907/s`** is already **10.64% cheaper** than Replicate, and **20% off `$0.07256/s`** (5s **`$0.3628`**, 15s **`$1.0884`**) is **28.51% cheaper** (1080p promo `$0.15696/s` is **23.10% cheaper** than Replicate 1080p). Caution: `models.json` `pricing.from` (`$0.0577` t2v/i2v, `$0.0352` r2v) is the starting tier, **not 720p**.")
    lines.append("- **OpenRouter:** **0 Seedance models** (0 of 489 on 2026-12-25).")

    lines.append("")
    lines.append("### Existing HopBase Seedance 2.5 / 2.0 Models (same 1280x720 token basis)")
    lines.append("")
    lines.append("Same `1280×720 @ 24fps` (`21,600 tok/s`) conversion, official USD list price (`720p_no_ref`, before group multiplier):")
    lines.append("")
    lines.append("| HopBase Model ID | 720p No-Ref Rate ($/1M tok) | 5s (108,000 tok) | 15s (324,000 tok) |")
    lines.append("| --- | --- | --- | --- |")
    for a in bench["hopbase_currently_available_alternatives"]:
        lines.append("| `{}` | {} | {} | {} |".format(a["id"], a["rate_display"], a["cost_5s_display"], a["cost_15s_display"]))

    lines.append("")
    lines.append("- **CLI check (market benchmark, never sent to HopBase):** `python3 video_cost.py --market-seedance26` (add `--json` for machine-readable output).")
    md_cta_note = ("IDs currently in pricing API: `" + "`, `".join(avail["model_ids"]) + "` — verify group access before use.") if avail["listed_on_hopbase"] else "use for Seedance 2.5 / 2.0 or other listed HopBase models; **2.6 is not on HopBase yet**."
    lines.append("- **Primary campaign CTA (partner referral link, disclosed):** [{}]({}) — {}".format(cta["label"], cta["url"], md_cta_note))
    lines.append("- On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.")
    lines.append("- [Backup registration link without campaign tags](https://api.hop-base.com/login?tab=register&inv=d8cb8ays)")
    lines.append("- **Top-up vs. generation cost — minimum deposit {}:** {}".format(TOP_UP_SHORT, cta["top_up_detail"]))
    lines.append("- **Partner disclosure:** {}".format(cta["disclosure"]))
    lines.append("- **Quickstart (Japanese):** [日本語クイックスタート](https://detongz.github.io/video-api-cost-calculator/ja/#seedance26) · **Raw JSON benchmark:** [`seedance_2_6_market_benchmark` in `video-pricing.json`](" + json_link + ")")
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
        "<title>AI Video API Cost Calculator | Seedance &amp; Kling Retakes</title>",
        content,
        "title",
    )
    content = _sub_count(
        r'<meta name="description" content="[^"]*">',
        '<meta name="description" content="Compare {} HopBase video API prices (Kling 4.5, Seedance 2.5), Nano Banana 3 $0.0336 batch calc &amp; DeepSeek UTC+8 clock, plus Seedance 2.6 market prices.">'.format(n),
        content,
        "meta description",
    )
    content = _sub_count(
        r'<meta property="og:title" content="[^"]*">',
        '<meta property="og:title" content="Video API Costs | How Many Retakes Fit Your Budget?">',
        content,
        "og:title",
    )
    content = _sub_count(
        r'<meta property="og:description" content="[^"]*">',
        '<meta property="og:description" content="Official USD list prices for {} HopBase video APIs (Kling 4.5, Seedance 2.5 — no Seedance 2.6 or Veo on HopBase), Nano Banana 3 batch rates from $0.0336, DeepSeek UTC+8 peak/off-peak clock, and {} Seedance 2.6 market prices.">'.format(n, SEEDANCE_2_6_COMPETITOR_VERIFIED_AT),
        content,
        "og:description",
    )
    content = _sub_count(
        r'"description": "Interactive cost calculator comparing official USD list prices[^"]*"',
        '"description": "Interactive cost calculator comparing official USD list prices across {} HopBase AI video APIs (Kling 4.5 Preview, Seedance 2.5/2.0 — no Seedance 2.6 or Veo on HopBase, Wan 3.0, Hailuo H3), Nano Banana 3 batch calculator ($0.0336 1K / $0.0504 2K / $0.1134 4K), DeepSeek V4.1 Flash real-time UTC+8 peak/off-peak clock, plus a static Seedance 2.6 market benchmark section."'.format(n),
        content,
        "WebApplication JSON-LD description",
    )

    content = _sub_count(r'id="snapshot-badge">[^<]*</span>', 'id="snapshot-badge">● Verified {} · {} Video Models</span>'.format(fetched, n), content, "snapshot badge")
    if 'href="#seedance-2-6-market"' not in content:
        content = _sub_count(r'<a href="#calculator">Calculator</a>', '<a href="#calculator">Calculator</a>\n        <a href="#seedance-2-6-market">Seedance 2.6 Prices</a>', content, "nav seedance26 link")
    content = _sub_count(r'<a href="#catalog">\d+-Model Catalog</a>', '<a href="#catalog">{}-Model Catalog</a>'.format(n), content, "nav catalog count")
    content = _sub_count(
        r'(<a class="btn-cta-sm" )href="[^"]*"([^>]*>)[^<]*</a>',
        r'\1href="{}"\2{}</a>'.format(SEEDANCE_2_6_PARTNER_URL, "Try HopBase · referral link ↗"),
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
        r"## December 2026 (?:Key|HopBase) Official USD List Rates \(Verified \d{4}-\d{2}-\d{2}\)",
        "## December 2026 HopBase Official USD List Rates (Verified {})".format(fetched),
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
        "Prices in `models` are strictly unmodified official USD list prices from `https://api.hop-base.com/api/v1/models/pricing` (charged cost follows list_price × group_multiplier). Seedance 2.6 / 2.6 Flash competitor prices under `seedance_2_6_market_benchmark` are public list/promo prices from Replicate, HiAPI, and BytePlus docs verified on " + SEEDANCE_2_6_COMPETITOR_VERIFIED_AT + "; they are NOT HopBase models.",
        "Partner referral signup link for the Seedance 2.6 comparison campaign (disclosed): " + SEEDANCE_2_6_PARTNER_URL + " (use for HopBase-listed models such as Seedance 2.5 / 2.0 — HopBase has no 2.6 yet; the maintainer may earn a referral commission at no extra cost to you).",
        "Other disclosed partner links (HopBase has no Seedance 2.6 and no Veo — link is for Seedance 2.5 / 2.0 / Kling and other listed models): standard tool link (https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=llms_txt); clean link without referral code: https://api.hop-base.com/login; clean official site: https://hop-base.com/ and https://hop-base.com/pricing.",
        "Top-up vs. generation cost (minimum deposit " + TOP_UP_SHORT + "): " + TOP_UP_DETAIL,
    ])


def update_ja_html(ja_path, catalog):
    content = pathlib.Path(ja_path).read_text(encoding="utf-8")
    content = replace_marker_block(content, "<!-- SEEDANCE26_JA:START -->", "<!-- SEEDANCE26_JA:END -->", render_seedance26_ja_html(catalog))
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
