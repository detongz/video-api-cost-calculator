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
    python3 video_cost.py --usable-clip --seconds 5 --drafts 3 --finals 1
    python3 video_cost.py --market-seedance26
"""

import argparse
import json
from decimal import Decimal, InvalidOperation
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
        precision = 5 if rate == round(rate, 5) and rate != round(rate, 4) else 4
        billed_seconds = max(5, seconds) if model["id"] == "kling-lip-sync" else seconds
        per_clip = billed_seconds * rate
        monthly = per_clip * clips
        return {
            "id": model["id"],
            "name": model["name"],
            "family": model["family"],
            "tier": tier,
            "price_unit": unit,
            "official_rate_usd": rate,
            "rate_display": f"${rate:.{precision}f} / sec",
            "per_clip_usd": round(per_clip, 6),
            "monthly_usd": round(monthly, 4),
            "basis": "exact_per_second",
            "formula": "{}s{} * ${:.{precision}f}/s".format(
                billed_seconds, " minimum" if billed_seconds > seconds else "", rate, precision=precision
            ),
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


def print_market_benchmark(bench):
    avail = bench["hopbase_availability"]
    print(
        "Seedance 2.6 / 2.6 Flash Market Benchmark (competitor prices verified {})".format(
            bench["competitor_prices_verified_at"]
        )
    )
    print("HopBase availability ({}): {}".format(avail["checked_at"], avail["note"]))
    print(
        "Basis: 1280x720 @ 24fps = {:,} tok/s (5s = {:,}, 15s = {:,} tok), no video input, USD official list prices.".format(
            bench["basis"]["tokens_per_second_720p"],
            bench["basis"]["tokens_5s_720p"],
            bench["basis"]["tokens_15s_720p"],
        )
    )
    rows = []
    for o in bench["offers"]:
        if o["list_5s_usd"] is not None:
            l5 = "$" + "{:.4f}".format(o["list_5s_usd"]).rstrip("0").rstrip(".")
            l15 = "$" + "{:.4f}".format(o["list_15s_usd"]).rstrip("0").rstrip(".")
        else:
            l5 = l15 = "N/A"
        label = "{} ({})".format(o["provider"].split(" (")[0], o["series"].replace("Seedance ", ""))
        rows.append([label, o["status"], o["list_rate_display"], l5, l15])
    print()
    print_table(rows, ["Provider (Series)", "Status", "720p List Rate", "5s List", "15s List"])
    cta = bench["partner_cta"]
    print()
    print("Partner CTA (disclosed): {}".format(cta["url"]))
    print("Minimum top-up: {}".format(cta.get("top_up_short", "$10 (~$10.67 w/ card fee)")))
    print(cta["disclosure"])


ROUTES = ("kling-v4-5-preview", "happywan", "MiniMax-H3-SelfHosted")


def usable_clip(catalog, model_id=ROUTES[0], seconds=5, drafts=3, finals=1,
                reference_seconds=0, economy_rate="0.01", economy_retakes=9,
                economy_input_rate="0"):
    """One delivery, including all billed drafts and final attempts."""
    by_id = {m["id"]: m for m in catalog["models"]}
    if model_id not in ROUTES or model_id not in by_id:
        raise ValueError("Choose an available 480p → 1080p route")
    model = by_id[model_id]
    for label, value, low, high in [
        ("seconds", seconds, model["min_seconds"], model["max_seconds"]),
        ("reference seconds", reference_seconds, 0, 30),
        ("drafts", drafts, 0, 9999), ("finals", finals, 1, 9999),
        ("economy retakes", economy_retakes, 0, 9999),
    ]:
        if not low <= value <= high or value != int(value):
            raise ValueError(f"{label} must be a whole number from {low} to {high}")
    seconds = int(seconds)
    out_rate, in_rate = Decimal(str(economy_rate)), Decimal(str(economy_input_rate))
    for rate in (out_rate, in_rate):
        if not rate.is_finite() or not 0 <= rate <= 999 or rate != rate.quantize(Decimal("0.000001")):
            raise ValueError("Economy rates must be 0–999 USD/s with up to six decimals")
    if out_rate == 0:
        raise ValueError("Economy output rate must be positive")

    low, high = [Decimal(str(model["rates"][resolve_tier(model, tier)])) for tier in ("480p", "1080p")]
    takes = drafts + finals
    billed = seconds + (0 if model["reference_video"] == "unsupported" else reference_seconds)
    blind = takes * billed * high
    routed = billed * (drafts * low + finals * high)
    economy = (economy_retakes + finals) * (seconds * out_rate + reference_seconds * in_rate)
    meta = catalog["external_benchmarks"]["muse-video-2.0"]
    h3 = by_id["MiniMax-H3"]

    def compare(m, output_rate, input_rate):
        if m["min_seconds"] <= seconds <= m["max_seconds"]:
            return float(takes * (seconds * Decimal(str(output_rate)) +
                                  reference_seconds * Decimal(str(input_rate))))
        return None

    return {
        "checked_at": catalog["fetched_at"], "model": model_id, "seconds": seconds,
        "reference_seconds": reference_seconds, "route_reference": model["reference_video"],
        "drafts": drafts, "finals": finals, "billed_seconds_per_route_take": billed,
        "draft_rate": float(low), "final_rate": float(high),
        "blind_1080p_usd": float(blind), "two_stage_usd": float(routed),
        "savings_usd": float(blind - routed),
        "savings_pct": round(float((blind - routed) * 100 / blind), 2),
        "minimax_h3_usd": {tier: compare(h3, rate, rate) for tier, rate in h3["rates"].items()},
        "external_benchmarks": {
            "hosted_on_hopbase": False, "economy_retakes": economy_retakes,
            "economy_rate": float(out_rate), "economy_input_rate": float(in_rate),
            "economy_usd": float(economy),
            "meta_muse_720p_usd": compare(meta, meta["output_usd_per_second"], meta["input_usd_per_second"]),
        },
    }


def print_usable(result, catalog):
    def money(amount):
        if amount is None:
            return "outside duration range"
        whole, fraction = f"{amount:.6f}".split(".")
        return "$" + whole + "." + fraction.rstrip("0").ljust(2, "0")

    r = result
    ext = r["external_benchmarks"]
    print(f"Cost per usable clip · {r['model']} · {r['seconds']}s · {r['checked_at']}")
    print(f"One delivery · Drafts {r['drafts']} · Final renders {r['finals']} · Reference {r['reference_seconds']}s per take")
    if r["route_reference"] == "unsupported":
        print("Kling cannot take reference video. Kling totals cover output only.")
    print(f"Blind 1080p retakes  {money(r['blind_1080p_usd'])}")
    print(f"480p draft → 1080p final  {money(r['two_stage_usd'])}  ({money(r['draft_rate'])}/s → {money(r['final_rate'])}/s)")
    print(f"Savings  {money(r['savings_usd'])} ({r['savings_pct']:.2f}%)")
    print("MiniMax-H3 (same input and output rate)  " +
          " · ".join(tier + " " + money(cost) for tier, cost in r["minimax_h3_usd"].items()))
    print("External benchmarks (not hosted on HopBase)")
    print(f"Custom economy  {money(ext['economy_usd'])}  ({ext['economy_retakes'] + r['finals']} takes, "
          f"{money(ext['economy_rate'])}/s output + {money(ext['economy_input_rate'])}/s input)")
    print("Meta Muse Video 2.0 720p ($0.08/s output + $0.08/s input)  " + money(ext["meta_muse_720p_usd"]))
    print("HopBase · Actual charge = official list price × group multiplier. Enterprise inquiries https://hop-base.com/#contact")
    print("HopBase signup (partner link, I may earn a commission at no extra cost to you)")
    print(catalog["seedance_2_6_market_benchmark"]["partner_cta"]["url"])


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
        default=None,
        help="Clip duration in seconds (default 10, or 5 for --usable-clip).",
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
        "--market-seedance26",
        action="store_true",
        help="Print the 2026-12-25 verified Seedance 2.6 / 2.6 Flash external market benchmark (Replicate/HiAPI/BytePlus); never treats them as HopBase models.",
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
    group = parser.add_argument_group("One usable clip, including billed retakes")
    group.add_argument("--usable-clip", action="store_true", help="Compare blind 1080p vs 480p drafts and external benchmarks.")
    group.add_argument("--route", choices=ROUTES, default=ROUTES[0])
    group.add_argument("--drafts", type=int, default=3, help="Paid drafts per delivery (default 3)")
    group.add_argument("--finals", type=int, default=1, help="Final attempts per delivery (default 1)")
    group.add_argument("--reference-seconds", type=int, default=0, help="Whole input seconds per take")
    group.add_argument("--economy-retakes", type=int, default=9, help="External retakes before finals (default 9)")
    group.add_argument("--economy-rate", default="0.01", help="External output USD/s (default 0.01)")
    group.add_argument("--economy-input-rate", default="0", help="External reference USD/s (default 0)")
    args = parser.parse_args()
    if args.seconds is None:
        args.seconds = 5.0 if args.usable_clip else 10.0

    catalog = load_catalog(live=args.live)

    if args.usable_clip:
        try:
            result = usable_clip(catalog, args.route, args.seconds, args.drafts, args.finals,
                                 args.reference_seconds, args.economy_rate, args.economy_retakes,
                                 args.economy_input_rate)
        except InvalidOperation:
            parser.error("Enter a valid decimal economy rate")
        except ValueError as exc:
            parser.error(str(exc))
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print_usable(result, catalog)
        return 0

    if args.market_seedance26:
        bench = catalog.get("seedance_2_6_market_benchmark")
        if not bench:
            print("Error: catalog has no seedance_2_6_market_benchmark block.", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(bench, indent=2, ensure_ascii=False))
        else:
            print_market_benchmark(bench)
        return 0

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
