#!/usr/bin/env python3
"""Zero-dependency CLI cost estimator for AI Video APIs (Seedance, Kling, Wan 3.0, MiniMax Hailuo).

Uses official list prices from HopBase (https://api.hop-base.com/api/v1/models/pricing).
Transparently distinguishes exact per-second billing from video-token billing and never
fabricates unverified resolution multipliers.

Examples:
    python3 video_cost.py
    python3 video_cost.py --models dreamina-seedance-2-5-260628 kling-v4 wan3.0-video MiniMax-H3 --seconds 10 --clips 1000
    python3 video_cost.py --list --vendor kling
    python3 video_cost.py --models dreamina-seedance-2-5-260628 --tier 1080p_no_ref --tokens 450000 --clips 100
"""

import argparse
import json
import pathlib
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DATA_FILE = SCRIPT_DIR / "data" / "video-pricing.json"

DEFAULT_MODELS = [
    "dreamina-seedance-2-5-260628",
    "dreamina-seedance-2-0-260128",
    "kling-v4",
    "wan3.0-video",
]

# ByteDance / HopBase published benchmark for 480p / 720p standard clips:
# ~309,000 video tokens per 15s clip (~20,600 tokens/sec).
SEEDANCE_BENCHMARK_TOK_PER_SEC_480_720 = 309000.0 / 15.0


def load_catalog(live=False):
    if live:
        sys.path.insert(0, str(SCRIPT_DIR / "scripts"))
        import sync_pricing  # noqa: E402

        return sync_pricing.normalize_video_catalog(sync_pricing.fetch_raw_pricing())
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def resolve_tier(model, requested_tier=None):
    rates = model["rates"]
    if not requested_tier:
        return model["default_tier"]
    if requested_tier in rates:
        return requested_tier
    req_low = requested_tier.lower()
    # Try prefix match (e.g. "1080p" -> "1080p_no_ref" or "1080p_silent_noref")
    for k in rates:
        if k.lower().startswith(req_low):
            return k
    # Fallback to substring match
    for k in rates:
        if req_low in k.lower():
            return k
    return model["default_tier"]


def estimate_model(model, seconds, clips, tier_override=None, custom_tokens=None):
    tier = resolve_tier(model, tier_override)
    rate = model["rates"][tier]
    unit = model["price_unit"]

    if unit == "second":
        per_clip = seconds * rate
        monthly = per_clip * clips
        return {
            "id": model["id"],
            "name": model["name"],
            "family": model["family"],
            "tier": tier,
            "price_unit": unit,
            "official_rate_usd": rate,
            "rate_display": "${:.4f} / sec".format(rate),
            "per_clip_usd": round(per_clip, 6),
            "monthly_usd": round(monthly, 4),
            "basis": "exact_per_second",
            "formula": "{}s * ${:.4f}/s".format(seconds, rate),
        }

    # Video-token billed model (Seedance native)
    if custom_tokens is not None:
        per_clip = (custom_tokens / 1_000_000.0) * rate
        monthly = per_clip * clips
        return {
            "id": model["id"],
            "name": model["name"],
            "family": model["family"],
            "tier": tier,
            "price_unit": unit,
            "official_rate_usd": rate,
            "rate_display": "${:g} / 1M tok".format(rate),
            "per_clip_usd": round(per_clip, 6),
            "monthly_usd": round(monthly, 4),
            "basis": "exact_custom_tokens",
            "formula": "{:,} tok / 1M * ${:g}".format(int(custom_tokens), rate),
        }

    # Only 480p and 720p have a published HopBase / ByteDance benchmark (~309k tok / 15s)
    if tier.startswith("480p") or tier.startswith("720p"):
        est_tokens = seconds * SEEDANCE_BENCHMARK_TOK_PER_SEC_480_720
        per_clip = (est_tokens / 1_000_000.0) * rate
        monthly = per_clip * clips
        return {
            "id": model["id"],
            "name": model["name"],
            "family": model["family"],
            "tier": tier,
            "price_unit": unit,
            "official_rate_usd": rate,
            "rate_display": "${:g} / 1M tok".format(rate),
            "per_clip_usd": round(per_clip, 6),
            "monthly_usd": round(monthly, 4),
            "basis": "benchmark_480p_720p_309k_per_15s",
            "formula": "~{:,} tok ({}s @ 20.6k/s) / 1M * ${:g}".format(
                int(round(est_tokens)), seconds, rate
            ),
        }

    # 1080p / 4K token-billed: do NOT fabricate an unverified multiplier!
    return {
        "id": model["id"],
        "name": model["name"],
        "family": model["family"],
        "tier": tier,
        "price_unit": unit,
        "official_rate_usd": rate,
        "rate_display": "${:g} / 1M tok".format(rate),
        "per_clip_usd": None,
        "monthly_usd": None,
        "basis": "token_rate_only_pass_--tokens",
        "formula": "usage.completion_tokens / 1M * ${:g} (pass --tokens for 1080p/4K)".format(rate),
    }


