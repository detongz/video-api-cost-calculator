#!/usr/bin/env python3
"""Sync live video model list prices from HopBase into data/video-pricing.json.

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
import pathlib
import re
import sys
import urllib.request

PRICING_API_URL = "https://api.hop-base.com/api/v1/models/pricing"
CATALOG_PAGE_URL = "https://hop-base.com/pricing"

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


def fetch_raw_pricing(url=PRICING_API_URL, timeout=20):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "video-api-cost-calculator/1.0 (+https://github.com/detongz/video-api-cost-calculator)",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
            "per_second": "Exact official list price in USD per output second. Formula: duration_seconds * rate_per_second.",
            "per_million_video_tokens": (
                "Official list price in USD per 1,000,000 video tokens (Seedance). "
                "Exact formula: usage.completion_tokens / 1,000,000 * rate_per_1m_tokens. "
                "HopBase / ByteDance benchmark for 480p/720p standard clips is ~309,000 tokens per 15s (~20,600 tokens/s); "
                "1080p and 4K consume more tokens per second and have no fixed published per-second multiplier."
            ),
            "seedance_benchmark_tokens_per_15s_480p_720p": 309000,
        },
        "model_count": len(models),
        "models": models,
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
                id=html.escape(m["id"]),
                plat=html.escape(m["platform"]),
                name=html.escape(m["name"]),
                family=html.escape(m["family"]),
                unit=html.escape(m["price_unit"]),
                unit_label=html.escape(unit_label),
                rates=rate_badges,
            )
        )
    return "\n".join(rows)


def update_index_html(index_path, catalog):
    content = index_path.read_text(encoding="utf-8")

    # Replace embedded JSON block
    json_payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    content, count_json = re.subn(
        r"(<!-- EMBEDDED_PRICING_JSON:START -->\s*<script id=\"embedded-pricing-data\" type=\"application/json\">).*?(</script>\s*<!-- EMBEDDED_PRICING_JSON:END -->)",
        lambda match: match.group(1) + json_payload + match.group(2),
        content,
        flags=re.S,
    )

    # Replace static crawler-friendly table rows
    tbody_html = "\n" + render_static_tbody(catalog) + "\n        "
    content, count_rows = re.subn(
        r"(<!-- STATIC_CATALOG_ROWS:START -->).*?(<!-- STATIC_CATALOG_ROWS:END -->)",
        lambda match: match.group(1) + tbody_html + match.group(2),
        content,
        flags=re.S,
    )

    if count_json != 1 or count_rows != 1:
        raise RuntimeError(
            "Expected markers in index.html not found (json={}, rows={})".format(
                count_json, count_rows
            )
        )

    index_path.write_text(content, encoding="utf-8")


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
        help="Also refresh embedded JSON and static fallback table inside index.html.",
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
        "Wrote {} video models (fetched_at={}) to {}".format(
            catalog["model_count"], catalog["fetched_at"], output_path
        )
    )

    if args.update_html:
        index_path = repo_root / "index.html"
        update_index_html(index_path, catalog)
        print("Updated embedded data and static fallback table in {}".format(index_path))


if __name__ == "__main__":
    sys.exit(main())
