"use strict";
const $ = (id) => document.getElementById(id),
  html = (id, v) => ($(id).innerHTML = v),
  uniq = (a) => [...new Set(a)];
const val = (id) => $(id).value,
  set = (id, x) => ($(id).value = x),
  num = (v, p = 2) =>
    v == null || !Number.isFinite(+v) ? "—" : (+v).toFixed(p),
  signed = (x, p = 3) => (x > 0 ? "+" : "") + num(x, p);
const months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
const teal = "#00745d",
  amber = "#ab4606",
  ink = "#25343c",
  blue = "#3e54a9",
  purple = "#744595",
  slate = "#496f85";
let data, selected, trace, resize;
const names = {
  D25: "D6 · 25 / 0.95",
  D10: "D6 · 10 / 0.95",
  D25L: "D6 · 25 / 0.80",
  D10L: "D6 · 10 / 0.80",
  P25: "Previous · 25 / 0.95",
  P10: "Previous · 10 / 0.95",
  P25L: "Previous · 25 / 0.80",
  P10L: "Previous · 10 / 0.80",
  Q25: "D6 PRISM · 25 / 0.95",
  S10: "Standard · 10 / 0.95",
  S25: "Standard · 25 / 0.95",
  N5: "N5 · archived",
  F: "wepp_260430",
  obs: "Observed",
};
const color = (k) =>
  k == "obs"
    ? ink
    : k == "F"
      ? blue
      : k == "Q25"
        ? purple
        : k[0] == "D"
          ? teal
          : k[0] == "P"
            ? amber
            : slate;
