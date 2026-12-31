let data, d, black, keys, timer;
const names = {
  obs: "USGS",
  D25: "D25 · archived",
  Survey: "Survey · 0.01",
  Rule: "New rule",
  Map: "Project map",
  wepp_260430: "wepp_260430",
};
const colors = {
  obs: ink,
  D25: amber,
  Survey: amber,
  Map: amber,
  Rule: teal,
  wepp_260430: blue,
};
const flows = {
  base: "Groundwater release",
  deep: "Recharge",
  surface: "Surface runoff",
  lateral: "Lateral flow",
  et: "Evapotranspiration",
  soil: "Mean soil water",
  swe: "Mean snow water",
  gw: "Mean groundwater storage",
  liquid: "Liquid supply",
};
const series = (label, values, c) => ({ label, values, c });
const line = (rows, k, suffix = "") =>
  series(
    names[k],
    rows.map((r) => r[k + suffix]),
    colors[k],
  );
const byPeriod = (kind) => d[kind].filter((r) => r.period === val("period"));
const pick = (kind, k, match) =>
  byPeriod(kind).find((r) => r.model === k && match(r));
const budget = (k, season = "Annual") =>
  pick("budget", k, (r) => r.season === season);
const sum = (x, fn) => x.reduce((s, r) => s + fn(r), 0);
const shift = (v, dec = 1) => signed(v, dec);
const pair = () => [val("control"), "Rule"];
const traces = () => ["obs", ...pair()];

const years = () =>
  black
    ? val("period")
    : val("period") === "1982–1994"
      ? "1982–1994"
      : "1995–2002";
