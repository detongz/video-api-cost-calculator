# AI Video API Cost Calculator

Compare live official USD list prices across **38 AI video generation APIs** — **ByteDance Seedance 2.5 / 2.0**, **Kuaishou Kling 4.0 / 3.0 / 2.6 / Avatar / Lip Sync**, **Alibaba Wan 3.0 / HappyWan / HappyHorse 1.1**, and **MiniMax Hailuo H3** — in your browser or terminal.

**Live Calculator (GitHub Pages):** https://detongz.github.io/video-api-cost-calculator/  
**Machine-Readable Summary (`llms.txt`):** [`llms.txt`](llms.txt) · **Structured JSON:** [`data/video-pricing.json`](data/video-pricing.json)  
**日本語クイックスタート (Japanese Quickstart):** https://detongz.github.io/video-api-cost-calculator/ja/

---

## December 2026 Seedance 2.5 vs Kling 4.0 vs Wan 3.0 API Pricing & Billing Units

Synced directly from `GET https://api.hop-base.com/api/v1/models/pricing` on **`2026-12-21`** (all 38 video model rates verified unchanged vs. `2026-12-17` snapshot). All figures are unmodified official USD list prices.

| Model ID | Family | Billing Unit | Live Official Tier Rates (USD) | Est. 10s @ 720p/768p | Endpoint Path (Gotcha) |
| --- | --- | --- | --- | --- | --- |
| `dreamina-seedance-2-5-260628` | ByteDance Seedance | Per 1M video tokens | `480p`/`720p`: `$10.70` no-ref / `$6.40` ref · `1080p`: `$11.70` / `$7.00` · `4k`: `$4.70` / `$2.90` | `~$2.20` no-ref / `~$1.32` ref * | `POST /v1/video/generate` |
| `dreamina-seedance-2-5-flash-261115` | ByteDance Seedance | Per 1M video tokens | `480p`/`720p`: `$7.00` no-ref / `$4.30` ref *(no 1080p/4K)* | `~$1.44` no-ref * | `POST /v1/video/generate` |
| `dreamina-seedance-2-5-260628-sr` | ByteDance Seedance (SR) | **Per output second** | `1080p`: `$0.3804/s` (`$0.2324/s` ref) · `4k`: `$1.0304/s` (`$0.6244/s` ref) | `$3.80` @ 1080p *(exact)* | `POST /v1/video/generate` |
| `dreamina-seedance-2-0-260128` | ByteDance Seedance | Per 1M video tokens | `480p`/`720p`: `$7.00` / `$4.30` · `1080p`: `$7.70` / `$4.70` · `4k`: `$4.00` / `$2.40` | `~$1.44` no-ref * | `POST /v1/video/generate` |
| `doubao-seedance-2-5-260628-a` | ByteDance Seedance (CN) | Per 1M video tokens | `480p`/`720p`: `$10.294` / `$6.176` · `1080p`: `$11.324` / `$6.765` · `4k`: `$4.559` / `$2.794` | `~$2.12` no-ref * | `POST /v1/video/generate` |
| `kling-v4` | Kuaishou Kling | Per output second | `720p`: `$0.1471/s` · `1080p`: `$0.2206/s` *(audio = silent)* | `$1.4706` *(exact)* | `POST /v1/video/generate` |
| `kling-v4-flash` | Kuaishou Kling | Per output second | `720p`: `$0.0882/s` *(audio = silent)* | `$0.8824` *(exact)* | `POST /v1/video/generate` |
| `kling-v3` | Kuaishou Kling | Per output second | `720p`: `$0.0882/s` silent / `$0.1324/s` audio · `1080p`: `$0.1176/s` silent / `$0.1765/s` audio · `4k`: `$0.4412/s` | `$0.8824` silent *(exact)* | `POST /v1/video/generate` |
| `kling-avatar` | Kuaishou Kling | Per output second | `avatar_720p`: `$0.0588/s` · `avatar_1080p`: `$0.1176/s` | `$0.5882` *(exact)* | `POST /v1/video/generate` *(no `duration`)* |
| `wan3.0-video` | Alibaba Wan | Per output second | `480p`: `$0.0441/s` · `720p`: `$0.0882/s` · `1080p`: `$0.1765/s` | `$0.8824` *(exact)* | `POST /api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `wan3.0-video-prime` | Alibaba Wan | Per output second | `480p`: `$0.0662/s` · `720p`: `$0.1324/s` · `1080p`: `$0.2647/s` | `$1.3235` *(exact)* | `POST /api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happyhorse-1.1-t2v` | Alibaba HappyHorse | Per output second | `480p`: `$0.0662/s` · `720p`: `$0.1324/s` · `1080p`: `$0.1765/s` | `$1.3235` *(exact)* | `POST /api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `MiniMax-H3` | MiniMax Hailuo | Per output second | `768p`: `$0.0800/s` · `2k`: `$0.1300/s` | `$0.8000` @ 768p *(exact)* | `POST /v1/video/generate` |
| `MiniMax-H3-SelfHosted` | MiniMax Hailuo | Per output second | `480p`: `$0.0437/s` · `768p`: `$0.0551/s` · `1080p`: `$0.0735/s` · `2k`: `$0.0919/s` · `4k`: `$0.1103/s` | `$0.5515` @ 768p *(exact)* | `POST /v1/video/generate` |

