# AI Video API Cost Calculator

**Out of credits? [Check a $35 budget for ten 1080p takes](https://detongz.github.io/video-api-cost-calculator/?example=overage35#approved-cost).** Compare the cost of two extra takes with three. This five-second Seedance 2.5 example assumes 243,000 video tokens per take, no reference input and a 1× rate. Replace the estimate with your own token usage. No account needed to calculate.

[Plan five takes on a $10 budget](https://detongz.github.io/video-api-cost-calculator/?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=5#approved-cost) and see how many retakes fit. Compare **39 HopBase video models** at USD list rates, then use your settled bill to calculate what each approved shot cost.

**Live Calculator** · [All models](https://detongz.github.io/video-api-cost-calculator/) · [日本語](https://detongz.github.io/video-api-cost-calculator/ja/) · [Price data](data/video-pricing.json) · [llms.txt](llms.txt)

---

## [Cost per Usable Clip & Two-Stage Routing](https://detongz.github.io/video-api-cost-calculator/#usable-clip)

**Five seconds of Kling 4.5 Preview** with three drafts and one final cost **$1.9853** at [official list prices](https://hop-base.com/en/docs/models/kling-v4-5-preview) checked 2027-01-01. Four 1080p attempts cost **$4.412**. Rendering the drafts at 480p saves **$2.4267 (55.00%)**. This assumes the same number of attempts either way. A new render can change the result.

| Route for one delivered clip | USD calculation |
| --- | --- |
| Blind 1080p retakes | (drafts + finals) × billed seconds × 1080p rate |
| 480p drafts → 1080p final | billed seconds × (drafts × 480p rate + finals × 1080p rate) |
| Custom economy | (economy retakes + finals) × (output seconds × rate + reference seconds × input rate) |

Count all paid attempts for one usable clip, including any repeated final renders. Rates come from the [HopBase catalog](https://hop-base.com/pricing) and use the precision published on the linked model pages. The public pricing feed can carry more decimals. Excludes image fees, payment fees and deposits.

- [Kling 4.5 Preview](https://hop-base.com/en/docs/models/kling-v4-5-preview) accepts 3–45s, defaults to 1080p ($0.2206/s) and supports 480p ($0.05882/s). Kling cannot take reference video. Its estimate covers output only.
- [HappyWan](https://hop-base.com/en/docs/models/happywan) accepts 2–45s at 480p $0.0441/s, 720p $0.0882/s or 1080p $0.1765/s. Include input video seconds on every take.
- [MiniMax-H3-SelfHosted](https://hop-base.com/en/docs/models/MiniMax-H3-SelfHosted) accepts 4–15s at 480p $0.0437/s or 1080p $0.0735/s. Round reference time up to whole seconds. [MiniMax-H3](https://hop-base.com/en/docs/models/MiniMax-H3) costs $0.08/s at 768p or $0.13/s at 2K. Both bill reference seconds at the output rate.
- [Seedance 2.5 Overseas](https://hop-base.com/en/docs/media/seedance) bills per million video tokens. Without/with reference video the rates are $10.70/$6.40 at 720p and $11.70/$7.00 at 1080p. Use measured tokens in the main calculator.
- **External benchmarks (not hosted on HopBase).** [Meta Muse Video 2.0](https://dev.meta.ai/models/muse-video) at 720p costs $0.08/s plus $0.08/s of input video. A 5s render with a 5s reference costs $0.80 per take. The $0.01/s economy tier is a customizable assumption. At 5s with no input fees, nine retakes plus one final cost $0.50. Retake counts are examples, not measured quality differences.

```sh
python3 video_cost.py --usable-clip --seconds 5 --drafts 3 --finals 1
python3 video_cost.py --usable-clip --route MiniMax-H3-SelfHosted --seconds 5 --reference-seconds 5 --economy-rate 0.01 --economy-retakes 9 --economy-input-rate 0.08 --json
```

Actual charge = official list price × group multiplier. [Enterprise inquiries](https://hop-base.com/#contact). [Register with HopBase](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027) through this partner link and I may earn a commission at no extra cost to you.

### Sharing a creator link

Put tags before `#usable-clip` on either the English or Japanese calculator, for example
[this Instagram Reels link](https://detongz.github.io/video-api-cost-calculator/?utm_source=ig_reels&utm_medium=creator&utm_campaign=marceljedidi#usable-clip).

Signup buttons accept `utm_source`, `utm_medium`, `utm_campaign` and optional `utm_content`.
Use 1–64 ASCII letters, digits, dots, underscores or hyphens per value.
Missing or invalid values keep the defaults (`github`, `calculator`, `usable_clip_2027`, no content tag).
Both signup options keep `tab=register&inv=d8cb8ays`. The backup always omits UTM tags.

## Will a $10 video budget cover five shots?

**Five takes plus four retakes** fit this example. Assume five seconds per take on Seedance 2.5 Overseas at 720p, no reference video, 103,000 tokens per take and the [Jan 1 list rate](https://api.hop-base.com/api/v1/models/pricing) of $10.70 per million at 1×.

| Paid takes | Estimated spend | Compared with $10 |
| ---: | ---: | ---: |
| 5 | $5.5105 | $4.4895 left |
| 9 | $9.9189 | $0.0811 left |
| 10 | $11.0210 | $1.0210 over |

Change **Generation budget** to run your own numbers. The calculator uses the unrounded unit price. Measured token counts and account rates can change this result.

Before paying, [check your key’s model access](https://detongz.github.io/video-api-cost-calculator/#results-next-step) and compare the credit and fees at checkout. The $10 example is a generation budget. For a rate question, [open a public GitHub draft](https://github.com/detongz/video-api-cost-calculator/issues/new?title=Video%20rate%20check&body=Model%20ID%3A%20%0ATier%3A%20%0AWhich%20billing%20unit%20applies%3F). Share only the public model and tier. Leave out keys, prompts, bills and task IDs.

[Create an account to check model access](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027). On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. I may earn a commission on qualifying purchases at no extra cost to you.<br>

## Live Micro-Tools (Pure Frontend, Zero External CDN)

- **[What does one approved shot cost?](https://detongz.github.io/video-api-cost-calculator/?models=dreamina-seedance-2-5-260628&tiers=720p_no_ref&sec=5&clips=2#approved-cost)** Try two five-second Seedance 2.5 takes at 720p without a video reference. Change **Approved shots** from 1 to 2 to compare shipping one cut with using both.
  - Example at the Jan 1 list rate and a 1.0 multiplier. At an estimated 103,000 video tokens per take and $10.70 per million, the two takes cost $2.2042 in total. Keep one and the full $2.2042 goes to that shot. Keep both and the cost is $1.1021 each.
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

Synced directly from `GET https://api.hop-base.com/api/v1/models/pricing` on **`2027-01-01`** (39 HopBase video models: 29 per-second, 10 per-1M-video-tokens; Seedance 2.6 IDs on HopBase: **0**). All figures are unmodified official USD list prices.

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
| `kling-v4-5-preview` | Kuaishou Kling | Per output second | `1080p_audio_noref/1080p_silent_noref: $0.2206/s · 480p_audio_noref/480p_silent_noref: $0.05882/s` | `$2.2060` @ `1080p_audio_noref` *(exact)* | `/v1/video/generate` |
| `kling-v4-flash` | Kuaishou Kling | Per output second | `720p_audio_noref/720p_silent_noref: $0.0882/s` | `$0.8824` @ `720p_silent_noref` *(exact)* | `/v1/video/generate` |
| `happyhorse-1.1-i2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happyhorse-1.1-r2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happyhorse-1.1-t2v` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happywan` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0441/s · 720p: $0.0882/s` | `$0.8820` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `happywan-prime` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.2647/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `wan3.0-video` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.1765/s · 480p: $0.0441/s · 720p: $0.0882/s` | `$0.8824` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `wan3.0-video-prime` | Alibaba Wan / HappyHorse | Per output second | `1080p: $0.2647/s · 480p: $0.0662/s · 720p: $0.1324/s` | `$1.3235` @ `720p` *(exact)* | `/api/v1/services/aigc/video-generation/video-synthesis` **(no `/v1` base)** |
| `MiniMax-H3` | MiniMax Hailuo | Per output second | `2k: $0.1300/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-Max` | MiniMax Hailuo | Per output second | `480p: $0.0500/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-SelfHosted` | MiniMax Hailuo | Per output second | `1080p: $0.0735/s · 2k: $0.0919/s · 480p: $0.0437/s · 4k: $0.1103/s · +1 more tiers` | `$0.5510` @ `768p` *(exact)* | `/v1/video/generate` |
| `MiniMax-H3-SelfHosted-Lite` | MiniMax Hailuo | Per output second | `2k: $0.1300/s · 480p: $0.0500/s · 768p: $0.0800/s` | `$0.8000` @ `768p` *(exact)* | `/v1/video/generate` |
<!-- README_CATALOG_TABLE:END -->

*\* Seedance native models bill strictly by `usage.completion_tokens ÷ 1,000,000 × tier_rate`. The 10s 720p estimate above uses ByteDance / HopBase's published benchmark of `~309,000 tokens per 15s` (`~206,000 tok` for 10s) at 480p/720p only. No unverified 1080p/4K token multiplier is fabricated — pass your measured `--tokens` count from a task response for 1080p/4K clips.*

> **Full 39-model dataset:** see [`data/video-pricing.json`](data/video-pricing.json) for every Kling 1.6–4.5, Motion Control, Lip Sync, HappyWan, Seedance China/Overseas, and MiniMax H3 tier.

---

<!-- SEEDANCE26:START -->
## Seedance 2.6 / 2.6 Flash external list prices (2026-12-25 snapshot)

HopBase availability update (2027-01-01) · HopBase currently lists 0 Seedance 2.6 / 2.6 Flash model IDs (12 Seedance IDs total, all Seedance 2.0 / 2.5 or SR upscalers). HopBase sells Seedance 2.0 and 2.5 only — do NOT top up on HopBase expecting to call Seedance 2.6.

720p, 24 fps, no reference video, 21,600 tokens/s.

| Provider | API | USD list | 5s | 15s |
| --- | --- | ---: | ---: | ---: |
| [Replicate](https://replicate.com/bytedance/seedance-2.6) | Seedance 2.6 | $0.2527/s | $1.2635 | $3.7905 |
| [HiAPI](https://hiapi.ai/en/models/seedance-2.6-text-to-video) | Seedance 2.6 | $0.361/s | $1.805 | $5.415 |
| [BytePlus ModelArk (official upstream anchor)](https://docs.byteplus.com/en/docs/modelark/model-pricing) | Seedance 2.6 | $11.70/1M tok (= $0.25272/s @ 21,600 tok/s) | $1.2636 (official 5s example $1.264) | $3.7908 |
| [Replicate](https://replicate.com/bytedance/seedance-2.6-flash) | Seedance 2.6 Flash | $0.1015/s | $0.5075 | $1.5225 |
| [BytePlus ModelArk (official upstream anchor)](https://docs.byteplus.com/en/docs/modelark/model-pricing) | Seedance 2.6 Flash | $4.70/1M tok (= $0.10152/s @ 21,600 tok/s) | $0.5076 (official 5s example $0.508) | $1.5228 |
| [HiAPI](https://hiapi.ai/en/models/seedance-2.6-flash-text-to-video) | Seedance 2.6 Flash | $0.0907/s | $0.4535 | $1.3605 |
<!-- SEEDANCE26:END -->

---

## Critical Billing Unit & Endpoint Gotchas

1. **Token-billed vs. per-second gotcha (do not compare raw numbers directly)**
   - **Per-second models** (29 models: Kling, Alibaba Wan 3.0 / HappyHorse 1.1, MiniMax Hailuo H3, and **Seedance Super-Resolution `-sr`**) have a base output cost of `duration_seconds × rate_per_second` before any input charges.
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

- **100% live-verified official list prices (`2027-01-01`)** synced directly from `https://api.hop-base.com/api/v1/models/pricing` (`data/video-pricing.json`).
- Actual charge = official list price × group multiplier. [Enterprise inquiries](https://hop-base.com/#contact).
- **Honest availability note:** HopBase currently serves Seedance 2.0/2.5; Seedance 2.6 market benchmark shown for comparison.
- **0-billing preflight check:** `curl -sS https://api.hop-base.com/v1/models -H "Authorization: Bearer $HOPBASE_API_KEY"` lists model IDs available to your API key's groups without creating a generation task (`0` generation tokens billed). Confirm access to IDs like `dreamina-seedance-2-5-260628` or `kling-v4-5-preview` before submitting paid jobs.
- **Lost the response to a video request?** With an ID, resume polling the same task. For a Seedance submission without an ID, check the [task list](https://hop-base.com/en/docs/media/seedance#task-list) and account usage before submitting again. On a shared account, a single new job with the same model could belong to someone else. If two submissions both complete successfully, each has its own charge. Failed tasks cost zero.
- [Creator links](#sharing-a-creator-link) can customize signup attribution while keeping the registration destination and invite code fixed.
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

The sync script inlines [the shared calculator](scripts/usable.js) and pricing data into both languages. Recheck model documentation, dates and worked examples before publishing a new snapshot.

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

### How do some 720p/768p list rates compare in January 2027?
Among the 29 per-second models in the `2027-01-01` live catalog:
- `MiniMax-H3-SelfHosted` at `768p`: **`$0.0551/s`** (`$0.5510` / 10s; typical 3–6 min async render)
- `kling-avatar` at `720p` (digital human only): **`$0.0588/s`** (`$0.5882` / 10s)
- `MiniMax-H3` at `768p`: **`$0.0800/s`** (`$0.8000` / 10s)
- `kling-v4-flash`, `kling-v3` (silent), `wan3.0-video` at `720p`: **`$0.0882/s`** (`$0.8824` / 10s)

### Why do my Alibaba Wan 3.0 API calls return HTTP 404?
Alibaba Wan 3.0 and HappyHorse 1.1 mirror DashScope's native paths (`/api/v1/services/aigc/video-generation/video-synthesis` and `/api/v1/tasks/{task_id}`). Point your client base URL to `https://api.hop-base.com` **without** `/v1`, otherwise your request becomes `/v1/api/v1/...`.

### Does Kling 4.0 charge extra for audio generation?
No. In the live `2027-01-01` catalog, `kling-v4` and `kling-v4-flash` list identical rates for `*_audio_noref` and `*_silent_noref` (`$0.1471/s` at 720p and `$0.2206/s` at 1080p for `kling-v4`; `$0.0882/s` at 720p for `kling-v4-flash`). By contrast, `kling-v3` charges more for audio at 720p/1080p/2K.

### Does HopBase have Seedance 2.6 or Seedance 2.6 Flash?
No — as re-checked against `https://api.hop-base.com/api/v1/models/pricing` on **`2027-01-01`**, HopBase lists **0** Seedance 2.6 or 2.6 Flash model IDs. Its Seedance family has **12** model IDs, all **Seedance 2.0, 2.5, 2.5 Flash, or SR upscalers**. Do not top up on HopBase expecting to call 2.6. In the Dec 25 comparison, Replicate listed `bytedance/seedance-2.6` at `$0.2527/s` and 2.6 Flash at `$0.1015/s` (see the benchmark table above).

### How do I verify actual spend per generated video clip?
For [Seedance](https://hop-base.com/en/docs/media/seedance#billing), use the final `usage.cost_usd` for each distinct task ID. It already includes the group rate. Three polls of one job give one amount. Only subtract a posted refund if the total has not already accounted for it.

---

## Data Provenance & Disclosure

- **Official Pricing API (no auth required)**: https://api.hop-base.com/api/v1/models/pricing
- **Clean Official Site & Pricing Page**: https://hop-base.com/ · https://hop-base.com/pricing
- [Create a HopBase account](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027). I may earn a commission on qualifying purchases through this referral link at no extra cost to you.
- Clean link without referral code [for existing accounts](https://api.hop-base.com/login)
- On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.
- **Minimum Top-Up vs. Per-Clip Generation Cost**: All calculator, CLI, and snippet estimates cover **generation charges only** and exclude deposits and payment fees. If existing balance or approved test credits do not cover a task, self-paid top-ups showed a **$10 minimum deposit** in a Dec 23, 2026 card checkout preview — **$0.67** card fee, or **$10.67** charged for **$10** in credit. Amounts and other payment methods vary by account; sign in to your HopBase console to check the live top-up page before paying.

## License

[MIT](LICENSE)
