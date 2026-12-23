const sites = ["848", "809", "724", "784"];
function score(r, metric = state.metric) {
  const field = (k) =>
    state.focus === "all" ? r[k] : r["s" + state.focus + "_" + k];
  return metric === "joint" ? (field("nse") + field("kge")) / 2 : field(metric);
}
function profile() {
  const rows = rules.map((rule) =>
    data.response.filter((r) => r.rule === rule && r.mode === "D"),
  );
  const groups = rows.map((curve) => {
    const best = curve.reduce((a, b) => (score(a) >= score(b) ? a : b));
    const shown =
      state.window === "full"
        ? curve
        : curve.filter(
            (r) => Math.abs(r.value_c - best.value_c) <= Number(state.window),
          );
    return { best, shown, rule: best.rule };
  });
  const ys = groups.flatMap((g) => g.shown.map((r) => score(r)));
  const lo = Math.min(...ys),
    hi = Math.max(...ys),
    pad = Math.max(0.000001, (hi - lo) * 0.055);
  const overall = state.metric === "joint" && state.focus === "all";
  $("content").innerHTML = `<div class="tools control">
 ${select("focus", "SWE sample", [["all", "Four stations · equal weight"], ...sites.map((s) => [s, siteNames[s]])])}
 ${select("metric", "Score", [
   ["joint", "Mean of NSE and KGE"],
   ["nse", "NSE"],
   ["kge", "Original KGE"],
 ])}
 ${select("window", "Temperature range", [
   ["full", "Full search"],
   ["0.25", "±0.25 °C near best"],
   ["0.01", "±0.01 °C near best"],
 ])}
 </div><div class="equal">${groups
   .map(
     ({ rule, best, shown }) => `<section class="fit ${slot(rule)}">
 <h2>${title(rule)}</h2><p>${rule === "RST" ? "Air threshold · warmer gives more snow" : "Hydrometeor offset · warmer gives more rain"}</p>
 <div class="row"><b class="big">${temp(best.value_c)}</b><strong>${overall ? "Selected" : "Sample best"} · ${num(score(best), 6)}</strong></div>
 <svg id="${rule}" tabindex="0" role="img" aria-label="${title(rule)} score versus temperature in degrees Celsius. Use arrow keys to inspect tested settings."></svg>
 <div class="read" id="${rule}Read" aria-live="polite"></div>
 <p class="note">${num(shown.length, 0)} evaluated settings in view · ${rule === "RST" ? "Threshold (°C)" : "Offset (°C)"}</p></section>`,
   )
   .join("")}</div>
 <section><h2>Four-station fit · daily SWE</h2><p>Higher scores indicate a better match. The ring marks the best value for the selected sample. Hover, tap or use ← → to inspect settings. Both panels use the same vertical scale. Lines between hourly offset samples guide the eye.</p>
 ${table(
   [
     "Rule",
     "Starting °C",
     "Starting score",
     "Selected °C",
     "NSE",
     "KGE",
     "Mean",
     "Standard check",
   ],
   rows.map((curve) => {
     const rule = curve[0].rule,
       base = curve.find((r) => r.value_c === (rule === "RST" ? -1.5 : 0)),
       fit = opt(rule),
       std = data.response.find(
         (r) => r.rule === rule && r.mode === "S" && r.value_c === fit.value_c,
       );
     return [
       title(rule),
       base.value_c,
       num(base.joint, 5),
       temp(fit.value_c),
       num(fit.nse, 5),
       num(fit.kge, 5),
       num(fit.joint, 5),
       num(std.joint, 5),
     ];
   }),
   "Selected daily SWE scores",
 )}
 <div class="callout"><b>One setting cannot match both low-elevation stations.</b> With Tahoe City Cross excluded, the best three-station scores are 0.7441 for RST and 0.7439 for H–P. <button data-view="robust">Compare stations →</button></div>
 <p>Selections stay fixed when the controls above change. RST covers every distinct wet-hour split inside the bounds. The hourly curve shows the best sampled offset. Extra decimal places identify the run, not measurement accuracy. Watershed evaluation is deferred.</p></section>`;
  groups.forEach((g) => drawProfile(g, lo - pad, hi + pad));
  save(data.response, "snow-response", "profiles");
}
function drawProfile({ rule, best, shown }, low, high) {
  const svg = $(rule),
    n = shown.length;
  let i = shown.indexOf(best),
    x,
    y;
  function inspect(j) {
    i = Math.min(n - 1, Math.max(0, j));
    const r = shown[i];
    svg.querySelector(".cursor").innerHTML =
      `<circle cx="${x(r)}" cy="${y(score(r))}" r="4" stroke="white" fill="currentColor"/>`;
    $(rule + "Read").innerHTML =
      `<strong>${temp(r.value_c)}</strong><b>${num(score(r), 6)}</b><span>NSE ${num(score(r, "nse"), 4)} · KGE ${num(score(r, "kge"), 4)}</span>`;
  }
  function draw() {
    const w = svg.clientWidth,
      h = svg.clientHeight,
      L = 57,
      R = w - 28,
      B = h - 28,
      T = 16;
    const a = shown[0].value_c,
      b = shown[n - 1].value_c;
    x = (r) => L + ((R - L) * (r.value_c - a)) / (b - a || 1);
    y = (v) => B - ((B - T) * (v - low)) / (high - low);
    const axis = (xx, yy, val, anchor) =>
      `<text x="${xx}" y="${yy}" text-anchor="${anchor}">${val}</text>`;
    let html = "";
    for (let j = 0; j <= 4; j++) {
      const value = low + ((high - low) * j) / 4;
      html +=
        `<path stroke="#dce5e6" d="M${L} ${y(value)}H${R}"/>` +
        axis(L - 6, y(value) + 4, num(value, high - low < 0.05 ? 4 : 2), "end");
      if (w >= 420 || j % 2 === 0)
        html += axis(
          L + ((R - L) * j) / 4,
          h - 7,
          Number(
            (a + ((b - a) * j) / 4).toFixed(state.window === "full" ? 1 : 4),
          ),
          "middle",
        );
    }
    const path = shown
      .map(
        (r, j) =>
          (j ? (rule === "RST" ? "H" : "L") : "M") +
          x(r).toFixed(3) +
          (j && rule === "RST" ? "V" : " ") +
          y(score(r)).toFixed(3),
      )
      .join("");
    html += `<path d="${path}" fill="none" stroke="currentColor" stroke-width="2.1" ${rule === "RST" ? 'stroke-dasharray="6 3"' : ""}/>
 <path d="M${x(best)} ${T}V${B}" stroke="currentColor" stroke-dasharray="2 4"/>
 <circle cx="${x(best)}" cy="${y(score(best))}" r="7" fill="white" stroke="currentColor" stroke-width="2"/><g class="cursor"/>`;
    svg.innerHTML = html;
    inspect(i);
  }
  svg.onkeydown = (e) => {
    const j = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: n - 1 }[
      e.key
    ];
    if (j != null) {
      e.preventDefault();
      inspect(j);
    }
  };
  svg.onpointermove = svg.onclick = (e) => {
    const pos = e.clientX - svg.getBoundingClientRect().left;
    let l = 0,
      r = n - 1;
    while (l < r) {
      let m = (l + r) >> 1;
      if (x(shown[m]) < pos) l = m + 1;
      else r = m;
    }
    inspect(l && pos - x(shown[l - 1]) < x(shown[l]) - pos ? l - 1 : l);
  };
  panels.push({ draw });
  draw();
}
function robust() {
  const rows = data.sensitivity;
  const pairTable = (samples, caption) =>
    table(
      ["Sample", "RST °C", "RST score", "H–P °C", "H–P score"],
      samples.map((sample) => [
        sample,
        ...rules.flatMap((rule) => {
          const v = rows.find((r) => r.rule === rule && r.sample === sample);
          return [temp(v.value_c), num(v.score, 5)];
        }),
      ]),
      caption,
    );
  const names = ["Ward Creek", "Tahoe City Cross", "Rubicon", "Palisades"];
  $("content").innerHTML =
    `<section><h2>Best sampled setting at each site</h2><p>These are separate maxima on the tested settings. The observed-versus-simulated view always uses the four-station fits.</p>
 ${pairTable(names, "Single-station maxima")}
 <div class="callout">Ward Creek and Tahoe City Cross use the same two modeled hills. Their mean annual peak SWE differs by 562 mm. Tahoe City Cross still favors a warmer H–P offset at the upper search limit. Its maximum is unresolved beyond +4 °C.</div></section>
 <section><h2>How much does each station influence selection?</h2><p>Refit the objective after leaving one station out. Scores describe the remaining three stations, not predictions for the excluded site.</p>
 ${pairTable(
   names.map((s) => "Without " + s),
   "Leave one station out",
 )}
 <p>Nearby stations share storms. Removing a site changes both the data and the relative weights. The profile for H–P is most densely sampled near maxima of the full four-site objective.</p></section>
 <section><h2>Separate metric maxima</h2>${pairTable(["nse", "kge"], "Single-metric maxima")}</section>`;
  save(rows, "station-influence", "sensitivity");
}
function checks() {
  $("content").innerHTML =
    `<section><h2>Convergence across the two searches</h2><p>Daily SWE · distributed. Grid levels are in °C. RST levels below summarize nested grids sampled from the complete step function. H–P refines the highest sampled local maxima and the best component scores.</p>
 ${table(
   [
     "Rule",
     "Level",
     "Settings",
     "Best °C",
     "Mean score",
     "Lower neighbor",
     "Upper neighbor",
   ],
   data.convergence.map((r) => [
     r.rule,
     r.level,
     num(r.n, 0),
     temp(r.value_c),
     num(r.joint, 8),
     num(r.left_score, 8),
     num(r.right_score, 8),
   ]),
   "Search convergence",
 )}
 <p>RST jumps to each next wet-hour temperature and restarts from 1980. For H–P, narrow maxima may remain between samples. The two optima are interior to the four-station search.</p></section>
 <section><h2>Standard hydrology · paired settings</h2>${table(
   ["Rule", "Temperature", "NSE", "KGE", "Mean score"],
   data.response
     .filter((r) => r.mode === "S")
     .map((r) => [
       r.rule,
       temp(r.value_c),
       num(r.nse, 7),
       num(r.kge, 7),
       num(r.joint, 7),
     ]),
   "Standard checks",
 )}</section>
 <section><div class="row"><h2>Station hills · 1980–2025 water balance</h2><button id="ledger">Download balances</button></div>
 <p>All values in mm water equivalent. Rain and snowfall are simulated before melt and retention. Daily residuals use the largest absolute OFE error in precipitation minus release minus change in SWE. The final stock closes each history starting bare.</p>
 ${table(
   [
     "Rule",
     "Mode",
     "Hill",
     "P",
     "Rain",
     "Snow",
     "Release",
     "Final SWE",
     "Max residual",
   ],
   data.balances.map((r) => [
     r.model[0] === "R" ? "RST" : "H–P",
     r.model[1] === "D" ? "Distributed" : "Standard",
     "H" + r.hill,
     ...["p_mm", "rain_mm", "snow_mm", "liquid_mm", "end_swe_mm"].map((k) =>
       num(r[k], 1),
     ),
     num(r.max_abs_residual_mm, 6),
   ]),
   "Water balance",
 )}</section>`;
  $("ledger").onclick = () => download(data.balances, "station-balances.csv");
  save(data.convergence, "fit-convergence", "convergence");
}