*\* Seedance native models bill strictly by `usage.completion_tokens ÷ 1,000,000 × tier_rate`. The 10s 720p estimate above uses ByteDance / HopBase's published benchmark of `~309,000 tokens per 15s` (`~206,000 tok` for 10s) at 480p/720p only. No unverified 1080p/4K token multiplier is fabricated — pass your measured `--tokens` count from a task response for 1080p/4K clips.*

> **Full 38-model dataset:** see [`data/video-pricing.json`](data/video-pricing.json) for every Kling 1.6–4.0, Motion Control, Lip Sync, HappyWan, Seedance China/Overseas, and MiniMax H3 tier.

---

## Critical Billing Unit & Endpoint Gotchas

1. **Token-billed vs. per-second gotcha (do not compare raw numbers directly)**
   - **Per-second models** (28 models: Kling, Alibaba Wan 3.0 / HappyHorse 1.1, MiniMax Hailuo H3, and **Seedance Super-Resolution `-sr`**) charge exact `duration_seconds × rate_per_second`.
   - **Video-token models** (10 models: native Seedance 2.5 & 2.0 China / Overseas) charge `usage.completion_tokens ÷ 1,000,000 × rate_per_1M_tokens`. That is why Seedance 2.5 `4k_no_ref` shows a *lower* per-1M-token price (`$4.70`) than `720p_no_ref` (`$10.70`) — 4K outputs generate far more video tokens per second. Always reconcile actual cost via `usage.cost_usd` in the task polling response.
2. **Alibaba DashScope / Wan 3.0 base URL gotcha (no `/v1` suffix)**
   - `wan3.0-video`, `wan3.0-video-prime`, `happywan*`, and `happyhorse-1.1-*` mirror the official Alibaba DashScope API paths:
     - Submit: `POST https://api.hop-base.com/api/v1/services/aigc/video-generation/video-synthesis`
     - Poll: `GET https://api.hop-base.com/api/v1/tasks/{task_id}`
   - Use **`https://api.hop-base.com`** as the base URL (**do NOT append `/v1`**), or requests land on `/v1/api/v1/...` and return `404`.
3. **Seedance 2.0 vs. 2.5 reference asset rule & China/Overseas key isolation**
   - China (`doubao-seedance-*`) and overseas (`dreamina-seedance-*`) require separate group keys. Seedance 2.0 real-person reference images must be uploaded via `POST /v1/sd/assets` and referenced as `asset://asset-id`; Seedance 2.5 has no asset route and rejects real-person references inline.
4. **24-hour signed output URLs**
   - Relay links returned in `outputs` and `source_outputs` expire **24 hours after task completion** (`410` after). Download and persist assets to your own object storage immediately.

---

## Highlights

- **100% live-verified official list prices (`2026-12-21`)** synced directly from `https://api.hop-base.com/api/v1/models/pricing` (`data/video-pricing.json`).
- **Zero fabricated multipliers** — exact formulas shown verbatim in both web UI and CLI.
- **Side-by-side 4-model workbench** with shareable deep-link URLs (`?models=...&tiers=...&sec=10&clips=100`).
- **Copyable cURL & Python async polling snippets** mapped to each model's real endpoint.
- **Zero-dependency Python 3.8+ CLI** (`video_cost.py`) and price sync script (`scripts/sync_pricing.py`).
- **Static HTML + `FAQPage` JSON-LD + `llms.txt`** so search engines, no-JS browsers, and AI search agents read all 38 models and billing rules cleanly.

