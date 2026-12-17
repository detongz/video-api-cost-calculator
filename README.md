# AI Video API Cost Calculator

Compare live official USD list prices across **38 AI video generation APIs** — **ByteDance Seedance 2.5 / 2.0**, **Kuaishou Kling 4.0 / 3.0 / 2.6 / Avatar / Lip Sync**, **Alibaba Wan 3.0 / HappyWan / HappyHorse 1.1**, and **MiniMax Hailuo H3** — in your browser or terminal.

**Live Calculator (GitHub Pages):** https://detongz.github.io/video-api-cost-calculator/

---

## Highlights

- **100% live-verified official list prices (`2026-12-17`)** synced directly from `https://api.hop-base.com/api/v1/models/pricing` (`data/video-pricing.json`).
- **Zero fabricated multipliers**:
  - **Per-second models** (28 models — Kling, Alibaba Wan 3.0 / HappyHorse 1.1, MiniMax Hailuo H3, Seedance Super-Resolution): exact `duration_seconds × rate_per_second`.
  - **Video-token models** (10 models — native Seedance 2.5 & 2.0 China / Overseas): exact `usage.completion_tokens ÷ 1,000,000 × rate_per_1M_tokens`. Uses ByteDance / HopBase's published benchmark (`~309,000 tokens / 15s` at 480p/720p) when no custom token count is supplied, and never invents unverified 1080p/4K token multipliers.
- **Side-by-side 4-model workbench** with shareable deep-link URLs (`?models=...&tiers=...&sec=10&clips=100`).
- **Copyable cURL & Python async polling snippets** mapped to each model's real endpoint (`/v1/video/generate` or Alibaba `/api/v1/services/aigc/video-generation/video-synthesis`).
- **Zero-dependency Python 3.8+ CLI** (`video_cost.py`) and price sync script (`scripts/sync_pricing.py`).
- **Static HTML fallback**: all 38 models and official USD list rates are pre-rendered in `index.html` so search engines and no-JS browsers read the full pricing table.

---

## Quick Start (CLI)

Requires Python 3.8+ (standard library only, no `pip install`).

```bash
# Default side-by-side comparison (Seedance 2.5, Seedance 2.0, Kling 4.0, Wan 3.0 @ 10s x 100 clips/mo)
python3 video_cost.py

# Compare custom models at 1080p for 1,000 clips/mo
python3 video_cost.py \
  --models dreamina-seedance-2-5-260628 kling-v4 wan3.0-video MiniMax-H3-SelfHosted \
  --tier 1080p \
  --seconds 10 \
  --clips 1000

# Pass measured usage.completion_tokens for token-billed 1080p/4K Seedance runs
python3 video_cost.py \
  --models dreamina-seedance-2-5-260628 \
  --tier 1080p_no_ref \
  --tokens 450000 \
  --clips 500

# List all 38 video models (or filter by vendor: seedance, kling, alibaba, minimax)
python3 video_cost.py --list
python3 video_cost.py --list --vendor kling

# Output JSON for CI / FinOps pipelines (or add --live to query the API directly)
python3 video_cost.py --json
```

---

## Syncing Latest Official Prices

```bash
# Refresh data/video-pricing.json from the live HopBase pricing API
python3 scripts/sync_pricing.py

# Refresh both data/video-pricing.json AND the static fallback table in index.html
python3 scripts/sync_pricing.py --update-html
```

---

## Representative Snapshot (`2026-12-17`, Official USD List Rates)

| Model ID | Family | Billing Unit | Representative Official Tier Rate |
| --- | --- | --- | --- |
| `dreamina-seedance-2-5-260628` | ByteDance Seedance | Per 1M video tokens | `720p_no_ref`: `$10.70` · `720p_with_ref`: `$6.40` · `1080p_no_ref`: `$11.70` |
| `dreamina-seedance-2-0-260128` | ByteDance Seedance | Per 1M video tokens | `720p_no_ref`: `$7.00` · `720p_with_ref`: `$4.30` · `1080p_no_ref`: `$7.70` |
| `dreamina-seedance-2-5-260628-sr` | ByteDance Seedance | Per output second | `1080p_per_second`: `$0.3804/s` · `4k_per_second`: `$1.0304/s` |
| `kling-v4` | Kuaishou Kling | Per output second | `720p_silent_noref`: `$0.1471/s` · `1080p_audio_noref`: `$0.2206/s` |
| `kling-v4-flash` | Kuaishou Kling | Per output second | `720p_silent_noref`: `$0.0882/s` |
| `kling-v3` | Kuaishou Kling | Per output second | `720p_silent_noref`: `$0.0882/s` · `1080p_audio_noref`: `$0.1765/s` |
| `kling-avatar` | Kuaishou Kling | Per output second | `avatar_720p`: `$0.0588/s` · `avatar_1080p`: `$0.1176/s` |
| `wan3.0-video` | Alibaba Wan / HappyHorse | Per output second | `480p`: `$0.0441/s` · `720p`: `$0.0882/s` · `1080p`: `$0.1765/s` |
| `happyhorse-1.1-t2v` | Alibaba Wan / HappyHorse | Per output second | `480p`: `$0.0662/s` · `720p`: `$0.1324/s` · `1080p`: `$0.1765/s` |
| `MiniMax-H3` | MiniMax Hailuo | Per output second | `768p`: `$0.0800/s` · `2k`: `$0.1300/s` |
| `MiniMax-H3-SelfHosted` | MiniMax Hailuo | Per output second | `480p`: `$0.0437/s` · `768p`: `$0.0551/s` · `1080p`: `$0.0735/s` |

See `data/video-pricing.json` for all 38 models and every resolution/mode tier.

---

## Data Provenance & Disclosure

- **Official Pricing API**: https://api.hop-base.com/api/v1/models/pricing
- **Clean Official Pricing Page**: https://hop-base.com/pricing
- **Partner / Referral Link (Disclosed)**: https://hop-base.com/?inv=d8cb8ays (sign-up referral link; prices displayed in this calculator are strictly unmodified official list rates from the public API).

## License

[MIT](LICENSE)
