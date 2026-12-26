# AI Video API Cost Calculator

**Out of credits? [Check a $35 budget for ten 1080p takes](https://detongz.github.io/video-api-cost-calculator/?example=overage35#approved-cost).** Compare the cost of two extra takes with three. This five-second Seedance 2.5 example assumes 243,000 video tokens per take, no reference input and a 1× rate. Replace the estimate with your own token usage. No account needed to calculate.

[Plan five takes on a $10 budget](https://detongz.github.io/video-api-cost-calculator/?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=5#approved-cost) and see how many retakes fit. Compare **39 HopBase video models** at USD list rates, then use your settled bill to calculate what each approved shot cost.

**Live Calculator** · [All models](https://detongz.github.io/video-api-cost-calculator/) · [日本語](https://detongz.github.io/video-api-cost-calculator/ja/) · [Price data](data/video-pricing.json) · [llms.txt](llms.txt)

---

## Will a $10 video budget cover five shots?

**Five takes plus four retakes** fit this example. Assume five seconds per take on Seedance 2.5 Overseas at 720p, no reference video, 103,000 tokens per take and the [Dec 25 list rate](https://api.hop-base.com/api/v1/models/pricing) of $10.70 per million at 1×.

| Paid takes | Estimated spend | Compared with $10 |
| ---: | ---: | ---: |
| 5 | $5.5105 | $4.4895 left |
| 9 | $9.9189 | $0.0811 left |
| 10 | $11.0210 | $1.0210 over |

Change **Generation budget** to run your own numbers. The calculator uses the unrounded unit price. Measured token counts and account rates can change this result.

Before paying, [check your key’s model access](https://detongz.github.io/video-api-cost-calculator/#results-next-step) and compare the credit and fees at checkout. The $10 example is a generation budget. For a rate question, [open a public GitHub draft](https://github.com/detongz/video-api-cost-calculator/issues/new?title=Video%20rate%20check&body=Model%20ID%3A%20%0ATier%3A%20%0AWhich%20billing%20unit%20applies%3F). Share only the public model and tier. Leave out keys, prompts, bills and task IDs.

[Create an account to check model access](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=video_budget_preflight). On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. I may earn a commission on qualifying purchases at no extra cost to you.<br>
[Backup registration link without campaign tags](https://api.hop-base.com/login?tab=register&inv=d8cb8ays)

## Live Micro-Tools (Pure Frontend, Zero External CDN)

- **[What does one approved shot cost?](https://detongz.github.io/video-api-cost-calculator/?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=2#approved-cost)** Try two five-second Seedance 2.5 takes at 720p without a video reference. Change **Approved shots** from 1 to 2 to compare shipping one cut with using both.
  - Example at the Dec 25 list rate and a 1.0 multiplier. At an estimated 103,000 video tokens per take and $10.70 per million, the two takes cost $2.2042 in total. Keep one and the full $2.2042 goes to that shot. Keep both and the cost is $1.1021 each.
  - Match the model, tier, duration and take count to your batch. Select **My settled bill (USD)** and include paid takes you discarded. For Seedance, use `usage.cost_usd` once per task. The same charge appears in CNY under `usage.cost`. Leave the total blank while any charge or refund is pending.
  - Changing the batch or returning to the estimate clears the bill entries. They stay out of shared links and local storage. Changing duration also clears the custom token count.

- **Nano Banana 3 Batch Calculator** — https://detongz.github.io/video-api-cost-calculator/#nano-banana-3-batch
  - Input `1–1000` images and pick `1K` ($0.0336), `2K` ($0.0504), or `4K` ($0.1134) per-image reference tiers (live-verified from `https://api.hop-base.com/api/v1/models/pricing` on 2026-12-25) to get total list cost and a safe batch split honoring per-request `n` caps (`1K` `n ≤ 10`, `2K` `n ≤ 5`, `4K` `n ≤ 2`).
  - One-click safe cURL copy (`POST /v1/images/generations`) plus the **4 parameters that return `400`** (`mask`, `background: "transparent"`, `stream: true`, over-cap `n`) and the official **all-or-nothing** rule (images in a request generate in parallel; if any image fails, the whole request fails and is not billed).
- **DeepSeek V4.1 Flash Realtime Peak / Off-Peak Clock** — https://detongz.github.io/video-api-cost-calculator/#deepseek-peak-clock
  - Converts browser real time to `UTC+8` (Beijing) and shows `PEAK 1x` (Mon–Fri `09:00–12:00` and `14:00–18:00` UTC+8) vs `OFF-PEAK 0.5x` (all other weekday hours and all weekend hours), next switch countdown, and a live output-token estimate.
  - Follows **DeepSeek's official public peak/off-peak time policy** (official public schedule, **not** an exclusive HopBase promotion); peak official list rates `$0.2941` in / `$0.005882` cached / `$1.1765` out per 1M tokens, with key group rate on top (`usage.cost_usd` for non-streaming reconciliation).

---

## December 2026 Seedance 2.5 vs Kling 4.0 vs Wan 3.0 API Pricing & Billing Units

Synced directly from `GET https://api.hop-base.com/api/v1/models/pricing` on **`2026-12-25`** (39 HopBase video models: 29 per-second, 10 per-1M-video-tokens; Seedance 2.6 IDs on HopBase: **0**). All figures are unmodified official USD list prices.

<!-- README_CATALOG_TABLE:START -->
| Model ID | Family | Billing Unit | Live Official Tier Rates (USD) | Est. 10s @ Default Tier | Endpoint Path (Gotcha) |
| --- | --- | --- | --- | --- | --- |
| `doubao-seedance-2-0-260128-a` | ByteDance Seedance | Per 1M video tokens | `1080p_no_ref: $7.500/1M tok · 1080p_with_ref: $4.559/1M tok · 480p_no_ref/720p_no_ref: $6.765/1M tok · 480p_with_ref/720p_with_ref: $4.118/1M tok` | `~$1.39` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `doubao-seedance-2-0-fast-260128-a` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $5.441/1M tok · 480p_with_ref/720p_with_ref: $3.235/1M tok` | `~$1.12` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `doubao-seedance-2-0-mini-260615-a` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $3.382/1M tok · 480p_with_ref/720p_with_ref: $2.059/1M tok` | `~$0.70` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `doubao-seedance-2-5-260628-a` | ByteDance Seedance | Per 1M video tokens | `1080p_no_ref: $11.324/1M tok · 1080p_with_ref: $6.765/1M tok · 480p_no_ref/720p_no_ref: $10.294/1M tok · 480p_with_ref/720p_with_ref: $6.176/1M tok · +2 more tiers` | `~$2.12` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `doubao-seedance-2-5-flash-261115-a` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $6.765/1M tok · 480p_with_ref/720p_with_ref: $4.118/1M tok` | `~$1.39` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `dreamina-seedance-2-0-260128` | ByteDance Seedance | Per 1M video tokens | `1080p_no_ref: $7.700/1M tok · 1080p_with_ref: $4.700/1M tok · 480p_no_ref/720p_no_ref: $7.00/1M tok · 480p_with_ref/720p_with_ref: $4.300/1M tok · +2 more tiers` | `~$1.44` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `dreamina-seedance-2-0-260128-sr` | ByteDance Seedance | **Per output second** (SR upscaler) | `1080p_per_second: $0.2544/s · 1080p_with_ref_per_second: $0.1588/s · 4k_per_second: $0.7206/s · 4k_with_ref_per_second: $0.4412/s` | `$2.5441` @ `1080p_per_second` *(exact)* | `/v1/video/generate` |
| `dreamina-seedance-2-0-fast-260128` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $5.600/1M tok · 480p_with_ref/720p_with_ref: $3.300/1M tok` | `~$1.15` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `dreamina-seedance-2-0-mini-260615` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $3.500/1M tok · 480p_with_ref/720p_with_ref: $2.100/1M tok` | `~$0.72` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `dreamina-seedance-2-5-260628` | ByteDance Seedance | Per 1M video tokens | `1080p_no_ref: $11.700/1M tok · 1080p_with_ref: $7.00/1M tok · 480p_no_ref/720p_no_ref: $10.700/1M tok · 480p_with_ref/720p_with_ref: $6.400/1M tok · +2 more tiers` | `~$2.20` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `dreamina-seedance-2-5-260628-sr` | ByteDance Seedance | **Per output second** (SR upscaler) | `1080p_per_second: $0.3804/s · 1080p_with_ref_per_second: $0.2324/s · 4k_per_second: $1.0304/s · 4k_with_ref_per_second: $0.6244/s` | `$3.8044` @ `1080p_per_second` *(exact)* | `/v1/video/generate` |
| `dreamina-seedance-2-5-flash-261115` | ByteDance Seedance | Per 1M video tokens | `480p_no_ref/720p_no_ref: $7.00/1M tok · 480p_with_ref/720p_with_ref: $4.300/1M tok` | `~$1.44` no-ref @ `720p_no_ref` * | `/v1/video/generate` |
| `kling-avatar` | Kuaishou Kling | Per output second | `avatar_1080p: $0.1176/s · avatar_720p: $0.0588/s` | `$0.5882` @ `avatar_720p` *(exact)* | `/v1/video/generate` |
| `kling-lip-sync` | Kuaishou Kling | Per output second | `lip_sync: $0.0147/s` | `$0.1471` @ `lip_sync` *(exact)* | `/v1/video/generate` |
| `kling-o1` | Kuaishou Kling | Per output second | `1080p_silent_noref: $0.1176/s · 1080p_silent_ref/2k_silent_noref/multi_elements_1080p: $0.1765/s · 2k_silent_ref/4k_silent_noref/multi_elements_2k: $0.2647/s · 4k_silent_ref/multi_elements_4k: $0.3971/s · +2 more tiers` | `$0.8824` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v1-6` | Kuaishou Kling | Per output second | `1080p_silent_noref: $0.1029/s · 2k_silent_noref/multi_elements_1080p: $0.1471/s · 4k_silent_noref: $0.2206/s · 720p_silent_noref: $0.0588/s · +3 more tiers` | `$0.5882` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v2-0` | Kuaishou Kling | Per output second | `1080p_silent_noref: $0.1029/s · 2k_silent_noref: $0.1471/s · 4k_silent_noref: $0.2206/s · 720p_silent_noref: $0.0588/s` | `$0.5882` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v2-1` | Kuaishou Kling | Per output second | `1080p_silent_noref: $0.1029/s · 2k_silent_noref: $0.1471/s · 4k_silent_noref: $0.2206/s · 720p_silent_noref: $0.0588/s` | `$0.5882` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v2-5-turbo` | Kuaishou Kling | Per output second | `1080p_silent_noref: $0.0735/s · 720p_silent_noref: $0.0441/s` | `$0.4412` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v2-6` | Kuaishou Kling | Per output second | `1080p_audio_noref: $0.1471/s · 1080p_silent_noref/motion_control_720p: $0.0735/s · 2k_audio_noref: $0.2206/s · 2k_silent_noref: $0.1103/s · +6 more tiers` | `$0.4412` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v2-6-motion-control` | Kuaishou Kling | Per output second | `motion_control_1080p: $0.1176/s · motion_control_720p: $0.0735/s` | `$0.7353` @ `motion_control_720p` *(exact)* | `/v1/video/generate` |
| `kling-v3` | Kuaishou Kling | Per output second | `1080p_audio_noref/motion_control_1080p: $0.1765/s · 1080p_silent_noref: $0.1176/s · 2k_audio_noref: $0.2206/s · 2k_silent_noref: $0.1471/s · +5 more tiers` | `$0.8824` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v3-motion-control` | Kuaishou Kling | Per output second | `motion_control_1080p: $0.1765/s · motion_control_2k: $0.2647/s · motion_control_4k: $0.3971/s · motion_control_720p: $0.1324/s` | `$1.3235` @ `motion_control_720p` *(exact)* | `/v1/video/generate` |
| `kling-v3-omni` | Kuaishou Kling | Per output second | `1080p_audio_noref/2k_silent_noref: $0.1471/s · 1080p_audio_ref/1080p_silent_ref/2k_audio_noref/multi_elements_1080p: $0.1765/s · 1080p_silent_noref/720p_audio_noref: $0.1176/s · 2k_audio_ref/2k_silent_ref/multi_elements_2k: $0.2206/s · +3 more tiers` | `$0.8824` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v3-turbo` | Kuaishou Kling | Per output second | `1080p_voice_noref: $0.1471/s · 2k_voice_noref: $0.1765/s · 4k_voice_noref: $0.2118/s · 720p_voice_noref: $0.1176/s` | `$1.1765` @ `720p_voice_noref` *(exact)* | `/v1/video/generate` |
| `kling-v4` | Kuaishou Kling | Per output second | `1080p_audio_noref/1080p_silent_noref: $0.2206/s · 720p_audio_noref/720p_silent_noref: $0.1471/s` | `$1.4706` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v4-5-preview` | Kuaishou Kling | Per output second | `1080p_audio_noref/1080p_silent_noref: $0.2206/s · 480p_audio_noref/480p_silent_noref: $0.0588/s` | `$2.2059` @ `1080p_silent_noref` *(exact)* | `/v1/video/generate` |
| `kling-v4-flash` | Kuaishou Kling | Per output second | `720p_audio_noref/720p_silent_noref: $0.0882/s` | `$0.8824` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `happyhorse-1.1-i2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happyhorse-1.1-r2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happyhorse-1.1-t2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happywan` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0441/s · 720p: $0.0882/s` | `$0.8824` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happywan-prime` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.2647/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `wan3.0-video` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0441/s · 720p: $0.0882/s` | `$0.8824` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `wan3.0-video-prime` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.2647/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `MiniMax-H3` | MiniMax Hailuo | Per output second | `2k: $0.1300/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-Max` | MiniMax Hailuo | Per output second | `480p: $0.0500/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-SelfHosted` | MiniMax Hailuo | Per output second | `1080p: $0.0735/s · 2k: $0.0919/s · 480p: $0.0437/s · 4k: $0.1103/s · +1 more tiers` | `$0.5515` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-SelfHosted-Lite` | MiniMax Hailuo | Per output second | `2k: $0.1300/s · 480p: $0.0500/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
<!-- README_CATALOG_TABLE:END -->

*\* Seedance native models bill strictly by `usage.completion_tokens ÷ 1,000,000 × tier_rate`. The 10s 720p estimate above uses ByteDance / HopBase's published benchmark of `~309,000 tokens per 15s` (`~206,000 tok` for 10s) at 480p/720p only. No unverified 1080p/4K token multiplier is fabricated — pass your measured `--tokens` count from a task response for 1080p/4K clips.*

> **Full 39-model dataset:** see [`data/video-pricing.json`](data/video-pricing.json) for every Kling 1.6–4.5, Motion Control, Lip Sync, HappyWan, Seedance China/Overseas, and MiniMax H3 tier.

---

<!-- SEEDANCE26:START -->
## Seedance 2.6 & 2.6 Flash API Pricing — Verified Market Benchmark (2026-12-25)

> **HopBase availability (re-checked via `GET https://api.hop-base.com/api/v1/models/pricing` on 2026-12-25): 0 Seedance 2.6 / 2.6 Flash model IDs.** HopBase currently sells **Seedance 2.0, 2.5, and 2.5 Flash** only (12 Seedance IDs including 2 SR upscalers; 179 unique model IDs overall). **Do NOT top up on HopBase expecting to call Seedance 2.6** — for 2.6 today use Replicate or HiAPI below. `seedance_2_6_market_benchmark` in [`data/video-pricing.json`](data/video-pricing.json) stores this benchmark separately from `models` so neither the calculator nor the CLI ever emits a 2.6 call against HopBase.

**Comparable basis (5s / 15s, 720p, no video reference input):** BytePlus official formula `tokens = (input_video_s + output_s) × W × H × fps ÷ 1024` with `1280×720` at `24 fps` gives **21,600 tokens/s** (`5s = 108,000` tokens, `15s = 324,000` tokens). Cross-checked against BytePlus official 5s examples (`$1.264` for 2.6, `$0.508` for 2.6 Flash) and Replicate published per-second prices. All figures are official USD list prices before group multipliers; limited-time promos are shown in their own column.

| Provider / Series | Model ID(s) | Status | 720p No-Video-In List Rate | 5s List | 15s List | Promo & Discounted Price | Notes & Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Replicate (Seedance 2.6) | `bytedance/seedance-2.6` | online | `$0.2527/s` | $1.2635 | $3.7905 | None | non_video_in 4K $1.22/s; video_in (video reference input) 720p $1.0584/s, 4K $5.08/s. No 1080p option on Replicate 2.6 (resolution enum: 720p, 4k). Official model on Replicate, per output second (metric: video_output_duration_seconds), non_video_in tier. Duration 4–30s (or -1 smart duration, default 5). No public discount (current_description: null). [Source](https://replicate.com/bytedance/seedance-2.6) |
| HiAPI (Seedance 2.6) | `seedance-2.6/text-to-video`<br>`seedance-2.6/image-to-video`<br>`seedance-2.6/reference-to-video` | online | `$0.361/s` | $1.805 | $5.415 | **20% off (Seedance 2.6 New Model Launch)**: `$0.2888/s` (5s `$1.444`, 15s `$4.332`) — Expires 2026-12-26T04:13:24Z (2026-12-26 12:13:24 BJT / UTC+8) | List 1080p $0.8888/s, 4K $1.4442/s; 20% off 1080p $0.71104/s, 4K $1.15536/s. All 3 routes online in models.json (pricing.from = 0.361 USD/s; $1 = 2,000 credits). List is +42.86% above Replicate list; even after 20% off, $0.2888/s is still +14.29% above Replicate's $0.2527/s list (+$0.1805 per 5s, +$0.5415 per 15s). reference-to-video also bills input reference video seconds (output + reference duration, <=30s cap); no-reference comparison uses t2v rate. [Source](https://hiapi.ai/en/models/seedance-2.6-text-to-video) · [Promo terms](https://hiapi.ai/en/promotions/seedance-2-6-launch) |
| BytePlus ModelArk (official upstream anchor) (Seedance 2.6) | `dreamina-seedance-2-6-261215` | online *(upstream anchor)* | `$11.70/1M tok (= $0.25272/s @ 21,600 tok/s)` | $1.2636 (official 5s example $1.264) | $3.7908 | None | No video input list: 1080p $12.80/1M tok, 4K $5.20/1M tok (per-1M-token rate differs by resolution because token consumption scales with pixels). With video input list: 720p $7.00, 1080p $7.70, 4K $3.20 /1M tok. Upstream official USD token list anchor (not a reseller gateway). No video input = $11.70/1M tokens; official 5s example $1.264/video and $0.253/s cross-check the 21,600 tok/s formula. No list discount on standard 2.6. [Source](https://docs.byteplus.com/en/docs/modelark/model-pricing) |
| Replicate (Seedance 2.6 Flash) | `bytedance/seedance-2.6-flash` | online | `$0.1015/s` | $0.5075 | $1.5225 | None | non_video_in 1080p $0.2041/s (no 4K tier); video_in 720p $0.4234/s, 1080p $0.8506/s. Resolution enum: 720p (default), 1080p. Official model on Replicate, non_video_in per output second; duration 4–30s (or -1). No public discount (current_description: null). [Source](https://replicate.com/bytedance/seedance-2.6-flash) |
| BytePlus ModelArk (official upstream anchor) (Seedance 2.6 Flash) | `dreamina-seedance-2-6-flash-261215` | online *(upstream anchor)* | `$4.70/1M tok (= $0.10152/s @ 21,600 tok/s)` | $0.5076 (official 5s example $0.508) | $1.5228 | **Limited-time 20% off (BytePlus upstream only)**: `$3.76/1M tok (= $0.081216/s)` (5s `$0.40608`, 15s `$1.21824`) — Enterprise ends 2027-01-31 24:00 UTC+8; Individual ends 2027-01-14 24:00 UTC+8 | No video input list (original price): 480p $5.20, 1080p $4.20 /1M tok (20% off $4.16 and $3.36); with video input list: 480p $3.20, 720p $2.80, 1080p $2.50 /1M tok. Upstream official list anchor. List 720p is $4.70/1M tok (official 5s example $0.508/video, $0.102/s); 20% off brings 720p to $3.76/1M tok. Upstream promo prices are NOT available via HopBase or HiAPI. [Source](https://docs.byteplus.com/en/docs/modelark/model-pricing) |
| HiAPI (Seedance 2.6 Flash) | `seedance-2.6-flash/text-to-video`<br>`seedance-2.6-flash/image-to-video`<br>`seedance-2.6-flash/reference-to-video` | online | `$0.0907/s` | $0.4535 | $1.3605 | **20% off (Seedance 2.6 Flash Launch)**: `$0.07256/s` (5s `$0.3628`, 15s `$1.0884`) — Expires 2026-12-31T15:37:21Z (2026-12-31 23:37:21 BJT / UTC+8) | List 480p $0.0577/s, 1080p $0.1962/s; 20% off 480p $0.04616/s, 1080p $0.15696/s. r2v with reference video URLs list $0.0352/$0.059/$0.117 (20% off $0.02816/$0.0472/$0.0936). models.json pricing.from ($0.0577 t2v/i2v, $0.0352 r2v) is the starting tier, not 720p. NEW vs 2026-12-24 baseline: all 3 Flash routes moved from coming_soon to online (native 1080p, 4–30s; -1 auto duration at 720p only; changelog 2026-12-24T15:34:42Z). Even list $0.0907/s is 10.64% below Replicate Flash $0.1015/s; with 20% off, $0.07256/s is 28.51% below Replicate list (5s saves $0.1447, 15s saves $0.4341); 1080p promo $0.15696/s is 23.10% below Replicate 1080p $0.2041/s. [Source](https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video) · [Promo terms](https://hiapi.ai/en/promotions/seedance-2-6-flash-launch) |
| OpenRouter (Seedance 2.6 & 2.6 Flash) | N/A | not_listed | `N/A (0 Seedance models)` | N/A | N/A | None | N/A GET https://openrouter.ai/api/v1/models returned 489 models on 2026-12-25; case-insensitive search of id and name for 'seedance' matched 0. Neither Seedance 2.6 nor 2.6 Flash is listed on OpenRouter. [Source](https://openrouter.ai/api/v1/models) |

### HiAPI 20% Off Windows vs. Replicate (2026-12-25 Promo Check)

- **Standard 2.6 exact expiry:** `2026-12-26T04:13:24Z` = **2026-12-26 12:13:24 Beijing time (UTC+8)** (HiAPI `<time>` tag `2026-12-26T04:13:24.000Z`; range text `Dec 19, 2026 - Dec 26, 2026`; window `2026-12-19T04:13:24Z` to `2026-12-26T04:13:24Z`).
- **Standard 2.6 list price:** HiAPI 720p `$0.361/s` (5s `$1.805`, 15s `$5.415`) is **+42.86%** above Replicate `non_video_in` `$0.2527/s` (5s `$1.2635`, 15s `$3.7905`).
- **Standard 2.6 20% off price:** HiAPI 720p `$0.2888/s` (5s `$1.444`, 15s `$4.332`) is **still +14.29% above Replicate list** (`+$0.1805`/5s, `+$0.5415`/15s).
- **2.6 competitor list-price range (excl. promos):** **`$0.2527–$0.361/s`**, **5s `$1.2635–$1.805`**, **15s `$3.7905–$5.415`**. Including standard promos, the lowest 5s 2.6 price is still Replicate's `$1.2635` (HiAPI standard promo `$1.444` is higher).
- **Scope & billing gotchas:** Standard 2.6 promo covers `seedance-2.6` text/image/reference-to-video only. Standard `reference-to-video` bills `output duration + total reference video duration` (capped at 30s); Replicate 2.6 has **no 1080p tier** (`720p` or `4k` only, unlike HiAPI/BytePlus).
- **NEW — 2.6 Flash on HiAPI (was `coming_soon` on 12/24, now `online`):** All 3 HiAPI Flash routes are live with native 1080p and 4–30s, under a **separate 20% off launch promo** ending **`2026-12-31T15:37:21Z`** (**2026-12-31 23:37:21 BJT**, `<time>` `2026-12-31T15:37:21.000Z`).
- **2.6 Flash price war flip:** Replicate `bytedance/seedance-2.6-flash` is **`$0.1015/s`** at 720p `non_video_in` (5s **`$0.5075`**, 15s **`$1.5225`**, no public discount; 1080p `$0.2041/s`). HiAPI Flash 720p **list `$0.0907/s`** is already **10.64% cheaper** than Replicate, and **20% off `$0.07256/s`** (5s **`$0.3628`**, 15s **`$1.0884`**) is **28.51% cheaper** (1080p promo `$0.15696/s` is **23.10% cheaper** than Replicate 1080p). Caution: `models.json` `pricing.from` (`$0.0577` t2v/i2v, `$0.0352` r2v) is the starting tier, **not 720p**.
- **OpenRouter:** **0 Seedance models** (0 of 489 on 2026-12-25).

### Existing HopBase Seedance 2.5 / 2.0 Models (same 1280x720 token basis)

Same `1280×720 @ 24fps` (`21,600 tok/s`) conversion, official USD list price (`720p_no_ref`, before group multiplier):

| HopBase Model ID | 720p No-Ref Rate ($/1M tok) | 5s (108,000 tok) | 15s (324,000 tok) |
| --- | --- | --- | --- |
| `dreamina-seedance-2-5-260628` | $10.7/1M tok | $1.1556 | $3.4668 |
| `dreamina-seedance-2-5-flash-261115` | $7/1M tok | $0.7560 | $2.2680 |
| `dreamina-seedance-2-0-260128` | $7/1M tok | $0.7560 | $2.2680 |
| `dreamina-seedance-2-0-fast-260128` | $5.6/1M tok | $0.6048 | $1.8144 |
| `dreamina-seedance-2-0-mini-260615` | $3.5/1M tok | $0.3780 | $1.1340 |

- **CLI check (market benchmark, never sent to HopBase):** `python3 video_cost.py --market-seedance26` (add `--json` for machine-readable output).
- **Primary campaign CTA (partner referral link, disclosed):** [Open HopBase Console (Seedance 2.5 / 2.0 available now — no 2.6 yet)](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=tool&utm_campaign=video_api_cost_calc_seedance26) — use for Seedance 2.5 / 2.0 or other listed HopBase models; **2.6 is not on HopBase yet**.
- On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.
- [Backup registration link without campaign tags](https://api.hop-base.com/login?tab=register&inv=d8cb8ays)
- **Top-up vs. generation cost — minimum deposit $10 (~$10.67 w/ card fee):** Calculator, benchmark, and snippet figures cover generation charges only and exclude deposits and card fees. In a Dec 23, 2026 card checkout preview, self-paid top-ups showed a $10 minimum deposit plus a $0.67 card fee ($10.67 charged for $10 credit). Amounts and other payment methods vary by account; sign in to the console to check the live top-up page before paying: https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=tool&utm_campaign=video_api_cost_calc_seedance26
- **Partner disclosure:** Partner / referral link (disclosed): the maintainer may earn a referral commission from HopBase at no extra cost to you; your list pricing is unchanged. Clean official pricing: https://hop-base.com/pricing. Clean link without referral code: https://api.hop-base.com/login
- **Quickstart (Japanese):** [日本語クイックスタート](https://detongz.github.io/video-api-cost-calculator/ja/#seedance26) · **Raw JSON benchmark:** [`seedance_2_6_market_benchmark` in `video-pricing.json`](data/video-pricing.json)
<!-- SEEDANCE26:END -->

---

## Critical Billing Unit & Endpoint Gotchas

1. **Token-billed vs. per-second gotcha (do not compare raw numbers directly)**
   - **Per-second models** (29 models: Kling, Alibaba Wan 3.0 / HappyHorse 1.1, MiniMax Hailuo H3, and **Seedance Super-Resolution `-sr`**) charge exact `duration_seconds × rate_per_second`.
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

- **100% live-verified official list prices (`2026-12-25`)** synced directly from `https://api.hop-base.com/api/v1/models/pricing` (`data/video-pricing.json`).
- **Explicit pricing formula & group multiplier:** `list_price × group_multiplier` — this calculator displays official `list_price` at `group_multiplier = 1.0` (per-second: `duration_seconds × list_price × group_multiplier`; Seedance tokens: `usage.completion_tokens ÷ 1,000,000 × list_price × group_multiplier`). Your account/group discount factor (`group_multiplier`) is quoted per customer and shown in the signed-in Model Plaza; HopBase Usage CSV reconciles `official cost × discount ÷ exchange rate = charged amount`.
- **Honest availability note:** HopBase currently serves Seedance 2.0/2.5; Seedance 2.6 market benchmark shown for comparison.
- **0-billing preflight check:** `curl -sS https://api.hop-base.com/v1/models -H "Authorization: Bearer $HOPBASE_API_KEY"` lists model IDs available to your API key's groups without creating a generation task (`0` generation tokens billed). Confirm access to IDs like `dreamina-seedance-2-5-260628` or `kling-v4-5-preview` before submitting paid jobs.
- **Lost the response to a video request?** With an ID, resume polling the same task. For a Seedance submission without an ID, check the [task list](https://hop-base.com/en/docs/media/seedance#task-list) and account usage before submitting again. On a shared account, a single new job with the same model could belong to someone else. If two submissions both complete successfully, each has its own charge. Failed tasks cost zero.
- **Link attribution.** The calculator keeps the first visit’s campaign tags in `first_touch` in local storage. An untagged visit stays `unknown` there. In that case the registration buttons retain their own tool campaign. The backup link always omits campaign tags.
- **Zero fabricated multipliers** — exact formulas shown verbatim in both web UI and CLI.
- **Side-by-side 4-model workbench** with shareable deep-link URLs (`?models=...&tiers=...&sec=10&clips=100`).
- **Copyable cURL & Python async polling snippets** mapped to each model's real endpoint.
- **Zero-dependency Python 3.8+ CLI** (`video_cost.py`) and price sync script (`scripts/sync_pricing.py`).
- **Static HTML + `FAQPage` JSON-LD + `llms.txt`** so search engines, no-JS browsers, and AI search agents read all 39 HopBase models and billing rules cleanly, plus a static no-JS Seedance 2.6 market benchmark.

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

# List all 39 HopBase video models (or filter by vendor: seedance, kling, alibaba, minimax)
python3 video_cost.py --list
python3 video_cost.py --list --vendor kling

# Output JSON for CI / FinOps pipelines (or add --live to query the API directly)
python3 video_cost.py --json

# Print the verified 2026-12-25 Seedance 2.6 / 2.6 Flash market benchmark (never queried as a HopBase model)
python3 video_cost.py --market-seedance26
```

---

## Syncing Latest Official Prices

```bash
# Refresh data/video-pricing.json from the live HopBase pricing API
python3 scripts/sync_pricing.py

# Refresh both data/video-pricing.json AND the static fallback table in index.html
python3 scripts/sync_pricing.py --update-html
# ^ Regenerates data/video-pricing.json AND marked generated blocks in index.html, ja/index.html, README.md, llms.txt

# Run offline unit / mock / link / snippet tests
python3 scripts/test_calculator.py
```

---

## FAQ

### What if Kling lip-sync outputs a four-second clip?

[Kling lip-sync](https://hop-base.com/en/docs/media/kling#billing) has a five-second billing minimum. The browser and CLI both apply that floor to shorter clips.

### Why is Seedance 2.5 4K cheaper per million tokens than 720p?
Because Seedance 2.5 bills per **video token**, not per second. A 4K clip outputs substantially more tokens per second than a 720p clip, so ByteDance sets a lower unit rate per 1M tokens (`$4.70` vs `$10.70` without video reference on overseas `dreamina-seedance-2-5-260628`). Always multiply by your actual `usage.completion_tokens` (or check `usage.cost_usd` in the task response) rather than assuming 4K is cheaper per second.

### What is the cheapest 720p/768p AI video API per second in December 2026?
Among the 29 per-second models in the `2026-12-25` live catalog:
- `MiniMax-H3-SelfHosted` at `768p`: **`$0.0551/s`** (`$0.5515` / 10s; typical 3–6 min async render)
- `kling-avatar` at `720p` (digital human only): **`$0.0588/s`** (`$0.5882` / 10s)
- `MiniMax-H3` at `768p`: **`$0.0800/s`** (`$0.8000` / 10s)
- `kling-v4-flash`, `kling-v3` (silent), `wan3.0-video`, and `happywan` at `720p`: **`$0.0882/s`** (`$0.8824` / 10s)

### Why do my Alibaba Wan 3.0 API calls return HTTP 404?
Alibaba Wan 3.0 and HappyHorse 1.1 mirror DashScope's native paths (`/api/v1/services/aigc/video-generation/video-synthesis` and `/api/v1/tasks/{task_id}`). Point your client base URL to `https://api.hop-base.com` **without** `/v1`, otherwise your request becomes `/v1/api/v1/...`.

### Does Kling 4.0 charge extra for audio generation?
No. In the live `2026-12-25` catalog, `kling-v4` and `kling-v4-flash` list identical rates for `*_audio_noref` and `*_silent_noref` (`$0.1471/s` at 720p and `$0.2206/s` at 1080p for `kling-v4`; `$0.0882/s` at 720p for `kling-v4-flash`). By contrast, `kling-v3` charges more for audio at 720p/1080p/2K.

### Does HopBase have Seedance 2.6 or Seedance 2.6 Flash?
No — as re-checked against `https://api.hop-base.com/api/v1/models/pricing` on **`2026-12-25`**, HopBase lists **0** Seedance 2.6 or 2.6 Flash model IDs. Its Seedance family has **12** model IDs, all **Seedance 2.0, 2.5, 2.5 Flash, or SR upscalers**. Do not top up on HopBase expecting to call 2.6. For 2.6 today, Replicate lists `bytedance/seedance-2.6` at `$0.2527/s` and 2.6 Flash at `$0.1015/s` (see the benchmark table above).

### Is HiAPI's 20% off Seedance 2.6 promo cheaper than Replicate?
For **standard Seedance 2.6, No**: HiAPI 20% off drops 720p from `$0.361/s` list to `$0.2888/s` (5s `$1.805` → `$1.444`), which is **still 14.29% more expensive than Replicate's `$0.2527/s` list** (`$1.2635`/5s). That promo ends at **`2026-12-26T04:13:24Z`** (Beijing **`2026-12-26 12:13:24`**).

**For Seedance 2.6 Flash, Yes — HiAPI Flash is now live and cheaper:** as of `2026-12-25`, all three HiAPI Flash routes moved from `coming_soon` to `online` (native 1080p, 4–30s) with their own separate **20% off** promo (`2026-12-24T15:37:21Z` → **`2026-12-31T15:37:21Z`**, Beijing **`2026-12-31 23:37:21`**). HiAPI Flash 720p list `$0.0907/s` is already **10.64% below** Replicate Flash's `$0.1015/s`, and the 20% off price **`$0.07256/s`** (5s `$0.3628`, 15s `$1.0884`) is **28.51% below** Replicate's 720p list.

### How do I verify actual spend per generated video clip?
For [Seedance](https://hop-base.com/en/docs/media/seedance#billing), use the final `usage.cost_usd` for each distinct task ID. It already includes the group rate. Three polls of one job give one amount. Only subtract a posted refund if the total has not already accounted for it.

---

## Data Provenance & Disclosure

- **Official Pricing API (no auth required)**: https://api.hop-base.com/api/v1/models/pricing
- **Clean Official Site & Pricing Page**: https://hop-base.com/ · https://hop-base.com/pricing
- [Create a HopBase account](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=github_tools_oss&utm_content=video_api_cost_calculator). I may earn a commission on qualifying purchases through either referral link at no extra cost to you.
- [Backup registration link without campaign tags](https://api.hop-base.com/login?tab=register&inv=d8cb8ays)
- Clean link without referral code [for existing accounts](https://api.hop-base.com/login)
- On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.
- **Minimum Top-Up vs. Per-Clip Generation Cost**: All calculator, CLI, and snippet estimates cover **generation charges only** and exclude deposits and payment fees. If existing balance or approved test credits do not cover a task, self-paid top-ups showed a **$10 minimum deposit** in a Dec 23, 2026 card checkout preview — **$0.67** card fee, or **$10.67** charged for **$10** in credit. Amounts and other payment methods vary by account; sign in to your HopBase console to check the live top-up page before paying.

## License

[MIT](LICENSE)
