// Inlined into both pages by sync_pricing.py. All prices are USD list estimates.
(function () {
  "use strict";
  const el = id => document.getElementById("uc-" + id);
  const {models, meta} = JSON.parse(document.getElementById("usable-data").textContent);
  const ja = document.documentElement.lang === "ja";
  const tr = (en, jp) => ja ? jp : en;
  const usd = v => "$" + v.toFixed(6).replace(/(\.\d\d\d*?)0+$/, "$1");

  // Capture the landing query before the main calculator updates the share URL.
  const incoming = new URLSearchParams(window.location.search);
  const defaultSignup = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=calculator&utm_campaign=usable_clip_2027";
  const signup = new URL(defaultSignup);
  for (const key of ["utm_source", "utm_medium", "utm_campaign", "utm_content"]) {
    const value = incoming.get(key);
    if (value && /^[a-zA-Z0-9._-]{1,64}$/.test(value)) signup.searchParams.set(key, value);
  }
  // Later sections and the footer contain CTAs too. Exclude the backup and plain login.
  if (signup.href !== defaultSignup) {
    document.addEventListener("DOMContentLoaded", () => {
      for (const link of document.querySelectorAll("a[href]")) {
        if (link.href === defaultSignup) link.href = signup.href;
      }
    });
  }

  function render() {
    const model = models[el("route").value];
    const rate = resolution => model.rates[resolution] ?? model.rates[resolution + "_audio_noref"];
    const low = rate("480p"), high = rate("1080p");
    const accepts = model.reference_video !== "unsupported";
    const range = model.min_seconds + "–" + model.max_seconds + "s";
    el("seconds").min = model.min_seconds;
    el("seconds").max = model.max_seconds;
    el("rates").textContent = range + " · 480p " + usd(low) + "/s · 1080p " + usd(high) + "/s · " +
      (accepts ? tr("Reference billed at each tier’s rate.", "参照も各解像度の秒単価で課金。")
               : tr("Kling cannot take reference video. Kling totals cover output only.", "Kling は参照動画非対応のため出力分のみ。"));
    const invalid = Array.from(el("inputs").querySelectorAll("input")).find(field => !field.validity.valid);
    el("results").hidden = !!invalid;
    el("error").textContent = invalid ? invalid.labels[0].textContent.trim() + " · " +
      invalid.min + "–" + invalid.max + tr(" in steps of ", "、刻み幅 ") + invalid.step : "";
    if (invalid) return;

    const read = id => Number(el(id).value);
    const s = read("seconds"), ref = read("reference");
    const drafts = read("drafts"), finals = read("finals"), takes = drafts + finals;
    const econTakes = read("retakes") + finals, outRate = read("rate"), inRate = read("input-rate");
    const billed = s + (accepts ? ref : 0);
    const blind = takes * billed * high;
    const routed = billed * (drafts * low + finals * high);
    const saved = drafts * billed * (high - low);
    const economy = econTakes * (s * outRate + ref * inRate);
    el("blind").textContent = usd(blind);
    el("blind-detail").textContent = takes + " × " + billed + "s × " + usd(high);
    el("routed").textContent = usd(routed);
    el("route-detail").textContent = drafts + " × " + billed + "s × " + usd(low) + " + " +
      finals + " × " + billed + "s × " + usd(high);
    el("economy").textContent = usd(economy);
    el("econ-detail").textContent = econTakes + " × (" + s + "s × " + usd(outRate) + " + " +
      ref + "s × " + usd(inRate) + ")";
    el("save").textContent = tr("Two-stage savings vs all 1080p", "全て1080pの場合と比べた節約額") +
      " · " + usd(saved) + " (" + (100 * saved / blind).toFixed(2) + "%)";
    const compare = (m, cost) => m.min_seconds <= s && s <= m.max_seconds ?
      takes + " × " + usd(cost) + " = " + usd(takes * cost) :
      tr("Requires ", "対応時間 ") + m.min_seconds + "–" + m.max_seconds + "s";
    const h3 = models["MiniMax-H3"];
    el("meta").textContent = compare(meta, s * meta.output_usd_per_second + ref * meta.input_usd_per_second);
    el("h3").textContent = ["768p", "2k"].map(tier =>
      tier + " · " + compare(h3, (s + ref) * h3.rates[tier])).join("  /  ");
  }
  el("inputs").addEventListener("input", render);
  el("inputs").addEventListener("change", render);
  render();
})();