---

## Quick Start (CLI)

Requires Python 3.8+ (standard library only, no `pip install`).

```bash
# Default side-by-side comparison (Seedance 2.5, Seedance 2.0, Kling 4.0, Wan 3.0 @ 10s x 100 clips/mo)
python3 video_cost.py

# Compare Seedance 2.5, Kling 4.0, Wan 3.0, and MiniMax H3 Self-Hosted at 1080p for 1,000 clips/mo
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

## FAQ

### Why is Seedance 2.5 4K cheaper per million tokens than 720p?
Because Seedance 2.5 bills per **video token**, not per second. A 4K clip outputs substantially more tokens per second than a 720p clip, so ByteDance sets a lower unit rate per 1M tokens (`$4.70` vs `$10.70` without video reference on overseas `dreamina-seedance-2-5-260628`). Always multiply by your actual `usage.completion_tokens` (or check `usage.cost_usd` in the task response) rather than assuming 4K is cheaper per second.

### What is the cheapest 720p/768p AI video API per second in December 2026?
Among the 28 per-second models in the `2026-12-21` live catalog:
- `MiniMax-H3-SelfHosted` at `768p`: **`$0.0551/s`** (`$0.5515` / 10s; typical 3–6 min async render)
- `kling-avatar` at `720p` (digital human only): **`$0.0588/s`** (`$0.5882` / 10s)
- `MiniMax-H3` at `768p`: **`$0.0800/s`** (`$0.8000` / 10s)
- `kling-v4-flash`, `kling-v3` (silent), `wan3.0-video`, and `happywan` at `720p`: **`$0.0882/s`** (`$0.8824` / 10s)

### Why do my Alibaba Wan 3.0 API calls return HTTP 404?
Alibaba Wan 3.0 and HappyHorse 1.1 mirror DashScope's native paths (`/api/v1/services/aigc/video-generation/video-synthesis` and `/api/v1/tasks/{task_id}`). Point your client base URL to `https://api.hop-base.com` **without** `/v1`, otherwise your request becomes `/v1/api/v1/...`.

### Does Kling 4.0 charge extra for audio generation?
No. In the live `2026-12-21` catalog, `kling-v4` and `kling-v4-flash` list identical rates for `*_audio_noref` and `*_silent_noref` (`$0.1471/s` at 720p and `$0.2206/s` at 1080p for `kling-v4`; `$0.0882/s` at 720p for `kling-v4-flash`). By contrast, `kling-v3` charges more for audio at 720p/1080p/2K.

### How do I verify actual spend per generated video clip?
Once an async video task reaches a terminal state (`completed` / `SUCCEEDED`), both `GET /v1/video/tasks/{task_id}` and `GET /api/v1/tasks/{task_id}` return `usage.cost_usd` (actual USD deducted from balance). Failed tasks rejected before output return `usage.cost_usd: 0`.

---

## Data Provenance & Disclosure

- **Official Pricing API (no auth required)**: https://api.hop-base.com/api/v1/models/pricing
- **Clean Official Site & Pricing Page**: https://hop-base.com/ · https://hop-base.com/pricing
- **Partner / Referral Link (Disclosed)**: https://api.hop-base.com/login?inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=github_tools_oss&utm_content=video_api_cost_calculator *(affiliate referral link — the maintainer may earn a referral commission from HopBase at no extra cost to you; your pricing and billing are unchanged, and all rates shown in this repo are strictly unmodified official list prices from the public API)*. Prefer no referral code? Standard sign-in: https://api.hop-base.com/login (or your existing account).
- **Minimum Top-Up vs. Per-Clip Generation Cost**: All calculator, CLI, and snippet estimates cover **generation charges only** and exclude deposits and payment fees. If existing balance or approved test credits do not cover a task, self-paid top-ups showed a **$10 minimum deposit** in a Dec 23, 2026 card checkout preview — **$0.67** card fee, or **$10.67** charged for **$10** in credit. Amounts and other payment methods vary by account; check your live [top-up page](https://api.hop-base.com/plugins/payment-epay/recharge) before paying.

## License

[MIT](LICENSE)
