// Reuse the report's teal candidate and amber control drawing slots.
// Data keys and downloads retain the actual hydrology and phase selections.
const trialNames = { obs: "Observed", D: "Hourly H–P", S: "Legacy", F: "wepp_260430" };
const trialKey = (k) => ({ obs: "obs", D: "H" + state.trialMode, S: state.trialMode, F: "F" })[k];
const trialValues = (fn) => Object.fromEntries(modes.map((k) => [k, fn(trialKey(k))]));
const trialLabels = (ks) => ks.map((k) => `<span class="${k}">${trialNames[k]}</span>`);
const trialFlow = (i) => ({
  label: data.flow.date[i],
  tick: data.flow.date[i].endsWith("-01") ? when(data.flow.date[i]).split(" ")[0] : null,
  ...trialValues((k) => (k.startsWith("H") ? data.phase.daily : data.flow)[k][i]),
  estimated: data.flow.estimated[i],
  F_flag: data.flow.F_flag[i],
});
const trialCSV = (rows, unit) =>
  rows.map(({ label, tick, obs, D, S, F, ...extra }) => ({
    date: label,
    hydrology: state.trialMode === "D" ? "distributed" : "standard",
    unit,
    observed: obs,
    harder_pomeroy_hourly: D,
    legacy_rst: S,
    wepp_260430: F,
    ...extra,
  }));
const trialTable = (title, items, head, values) =>
  table(
    ["Model", ...head],
    models.map((k) => [...trialLabels([k]), ...values(items.find((r) => r.model === trialKey(k)))]),
    title,
  );