function opts(id, m, first) {
  const pairs = Array.isArray(m) ? m.map((x) => [x, x]) : Object.entries(m);
  html(
    id,
    pairs.map(([k, v]) => `<option value="${k}">${v}</option>`).join(""),
  );
  if (first != null) set(id, first);
}
const table = (id, columns, rows) =>
  html(
    id,
    `<div class="scroller" tabindex="0" role="region" aria-label="${columns.join(", ")}"><table><thead><tr>${columns.map((s) => `<th scope="col">${s}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr class="${r.win ? "win" : ""}">${r.map((v, i) => `<td>${v ?? "—"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`,
  );
function save(name, rows) {
  const keys = Object.keys(rows[0]),
    quote = (x) => `"${String(x ?? "").replaceAll('"', '""')}"`;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [
        [keys, ...rows.map((r) => keys.map((k) => r[k]))]
          .map((r) => r.map(quote).join(","))
          .join("\r\n"),
      ],
      { type: "text/csv" },
    ),
  );
  a.download = `Blackwood-${name}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const pair = () => uniq([val("left"), val("right")]),
  series = (label, values, c) => ({ label, values, c });
const byModel = (keys, fn) =>
  keys.map((k) => series(names[k], fn(k), color(k)));
function chart(id, labels, lines, unit, config = {}) {
  const el = $(id),
    width = Math.max(240, Math.floor(el.clientWidth)),
    height = config.short ? 196 : 256;
  const l = 55,
    r = 14,
    t = 15,
    b = height - 33,
    n = labels.length;
  lines = lines.filter((s) => s.values.some(Number.isFinite));
  if (!lines.length) {
    el.textContent = "No matched series for these runs.";
    return;
  }
  const values = lines.flatMap((s) => s.values).filter(Number.isFinite);
  const min = config.range?.[0] ?? Math.min(0, ...values),
    max = config.range?.[1] ?? Math.max(0, ...values);
  const scale = Math.max(1e-9, max - min),
    hi = max + scale * 0.07,
    lo = min - (min === 0 ? 0 : scale * 0.07);
  const pad = n <= 10 || config.bars ? 0.5 : 0,
    step = (width - l - r) / (n - 1 + pad * 2),
    x = (i) => l + (i + pad) * step,
    y = (v) => b - ((b - t) * (v - lo)) / (hi - lo);
  const digits =
    scale < 0.01 ? 4 : scale < 0.5 ? 3 : scale < 3 ? 2 : scale < 15 ? 1 : 0;
  let a =
    `<div class="key"><strong>${unit}</strong>` +
    lines
      .map(
        (s, i) =>
          `<span><i style="border-top:3px ${["solid", "dashed", "dotted"][i % 3]} ${s.c}"></i>${s.label}</span>`,
      )
      .join("") +
    `</div><svg role="img" aria-label="${unit}, ${lines.map((s) => s.label).join(", ")}, ${labels[0]} to ${labels[n - 1]}. Use left and right arrow keys for values." tabindex="0" viewBox="0 0 ${width} ${height}">`;
  for (let i = 0; i <= 4; i++) {
    const v = lo + ((hi - lo) * i) / 4;
    a += `<path stroke="#dfe8ea" d="M${l},${y(v)}H${width - r}"/><text fill="#46636b" font-size="11" x="${l - 7}" y="${y(v) + 4}" text-anchor="end">${num(v, digits)}</text>`;
  }
  const ticks = Math.max(
    2,
    Math.floor((width - l) / ((labels[0] + "").length > 6 ? 96 : 46)),
  );
  for (let i = 0; i < Math.min(ticks, n); i++) {
    const j = Math.round((i * (n - 1)) / (Math.min(ticks, n) - 1));
    const label = (labels[j] + "").replace(" 00:00:00", "");
    a += `<text fill="#46636b" font-size="11" x="${x(j)}" y="${height - 10}" text-anchor="${i === 0 && !pad ? "start" : j === n - 1 && !pad ? "end" : "middle"}">${label}</text>`;
  }
  lines.forEach((s, i) => {
    let path = "",
      dots = "",
      move = true;
    s.values.forEach((v, j) => {
      if (!Number.isFinite(v)) {
        move = true;
        return;
      }
      if (config.bars) {
        const w = (step * 0.8) / lines.length;
        dots +=
          '<rect x="' +
          (x(j) - step * 0.4 + i * w) +
          '" y="' +
          y(v) +
          '" width="' +
          w +
          '" height="' +
          Math.max(0, y(0) - y(v)) +
          '" fill="' +
          s.c +
          '"/>';
        return;
      }
      path += (move ? "M" : "L") + x(j).toFixed(2) + "," + y(v).toFixed(2);
      move = false;
      if (n <= 25)
        dots +=
          i % 2
            ? `<rect x="${x(j) - 3}" y="${y(v) - 3}" width="6" height="6" fill="white" stroke="${s.c}" stroke-width="2"/>`
            : `<circle cx="${x(j)}" cy="${y(v)}" r="3.2" fill="${s.c}"/>`;
    });
    a += `<path fill="none" stroke="${s.c}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="${["none", "8 4", "2 4"][i % 3]}" d="${path}"/>${dots}`;
  });
  el.innerHTML =
    a +
    `<path class="cross" stroke="#6c858c" stroke-dasharray="3 4"/></svg><div class="reading" aria-live="polite"></div>`;
  const svg = el.querySelector("svg");
  let pos =
    config.start ??
    lines[0].values.indexOf(
      Math.max(...lines[0].values.filter(Number.isFinite)),
    );
  function show(i) {
    pos = Math.min(n - 1, Math.max(0, i));
    svg.querySelector(".cross").setAttribute("d", `M${x(pos)},${t}V${b}`);
    el.querySelector(".reading").innerHTML =
      `<strong>${config.reading ? config.reading(pos) : labels[pos]}</strong> &nbsp; ` +
      lines
        .map(
          (s) =>
            `<span style="color:${s.c}">${s.label} <b>${num(s.values[pos], config.prec ?? Math.max(2, digits))}</b></span>`,
        )
        .join(" &nbsp; ");
  }
  svg.onpointermove = (e) => {
    const rect = svg.getBoundingClientRect();
    show(
      Math.round(
        (((e.clientX - rect.left) * width) / rect.width - l) / step - pad,
      ),
    );
  };
  svg.onpointerdown = svg.onpointermove;
  svg.onkeydown = (e) => {
    let next = { ArrowLeft: pos - 1, ArrowRight: pos + 1, Home: 0, End: n - 1 }[
      e.key
    ];
    if (next != null) {
      e.preventDefault();
      show(next);
    }
  };
  show(pos);
}
function fit() {
  const records = data.scores.filter(
      (r) => r.period === val("period") && r.step === val("step"),
    ),
    m = val("metric");
  const grid = records.filter((r) => "DP".includes(r.model[0]));
  const range = [
    Math.min(...grid.map((r) => r[m])),
    Math.max(...grid.map((r) => r[m])),
  ];
  for (const p of ["D", "P"]) {
    chart(
      "curve" + p,
      ["Ratio 10", "Ratio 25"],
      ["", "L"].map((suffix, i) =>
        series(
          "Kcb " + (i ? "0.80" : "0.95"),
          [10, 25].map(
            (v) => grid.find((r) => r.model === p + v + suffix)?.[m] ?? null,
          ),
          i ? slate : color(p),
        ),
      ),
      $("metric").selectedOptions[0].text,
      { range, prec: 4, short: true },
    );
  }
  table(
    "fitTable",
    [
      "Model · ratio / Kcb",
      "n",
      "Mean score",
      "NSE",
      "KGE",
      "r",
      "α",
      "β",
      "Bias %",
      "RMSE m³/s",
      "Δ Mm³",
    ],
    records
      .sort((a, b) => b.joint - a.joint)
      .map((r) => {
        const row = [
          names[r.model],
          r.n,
          ...["joint", "nse", "kge", "r", "alpha", "beta"].map((k) =>
            num(r[k], 4),
          ),
          signed(r.bias_pct, 1),
          num(r.rmse, 3),
          signed(r.volume_error_Mm3, 1),
        ];
        row.win = [selected.left, selected.right].includes(r.model);
        return row;
      }),
  );
  html(
    "fitNote",
    "KGE uses correlation r, the standard deviation ratio α and mean ratio β. Δ volume uses the included daily means. Monthly scores weight months equally. “Clean” also excludes flagged native days. N5 masks begin in 1982. PRISM starts in 1981 and appears only on common dates.",
  );
}
function calibrationGuide() {
  const metrics = ["Mean score", "NSE", "KGE", "Bias %", "RMSE m³/s"];
  function values(r) {
    return [
      num(r.joint, 4),
      num(r.nse, 4),
      num(r.kge, 4),
      signed(r.bias_pct, 2),
      num(r.rmse, 3),
    ];
  }
  const full = data.scores.filter(
    (r) =>
      r.period === "1980–2025" && r.step === "daily" && r.model.startsWith("D"),
  );
  table(
    "d6Grid",
    ["Run", "Anisotropy", "Kcb", ...metrics, "Monthly NSE", "Monthly KGE"],
    full
      .sort((a, b) => b.joint - a.joint)
      .map((r) => {
        const month = data.scores.find(
          (m) =>
            m.model === r.model &&
            m.step === "monthly" &&
            m.period === r.period,
        );
        const row = [
          r.model,
          r.model.slice(1, 3),
          r.model.endsWith("L") ? "0.80" : "0.95",
          ...values(r),
          num(month.nse, 4),
          num(month.kge, 4),
        ];
        row.win = r.model === selected.left;
        return row;
      }),
  );
  const matched = data.scores.filter(
    (r) => r.period === "1981–2025" && ["D25", "Q25"].includes(r.model),
  );
  table(
    "prismPair",
    ["Run", "Weather", "Anisotropy", "Kcb", "Time step", "Count", ...metrics],
    matched.map((r) => [
      r.model,
      r.model === "Q25" ? "Daily PRISM" : "Archived",
      "25",
      "0.95",
      r.step,
      r.n.toLocaleString("en-US"),
      ...values(r),
    ]),
  );
  function showPair(first, second) {
    set("left", first);
    set("right", second);
    render();
    $("flow").scrollIntoView();
    $("left").focus({ preventScroll: true });
  }
  $("openGrid").onclick = () => showPair(selected.left, "D25");
  $("openWeather").onclick = () => showPair("Q25", "D25");
}
function intro() {
  selected = data.headroom.find((r) => r.pair === "Selected");
  const full = data.scores.filter(
    (r) => r.period === "1980–2025" && r.step === "daily",
  );
  const pick = (k) => full.find((r) => r.model === k).joint;
  const cards = [
    ["D6 paired best", num(pick(selected.left), 4), names[selected.left]],
    [
      "Previous paired best",
      num(pick(selected.right), 4),
      names[selected.right],
    ],
    [
      "D6 headroom",
      signed(data.headroom.find((r) => r.pair === "D6 gain").joint, 4),
      "all four D6 settings vs 25 / 0.95",
    ],
    [
      "Previous headroom",
      signed(data.headroom.find((r) => r.pair === "Previous gain").joint, 4),
      "all four previous settings vs 25 / 0.95",
    ],
  ];
  html(
    "metrics",
    cards
      .map(
        (c) =>
          `<div class="box"><small>${c[0]}</small><b>${c[1]}</b>${c[2]}</div>`,
      )
      .join(""),
  );
  html(
    "answer",
    `At their selected settings, D6 scores <strong>${num(Math.abs(selected.joint), 4)} ${selected.joint > 0 ? "above" : selected.joint < 0 ? "below" : "away from"}</strong> the previous solver. The paired 95% interval for D6 minus previous runs from ${signed(selected.joint_lo, 4)} to ${signed(selected.joint_hi, 4)}. D6 gained more from calibration, but the previous solver still fit daily discharge better.`,
  );
  table(
    "intervals",
    [
      "Contrast",
      "First",
      "Second",
      "Δ mean",
      "95% interval",
      "Δ NSE",
      "Δ KGE",
      "Largest daily gap",
      "Δ m³/s",
    ],
    data.headroom.map((r) => [
      r.pair,
      names[r.left],
      names[r.right],
      signed(r.joint, 4),
      `${signed(r.joint_lo, 4)} to ${signed(r.joint_hi, 4)}`,
      signed(r.nse, 4),
      signed(r.kge, 4),
      r.largest,
      signed(r.delta_m3s, 2),
    ]),
  );
}
function weather() {
  const annual = data.rain.filter((r) => !r.month);
  table(
    "rainTable",
    [
      "Forcing",
      "mm/yr",
      "Wet d/yr",
      "≥1 mm",
      "≥10 mm",
      "≥25 mm",
      "mm/wet day",
      "Largest day",
      "mm",
    ],
    annual.map((r) => [
      r.source,
      ...["mm", "positive", "ge1", "ge10", "ge25", "mm_per_wet_day"].map((k) =>
        num(r[k], 1),
      ),
      r.max_date,
      num(r.max_day, 1),
    ]),
  );
  const m = val("rainMetric");
  chart(
    "rainCycle",
    months,
    annual.slice(0, 2).map((r, i) =>
      series(
        r.source,
        data.rain
          .filter((x) => x.month && x.source === r.source)
          .map((x) => x[m]),
        i ? purple : teal,
      ),
    ),
    $("rainMetric").selectedOptions[0].text,
  );
  const a = data.rainfall,
    i = a.findIndex((r) => r.date === val("rainEvent")),
    v = a.slice(i - 6, i + 7);
  chart(
    "stormRain",
    v.map((r) => r.date),
    ["deck", "prism"].map((k, j) =>
      series(
        annual[j].source,
        v.map((r) => 1.2 * r[k]),
        j ? purple : teal,
      ),
    ),
    "mm/day",
  );
  const ph = val("phaseMetric"),
    win = data.phase.slice(i - 6, i + 7),
    keys = ["D25", "Q25"];
  const value = (row, k, field) =>
    field === "rain"
      ? Math.max(0, row[k + "_precip"] - row[k + "_snow"] - row[k + "_omitted"])
      : row[k + "_" + field];
  chart(
    "phase",
    win.map((r) => r.date),
    byModel(keys, (k) => win.map((d) => value(d, k, ph))),
    ph === "swe" ? "mm SWE" : "mm/day",
  );
  table(
    "phaseTable",
    [
      "13 days",
      "File P mm",
      "Received P mm",
      "Snow mm",
      "Rain mm",
      "Liquid mm",
      "End SWE mm",
    ],
    keys.map((k, j) => [
      names[k],
      num(
        v.reduce((s, d) => s + 1.2 * d[j ? "prism" : "deck"], 0),
        1,
      ),
      ...["precip", "snow", "rain", "liquid"].map((field) =>
        num(
          win.reduce((s, d) => s + value(d, k, field), 0),
          1,
        ),
      ),
      num(value(win.at(-1), k, "swe"), 1),
    ]),
  );
  const r = data.scores.filter(
    (r) =>
      ["D25", "Q25"].includes(r.model) &&
      r.period === "1981–2025" &&
      r.step === "daily",
  );
  table(
    "forceTable",
    [
      "Forcing",
      "NSE",
      "KGE",
      "Bias %",
      "P mm/yr",
      "Snow mm/yr",
      "ET mm/yr",
      "Outlet mm/yr",
    ],
    r.map((s) => {
      const x = data.common_season.find(
        (z) => z.model === s.model && z.period === "annual",
      );
      return [
        names[s.model],
        num(s.nse, 4),
        num(s.kge, 4),
        signed(s.bias_pct, 1),
        ...[x.precip, x.snow, x.et, x.runoff].map((v) => num(v, 1)),
      ];
    }),
  );
  table(
    "weatherBudget",
    [
      "Weather",
      "Dew point",
      "Deficit",
      "Liquid",
      "Plant + canopy",
      "Soil + residue",
      "ET",
      "Outlet",
      "Gauge",
    ],
    data.components
      .filter((r) => r.period === val("weatherPeriod"))
      .map((r) => [
        names[r.case],
        num(r.dew_c),
        num(r.deficit_kPa, 3),
        ...[r.liquid, r.Ep, r.Es + r.Er, r.et, r.outlet_mm, r.gauge_mm].map(
          (v) => num(v, 1),
        ),
      ]),
  );
  table(
    "weatherOffset",
    ["Model day vs gauge", "Archived NSE", "PRISM NSE"],
    [-1, 0, 1].map((n, i) => [
      ["Earlier", "Same", "Later"][i],
      ...["D25", "Q25"].map((k) =>
        num(
          data.timing.find((r) => r.case === k && r.model_offset_days === n)
            .nse,
          3,
        ),
      ),
    ]),
  );
  const diff = data.headroom.find((z) => z.pair === "PRISM");
  html(
    "forceText",
    `PRISM changes the paired daily objective by ${signed(diff.joint, 4)}. The largest daily flow difference is ${signed(diff.delta_m3s, 2)} m³/s on ${diff.largest}. The archived-weather run carries 1980 storage into 1981. PRISM begins from the prescribed initial state.`,
  );
}
const mean = (a) => a.reduce((v, x) => v + x, 0) / a.length;
function stormResponse() {
  const models = ["D25", "Q25"],
    sources = ["Daymet", "PRISM"];
  function compare(id, rows, measures) {
    const pair = models.map((k) => rows.find((r) => r.model === k));
    table(
      id,
      ["Measure", ...sources],
      measures.map(([label, key, digits]) => [
        label,
        ...pair.map((r) => num(r[key], digits)),
      ]),
    );
  }
  compare("rates", data.intensity, [
    ["Precipitation · mm/year", "annual_mm", 1],
    ["Wet days/year", "wet_days_y", 1],
    ["Depth · mm/wet day", "mm_per_wet_day", 1],
    ["Mean duration · h", "duration_h", 2],
    ["Mean rate · mm/h", "mean_mm_h", 2],
    ["Mean peak · mm/h", "peak_mm_h", 2],
    ["Days/year above 25 mm/h peak", "peak_above_25_mm_h_days_y", 1],
  ]);
  compare("transients", data.response, [
    ["Daily change correlation", "change_r", 3],
    ["Peak-day MAE · m³/s", "peak_day_mae_m3s", 2],
    ["±1 day peak MAE · m³/s", "nearby_peak_mae_m3s", 2],
    ["One day early", "early", 0],
    ["Correct date", "on_time", 0],
    ["One day late", "late", 0],
    ["Weekly volume MAE · million m³", "week_mae_million_m3", 3],
  ]);
  const metric = val("responseMetric"),
    weeks = data.leverage.filter((r) => r.exclusion === "weeks"),
    lines = models.map((k, i) =>
      series(
        sources[i],
        weeks.map((r) => r[k + "_" + metric]),
        color(k),
      ),
    ),
    values = lines.flatMap((s) => s.values);
  chart(
    "sensitivity",
    weeks.map((r) => r.weeks),
    lines,
    metric.toUpperCase() + " · largest flood weeks omitted",
    {
      range: [Math.min(...values), Math.max(...values)],
      start: 1,
      prec: 4,
      reading: (i) =>
        i ? i + " removed · last peak " + weeks[i].last_peak : "All days",
    },
  );
  table(
    "excluded",
    [
      "Omitted",
      ...sources.map((source) => source + " " + metric.toUpperCase()),
      "Days scored",
    ],
    data.leverage
      .filter((r) => r.weeks == null || [0, 1, 5, 50].includes(r.weeks))
      .map((r) => [
        r.exclusion === "peak_dates"
          ? "50 peak dates"
          : r.exclusion === "highest_1pct"
            ? "Highest 1% of flows"
            : r.weeks === 0
              ? "None"
              : r.weeks === 1
                ? "January 1997 week"
                : "Top " + r.weeks + " flood weeks",
        ...models.map((k) => num(r[k + "_" + metric], 4)),
        r.days.toLocaleString("en-US"),
      ]),
  );
  table(
    "peakPairs",
    [
      "View hydrograph",
      "Observed",
      "Daymet",
      "PRISM",
      "Daymet lag h",
      "PRISM lag h",
    ],
    data.storms
      .filter((r) => r.model === "D25")
      .map((d) => {
        const q = data.storms.find(
          (r) => r.model === "Q25" && r.event === d.event,
        );
        return [
          `<button data-storm="${d.event}">${d.event}</button>`,
          num(d.obs, 1),
          num(d.peak, 1),
          num(q.peak, 1),
          signed(d.lag_h, 1),
          signed(q.lag_h, 1),
        ];
      }),
  );
  for (const button of $("peakPairs").querySelectorAll("[data-storm]"))
    button.onclick = () => {
      set("left", "D25");
      set("right", "Q25");
      set("block", button.dataset.storm);
      render();
      $("block").scrollIntoView({ block: "center" });
      $("block").focus({ preventScroll: true });
    };
}
function flow() {
  const event = val("event"),
    keys = ["obs", ...pair()];
  let rows;
  if (event) {
    const i = data.daily.findIndex((d) => d.date === event);
    rows = data.daily.slice(i - 9, i + 12);
  } else
    rows = data.daily.filter((d) =>
      d.date.startsWith(
        val("year") + (val("month") === "all" ? "" : "-" + val("month")),
      ),
    );
  chart(
    "hydro",
    rows.map((d) => d.date + (d.estimated ? " *" : "")),
    byModel(keys, (k) => rows.map((d) => d[k])),
    "m³/s",
    { prec: 3 },
  );
  table(
    "hydroSummary",
    ["Visible window", "Mean m³/s", "Volume Mm³", "Peak m³/s", "Peak date"],
    keys.map((k) => {
      const arr = rows.map((d) => d[k]).filter(Number.isFinite),
        peak = Math.max(...arr);
      return arr.length
        ? [
            names[k],
            num(mean(arr), 3),
            num(mean(arr) * arr.length * 0.0864, 3),
            num(peak, 3),
            rows.find((d) => d[k] === peak).date,
          ]
        : [names[k], "No record", "—", "—", "—"];
    }),
  );
  chart(
    "regime",
    months,
    byModel(keys, (k) =>
      data.common_cycle.filter((d) => d.model === k).map((d) => d.q),
    ),
    "m³/s",
  );
  const yr = (k) => data.common_years.filter((r) => r.model === k);
  const observed = yr("obs");
  table(
    "timing",
    [
      "Series",
      "Annual mm",
      "Nov–Mar mm",
      "Apr–Jul mm",
      "Aug–Oct mm",
      "Low m³/s",
      "Centroid lag d",
      "Half-volume MAE d",
    ],
    keys.map((k) => {
      const ss = data.common_season.filter((r) => r.model === k);
      return [
        names[k],
        ...ss.slice(0, 4).map((r) => num(r.runoff, 1)),
        num(ss[3].p10, 3),
        signed(mean(yr(k).map((r, i) => r.centroid - observed[i].centroid)), 1),
        num(mean(yr(k).map((r, i) => Math.abs(r.half - observed[i].half))), 1),
      ];
    }),
  );
}
function floods() {
  const pool = data.pools.filter(
    (r) =>
      pair().includes(r.model) && r.pool === val("pool") && r.n == val("rank"),
  );
  table(
    "eventStats",
    [
      "Model",
      "Same date %",
      "±1 d peak %",
      "Mean lag d",
      "MAE d",
      "Week %",
      "Recession %",
      "Below half",
    ],
    pool.map((r) => [
      names[r.model],
      signed(r.same_pct, 1),
      signed(r.best_pct, 1),
      signed(r.lag, 2),
      num(r.abs_lag),
      signed(r.week_pct, 1),
      signed(r.tail_pct, 1),
      r.missed,
    ]),
  );
  const rows = data.blocks.filter((r) => r.event === val("block"));
  const kk = pair().filter((k) => k !== "F");
  chart(
    "half",
    rows.map((r) => r.start.slice(5, 16)),
    [
      series(
        "Observed",
        rows.map((r) => r.observed),
        ink,
      ),
      ...byModel(kk, (k) => rows.map((r) => r[k])),
    ],
    "m³/s",
  );
  table(
    "halfStats",
    [
      "Model",
      "Observed peak",
      "Modeled peak m³/s",
      "Lag h",
      "Observed Mm³",
      "Modeled Mm³",
      "RMSE m³/s",
    ],
    data.storms
      .filter((r) => r.event === val("block") && kk.includes(r.model))
      .map((r) => [
        names[r.model],
        num(r.obs),
        num(r.peak),
        signed(r.lag_h, 1),
        num(r.obs_m3 / 1e6),
        num(r.model_m3 / 1e6),
        num(r.rmse),
      ]),
  );
}
function snow() {
  const ref = val("survey"),
    aso = ref === "ASO";
  $("snowMetric").querySelector('[value="depth_m"]').disabled = !aso;
  if (!aso && val("snowMetric") === "depth_m") set("snowMetric", "swe_mm");
  const m = val("snowMetric"),
    target = {
      swe_mm: "grid_mm",
      depth_m: "grid_depth_m",
      cover_pct: "grid_positive_pct",
    }[m];
  const rows = data.grids.filter(
    (r) =>
      r.group === val("group") &&
      (aso
        ? r.source === "ASO" && r.close === r.end
        : r.source === "SNODAS" &&
          r.end.startsWith(ref.slice(0, 4)) &&
          Date.parse(r.end) - Date.parse(r.close) ===
            Number(ref.at(-1)) * 86400000),
  );
  const keys = pair();
  const dates = rows
    .filter((r) => r.model === "N5")
    .sort((a, b) => a.end.localeCompare(b.end));
  const xx = (k) =>
    dates.map((d) => rows.find((r) => r.model === k && r.end === d.end)?.[m]);
  const lines = [
    series(
      "Reference",
      dates.map((r) => r[target]),
      ink,
    ),
    ...byModel(keys, xx),
  ];
  chart(
    "aso",
    dates.map((r) => r.end),
    lines,
    $("snowMetric").selectedOptions[0].text,
  );
  table(
    "gridTable",
    ["Source", "Date", "Model close", "Pixels", ...lines.map((s) => s.label)],
    dates.map((d, i) => [
      d.source,
      d.end,
      d.close,
      d.cells,
      ...lines.map((s) => num(s.values[i], m === "depth_m" ? 3 : 1)),
    ]),
  );
  const [site, hill] = val("site").split("-"),
    y = +val("wy");
  const a = data.stations.filter((r) => r.site == site && r.hill == hill);
  const r = a[0];
  html(
    "siteNote",
    `<b>${r.name}</b> at ${num(r.station_m, 0)} m · Hill ${hill} at ${num(r.hill_m, 0)} m · ${num(r.km, 1)} km apart · ${r.years} complete years`,
  );
  const start = (Date.UTC(y - 1, 9, 1) - Date.UTC(1982, 0, 1)) / 86400000;
  const dates2 = data.daily
    .slice(
      731 + start,
      731 + start + (Date.UTC(y, 9, 1) - Date.UTC(y - 1, 9, 1)) / 86400000,
    )
    .map((r) => r.date);
  const active = keys.filter((k) => k !== "F");
  const kk = ["obs", ...active];
  const siteSeries = byModel(kk, (k) =>
    data.sites[k === "obs" ? "site" + site : k + "_" + hill].slice(
      start,
      start + dates2.length,
    ),
  );
  chart("snowLine", dates2, siteSeries, "SWE · mm", { prec: 1 });
  trace = dates2.map((date, i) =>
    Object.fromEntries([
      ["date", date],
      ...siteSeries.map((s, j) => [kk[j], s.values[i]]),
    ]),
  );
  table(
    "siteTable",
    [
      "Model",
      "Observed peak mm",
      "Mean peak mm",
      "Peak MAE mm",
      "Peak lag d",
      "April 1 bias mm",
      "Melt years",
      "Melt lag d",
      "Melt MAE d",
    ],
    a
      .filter((r) => active.includes(r.model))
      .map((r) => [
        names[r.model],
        num(r.observed, 1),
        num(r.peak, 1),
        num(r.peak_mae, 1),
        signed(r.peak_lag, 1),
        signed(r.april_bias, 1),
        r.melt_years,
        signed(r.melt_lag, 1),
        num(r.melt_mae, 1),
      ]),
  );
}
function water() {
  const keys = pair().filter((k) => k !== "F"),
    m = val("component"),
    monthly = $("aggregation").selectedIndex === 0;
  const input = monthly ? data.common_cycle : data.common_budget;
  chart(
    "water",
    monthly ? months : uniq(input.map((r) => r.year)),
    byModel(keys, (k) => input.filter((r) => r.model === k).map((r) => r[m])),
    "mm",
  );
  table(
    "balanceTable",
    [
      "Model",
      "P",
      "Snow",
      "Liquid",
      "ET",
      "Surface",
      "Lateral",
      "Basal",
      "Baseflow",
      "Delivery",
      "Sept stock",
      "Depletion",
    ],
    keys.map((k) => {
      const v = data.common_budget.filter((r) => r.model === k);
      return [
        names[k],
        ...[
          "precip",
          "snow",
          "liquid",
          "et",
          "surface",
          "lateral",
          "deep",
          "base",
          "delivery",
          "sept_soil",
          "depletion",
        ].map((f) => num(mean(v.map((r) => r[f])), 1)),
      ];
    }),
  );
}
function layers() {
  const rows = data.layers.filter(
    (r) =>
      r.hill == val("hill") &&
      r.model === "D" + val("ratio") &&
      r.date === val("layerDate"),
  );
  const toe = data.hills.filter(
    (r) => r.hill == val("hill") && r.model === "D" + val("ratio"),
  );
  chart(
    "toe",
    toe.map((r) => r.date),
    [
      series(
        "Surface",
        toe.map((r) => r.surface_m3),
        ink,
      ),
      series(
        "Lateral",
        toe.map((r) => r.lateral_m3),
        teal,
      ),
      series(
        "Baseflow",
        toe.map((r) => r.base_m3),
        blue,
      ),
    ],
    "m³/day",
    { start: toe.findIndex((r) => r.date === val("layerDate")) },
  );
  chart(
    "layerChart",
    rows.map((r) => "E" + r.ofe + "·" + r.cell),
    [
      series(
        "Lateral out",
        rows.map((r) => r.lateral),
        teal,
      ),
      series(
        "Percolation",
        rows.map((r) => r.down),
        amber,
      ),
    ],
    "mm/day per element",
    { prec: 3, bars: true },
  );
  table(
    "layerTable",
    [
      "Element",
      "Cell",
      "Bottom mm",
      "Area m²",
      "Supply mm",
      "Lateral in",
      "Lateral out",
      "Down",
      "Δ storage",
    ],
    rows.map((r) => [
      r.ofe,
      r.cell,
      r.bottom_mm,
      num(r.area, 0),
      num(r.supply, 3),
      num(r.received, 3),
      num(r.lateral, 3),
      num(r.down, 3),
      signed(r.delta, 3),
    ]),
  );
}
function review() {
  const a = data.screens.filter((r) => r.pair === val("reviewPair")),
    count = a.filter((r) => r.flag).length;
  html(
    "reviewText",
    `<p><b>${names[a[0].left]} vs ${names[a[0].right]}</b> · ${count} of ${a.length} checks flagged</p>`,
  );
  const items = a.filter((r) => r.flag || $("flags").selectedIndex === 1);
  table(
    "reviewTable",
    [
      "Measure",
      "Window",
      "Unit",
      "First",
      "Second",
      "Observed / target",
      "Change",
      "Limit",
    ],
    items.map((r) => [
      r.measure,
      r.target,
      r.unit,
      num(r.candidate, 3),
      num(r.reference, 3),
      num(r.observed, 3),
      signed(r.change, 3),
      num(r.limit, 3),
    ]),
  );
  table(
    "audit",
    [
      "Model",
      "Days",
      "Hill CPU h",
      "Route CPU h",
      "Peak hill MiB",
      "Hill audit max m³",
      "Snow gap max mm",
      "Route gap max m³",
      "Unmet m³",
    ],
    data.closure.map((r) => [
      names[r.model],
      r.days,
      num(r.hill_cpu_s / 3600),
      num(r.route_cpu_s / 3600),
      num(r.hill_peak_kib / 1024, 0),
      r.max_hill_m3?.toExponential(2) ?? "—",
      num(r.local_snow_max_mm, 5),
      num(r.max_route_gap_m3, 5),
      num(r.unmet_m3, 5),
    ]),
  );
}
function render() {
  fit();
  weather();
  stormResponse();
  flow();
  floods();
  snow();
  water();
  layers();
  review();
}
function start() {
  $("content").hidden = false;
  intro();
  calibrationGuide();
  opts("metric", {
    joint: "Mean of NSE and KGE",
    nse: "NSE",
    kge: "KGE",
    r: "Correlation",
    alpha: "Variability ratio",
    beta: "Mean ratio",
    bias_pct: "Bias %",
    rmse: "RMSE m³/s",
  });
  opts("period", uniq(data.scores.map((d) => d.period)));
  opts("rainMetric", {
    mm: "mm per month",
    positive: "Wet days",
    ge1: "Days ≥1 mm",
    ge10: "Days ≥10 mm",
    mm_per_wet_day: "mm per wet day",
  });
  opts(
    "phaseMetric",
    {
      precip: "Received precipitation",
      snow: "Snowfall SWE",
      rain: "Rain",
      liquid: "Liquid supply",
      swe: "Closing SWE",
    },
    "snow",
  );
  opts(
    "rainEvent",
    uniq([
      "1997-01-01",
      "2021-10-24",
      "2022-12-30",
      ...data.floods.filter((r) => r.pool === "all").map((r) => r.date),
    ]),
  );
  const models = Object.fromEntries(
    Object.entries(names).filter(([k]) =>
      data.scores.some((r) => r.model === k),
    ),
  );
  opts("weatherPeriod", uniq(data.components.map((r) => r.period)), "annual");
  opts("left", models, "Q25");
  opts("right", models, "D25");
  opts(
    "year",
    Array.from({ length: 46 }, (_, i) => 1980 + i),
    1997,
  );
  opts(
    "month",
    Object.fromEntries([
      ["all", "Year"],
      ...months.map((m, i) => [("0" + (i + 1)).slice(-2), m]),
    ]),
    "all",
  );
  opts(
    "event",
    Object.fromEntries([
      ["", "Use year and month"],
      ...data.floods
        .filter((r) => r.model === "F" && r.pool === "all")
        .map((r) => [r.date, r.date]),
    ]),
    "1997-01-01",
  );
  opts("pool", uniq(data.pools.map((r) => r.pool)), "all");
  opts("block", uniq(data.blocks.map((r) => r.event)), "1997-01-01");
  opts(
    "survey",
    {
      ASO: "ASO · flight close",
      "2017-1": "SNODAS 2017 · 2 h after",
      "2017-2": "SNODAS 2017 · 22 h before",
      "2018-1": "SNODAS 2018 · 2 h after",
      "2018-2": "SNODAS 2018 · 22 h before",
    },
    "ASO",
  );
  opts("snowMetric", {
    swe_mm: "SWE · mm",
    depth_m: "Depth · m",
    cover_pct: "Snow cover · %",
  });
  opts(
    "group",
    Object.fromEntries(
      uniq(data.grids.map((r) => r.group)).map((k) => [
        k,
        {
          all: "All common pixels",
          below_2100: "Below 2,100 m",
          above_or_at_2300: "2,300 m and above",
          "2100_to_2300": "2,100 to 2,300 m",
        }[k] || k,
      ]),
    ),
  );
  opts(
    "site",
    Object.fromEntries(
      data.stations.map((r) => [
        r.site + "-" + r.hill,
        r.name + " · H" + r.hill,
      ]),
    ),
    "848-149",
  );
  opts(
    "wy",
    Array.from({ length: 43 }, (_, i) => 1983 + i),
    2022,
  );
  opts(
    "component",
    {
      precip: "Precipitation",
      snow: "Snowfall SWE",
      liquid: "Liquid supply",
      et: "Evapotranspiration",
      surface: "Surface export",
      lateral: "Lateral export",
      deep: "Basal drainage",
      base: "Baseflow",
      delivery: "Total delivery",
    },
    "lateral",
  );
  opts("hill", uniq(data.layers.map((r) => r.hill)), 581);
  opts("layerDate", uniq(data.layers.map((r) => r.date)), "1997-01-01");
  opts("reviewPair", uniq(data.screens.map((r) => r.pair)), "Selected");
  for (const el of document.querySelectorAll("select"))
    el.onchange = () => {
      if (["year", "month"].includes(el.id)) set("event", "");
      render();
    };
  $("best").onclick = () => {
    set("left", selected.left);
    set("right", selected.right);
    render();
  };
  $("forcing").onclick = () => {
    set("left", "Q25");
    set("right", "D25");
    render();
  };
  for (const b of document.querySelectorAll("[data-csv]"))
    b.onclick = () => save(b.dataset.csv, data[b.dataset.csv]);
  $("saveSite").onclick = () =>
    save("SWE-" + val("site") + "-" + val("wy"), trace);
  window.onresize = () => {
    clearTimeout(resize);
    resize = setTimeout(render, 130);
  };
  render();
  $("loading").hidden = true;
  // Section links can arrive before decompression makes the report visible.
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
    $("loading").textContent =
      "Unable to open the embedded study. Use a current browser with gzip support. " +
      e.message;
    throw e;
  }
})();
