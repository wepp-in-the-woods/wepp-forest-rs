let data, timer;
const series = (label, values, c) => ({ label, values, c });
const name = (key) =>
  ({
    F: "wepp_260430",
    D25: "D25 · archived",
    obs: "Observed",
    Survey: "Survey · b 0.040",
  })[key] || "0.115 · b " + num(+key.slice(1) / 1000, 3);
const lines = (rows, k) => [
  series(
    "Observed",
    rows.map((r) => r.obs),
    ink,
  ),
  series(
    "D25",
    rows.map((r) => r.D25),
    amber,
  ),
  series(
    name(k),
    rows.map((r) => r[k]),
    k === "F" ? blue : teal,
  ),
];
const cards = (arr) =>
  arr
    .map(
      ([title, v]) =>
        `<div class="box"><small>${title}</small><b>${v}</b></div>`,
    )
    .join("");
const scored = (period) => data.results.filter((r) => r.period === period);
const ranked = () =>
  scored("1980–2025")
    .filter((r) => r.model.startsWith("B"))
    .sort((a, b) => b.joint - a.joint);
function overview() {
  const rows = scored("1989–2005").filter((x) =>
      ["F", "D25", "B040", "Survey"].includes(x.model),
    ),
    a = rows.find((x) => x.model === "B040");
  const survey = rows.find((x) => x.model === "Survey");
  const published = {
    label: "Brooks et al.",
    surface_pct: 12.8,
    lateral_pct: 47.3,
    base_pct: 39.9,
    delivery: 1062,
    base: 423.738,
  };
  const all = [published, ...rows];
  html(
    "headline",
    cards([
      ["Published baseflow", "424 mm/yr"],
      ["D25 baseflow", "11.2 mm/yr"],
      ["Uniform K 0.115", num(a.base, 1) + " mm/yr"],
      ["Survey K", num(survey.base, 1) + " mm/yr"],
    ]),
  );
  html(
    "strips",
    all
      .map(
        (x) =>
          `<div><div class="barLabel"><b>${x.label || name(x.model)}</b><span>${num(x.base_pct, 1)}% groundwater</span></div><div class="bar" aria-hidden="true"><span class="surf" style="width:${x.surface_pct}%"></span><span class="lat" style="width:${x.lateral_pct}%"></span><span class="gw" style="width:${x.base_pct}%"></span></div></div>`,
      )
      .join(""),
  );
  table(
    "shares",
    [
      "Run",
      "Total mm",
      "Surface %",
      "Lateral %",
      "Base %",
      "Base mm",
      "Base million m³",
    ],
    all.map((x) => [
      x.label || name(x.model),
      num(x.delivery, 1),
      num(x.surface_pct, 1),
      num(x.lateral_pct, 1),
      num(x.base_pct, 1),
      num(x.base, 1),
      x.label ? "12.08 or 13.18" : num(x.base_Mm3),
    ]),
  );
  html(
    "verdict",
    `With a common bed conductivity of 0.115 mm/h, annual groundwater release differs from the paper by <b>${signed(a.base - published.base, 1)} mm</b>. Its share differs by <b>${signed(a.base_pct - published.base_pct, 1)} percentage points</b>. The denominator matters. At this run’s total delivery, a 39.9% share would require ${num(0.399 * a.delivery, 1)} mm/year.`,
  );
  const base = rows.find((x) => x.model === "D25");
  table(
    "pathways",
    [
      "1989–2005 · mm/year",
      "D25",
      "K 0.115",
      "Δ from D25",
      "Survey",
      "Δ from D25",
    ],
    Object.entries({
      precip: "Precipitation",
      surface: "Surface",
      lateral: "Lateral",
      et: "ET",
      deep: "Recharge",
      base: "Baseflow",
      delivery: "Delivery",
    }).map(([key, label]) => [
      label,
      num(base[key], 1),
      num(a[key], 1),
      signed(a[key] - base[key], 1),
      num(survey[key], 1),
      signed(survey[key] - base[key], 1),
    ]),
  );
  const soils = uniq(data.soils.map((r) => r.footer_mm_h)).sort(
    (a, b) => a - b,
  );
  table(
    "footers",
    ["D25 K", "Survey K", "OFEs", "Area %", "D25", "0.115", "Survey"],
    soils.map((k) => {
      const rows = data.soils.filter((r) => r.footer_mm_h === k);
      return [
        num(k, 5),
        num(rows[0].source_mm_h ?? k, 4),
        rows.reduce((s, r) => s + r.count, 0),
        num(
          rows.reduce((s, r) => s + r.area_pct, 0),
          1,
        ),
        ...["D25", "B040", "Survey"].map((key) =>
          num(
            data.by_soil.find((x) => x.case === key && x.archived_k === k)
              .deep_basin_mm,
            2,
          ),
        ),
      ];
    }),
  );
  const winner = ranked()[0];
  html(
    "decision",
    `Among routed cases at 0.115 mm/h, <b>${name(winner.model)}</b> scores highest on the 46-year daily objective. Keep <b>0.040/day</b> as the working reference. It better matches dry-week flow, with little loss in the daily score. Raising conductivity brings groundwater closer to the published amount while increasing total water delivery. Review the water surplus before adopting a new bed conductivity. The published groundwater fraction is a modeled reference, and this limited grid cannot identify a unique physical parameter pair.`,
  );
  table(
    "ledger",
    [
      "Case",
      "Max reservoir gap mm",
      "Max admission gap mm",
      "Closing stock mm",
      "Routing residual m³",
      "Unmet m³",
    ],
    data.closure.map((r) => [
      name(r.model),
      r.gw_max_mm.toExponential(2),
      r.admission_max_mm.toExponential(2),
      num(r.end_storage_mm),
      num(r.solver_sum_m3),
      num(r.unmet_m3, 0),
    ]),
  );
}
function bed() {
  const rows = data.panel.filter(
    (r) => r.hills == val("sample") && r.first === 1989,
  );
  const k = val("measure"),
    seriesRows = rows
      .filter((r) => Number.isFinite(+r.k_mm_h))
      .sort((a, b) => a.k_mm_h - b.k_mm_h);
  chart(
    "conductivity",
    seriesRows.map((r) => r.k_mm_h),
    [
      series(
        $("measure").selectedOptions[0].text,
        seriesRows.map((r) => r[k]),
        teal,
      ),
    ],
    "K · mm/h",
    {
      bars: true,
      prec: 1,
      start: seriesRows.findIndex((r) => +r.k_mm_h === 0.115),
    },
  );
  const r = (key) => rows.find((x) => x.k_mm_h === key);
  table(
    "panelTable",
    [
      "Bed K · mm/h",
      "Surface mm",
      "Lateral mm",
      "Base mm",
      "Base %",
      "Base P10–P90 mm",
      "Total mm",
    ],
    [r("control"), ...seriesRows, r("sealed"), r("source")].map((x) => {
      const row = [
        { control: "Archived", sealed: "Sealed", source: "Survey" }[x.k_mm_h] ||
          x.k_mm_h,
        ...[x.surface, x.lateral, x.base, x.base_pct].map((v) => num(v, 1)),
        num(x.p10, 0) + "–" + num(x.p90, 0),
        num(x.delivery, 1),
      ];
      row.win = +x.k_mm_h === 0.115;
      return row;
    }),
  );
}
function memory() {
  const b = +val("rate") / 1000,
    r = data.sweep.find((t) => t.source === "uniform" && t.b === b);
  $("rateText").value = num(b, 3) + " / day";
  html(
    "memory",
    cards([
      ["Half depletion", num(r.half_days, 1) + " days"],
      ["Mean lag", num(r.mean_lag_days, 1) + " days"],
      ["Annual release", num(r.base_mm_y, 1) + " mm"],
      ["Aug–Oct release", num(r.late_mm, 1) + " mm"],
    ]),
  );
  const test = data.sweep.filter((x) => x.source === "uniform");
  const control = data.sweep.filter((x) => x.source === "D25");
  const survey = data.sweep.filter((x) => x.source === "Survey");
  const scores = data.sweep.map((x) => x.joint);
  chart(
    "screen",
    test.map((x) => num(x.b, 3)),
    [
      series(
        "D25 soils",
        control.map((x) => x.joint),
        amber,
      ),
      series(
        "K 0.115",
        test.map((x) => x.joint),
        teal,
      ),
      series(
        "Survey",
        survey.map((x) => x.joint),
        purple,
      ),
    ],
    "Unrouted joint score · b per day",
    {
      prec: 5,
      start: test.indexOf(r),
      range: [Math.min(...scores), Math.max(...scores)],
    },
  );
  const n = Array.from({ length: 181 }, (_, i) => i);
  chart(
    "pulse",
    n,
    [b, 0.04].map((k, i) =>
      series(
        i ? "Control b 0.040" : "Selected b " + num(b, 3),
        n.map((t) => 10 * k * (1 - k) ** t),
        i ? amber : teal,
      ),
    ),
    "mm/day · days after recharge",
    { prec: 3, start: 0 },
  );
  const sums = Array.from({ length: 12 }, () => [0, 0, 0]);
  let store = 0,
    ref = 0;
  for (const row of data.daily) {
    const m = +row.date.slice(5, 7) - 1;
    store += row.deep;
    ref += row.deep;
    sums[m][0] += row.deep / 46;
    sums[m][1] += (store * b) / 46;
    sums[m][2] += (ref * 0.04) / 46;
    store *= 1 - b;
    ref *= 0.96;
  }
  chart(
    "cycle",
    months,
    ["Recharge", "Selected release", "Control release"].map((s, j) =>
      series(
        s,
        sums.map((v) => v[j]),
        [ink, teal, amber][j],
      ),
    ),
    "mm/month",
    { prec: 2, start: 5 },
  );
}
function gauge() {
  const period = val("period"),
    all = scored(period),
    key = val("model"),
    obs = data.observed.find((r) => r.period === period);
  table(
    "scoreTable",
    [
      "Routed case",
      "Joint",
      "NSE",
      "KGE",
      "Bias %",
      "Monthly NSE",
      "Center error d",
      "Nov–Mar mm",
      "Apr–Jul mm",
      "Aug–Oct mm",
    ],
    all
      .map((r) => {
        const row = [
          name(r.model),
          num(r.joint, 4),
          num(r.nse, 4),
          num(r.kge, 4),
          signed(r.bias_pct, 1),
          num(r.monthly_nse, 3),
          signed(r.center_days, 1),
          num(r.winter_mm, 1),
          num(r.spring_mm, 1),
          num(r.late_mm, 1),
        ];
        row.win = r.model === key;
        return row;
      })
      .concat([
        [
          "Observed",
          "—",
          "—",
          "—",
          "—",
          "—",
          "—",
          ...["winter", "spring", "late"].map((s) =>
            num(all[0][s + "_obs_mm"], 1),
          ),
        ],
      ]),
  );
  const mode = val("window"),
    [start, end] = period.split("–").map(Number),
    byMonth = mode === "monthly";
  const years = Array.from({ length: end - start + 1 }, (_, i) => i + start);
  if ($("year").options.length !== years.length)
    opts("year", years, years.includes(+val("year")) ? val("year") : 1997);
  $("year").disabled = byMonth;
  let rows = data.daily.filter(
    (r) => +r.date.slice(0, 4) >= start && +r.date.slice(0, 4) <= end,
  );
  if (byMonth) {
    const sums = Array.from({ length: 12 }, () => ({
      obs: 0,
      D25: 0,
      [key]: 0,
      count: 0,
    }));
    for (const x of rows) {
      const m = sums[+x.date.slice(5, 7) - 1];
      for (const k of ["obs", "D25", key]) m[k] += x[k];
      m.count++;
    }
    rows = sums.map((s) =>
      Object.fromEntries(Object.keys(s).map((k) => [k, s[k] / s.count])),
    );
  } else
    rows = rows.filter(
      (r) =>
        r.date.startsWith(val("year")) &&
        (mode !== "summer" || ["08", "09"].includes(r.date.slice(5, 7))),
    );
  chart(
    "flow",
    byMonth ? months : rows.map((r) => r.date + (r.estimated ? " *" : "")),
    lines(rows, key),
    "Daily mean m³/s" + (byMonth ? " · by month" : " · * estimated"),
    { prec: 4 },
  );
  table(
    "season",
    ["Case", "Mean lag d", "Nov–Mar", "Apr–Jul", "Aug–Oct", "Annual", "Base %"],
    all.map((r) => [
      name(r.model),
      num(r.model.startsWith("B") ? 1000 / +r.model.slice(1) - 1 : 24, 1),
      ...[
        "winter_base_mm",
        "spring_base_mm",
        "late_base_mm",
        "base",
        "base_pct",
      ].map((k) => num(r[k], 1)),
    ]),
  );
  table(
    "parts",
    [
      "Month · " + name(key),
      "Surface",
      "Lateral",
      "Base",
      "Delivery",
      "Outlet",
      "Gauge",
      "Error",
    ],
    data.monthly
      .filter((r) => r.model === key)
      .map((r) => [
        months[r.month - 1],
        ...["surface", "lateral", "base", "delivery", "q_mm", "obs_mm"].map(
          (k) => num(r[k], 1),
        ),
        signed(r.q_mm - r.obs_mm, 1),
      ]),
  );
  table(
    "dry",
    [
      "Dry intervals",
      "Count",
      "Median flow m³/s",
      "7-day retention %",
      "Apparent daily decline %",
    ],
    [{ model: "obs", ...obs }, ...all].map((r) => [
      name(r.model),
      r.dry_n,
      num(r.dry_median_m3s, 4),
      num(100 * r.retained_7d, 1),
      num(r.apparent_b * 100, 2),
    ]),
  );
}
function flood() {
  const ev = val("event"),
    key = val("stormModel"),
    x = data.half.filter((r) => r.event === ev);
  chart(
    "hydro",
    x.map((r) => r.start.slice(5, 16)),
    lines(
      x.map((r) => ({ ...r, obs: r.observed })),
      key,
    ),
    "Half-hour mean m³/s",
  );
  table(
    "stormStats",
    ["Run", "Observed m³/s", "Peak m³/s", "Lag h", "Volume error %"],
    data.storms
      .filter((r) => r.event === ev)
      .map((r) => [
        name(r.model),
        num(r.observed),
        num(r.peak),
        signed(r.lag_h, 1),
        signed((r.sim_m3 / r.obs_m3 - 1) * 100, 1),
      ]),
  );
  table(
    "peakStats",
    ["50 floods", "Peak MAE m³/s", "Timing MAE d", "Week MAE million m³"],
    scored("1980–2025").map((r) => [
      name(r.model),
      num(r.peak_mae),
      num(r.peak_lag_mae),
      num(r.week_mae_Mm3, 3),
    ]),
  );
}
function render() {
  bed();
  memory();
  gauge();
  flood();
}
function start() {
  $("content").hidden = false;
  overview();
  const keys = scored("1980–2025").map((r) => r.model),
    cases = keys.filter((k) => k.startsWith("B") || k === "Survey");
  for (const id of ["model", "stormModel"]) {
    const list = id === "model" ? ["F", ...cases] : cases;
    opts(id, Object.fromEntries(list.map((k) => [k, name(k)])), "B040");
  }
  opts("event", uniq(data.half.map((r) => r.event)));
  for (const id of ["sample", "measure"]) $(id).onchange = bed;
  for (const id of ["period", "year", "window", "model"])
    $(id).onchange = gauge;
  for (const id of ["event", "stormModel"]) $(id).onchange = flood;
  $("rate").oninput = memory;
  $("reset").onclick = () => {
    set("rate", 40);
    memory();
  };
  for (const b of document.querySelectorAll("[data-csv]"))
    b.onclick = () => save(b.dataset.csv, data[b.dataset.csv]);
  window.onresize = () => {
    clearTimeout(timer);
    timer = setTimeout(render, 130);
  };
  render();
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
