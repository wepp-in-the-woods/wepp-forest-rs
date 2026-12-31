let data, runs, ids, resize;
const full = "1982–2003";
const label = (k) => (k === "obs" ? "USGS" : ids[k]);
const name = (s) =>
  ids[s.model] +
  " · K ×" +
  s.map_multiplier +
  " · ratio " +
  s.anisotropy +
  " · " +
  s.bfcoeff +
  "/day";
const cols = {
  soil: "Soil water",
  surface: "Surface runoff",
  lateral: "Lateral flow",
  base: "Groundwater release",
  deep: "Recharge",
  liquid: "Liquid supply",
  swe: "Snow water",
  precip: "Precipitation",
  et: "ET",
};
const focus = () => uniq([val("left"), val("right")]);
const records = () => focus().map((k) => runs[k]);
const avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;
function fit() {
  const rows = data.fit
    .filter(
      (r) =>
        r.period === val("period") &&
        r.step === val("step") &&
        r.mask === val("mask"),
    )
    .sort((a, b) => b.joint - a.joint);
  const f = rows[0];
  $("sample").textContent =
    f.n.toLocaleString("en-US") +
    " " +
    (val("step") === "daily" ? "days" : "monthly means") +
    " · " +
    f.estimated +
    " estimated days included · Sorted by mean score";
  table(
    "runs",
    [
      "Run",
      "K multiplier",
      "Anisotropy",
      "Release / day",
      "NSE",
      "KGE",
      "Mean score",
      "Bias %",
      "RMSE m³/s",
    ],
    rows.map((r) => {
      const m = r.model,
        s = runs[m];
      const row = [
        '<button type="button" data-key="' +
          m +
          '" aria-label="Compare run ' +
          ids[m] +
          '" aria-pressed="' +
          (m === val("right")) +
          '">' +
          ids[m] +
          "</button>",
        "×" + s.map_multiplier,
        s.anisotropy,
        s.bfcoeff,
        num(r.nse, 4),
        num(r.kge, 4),
        num(r.joint, 4),
        signed(r.bias_pct, 2),
        num(r.rmse, 3),
      ];
      row.win = m === val("right");
      return row;
    }),
  );
  $("runs")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          const k = b.dataset.key;
          if (k === val("left")) set("left", val("right"));
          set("right", k);
          update();
          $("runs")
            .querySelector('[data-key="' + k + '"]')
            .focus({ preventScroll: true });
        }),
    );
}
function keyOf(k, v) {
  if (!v) return k;
  return (v === "base" ? k : k.replace(/04$/, "")) + "_" + v;
}
function daily(id, rows, variable = "", start) {
  const keys = variable ? focus() : ["obs", ...focus()];
  const lines = keys.map((k) => ({
    label: label(k),
    values: rows.map((r) => r[keyOf(k, variable)]),
    c: k === "obs" ? ink : k === val("left") ? amber : teal,
  }));
  const unit = variable
    ? cols[variable] +
      (["soil", "swe"].includes(variable) ? " · mm" : " · mm/day")
    : "Discharge · m³/s";
  chart(
    id,
    rows.map((r) => r.date),
    lines,
    unit,
    {
      start,
      reading: (i) =>
        rows[i].date + (!variable && rows[i].estimated ? " · estimated" : ""),
    },
  );
}
function hydro() {
  const rows = data.daily.filter(
    (r) =>
      r.date.startsWith(val("year")) &&
      (val("span") === "all" ||
        (val("span") === "summer"
          ? ["08", "09"].includes(r.date.slice(5, 7))
          : r.date.slice(5, 7) >= "10")),
  );
  daily("hydro", rows);
}
function storm() {
  const t = val("event"),
    i = data.daily.findIndex((r) => r.date === t),
    rows = data.daily.slice(i - 10, i + 11);
  daily("flood", rows, "", 10);
  daily("state", rows, val("variable"), 10);
  const p = data.events.filter((r) => r.date === t);
  const first = p[0];
  table(
    "stormtable",
    [
      "Series",
      "On date m³/s",
      "Nearby peak m³/s",
      "Lag days",
      "Week Mm³",
      "Opening soil mm",
    ],
    [
      ["USGS", num(first.obs), num(first.obs), 0, num(first.obs7 / 1e6), "—"],
      ...focus().map((k) => {
        const x = p.find((r) => r.model === k);
        return [
          ids[k],
          num(x.same),
          num(x.best),
          x.lag,
          num(x.sim7 / 1e6),
          num(data.daily[i - 4][keyOf(k, "soil")], 1),
        ];
      }),
    ],
  );
  const budgets = focus().map((k) =>
    data.storms.find((r) => r.date === t && r.model === k),
  );
  $("retention").textContent = budgets
    .map(
      (r) =>
        ids[r.model] +
        " received " +
        num(r.liquid, 1) +
        " mm of liquid and " +
        (r.soil_change < 0 ? "lost " : "gained ") +
        num(Math.abs(r.soil_change), 1) +
        " mm of soil water.",
    )
    .join(" ");
  table(
    "ledger",
    [
      "Run",
      "Liquid",
      "Δ Soil",
      "ET",
      "Surface",
      "Lateral",
      "Recharge",
      "GW release",
      "Outlet",
    ],
    budgets.map((r) => [
      ids[r.model],
      ...[
        "liquid",
        "soil_change",
        "et",
        "surface",
        "lateral",
        "deep",
        "base",
        "week_sim_mm",
      ].map((k) => num(r[k], 1)),
    ]),
  );
  table(
    "floods",
    [
      "Run",
      "Window",
      "Peaks",
      "Misses",
      "Nearby bias %",
      "Week bias %",
      "Mean absolute lag, days",
    ],
    data.floods
      .filter((r) => focus().includes(r.model))
      .map((r) => [
        ids[r.model],
        r.season,
        r.n,
        r.missed,
        signed(r.best_pct, 1),
        signed(r.week_pct, 1),
        num(r.abs_lag, 2),
      ]),
  );
}
function balance() {
  const q = (m) => data.cycle.find((r) => r.model === "obs" && r.month === m).q;
  table(
    "seasonal",
    ["Series", "April", "Dry week", "November"],
    [
      [
        "USGS",
        num(q(4), 3),
        num(
          data.dry.find((r) => r.period === full && r.model === "obs").end_m3s,
          3,
        ),
        num(q(11), 3),
      ],
      ...records().map((r) => [
        ids[r.model],
        num(r.apr_q, 3),
        num(r.dry_q, 3),
        num(r.nov_q, 3),
      ]),
    ],
  );
  html(
    "budget",
    records()
      .map(
        (r) =>
          '<div class="pick"><b>' +
          name(r) +
          "</b><span>" +
          num(r.delivery, 1) +
          ' mm/year</span></div><div class="bar">' +
          ["surface", "lateral", "base"]
            .map((k, i) => {
              const share = (100 * r[k]) / r.delivery;
              return (
                '<span style="background:' +
                ["#a0420f", "#496780", "#00745d"][i] +
                ";width:" +
                share +
                '%" title="' +
                cols[k] +
                " " +
                num(share, 1) +
                '%">' +
                num(share, 0) +
                "%</span>"
              );
            })
            .join("") +
          "</div>",
      )
      .join(""),
  );
  table(
    "pathways",
    [
      "Run",
      "Surface mm/yr",
      "Lateral mm/yr",
      "Recharge mm/yr",
      "Groundwater mm/yr",
      "ET mm/yr",
      "Sept soil mm",
    ],
    records().map((r) => [
      ids[r.model],
      ...["surface", "lateral", "deep", "base", "et", "sept"].map((k) =>
        num(r[k], 1),
      ),
    ]),
  );
  const v = val("variable");
  for (const field of ["q", v]) {
    const q = field === "q";
    const keys = q ? ["obs", ...focus()] : focus();
    const unit = q
      ? "Discharge · m³/s"
      : cols[v] + (["soil", "swe"].includes(v) ? " · mm" : " · mm/month");
    chart(
      q ? "cycle" : "monthly",
      months,
      keys.map((k) => ({
        label: label(k),
        values: data.cycle.filter((r) => r.model === k).map((r) => r[field]),
        c: k === "obs" ? ink : k === val("left") ? amber : teal,
      })),
      unit,
    );
  }
}
function compare() {
  const sse = (k, group) =>
    data.squared.find((r) => r.model === k && r.sample === group).sse;
  table(
    "errors",
    ["Run", "Peak dates SSE", "Other days SSE", "Total SSE"],
    data.summary.map((r) => {
      const a = sse(r.model, "peak dates"),
        b = sse(r.model, "other days");
      return [ids[r.model], num(a, 1), num(b, 1), num(a + b, 1)];
    }),
  );
  table(
    "recharge",
    [
      "Run",
      "Recharge mm/day",
      "Jan–May mm/day",
      "Max mm/day",
      "Daily variability %",
      "GW storage mm",
    ],
    data.recharge.map((r) => [
      ids[r.model],
      num(r.mean_mm_day, 3),
      num(r.jan_may_mm_day, 3),
      num(r.max_mm_day, 3),
      num(r.daily_cv_pct),
      num(r.storage_mm, 1),
    ]),
  );
  const factors = {
    map_multiplier: "K ×0.25 → ×0.125",
    anisotropy: "Ratio 10 → 25",
    bfcoeff: "Release 0.12 → 0.04",
  };
  table(
    "effects",
    [
      "Factor",
      "Δ NSE",
      "Δ KGE",
      "Δ Surface",
      "Δ Lateral",
      "Δ Groundwater",
      "Δ Sept soil",
    ],
    Object.entries(factors).map(([key, title]) => {
      const p = data.effects.filter((r) => r.factor === key);
      return [
        title,
        ...["nse", "kge", "surface", "lateral", "base", "sept"].map((v, i) =>
          signed(avg(p.map((r) => r[v])), i < 2 ? 4 : 1),
        ),
      ];
    }),
  );
  table(
    "risks",
    [
      "Run",
      "Δ Mean score",
      "95% interval",
      "Budget and timing flags",
      "Flood flags",
    ],
    data.uncertainty
      .filter((r) => r.period === full)
      .map((r) => {
        const flags = data.screens.filter((x) => x.model === r.model && x.flag);
        const storms = flags.filter((x) =>
          ["Peak", "Week", "Lag", "Recession"].includes(x.metric),
        ).length;
        return [
          ids[r.model],
          signed(runs[r.model].joint - runs.map.joint, 4),
          signed(r.joint_lo, 4) + " to " + signed(r.joint_hi, 4),
          flags.length - storms,
          storms,
        ];
      }),
  );
}
function update() {
  fit();
  storm();
  balance();
  hydro();
}
function discussion() {
  for (const [date, title] of [
    ["1994-10-27", "27 October 1994"],
    ["1999-11-25", "25 November 1999"],
  ]) {
    const r = data.storms.find((s) => s.date === date && s.model === "half");
    const percent = (100 * r.soil_change) / r.liquid;
    const card = document.createElement("div");
    card.className = "case";
    card.innerHTML = `<h4>${title}</h4>
      <p>Opening soil water · ${num(r.opening_soil, 0)} mm</p>
      <strong>${num(percent, 0)}%</strong> · ${num(r.soil_change, 0)} of ${num(r.liquid, 0)} mm
      <div class="meter" aria-hidden="true"><div style="width:${percent}%"></div></div>
      <p>Surface runoff · ${num(r.surface, 1)} mm over the week</p>
      <p>Gauge ${num(r.obs)} m³/s · C ${num(r.sim)} m³/s</p>
      <button>Compare C and G · ${title}</button>`;
    card.querySelector("button").onclick = () => {
      set("left", "half");
      set("right", "both");
      set("event", date);
      set("variable", "soil");
      update();
      $("event").focus({ preventScroll: true });
      $("storms").scrollIntoView();
    };
    $("contrast").append(card);
  }
}
function start() {
  runs = Object.fromEntries(data.summary.map((r) => [r.model, r]));
  ids = Object.fromEntries(
    data.summary.map((r, i) => [r.model, "ABCDEFGH"[i]]),
  );
  const choices = Object.fromEntries(
    data.summary.map((r) => [r.model, name(r)]),
  );
  const best = [...data.summary].sort((a, b) => b.joint - a.joint)[0];
  const challenge = [...data.summary]
    .filter((r) => r.model !== "map")
    .sort((a, b) => b.joint - a.joint)[0];
  const gauge = data.storms.find((r) => r.date === "1994-10-27");
  $("finding").textContent =
    "Run " +
    ids[best.model] +
    " leads on the full daily record with a mean score of " +
    num(best.joint, 4) +
    ". On 27 October 1994 the eight runs span " +
    num(Math.min(...data.summary.map((r) => r.q1994))) +
    " to " +
    num(Math.max(...data.summary.map((r) => r.q1994))) +
    " m³/s. The gauge recorded " +
    num(gauge.obs) +
    " m³/s.";
  opts("left", choices, "map");
  opts("right", choices, challenge.model);
  opts("period", {
    [full]: "1982 – Sep 2003",
    "1982–1994": "1982 – 1994",
    "1995–2003": "1995 – Sep 2003",
  });
  opts(
    "event",
    Object.fromEntries(
      data.events
        .filter((r) => r.model === "map")
        .sort((a, b) => a.date.localeCompare(b.date))
        .map((r) => [r.date, r.date + " · " + num(r.obs) + " m³/s"]),
    ),
    "1994-10-27",
  );
  opts("variable", cols);
  opts(
    "year",
    uniq(data.daily.map((r) => r.date.slice(0, 4))).slice(2),
    "1994",
  );
  opts("dataset", Object.keys(data), "summary");
  $("codes").textContent = Object.entries(ids)
    .map(([k, id]) => id + " = " + k)
    .join(" · ");
  $("download").onclick = () => save(val("dataset"), data[val("dataset")]);
  for (const k of ["step", "mask", "period"]) $(k).onchange = fit;
  for (const k of ["left", "right", "variable"]) $(k).onchange = update;
  for (const k of ["span", "year"]) $(k).onchange = hydro;
  $("event").onchange = storm;
  for (const [btn, date] of [
    ["oct", "1994-10-27"],
    ["nov", "1999-11-25"],
  ])
    $(btn).onclick = () => {
      set("event", date);
      storm();
    };
  $("content").hidden = false;
  update();
  compare();
  discussion();
  $("loading").hidden = true;
  window.addEventListener("resize", () => {
    clearTimeout(resize);
    resize = setTimeout(update, 120);
  });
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