def fmt_usd(val):
    if val is None:
        return "pass --tokens"
    if val >= 1000:
        return "${:,.2f}".format(val)
    if val >= 1:
        return "${:.4f}".format(val)
    return "${:.4f}".format(val)


def print_table(rows, headers):
    widths = [len(h) for h in headers]
    for r in rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(str(cell)))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    fmt = "| " + " | ".join("{:<" + str(w) + "}" for w in widths) + " |"
    print(sep)
    print(fmt.format(*headers))
    print(sep)
    for r in rows:
        print(fmt.format(*[str(c) for c in r]))
    print(sep)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate and compare official AI Video API list costs."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all supported video models and their official tiers.",
    )
    parser.add_argument(
        "--vendor",
        help="Filter --list by vendor/platform (seedance, kling, alibaba/bailian, minimax).",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=DEFAULT_MODELS,
        help="Model IDs to compare (default: Seedance 2.5, Seedance 2.0, Kling 4.0, Wan 3.0).",
    )
    parser.add_argument(
        "--tier",
        help="Preferred tier/resolution prefix or exact key (e.g. 720p, 1080p, 720p_with_ref).",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=10.0,
        help="Clip duration in seconds (default: 10).",
    )
    parser.add_argument(
        "--clips",
        type=int,
        default=100,
        help="Monthly clip volume (default: 100).",
    )
    parser.add_argument(
        "--tokens",
        type=int,
        default=None,
        help="Optional exact usage.completion_tokens per clip for token-billed Seedance models.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch live pricing directly from https://api.hop-base.com/api/v1/models/pricing.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )
    args = parser.parse_args()

    catalog = load_catalog(live=args.live)
    by_id = {m["id"]: m for m in catalog["models"]}

    if args.list:
        filtered = catalog["models"]
        if args.vendor:
            v = args.vendor.lower()
            filtered = [
                m
                for m in filtered
                if v in m["vendor"].lower()
                or v in m["platform"].lower()
                or v in m["family"].lower()
            ]
        if args.json:
            print(json.dumps(filtered, indent=2, ensure_ascii=False))
            return 0
        rows = [
            [
                m["id"],
                m["family"],
                m["price_unit"],
                ", ".join(sorted(m["rates"].keys())[:5])
                + (" (+more)" if len(m["rates"]) > 5 else ""),
            ]
            for m in filtered
        ]
        print(
            "AI Video API Catalog ({} models, snapshot {})".format(
                len(filtered), catalog["fetched_at"]
            )
        )
        print_table(rows, ["Model ID", "Family", "Unit", "Tiers (sample)"])
        return 0

    results = []
    missing = []
    for mid in args.models:
        if mid not in by_id:
            missing.append(mid)
            continue
        results.append(
            estimate_model(
                by_id[mid],
                seconds=args.seconds,
                clips=args.clips,
                tier_override=args.tier,
                custom_tokens=args.tokens,
            )
        )

    if missing:
        print(
            "Warning: unknown model ID(s) ignored: {} (run --list to see all {} models)".format(
                ", ".join(missing), catalog["model_count"]
            ),
            file=sys.stderr,
        )

    if not results:
        return 1

    if args.json:
        print(
            json.dumps(
                {
                    "fetched_at": catalog["fetched_at"],
                    "seconds": args.seconds,
                    "clips": args.clips,
                    "custom_tokens": args.tokens,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    print(
        "AI Video API Cost Comparison — {}s/clip x {:,} clips/mo (Official List Prices, {})".format(
            int(args.seconds) if args.seconds.is_integer() else args.seconds,
            args.clips,
            catalog["fetched_at"],
        )
    )
    rows = [
        [
            r["id"],
            r["tier"],
            r["rate_display"],
            fmt_usd(r["per_clip_usd"]),
            fmt_usd(r["monthly_usd"]),
            r["formula"],
        ]
        for r in results
    ]
    print_table(
        rows,
        ["Model ID", "Tier", "Official Rate", "Per Clip", "Monthly", "Formula"],
    )
    print(
        "Source: {} | Official catalog: https://hop-base.com/pricing".format(
            catalog["source_api"]
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