function summary() {
  const c = val("control"),
    a = budget(c),
    b = budget("Rule"),
    o = budget("obs");
  html(
    "intro",
    black
      ? "Blackwood · 601 hills, 2,335 soil profiles. D25 uses the old divisor and a 0.01 mm/h fallback. Survey removes the divisor. The new rule also raises the fallback to 0.10 mm/h. Select Survey to isolate the fallback change."
      : "Cedar · 864 hills, 1,904 soil profiles. All nine survey units lack a mapped restriction. The project supplies an independent bedrock map. Here we explicitly remove it to test uniform 0.10 mm/h. With the override in place, the producer change alone has no effect.",
  );
  html(
    "takeaway",
    black
      ? "<strong>Blackwood vs D25, 1980–2025.</strong> The median at the end of a dry week reaches 0.0538 m³/s against 0.0555 observed. Annual discharge bias grows from +2.1% to +12.6% as ET falls by 126 mm/year. Most of the shift comes from restoring mapped conductivity. Across 50 floods only 14 daily peaks improve."
      : "<strong>Cedar, 1982–2002.</strong> Without the project map, the groundwater share rises from 17.1% to 28.3%. Annual hillslope delivery changes by only 9.4 mm, while average September soil water drops by 68.4 mm. On November 25, 1999, routed discharge falls from 12.88 to 8.04 m³/s against 42.76 observed. Retain the map.",
  );
  html(
    "headline",
    [
      [
        "Groundwater",
        num(b.base_pct, 1) + "%",
        shift(b.base_pct - a.base_pct) + " percentage points",
      ],
      ["Baseflow", num(b.base, 1), shift(b.base - a.base) + " mm/year"],
      ["ET", num(b.et, 1), shift(b.et - a.et) + " mm/year"],
      [
        "Outlet error",
        shift(b.outlet - o.outlet),
        "vs " + shift(a.outlet - o.outlet) + " mm/year",
      ],
    ]
      .map(
        ([t, v, u]) =>
          '<div class="box"><small>' +
          t +
          "</small><b>" +
          v +
          "</b>" +
          u +
          "</div>",
      )
      .join(""),
  );
  html("splitTitle", years() + " · annual water balance in mm/year");
  const rows = keys.map((k) => ({ ...budget(k), title: names[k] }));
  if (black && years() === "1989–2005")
    rows.unshift({
      title: "Brooks et al. (2016)",
      delivery: 1062,
      surface: 0.128 * 1062,
      lateral: 0.473 * 1062,
      base: 0.399 * 1062,
      base_pct: 39.9,
    });
  html(
    "fractions",
    rows
      .map(
        (r) =>
          '<div class="split"><strong>' +
          r.title +
          "</strong><span>" +
          num(r.delivery, 1) +
          " mm/year · " +
          num(r.base_pct, 1) +
          '% groundwater</span></div><div class="bar">' +
          ["surface", "lateral", "base"]
            .map((k, i) => {
              const pct = (100 * r[k]) / r.delivery;
              return (
                '<span style="width:' +
                pct +
                "%;background:" +
                ["#a0420f", "#496780", "#00745d"][i] +
                '">' +
                (pct > 13 ? num(pct, 1) + "%" : "") +
                "</span>"
              );
            })
            .join("") +
          "</div>",
      )
      .join(""),
  );
  table(
    "balanceTable",
    [
      "Annual mean",
      "Surface",
      "Lateral",
      "Groundwater",
      "Delivery",
      "Recharge",
      "ET",
      "Routed outlet",
    ],
    [...rows, { title: "USGS", outlet: o.outlet }].map((r) => [
      r.title,
      ...["surface", "lateral", "base", "delivery", "deep", "et", "outlet"].map(
        (k) => num(r[k], 1),
      ),
    ]),
  );
  html(
    "interpret",
    black
      ? 'For 1989–2005, <a href="https://doi.org/10.1016/j.jhydrol.2015.12.004">Brooks et al. (2016)</a> modeled 423.7 mm/year of groundwater, 39.9% of total yield. The new rule produces 660.2 mm/year, or 47.7%. The precipitation and total yields differ between studies. Matching a percentage alone would miss the volume error.'
      : "Replacing spatial estimates with a single value increases conductivity on 79.3% of the area while lowering it on the other 20.7%. The existing project retains its map unless someone explicitly removes it.",
  );
}
function groups() {
  const groups = new Map(),
    area = sum(d.hills, (r) => r.area);
  for (const r of d.hills) {
    const id = black ? r.new : r.old < r.new ? 0 : 1;
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(r);
  }
  html("classTitle", black ? "Blackwood · 1989–2005" : "Cedar · 1982–2002");
  html(
    "classText",
    black
      ? "The two paralithic classes at 0.756 and 1.8 mm/h occupy 55.7% of the area. The 113 hills without a mapped restriction cover 11.2%. Changes below are relative to D25."
      : "The archived project averages a bedrock raster for each hill, then multiplies by 0.25. The table separates hills according to whether 0.10 mm/h increases or decreases conductivity.",
  );
  table(
    "classes",
    [
      "Group",
      "Hills",
      "Area",
      "Old K¹",
      "New K¹",
      "Δ recharge²",
      "Δ baseflow²",
      "Δ lateral²",
      "Δ surface²",
      "Δ ET²",
    ],
    [...groups.keys()]
      .sort((a, b) => a - b)
      .map((k) => {
        const rows = groups.get(k),
          a = sum(rows, (r) => r.area);
        const id = black
          ? {
              0.0018: "Lithic",
              0.1: "Unmapped",
              0.18: "Densic",
              0.756: "Paralithic",
              1.8: "Paralithic",
            }[k]
          : k
            ? "Decrease"
            : "Increase";
        return [
          id,
          rows.length,
          num((100 * a) / area, 1) + "%",
          num(sum(rows, (r) => r.old * r.area) / a, 5),
          num(rows[0].new, 4),
          ...["deep", "base", "lateral", "surface", "et"].map((c) =>
            shift(sum(rows, (r) => r.area * (r[c + "_rule"] - r[c])) / area, 2),
          ),
        ];
      }),
  );
  $("classText").append(
    " ¹ Area-weighted K in mm/h. ² Contributions in mm/year.",
  );
  hill();
}
function hill() {
  const h = d.hills.find((r) => r.hill === +val("hill"));
  html(
    "hillNote",
    num(h.area / 10000, 2) +
      " ha · " +
      h.ofes +
      " OFE" +
      (h.ofes === 1 ? "" : "s") +
      " · " +
      num(h.old, 6) +
      " → " +
      num(h.new, 4) +
      " mm/h",
  );
  const cols = ["deep", "base", "lateral", "surface", "et"];
  chart(
    "hillPlot",
    ["Drain", "Base", "Lat.", "Surf.", "ET"],
    [
      series(
        names[keys[0]],
        cols.map((k) => h[k]),
        amber,
      ),
      series(
        "New rule",
        cols.map((k) => h[k + "_rule"]),
        teal,
      ),
    ],
    "mm/year",
    { bars: true, reading: (i) => flows[cols[i]] },
  );
}
function seasonal() {
  table(
    "dry",
    [
      "Series",
      "Weeks",
      "Median closing flow m³/s",
      "Positive starts",
      "Median retained",
    ],
    byPeriod("dry").map((r) => [
      names[r.model],
      r.windows,
      num(r.end_m3s, 4),
      r.positive_starts,
      num(r.retained_pct, 1) + "%",
    ]),
  );
  const m = val("term"),
    v = byPeriod("monthly");
  const show = (k, f) =>
    series(
      names[k],
      v.filter((r) => r.model === k).map((r) => r[f]),
      colors[k],
    );
  chart(
    "cycle",
    months,
    traces().map((k) => show(k, "q")),
    "m³/s",
  );
  chart(
    "pathway",
    months,
    pair().map((k) => show(k, m)),
    ["soil", "gw", "swe"].includes(m) ? "mm" : "mm/month",
  );
  html(
    "seasonText",
    years() +
      " · Check whether changes in groundwater and soil storage coincide with the months when modeled discharge departs from the gauge. Select a pathway to see the monthly water balance.",
  );
  table(
    "seasonTable",
    [
      "Series",
      "Nov–Mar mm",
      "Apr–Jul mm",
      "Aug–Oct mm",
      "P10 m³/s",
      "Center MAE d",
      "Half MAE d",
    ],
    traces().map((k) => [
      names[k],
      ...["Nov–Mar", "Apr–Jul", "Aug–Oct"].map((s) =>
        num(budget(k, s).outlet, 1),
      ),
      num(budget(k, "Aug–Oct").p10, 3),
      num(budget(k, "Apr–Jul").centroid_mae, 1),
      num(budget(k, "Apr–Jul").half_mae, 1),
    ]),
  );
}
function fit() {
  const r = byPeriod("fit").filter(
    (r) => r.step === val("step") && r.mask === val("mask"),
  );
  const all = pick(
    "fit",
    "Rule",
    (r) => r.step === "daily" && r.mask === "all",
  );
  html(
    "coverage",
    "USGS " +
      (black ? "10336660" : "14139700") +
      " · " +
      val("period") +
      " · " +
      all.n.toLocaleString("en-US") +
      " daily readings, " +
      all.estimated +
      " estimated. " +
      (!black && val("period") === "1995–2003"
        ? "The gauge ends on 29 September 2003. Annual and seasonal summaries end in 2002."
        : "The full gauge window contributes to the budgets."),
  );
  table(
    "fitTable",
    [
      "Model",
      "N",
      "NSE",
      "KGE",
      "Mean score",
      "Bias",
      "r",
      "Spread ratio",
      "Mean ratio",
      "RMSE m³/s",
    ],
    r.map((x) => [
      names[x.model],
      x.n,
      ...["nse", "kge", "joint"].map((k) => num(x[k], 4)),
      shift(x.bias_pct, 2) + "%",
      ...["r", "alpha", "beta", "rmse"].map((k) => num(x[k], 3)),
    ]),
  );
  const u = byPeriod("uncertainty").find((r) => r.control === val("control"));
  html(
    "interval",
    "All readings, daily · Paired 95% range for the change in mean score against " +
      names[u.control] +
      " is " +
      shift(u.joint_lo, 4) +
      " to " +
      shift(u.joint_hi, 4) +
      " across 10,000 calendar-year resamples. This range measures sensitivity to the years available. Gauge, forcing and parameter uncertainty remain. The largest daily change was " +
      shift(u.delta_m3s, 3) +
      " m³/s on " +
      u.largest +
      ".",
  );
}
function hydro() {
  const rows = d.daily.filter(
    (r) =>
      r.date.startsWith(val("year")) &&
      {
        all: true,
        late: [8, 9, 10].includes(+r.date.slice(5, 7)),
        spring: [4, 5, 6, 7].includes(+r.date.slice(5, 7)),
        winter: +r.date.slice(5, 7) > 10,
      }[val("window")],
  );
  const labels = rows.map((r) => r.date),
    ks = traces();
  if (black && val("native") === "yes") ks.push("wepp_260430");
  chart(
    "hydro",
    labels,
    ks.map((k) => line(rows, k)),
    "Daily mean · m³/s",
    {
      prec: 3,
      reading: (i) => labels[i] + (rows[i].estimated ? " · estimated" : ""),
    },
  );
  chart(
    "basePlot",
    labels,
    pair().map((k) => line(rows, k, "_base")),
    "Groundwater · mm/day",
    { short: true, prec: 4 },
  );
  chart(
    "soilPlot",
    labels,
    pair().map((k) => line(rows, k, "_soil")),
    "Soil water · mm",
    { short: true },
  );
  const a = d.daily.reduce((prev, r) =>
    Math.abs(r.Rule_swe - r[val("control") + "_swe"]) >
    Math.abs(prev.Rule_swe - prev[val("control") + "_swe"])
      ? r
      : prev,
  );
  html(
    "snowText",
    "The largest daily difference in basin SWE across the complete run was " +
      shift(a.Rule_swe - a[val("control") + "_swe"], 4) +
      " mm on " +
      a.date +
      ". The soil series below uses the <a href='#year'>hydrograph year and window</a> above. Soil water includes ice.",
  );
}
function events() {
  const full = d.events.filter(
    (r) =>
      r.model === "Rule" &&
      (black
        ? r.pool === "all"
        : r.pool === (val("period") === "1982–1994" ? "fit" : "validation")),
  );
  html(
    "poolText",
    black
      ? "The 50 observed flood windows are fixed across Blackwood comparisons, independent of the record selected above."
      : "The 50 fixed observed flood windows follow the Cedar gauge record selected above.",
  );
  opts(
    "event",
    Object.fromEntries(
      full.map((r) => [
        r.date,
        "#" + r.rank + " · " + r.date + " · " + num(r.obs, 2) + " m³/s",
      ]),
    ),
    full[0].date,
  );
  flood();
  const rowsByPool = d.influence.filter((r) => r.pool === full[0].pool);
  const v = (k, exclusion) =>
    rowsByPool.find((r) => r.model === k && r.exclusion === exclusion);
  const base = v(val("control"), "No exclusions"),
    rule = v("Rule", "No exclusions");
  const change = base.sse - rule.sse,
    top =
      change -
      (v(val("control"), "Largest day").sse - v("Rule", "Largest day").sse);
  html(
    "sseNote",
    "Over " +
      base.n.toLocaleString("en-US") +
      " days, the new rule " +
      (change > 0 ? "reduces" : "increases") +
      " the sum of squared errors by " +
      num(Math.abs(change), 1) +
      " (m³/s)². The highest observed flow (" +
      rule.largest +
      ") alone " +
      (top > 0 ? "reduces" : "increases") +
      " it by " +
      num(Math.abs(top), 1) +
      ". Across all 50 peaks the mean absolute error changes from " +
      num(base.peak_mae_50, 2) +
      " to " +
      num(rule.peak_mae_50, 2) +
      " m³/s.",
  );
  table(
    "influence",
    ["Dates removed", "Days kept", names[val("control")], "New rule", "Δ NSE"],
    uniq(rowsByPool.map((r) => r.exclusion)).map((ex) => {
      const a = v(val("control"), ex),
        b = v("Rule", ex);
      return [ex, a.n, num(a.nse, 4), num(b.nse, 4), shift(b.nse - a.nse, 4)];
    }),
  );
  const rows = d.screens.filter(
    (r) =>
      r.control === val("control") &&
      r.flag &&
      ["Peak", "Lag", "Week", "Recession"].includes(r.metric) &&
      full.some((z) => z.date === r.target),
  );
  html(
    "eventFlags",
    uniq(rows.map((r) => r.target)).length +
      " of 50 windows require review. " +
      ["Peak", "Week", "Recession"]
        .map(
          (k) =>
            k +
            " error grew by over 10% of the observed value in " +
            rows.filter((r) => r.metric === k).length,
        )
        .join(". ") +
      ".",
  );
}
function flood() {
  const date = val("event"),
    i = d.daily.findIndex((r) => r.date === date),
    z = d.daily.slice(i - 3, i + 4);
  chart(
    "flood",
    z.map((r) => r.date.slice(5)),
    traces().map((k) => line(z, k)),
    "Daily mean · m³/s",
    { start: 3, reading: (i) => z[i].date },
  );
  table(
    "entering",
    [
      "Series",
      "Opening soil mm",
      "Liquid mm",
      "Surface mm",
      "Lateral mm",
      "Recharge mm",
      "Baseflow mm",
      "Outlet m³/s",
    ],
    [
      ["USGS", "—", "—", "—", "—", "—", "—", num(z[3].obs)],
      ...keys.map((k) => [
        names[k],
        num(z[2][k + "_soil"]),
        ...["liquid", "surface", "lateral", "deep", "base"].map((f) =>
          num(z[3][k + "_" + f]),
        ),
        num(z[3][k]),
      ]),
    ],
  );
  const a = d.events.filter(
    (r) => r.date === date && (!black || r.pool === "all"),
  );
  table(
    "eventStats",
    ["Series", "Peak m³/s", "Lag d", "Week Mm³", "Recession Mm³"],
    [
      ["USGS", num(a[0].obs), "—", num(a[0].obs7 / 1e6), num(a[0].obs3 / 1e6)],
      ...a.map((x) => [
        names[x.model],
        num(x.best),
        x.lag,
        num(x.sim7 / 1e6),
        num(x.sim3 / 1e6),
      ]),
    ],
  );
}
function storm() {
  if (!black) return;
  const rows = d.half
    .filter((r) => r.event === val("storm"))
    .map((r) => ({ ...r, obs: r.observed }));
  chart(
    "pulse",
    rows.map((r) => r.start.slice(5, 16)),
    traces().map((k) => line(rows, k)),
    "30-minute mean · m³/s",
    { reading: (i) => rows[i].start },
  );
  const a = d.storms.filter((r) => r.event === val("storm"));
  table(
    "stormStats",
    ["Series", "Peak m³/s", "Lag h", "48 h Mm³"],
    [
      ["USGS", num(a[0].obs), "—", num(a[0].obs_m3 / 1e6)],
      ...a.map((x) => [
        names[x.model],
        num(x.peak),
        x.lag_h,
        num(x.model_m3 / 1e6),
      ]),
    ],
  );
}
function checks() {
  if (black) {
    table(
      "archive",
      [
        "1990–Sep 2014",
        "Surface mm/y",
        "Lateral mm/y",
        "Baseflow mm/y",
        "Delivery mm/y",
        "Groundwater share",
      ],
      d.archive
        .filter((r) => r.end === "2014-09-30")
        .map((r) => [
          names[r.model] || r.model,
          ...[r.surface, r.lateral, r.base, r.delivery].map((v) => num(v, 1)),
          num(r.base_pct, 1) + "%",
        ]),
    );
    table(
      "flights",
      [
        "Flight end",
        "ASO SWE mm",
        "D25",
        "New rule",
        "Sample cells",
        "ASO depth m",
        "D25",
        "New rule",
      ],
      d.flights
        .filter((r) => r.end === r.close)
        .map((r) => [
          r.end,
          ...[r.swe_obs, r.swe_control, r.swe_rule].map((x) => num(x, 3)),
          r.panel_cells,
          ...[r.depth_obs, r.depth_control, r.depth_rule].map((x) => num(x, 4)),
        ]),
    );
    table(
      "stations",
      [
        "Site",
        "Hill",
        "km",
        "Model",
        "Years",
        "Peak MAE mm",
        "Melt years",
        "Melt MAE d",
      ],
      d.stations.map((r) => [
        r.name,
        r.hill,
        num(r.km, 1),
        names[r.model],
        r.years,
        num(r.peak_mae),
        r.melt_years,
        num(r.melt_mae),
      ]),
    );
  }
  html(
    "checkText",
    black
      ? "Blackwood uses the archived Daymet forcing with precipitation ×1.20, anisotropy 25 on anisotropic layers, Kcb 0.95 and recession 0.04/day. All 601 hills feed 315 reaches. We reused 488 survey histories and 8 uniform histories with identical inputs, ran 105 more and routed the full set."
      : "Cedar uses the archived weather, anisotropy 10 on anisotropic layers, Kcb 0.80 and recession 0.12/day. Both runs start with empty groundwater reservoirs, preserve channel-plane inputs and route 864 hills through 371 reaches.",
  );
  table(
    "ledger",
    [
      "Model",
      "Days",
      "Internal m³",
      "Groundwater mm",
      "Admission mm",
      "Routing m³",
      "Signed solver total m³",
    ],
    d.closure.map((r) => [
      names[r.model],
      r.days,
      ...[r.max_balance_m3, r.max_gw_mm, r.max_admission_mm].map((x) =>
        x.toExponential(2),
      ),
      num(r.max_route_m3, 3),
      num(r.sum_solver_m3, 3),
    ]),
  );
  const flags = d.screens.filter((r) => r.control === val("control") && r.flag);
  html(
    "flagText",
    "Against " +
      names[val("control")] +
      ", " +
      flags.length +
      " checks exceed the predeclared review limits. " +
      (black
        ? "The screens use the full 1980–2025 period."
        : "The screens include both Cedar periods.") +
      " For observed quantities, change is the increase in absolute error. For modeled stocks and fluxes it is the magnitude of the change.",
  );
  table(
    "flags",
    [
      "Measure",
      "Window",
      "Unit",
      "Observed",
      "Control",
      "Rule",
      "Change",
      "Limit",
    ],
    flags.map((r) => [
      r.metric,
      r.target,
      r.unit,
      ...[r.observed, r.control_value, r.rule_value, r.change, r.limit].map(
        (v) => num(v, 3),
      ),
    ]),
  );
}
function render() {
  summary();
  groups();
  seasonal();
  fit();
  hydro();
  events();
  storm();
  checks();
}
function choosePeriod() {
  const bounds = val("period").split("–").map(Number);
  const options = uniq(d.annual.map((r) => r.year)).filter(
    (y) => y >= bounds[0] && y <= bounds[1],
  );
  opts("year", options, options.includes(1997) ? 1997 : 1994);
  render();
}
function switchBasin() {
  d = data[val("basin")];
  black = val("basin") === "blackwood";
  names.Rule = black ? "New rule" : "No map · 0.10";
  keys = black ? ["D25", "Survey", "Rule"] : ["Map", "Rule"];
  opts("period", uniq(d.fit.map((r) => r.period)));
  opts(
    "control",
    Object.fromEntries(keys.slice(0, -1).map((k) => [k, names[k]])),
  );
  for (const id of ["subdaily", "observedSnow", "nativeBox", "legacy"])
    $(id).hidden = !black;
  opts(
    "hill",
    d.hills.map((r) => r.hill),
    black ? 101 : 1,
  );
  if (black) opts("storm", uniq(d.storms.map((r) => r.event)));
  opts("dataset", Object.keys(d), "daily");
  choosePeriod();
}
function start() {
  $("content").hidden = false;
  opts("term", flows);
  for (const [id, fn] of Object.entries({
    basin: switchBasin,
    period: choosePeriod,
    control: render,
    term: seasonal,
    year: hydro,
    window: hydro,
    native: hydro,
    mask: fit,
    step: fit,
    hill,
    event: flood,
    storm,
  }))
    $(id).onchange = fn;
  $("download").onclick = () =>
    save(val("basin") + "-" + val("dataset"), d[val("dataset")]);
  window.addEventListener("resize", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      hill();
      seasonal();
      hydro();
      flood();
      storm();
    }, 130);
  });
  switchBasin();
  $("loading").hidden = true;
  if (location.hash) $(location.hash.slice(1))?.scrollIntoView();
}
(async () => {
  try {
    const raw = Uint8Array.from(atob($("payload").textContent.trim()), (c) =>
      c.charCodeAt(0),
    );
    data = await new Response(
      new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).json();
    start();
  } catch (e) {
    $("loading").textContent = "Unable to load report. " + e.message;
    throw e;
  }
})();
