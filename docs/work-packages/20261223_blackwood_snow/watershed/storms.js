function storms() {
  const events = data.events.filter(
    (r) => r.model === "F" && r.pool === state.pool,
  );
  const selected = events.find((r) => r.rank === +state.rank);
  const i = data.date.indexOf(selected.date);
  const rows = range(i - 8, i + 8).map((j) => ({
    ...hydro(j),
    tick: when(data.date[j]),
  }));
  const options =
    select("pool", "Ranked within", [
      ["all", "All months"],
      ["Nov-Dec", "November – December"],
      ["Apr-Jul", "April – July"],
    ]) +
    select(
      "rank",
      "Observed flood",
      events.map((r) => [
        r.rank,
        `#${r.rank} · ${r.date} · ${num(r.obs_m3_s, 1)} m³/s`,
      ]),
    );
  const metric = (m, n) =>
    data.floods.find(
      (r) => r.model === m && r.pool === state.pool && r.n === n,
    );
  const a = i - 3,
    b = i + 3;
  $("content").innerHTML =
    controls(options) +
    `<div class="grid">
 <section><div class="row"><h2>Daily mean flow · m³/s</h2>${legend()}</div><p>Shaded week · ${data.date[a]} – ${data.date[b]} · ${help}</p>
 ${chart("flood", "Flood hydrograph centered on observed peak")}</section>
 <section><h2>Seven-day response</h2>
 ${table(
   ["Run", "Peak (m³/s)", "Volume (mm)"],
   [
     ["USGS", num(selected.obs_m3_s), num(selected.obs_7d_m3 / data.m3PerMm)],
     ...models.map((k) => {
       const r = data.events.find(
         (r) =>
           r.model === code(k) &&
           r.pool === state.pool &&
           r.rank === +state.rank,
       );
       return [marker(k), num(r.max_day_m3_s), num(r.sim_7d_m3 / data.m3PerMm)];
     }),
   ],
   "Selected flood",
 )}
 <p>Peak is the largest daily mean within one day of the observed peak. Volume spans the full week.</p>
 <button class="jump" id="stormSplit">See rain and snow for this week →</button>
 </section></div>
 <section><div class="row"><h2>Largest observed events · aggregate bias</h2><button id="floods">Event scores CSV</button></div>
 <p>Observed peaks are at least seven days apart. Compare sums over the top 20 and top 50. Negative bias means underprediction.</p>
 ${table(
   [
     "Run",
     "Top 20 same day",
     "Top 20 peak",
     "Top 20 volume",
     "Top 50 same day",
     "Top 50 peak",
     "Top 50 volume",
   ],
   allModels().map(([m, title]) => [
     title,
     ...[20, 50].flatMap((n) =>
       ["same_day_bias", "peak_bias", "volume_bias"].map(
         (key) => sign(metric(m, n)[key], 1) + "%",
       ),
     ),
   ]),
   "Flood bias",
 )}
 </section>
 <section><h2>Do overpredictions cancel missed floods?</h2>
 <p>Seven-day volume errors for the top 20 in the selected season, in million m³. The absolute total counts every error at its full size.</p>
 ${table(
   [
     "Run",
     "Overpredicted",
     "Excess",
     "Shortfall",
     "Absolute total",
     "Largest excess",
     "Largest shortfall",
   ],
   allModels().map(([m, title]) => {
     const r = data.flood_errors.find(
       (r) => r.model === m && r.pool === state.pool && r.n === 20,
     );
     return [
       title,
       r.over_count + " / 20",
       sign(r.over_Mm3),
       sign(r.under_Mm3),
       num(r.total_abs_Mm3),
       r.largest_over ?? "—",
       r.largest_under ?? "—",
     ];
   }),
   "Flood cancellation",
 )}
 <p>Across all months, the fitted rules reduce net bias relative to S12 RST. The sum of absolute seven-day errors increases for both. Inspect the February 1986 overprediction alongside the January 2017 and April 2018 misses.</p></section>`;
  overlay("flood", rows, "m³/s", 8, { band: [5, 11], digits: 3 });
  $("stormSplit").onclick = () => openInterval(data.date[a], data.date[b]);
  $("floods").onclick = () =>
    download(data.events, "blackwood-ranked-events.csv");
  save(flowRows(rows), "flood-" + selected.date, "flood");
}
function phase() {
  const selected = state.start + "/" + state.end;
  const windows = data.water.filter((r) => r.model === "RD" && r.start);
  const choices = windows.map((r) => [
    r.start + "/" + r.end,
    r.start + " – " + r.end,
  ]);
  state.interval = choices.some(([v]) => v === selected) ? selected : "";
  const input = (id, label) =>
    `<label>${label}<input type="date" id="${id}" min="${data.date[0]}" max="${data.date.at(-1)}" value="${state[id]}"></label>`;
  const options =
    select("interval", "Study interval", [["", "Custom dates"], ...choices]) +
    input("start", "From") +
    input("end", "Through") +
    select("scope", "Phase area", [
      ["basin", "601 hillslopes"],
      ...[149, 195, 210, 417].map((h) => [h, "H" + h]),
    ]);
  const a = data.date.indexOf(state.start),
    b = data.date.indexOf(state.end);
  if (a < 0 || b < a) {
    $("content").innerHTML =
      controls(options) +
      '<section role="alert">Choose dates in 1982–2025 with the end on or after the start date.</section>';
    save([], "invalid", "storm");
    return;
  }
  const source =
    state.scope === "basin" ? data.flow : data["hill" + state.scope];
  const amount = (k, v) => sum(source[code(k) + "_" + v].slice(a, b + 1));
  const rows = range(a, b).map((i) => {
    const r = {
      date: data.date[i],
      phase_area: state.scope,
      mode: labelMode(),
    };
    for (const [prefix, k] of [
      ["rst", "S"],
      ["hp", "D"],
    ]) {
      const m = code(k);
      for (const v of ["rain", "snow"])
        r[prefix + "_" + v + "_mm"] = source[m + "_" + v][i];
      for (const v of ["p", "liquid", "swe"])
        r[prefix + "_basin_" + v + "_mm"] = data.flow[m + "_" + v][i];
      r[prefix + "_m3_s"] = data.flow[m][i];
    }
    r.usgs_m3_s = data.flow.obs[i];
    r.wepp_260430_m3_s = data.flow.F[i];
    return r;
  });
  const cards = ["S", "D"]
    .map((k) => {
      const rain = amount(k, "rain"),
        snow = amount(k, "snow"),
        pct = rain + snow ? (100 * snow) / (rain + snow) : 0;
      return `<section><div class="row"><h2>${marker(k)}</h2><strong>${rain + snow ? num(pct, 1) + "% snow" : "Dry"}</strong></div>
    <p>${state.scope === "basin" ? "All hills" : "H" + state.scope} · ${num(rain + snow)} mm precipitation</p>
    <div class="split ${k}"><div class="stack"><i class="rain" style="width:${rain + snow ? 100 - pct : 0}%"></i><i style="width:${pct}%"></i></div>
    <div class="row"><b>Rain · ${num(rain)} mm</b><b>Snow · ${num(snow)} mm</b></div></div>
    <p class="note">Hatched rain · solid snowfall in water equivalent</p></section>`;
    })
    .join("");
  const wet = rows.filter(
    (r) => r.rst_rain_mm + r.rst_snow_mm + r.hp_rain_mm + r.hp_snow_mm > 0,
  );
  const local = rows.length > 62 ? wet : rows;
  $("content").innerHTML =
    controls(options) +
    `<div class="equal">${cards}</div>
 <section><h2>Where did the water go? · Basin totals in mm</h2>
 <p>${state.start} – ${state.end} inclusive. The phase split above uses the selected area. This ledger always covers all hills.</p>
 ${table(
   [
     "Model",
     "Start SWE",
     "Received P",
     "Rain",
     "Snow",
     "Liquid",
     "End SWE",
     "Outlet",
     "USGS",
   ],
   ["S", "D"].map((k) => {
     const m = code(k),
       v = (key) => total(a, b, m + "_" + key);
     return [
       marker(k),
       num(
         a
           ? data.flow[m + "_swe"][a - 1]
           : data.water.find((r) => r.model === m && r.start === data.date[0])
               .open_swe,
       ),
       num(v("p")),
       num(v("rain")),
       num(v("snow")),
       num(v("liquid")),
       num(data.flow[m + "_swe"][b]),
       num(flowMm(a, b, m)),
       num(flowMm(a, b, "obs")),
     ];
   }),
   "Storm balance",
 )}
 <p>Rain can stay in the snowpack. Liquid includes direct rain and release of stored water. The hourly split precedes retention and melt. There is no basin-wide phase observation. Each run carries its own snow and arrival history.</p>
 <div class="callout">Fitted H–P minus fitted RST · <strong>${sign(amount("D", "snow") - amount("S", "snow"))} mm</strong> snowfall for the selected area.</div></section>
 <section><h2>Daily split · mm</h2><p>${rows.length > 62 ? "Wet dates only. " : ""}The download includes all ${rows.length} days. Use Snow &amp; flow to select a wet spell or Floods to open a seven-day window.</p>
 ${table(
   ["Date", "RST rain", "RST snow", "H–P rain", "H–P snow", "USGS (m³/s)"],
   local.map((r) => [
     r.date,
     ...[
       r.rst_rain_mm,
       r.rst_snow_mm,
       r.hp_rain_mm,
       r.hp_snow_mm,
       r.usgs_m3_s,
     ].map((v) => num(v)),
   ]),
   "Daily rain and snow",
 )}</section>
 <section><div class="row"><h2>Average basin partition · 1982–2025</h2><button id="meanPhase">Phase means CSV</button></div>
 <p>Each row averages 44 calendar totals in mm. Snow fraction divides total snowfall by received precipitation.</p>
 ${table(
   ["Period", "Rule", "P", "Rain", "Snow", "Snow fraction", "Liquid"],
   ["annual", "Nov-Dec", "Jan-Mar", "Apr-Jul"].flatMap((period) =>
     ["S", "D"].map((k) => {
       const r = rowOf("phase", code(k), period);
       return [
         period,
         marker(k),
         num(r.p),
         num(r.rain),
         num(r.snow),
         num(r.snow_pct, 1) + "%",
         num(r.liquid),
       ];
     }),
   ),
   "Mean phase budgets",
 )}
 </section>`;
  $("meanPhase").onclick = () =>
    download(data.phase, "blackwood-phase-means.csv");
  save(rows, "storm-" + state.start + "-" + state.end, "storm");
}