function trial() {
  const pages = [
    ["outlet", "Outlet & seasons"],
    ["survey", "Airborne snow"],
    ["site", "Station snow"],
    ["storms", "Floods & storm grids"],
    ["balance", "Water & sediment"],
  ];
  $("content").innerHTML = `<div class="tools control">
    ${select("trialPage", "Compare", pages)}
    ${select("trialMode", "Rust hydrology", [
      ["D", "Distributed · primary"],
      ["S", "Standard · paired"],
    ])}
    <div id="trialOptions" class="tools"></div></div>
    <div id="comparison"></div>
    <details><summary>Run design and data sources</summary>
    <p>23 December 2026 · Experimental hourly Harder–Pomeroy (H–P) at e4b37223, legacy Rust at fd748085 and historical Fortran wepp_260430 at dac3c950. The selected hydrology applies to both Rust lines. The other five tabs preserve the S13 comparisons. In downloads D and S are legacy distributed and standard, HD and HS are their hourly candidates, and F is wepp_260430.</p>
    <p>Both candidate runs start in January 1980. All 601 hills and 315 channels use the hourly phase split with air temperature and climate-file dew point. The legacy winter threshold is −1.5 °C. Both treatments retain the S12 calibration including precipitation ×1.20. The first two years initialize storage. Full histories include differences in antecedent state. No parameters were fitted here.</p>
    <p>USGS 10336660 daily means include estimates. Flow depths divide both volumes by the 26.579 km² modeled hillslope area, 8.12% smaller than the gauge area. Station data are NRCS SNOTEL points. ASO uses measured depth and modeled density. SNODAS is a gridded analysis. Historical Fortran has daily snow balance gaps and unreliable instantaneous peaks.</p>
    </details>`;
  ({
    outlet: trialOutlet,
    survey: trialSurvey,
    site: trialSite,
    storms: trialStorms,
    balance: trialBalance,
  })[state.trialPage]();
}
function trialOutlet() {
  const p = data.phase,
    all = state.trialPeriod === "all";
  $("trialOptions").innerHTML = select("trialPeriod", "Hydrograph", [
    ["all", "1982–2025 · monthly pattern"],
    ...range(1982, 2025)
      .reverse()
      .map((y) => [y, y + " · daily"]),
  ]);
  const rows = all
    ? [9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8].map((m) => {
        const ii = data.flow.date.flatMap((d, i) => (+d.slice(5, 7) === m + 1 ? [i] : []));
        return {
          label: months[m],
          tick: months[m],
          ...trialValues((k) =>
            mean(ii.map((i) => (k.startsWith("H") ? p.daily : data.flow)[k][i])),
          ),
          days: ii.length,
          estimated: ii.filter((i) => data.flow.estimated[i]).length,
          F_flag: ii.filter((i) => data.flow.F_flag[i]).length,
        };
      })
    : data.flow.date.flatMap((d, i) => (d.startsWith(state.trialPeriod) ? [trialFlow(i)] : []));
  const seasons = ["Nov-Dec", "Jan-Mar", "Apr-May", "Jun-Jul", "Apr-Jul", "annual"];
  const season = (k, period) => p.means.find((r) => r.model === trialKey(k) && r.period === period);
  const score = (k, period) => p.scores.find((r) => r.model === trialKey(k) && r.period === period);
  $("comparison").innerHTML =
    `<div class="callout decision"><b>Keep the legacy default.</b> H–P reduces the April 2022 snow deficit but misses major floods. Daily NSE falls from ${num(score("S", "daily").nse, 3)} to ${num(score("D", "daily").nse, 3)}. Check how the pack holds rain during mixed storms before changing precipitation.</div>
  <div class="grid">
  <section><h2>Blackwood Creek discharge · m³/s</h2>
  <p>${all ? "Daily means grouped by calendar month, October first." : "Calendar year " + state.trialPeriod + " · daily means."} ${help}</p>
  <div class="chart-head">${key(modes, trialNames)}</div>${chart("trialQ", "USGS and simulated mean discharge")}
  <p id="trialFlags"></p></section>
  <section><h2>Flow by season · 44-year mean</h2><p>Equivalent water depth in mm. April–July combines the two spring rows.</p>
  ${table(
    ["Period", ...trialLabels(modes)],
    seasons.map((s) => [s, ...modes.map((k) => num(season(k, s).mm, 1))]),
    "Seasonal outlet depths",
  )}
  <p>Mean days from April 1 to half of April–July discharge</p>
  <div class="scores">${["obs", "S", "D"].map((k) => `<div class="${k}"><small>${trialNames[k]}</small><span class="big">${num(season(k, "Apr-Jul").half_day, 1)}</span></div>`).join("")}</div>
  </section></div>
  <section><div class="row"><h2>What changes with hourly phase?</h2><button id="scoresCSV">All scores CSV</button></div>
  <p id="phaseFinding">H–P nearly matches the November–December total. It underpredicts January through May, then produces nearly twice the measured June–July flow. On average, the halfway point of April–July runoff arrives ${num(season("D", "Apr-Jul").half_day - season("obs", "Apr-Jul").half_day, 1)} days after the observed halfway point. Daily SWE and depth RMSE increase on all seven station–hill pairs.</p>
  ${table(
    [
      "Model",
      "Daily NSE",
      "Daily KGE",
      "RMSE (m³/s)",
      "Bias (%)",
      "Monthly NSE",
      "Monthly KGE",
      "Daily NSE excluding estimates",
    ],
    models.map((k) => {
      const d = score(k, "daily"),
        m = score(k, "monthly");
      return [
        ...trialLabels([k]),
        num(d.nse, 3),
        num(d.kge, 3),
        num(d.rmse_m3_s, 3),
        sign(d.bias_pct),
        num(m.nse, 3),
        num(m.kge, 3),
        num(score(k, "no estimates").nse, 3),
      ];
    }),
    "Full-record outlet skill",
  )}
  <p>All 16,071 daily means and 528 monthly means. Higher Nash–Sutcliffe (NSE) and Kling–Gupta (KGE) efficiencies indicate better fit. The scores and seasonal table always cover 1982–2025.</p>
  </section>`;
  plot(
    "trialQ",
    rows,
    "m³/s",
    rows.findIndex((r) => r.obs === Math.max(...rows.map((t) => t.obs))),
    {
      names: trialNames,
      digits: 3,
      fill: true,
      detail: (r) =>
        ($("trialFlags").textContent = all
          ? `${num(r.days, 0)} days · ${r.estimated} gauge estimates · ${r.F_flag} Fortran warnings`
          : `${r.estimated ? "Estimated" : "Unflagged"} USGS flow${r.F_flag ? " · Fortran peak warning" : ""}`),
    },
  );
  $("scoresCSV").onclick = () => download(p.scores, "phase-outlet-scores.csv");
  save(trialCSV(rows, "m3/s"), "phase-flow-" + state.trialPeriod, "flow");
}
function trialSurvey() {
  $("trialOptions").innerHTML = surveyControls();
  const [suffix, unit, digits] = {
    swe: ["", "mm", 2],
    depth: ["_depth_m", "m", 3],
    positive: ["_positive_pct", "pp", 2],
  }[state.quantity];
  const survey = data.phase.grids.filter(
    (r) =>
      r.source === "ASO" &&
      r.group === state.area &&
      (state.close === "prior"
        ? r.close < r.start
        : r.close === (state.close === "last" ? r.end : r.start)),
  );
  const values = survey.map((r) =>
    trialValues((k) => (k === "obs" ? r["grid" + (suffix || "_mm")] : r[k + suffix])),
  );
  const max =
    state.quantity === "positive"
      ? 100
      : Math.max(...values.flatMap((row) => Object.values(row)).filter(Number.isFinite));
  $("comparison").innerHTML = `<section><h2>Airborne snow surveys · 2022</h2>
  <p>${num(survey[0].cells, 0)} shared cells · Common scale · Signed differences show H–P minus ASO${unit === "pp" ? " in percentage points" : ""}.</p>
  <div id="flights">${survey.map((r, i) => bars(when(r.start) + (r.end === r.start ? "" : "–" + Number(r.end.slice(-2))) + " · " + when(r.close) + " close", values[i], max || 1, unit, "ASO", digits, trialNames)).join("")}</div>
  <p>ASO sampled at 30 m cell centers on the same hillslope footprint for all three flights. The 50 m source pixels may repeat. Flight timing varies by pixel. Select adjacent model closes to test timing. Positive SWE counts cells with any snow.</p>
  <p>ASO derives SWE from lidar depth and modeled density. The April survey cites ±0.08 m long-term depth uncertainty. No basin SWE confidence interval is available. Fortran depth was unavailable.</p><div class="callout"><b>All shared hillslopes · flight-end closes.</b> H–P starts above the March survey and loses 318.4 mm SWE by April 9, compared with 165.8 mm from ASO. April mean depth nearly matches the grid, yet only 66.6% of modeled cells have snow versus 93.8% in ASO. May depth exceeds the survey by 0.75 m.</div><p>May 2023 data remain outstanding.</p>
  </section><section><h2>Where did the water go? · Whole hillslope area</h2>
  <p>Fixed flight-end intervals in mm over all 601 hills. The footprint differs slightly from the shared survey cells. Liquid includes rain and released melt. The last interval overlaps earlier rows.</p>
  ${trialWater(["2021-10-01", "2022-03-12", "2022-04-10", "2022-04-01"])}
  </section>`;
  save(data.phase.grids, "phase-grids", "all grids");
}
function trialWater(starts, end) {
  const items = data.phase.water.filter(
    (r) =>
      starts.includes(r.start) &&
      (!end || r.end === end) &&
      !(r.start === "2021-10-01" && r.end === "2022-04-09"),
  );
  return table(
    [
      "Interval",
      "Model",
      "Opening SWE",
      "P",
      "Liquid",
      "Closing SWE",
      "Δ soil",
      "ET",
      "Surface",
      "Lateral",
      "Base",
      "Outlet",
      "USGS",
    ],
    starts.flatMap((start) =>
      models.map((k) => {
        const r = items.find((t) => t.start === start && t.model === trialKey(k));
        return [
          r.start + " – " + r.end,
          ...trialLabels([k]),
          ...[
            "open_swe",
            "precip",
            "liquid",
            "closing_swe",
            "d_soil",
            "et",
            "surface",
            "lateral",
            "base",
            "outlet",
            "gauge",
          ].map((field) => num(r[field])),
        ];
      }),
    ),
    "Water on fixed intervals in mm",
  );
}
function trialSite() {
  const h = active().hill,
    years = data.years
      .filter(paired)
      .map((r) => r.wy)
      .sort((a, b) => b - a);
  if (!years.includes(+state.trialYear)) state.trialYear = "2022";
  const y = +state.trialYear;
  $("trialOptions").innerHTML =
    choosePair() +
    select(
      "trialYear",
      "Water year",
      years.map((y) => [y, y]),
    ) +
    select("trialStock", "Measure", [
      ["swe", "SWE (mm)"],
      ["depth", "Depth (m)"],
    ]);
  const v = state.trialStock,
    depth = v === "depth",
    unit = depth ? "m" : "mm",
    digits = depth ? 3 : 1;
  const rows = data.flow.date.flatMap((d, i) => {
    if (d < y - 1 + "-10-01" || d > y + "-09-30") return [];
    const site = data["site" + active().site];
    return [
      {
        label: d,
        tick: d.endsWith("-01") ? months[+d.slice(5, 7) - 1] : null,
        ...trialValues((k) => {
          if (k === "obs") return site["obs_" + v][i];
          if (k === "F" && depth) return null;
          return k.startsWith("H") ? data.phase[k[1] + h][v][i] : data["hill" + h][k + "_" + v][i];
        }),
        quality: site[depth ? "SNWD" : "WTEQ"][i],
        site: active().site,
        hill: h,
      },
    ];
  });
  const stats = data.phase.stations.filter(paired);
  $("comparison").innerHTML = `<section><h2>${pairNote()}</h2>
 <p>Water year ${y} · ${depth ? "Depth in m · Fortran depth unavailable" : "Snow water equivalent in mm"}. ${help}</p>
 <div class="chart-head">${key(depth ? modes.slice(0, -1) : modes, trialNames)}</div>
 ${chart("trialPack", "Measured and simulated snow")}
 <p id="trialQA"></p>
 </section>
 <section><div class="row"><h2>All ${stats[0].years} complete water years · ${active().name} / H${h}</h2><button id="stationCSV">Station scores CSV</button></div>
 <p>Mean observed annual peak SWE was ${num(stats[0].obs_peak, 1)} mm. Timing uses the first maximum of each series. Negative values mean earlier peaks.</p>
 ${trialTable("Station snow comparison", stats, ["Peak SWE (mm)", "Peak MAE (mm)", "Timing bias (d)", "SWE bias (mm)", "SWE RMSE (mm)", "Depth RMSE (m)"], (r) => [num(r.peak, 1), num(r.peak_mae, 1), sign(r.timing_bias_days, 1), sign(r.swe_bias, 1), num(r.swe_rmse, 1), num(r.depth_rmse, 3)])}
 <p>${num(stats[0].swe_n, 0)} SWE and ${num(stats[0].depth_n, 0)} depth observations. Missing observations break the line. Point measurements include edited values. Hill means differ in exposure and elevation. Pairs share sites and hills.</p></section>${conditionTable()}`;
  $("conditionsCSV").onclick = () => download(data.phase.conditions, "phase-conditions.csv");
  plot(
    "trialPack",
    rows,
    unit,
    rows.findIndex((r) => r.label === y + "-04-09"),
    {
      names: trialNames,
      digits,
      detail: (r) => ($("trialQA").textContent = "SNOTEL QC / QA · " + r.quality),
    },
  );
  $("stationCSV").onclick = () => download(data.phase.stations, "phase-stations.csv");
  save(trialCSV(rows, unit), "phase-" + state.pair + "-" + v + "-" + y, "station");
}
function trialStorms() {
  const start = state.trialStorm,
    hasGrid = ["2017-01-08", "2018-04-06"].includes(start);
  const storms = data.phase.water.filter(
    (r) =>
      r.model === "HD" &&
      r.start &&
      r.start >= "1996-12-29" &&
      r.start <= "2021-10-24" &&
      r.start !== r.end &&
      r.start !== "2018-04-07",
  );
  const end = storms.find((r) => r.start === start).end;
  const last = 6 + (Date.parse(end) - Date.parse(start)) / 86400000;
  $("trialOptions").innerHTML =
    select(
      "trialStorm",
      "Storm",
      storms.map((r) => [r.start, r.start + " – " + r.end]),
    ) +
    (hasGrid
      ? select("clock", "SNODAS pairing", [
          ["later", "Prior close"],
          ["earlier", "One day earlier"],
        ])
      : "") +
    select(
      "trialPool",
      "Flood ranking",
      ["all", "Nov-Dec", "Apr-Jul"].map((s) => [s, s === "all" ? "All months" : s]),
    );
  const i = data.flow.date.indexOf(start);
  const rows = range(i - 6, i + last).map((j) => ({
    ...trialFlow(j),
    tick: when(data.flow.date[j]),
  }));
  const grids = data.phase.grids.filter(
    (r) =>
      r.source === "SNODAS" &&
      r.group === "all" &&
      r.start.startsWith(start.slice(0, 7)) &&
      (Date.parse(r.start) - Date.parse(r.close)) / 86400000 === (state.clock === "later" ? 1 : 2),
  );
  const stormRows = rows.slice(6, last + 1);
  const floods = data.phase.floods.filter((r) => r.pool === state.trialPool);
  $("comparison").innerHTML =
    `<div class="grid"><section><h2>Daily mean discharge · m³/s</h2><p>Shaded interval · ${start} – ${end}. ${help}</p>
 <div class="chart-head">${key(modes, trialNames)}</div>${chart("trialFlood", "Observed flood hydrograph and simulations")}</section>
 <section>${
   hasGrid
     ? `<h2>Storm snow storage · mm SWE</h2>
 ${table(
   ["SNODAS", "Close", "Grid", ...trialLabels(models)],
   grids.map((r) => [
     when(r.start),
     when(r.close),
     num(r.grid_mm, 1),
     ...models.map((k) => num(r[trialKey(k)], 1)),
   ]),
   "Storm grid SWE",
 )}
 <p>SNODAS at 06 UTC pairs with the nearest midnight or the preceding close. The grid blends observations and a model. It cannot resolve individual hills or hourly rain retention.</p>`
     : `<h2>Daily flow in the selected window · m³/s</h2>
 ${table(
   ["Date", ...trialLabels(modes)],
   stormRows.map((r) => [r.label, ...modes.map((k) => num(r[k]))]),
   "Daily storm flow",
 )}
 <p>SNODAS grids are available for the January 2017 and April 2018 storms. Observations here are USGS daily means.</p>`
 }
 </section></div><section><h2>Storm water budget · mm</h2><p>Opening SWE precedes the shaded interval. Liquid is rain plus released melt. Rain can remain stored in the pack, so the change in SWE alone cannot identify snowfall.</p>${trialWater([start], end)}</section>
 <section><div class="row"><h2>Largest observed daily flows · ${state.trialPool === "all" ? "all months" : state.trialPool}</h2><button id="floodCSV">Flood scores CSV</button></div>
 <p>Bias across the top 20 and 50 observed events, separated by at least seven days. Peak uses the largest simulated daily mean within one day of the observation. Volume covers the centered week.</p>
 ${table(
   ["Model", "Top 20 peak", "Top 20 volume", "Top 50 peak", "Top 50 volume"],
   models.map((k) => [
     ...trialLabels([k]),
     ...[20, 50].flatMap((n) => {
       const r = floods.find((t) => t.model === trialKey(k) && t.n === n);
       return [sign(r.peak_bias, 1) + "%", sign(r.volume_bias, 1) + "%"];
     }),
   ]),
   "Flood bias",
 )}
 </section>`;
  plot(
    "trialFlood",
    rows,
    "m³/s",
    6 + stormRows.findIndex((r) => r.obs === Math.max(...stormRows.map((t) => t.obs))),
    {
      names: trialNames,
      band: [6, last],
      digits: 3,
    },
  );
  $("floodCSV").onclick = () => download(data.phase.floods, "phase-floods.csv");
  save(trialCSV(rows, "m3/s"), "phase-flood-" + start, "storm");
}
function trialBalance() {
  const p = data.phase,
    items = p.water.filter((r) => r.period === "annual");
  $("comparison").innerHTML =
    `<section><h2>Mean annual water budget · 1982–2025</h2><p>mm over all hillslopes. Gauge discharge was ${num(items[0].gauge)} mm/year. The download includes seasonal and event budgets.</p>
 ${trialTable("Annual water budget", items, ["P", "Liquid", "Δ SWE", "ET", "Δ soil", "Deep", "Surface", "Lateral", "Base", "Net routing", "Outlet"], (r) => ["precip", "liquid", "d_swe", "et", "d_soil", "deep", "surface", "lateral", "base", "net_route", "outlet"].map((k) => num(r[k])))}
 <p>Snow residual = P − liquid − Δ SWE. The soil remainder in the download includes unresolved stores and reporting differences. Net routing includes channel exchange and reach storage. Compare against the S13 archive for the original balance checks.</p></section>
 <section><div class="row"><h2>Candidate balance checks</h2><button id="auditCSV">Residuals CSV</button></div>
 ${table(
   ["Largest daily magnitude", "Date", "Signed value", "1982–2025 sum"],
   [
     ["snow_rem", "Snow (mm)"],
     ["hill_rem", "Hillslope remainder (mm)"],
     ["gw_rem", "Groundwater (mm)"],
     ["c_snow_rem", "Channel snow (mm)"],
     ["c_rem", "Channel soil (mm)"],
     ["reported_routing_m3", "Routing (m³)"],
   ].map(([id, label]) => {
     const r = p.audit.find((r) => r.model === trialKey("D") && r.quantity === id);
     return [label, r.date, r.signed_at_date.toPrecision(4), r.full_sum.toPrecision(4)];
   }),
   "Signed residuals",
 )}
 <p>Here the hillslope remainder also subtracts interception carryover. Stored mobile water and transfer timing limit interpretation. The routing check uses the solver ledger.</p></section>
 <section><div class="row"><h2>Sediment · 36 observed events</h2><button id="sedCSV">Sediment CSV</button></div>
 <p>January 1982 to September 1992 · ${num(p.sediment[0].obs_t, 0)} tonnes suspended at the gauge, including ${num(p.sediment[0].obs_events_t, 0)} tonnes inside event windows. Simulated total export and measured suspended load have different coverage.</p>
 ${trialTable("Sediment export", p.sediment, ["Total (t)", "Events (t)", "Total bias (%)", "Event bias (%)", "Within ±50%"], (r) => [num(r.sim_t, 0), num(r.sim_events_t, 0), sign(r.load_bias_pct, 1), sign(r.event_bias_pct, 1), r.hit + " / 36"])}
 </section>`;
  $("sedCSV").onclick = () => download(p.sediment, "phase-sediment.csv");
  $("auditCSV").onclick = () => download(p.audit, "phase-audit.csv");
  save(p.water, "phase-water", "water");
}
function conditionTable() {
  const rows = data.phase.conditions.filter((r) => paired(r) && r.sample === state.trialSample);
  return `<section><div class="row"><h2>November–December snow changes</h2>
  <div class="tools">${select("trialSample", "Days", [
    ["S13", "Original S13 dates"],
    ["common", "Same starting condition"],
    ["common_V", "Matched · V endpoints"],
  ])}
  <button id="conditionsCSV">All conditions CSV</button></div></div>
  <p>Mean daily change in SWE (mm) outside the 20 largest observed flood weeks in November and December. Positive means net gain. A station's gain can exceed reported precipitation.</p>
  ${table(
    ["S13 condition", "Days", ...trialLabels(modes), "Gains above P"],
    [
      ["bare", "Wet · bare start"],
      ["pack", "Wet · snowpack"],
      ["dry", "Dry · snowpack"],
    ].map(([kind, label]) => {
      const group = rows.filter((r) => r.kind === kind),
        first = group[0];
      const perDay = (v) => (first.days ? sign(v / first.days) : "—");
      return [
        label,
        first.days,
        perDay(first.obs_change),
        ...models.map((k) => perDay(group.find((r) => r.model === trialKey(k)).change)),
        first.gain_gt_p,
      ];
    }),
    "Daily SWE change on matched dates",
  )}
  <p>The S13 dates require matching wet or dry days and opening snow presence at the station and legacy distributed hill. The second selection also requires agreement with the distributed candidate. The third requires V quality codes at both endpoints for precipitation and SWE. Standard and Fortran use the same dates.</p></section>`;
}
