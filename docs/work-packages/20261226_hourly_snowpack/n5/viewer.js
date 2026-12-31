"use strict";
const $ = (id) => document.getElementById(id),
  data = JSON.parse($("data").textContent);
const cache = {},
  day = 86400000,
  date = (t) => new Date(t).toISOString().slice(0, 10);
const fmt = (x, d = 1) => (Number.isFinite(x) ? x.toFixed(d) : "—"),
  sum = (a) => a.reduce((s, x) => s + x, 0),
  mean = (a) => sum(a) / a.length;
const keyNames = {
  legacy: "Legacy",
  both: "H–P + pack",
  phase: "H–P only",
  pack: "Pack only",
};
const color = ["#253841", "#ad490d", "#00735e", "#3e54a9"],
  dash = [[], [7, 3], [], [2, 3]];
let state = {},
  generation = 0,
  siteVersion = 0;
async function openBlock(id) {
  if (!cache[id]) {
    const compressed = Uint8Array.from(atob(data.blocks[id]), (c) =>
      c.charCodeAt(0),
    );
    cache[id] = new Response(
      new Blob([compressed])
        .stream()
        .pipeThrough(new DecompressionStream("gzip")),
    ).json();
  }
  return cache[id];
}
function options(id, pairs, v) {
  const x = $(id);
  x.replaceChildren(...pairs.map(([k, title]) => new Option(title, k)));
  if (pairs.some((p) => String(p[0]) === String(v))) x.value = v;
}
function table(id, columns, rows, highlight) {
  $(id).innerHTML =
    '<div class="scroll" tabindex="0"><table><thead><tr>' +
    columns.map((x) => `<th scope="col">${x}</th>`).join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          `<tr class="${r[0] === highlight ? "selected" : ""}">` +
          r
            .map((x, i) => (i ? `<td>${x}</td>` : `<th scope="row">${x}</th>`))
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>";
}
function plot(id, title, dates, lines, digits = 2) {
  const box = document.createElement("div");
  box.innerHTML = `<h3>${title}</h3><div class="legend">${lines.map(([n, , k]) => `<span class="key"><svg width="26" height="10" aria-hidden="true"><path stroke="${color[k]}" stroke-width="2.5" stroke-dasharray="${dash[k].join(" ") || "none"}" d="M0 5H26"/></svg>${n}</span>`).join("")}</div><canvas tabindex="0" aria-label="${title}. Use arrow keys to inspect values."></canvas><div class="readout" aria-live="polite"></div>`;
  $(id).append(box);
  const c = box.querySelector("canvas"),
    g = c.getContext("2d"),
    value = box.lastElementChild;
  let j = 0,
    w;
  const n = dates.length,
    all = lines.flatMap((x) => x[1]).filter(Number.isFinite),
    peak = Math.max(0, ...all) || 1;
  const pow = 10 ** Math.floor(Math.log10(peak / 4)),
    unit = Math.ceil(peak / 4 / pow) * pow,
    hi = unit * 4;
  function draw() {
    const d = window.devicePixelRatio || 1,
      h = c.clientHeight;
    w = c.clientWidth;
    if (!w) return;
    c.width = w * d;
    c.height = h * d;
    g.scale(d, d);
    const x = (i) => 55 + ((w - 66) * i) / Math.max(1, n - 1),
      y = (v) => 11 + (h - 45) * (1 - v / hi);
    g.font = "11px system-ui";
    g.textAlign = "right";
    g.fillStyle = "#435c64";
    for (let a = 0; a <= 4; a++) {
      g.strokeStyle = "#dbe5e6";
      g.beginPath();
      g.moveTo(54, y(unit * a));
      g.lineTo(w - 10, y(unit * a));
      g.stroke();
      g.fillText(
        fmt(unit * a, Math.max(0, -Math.floor(Math.log10(unit)))),
        49,
        y(unit * a) + 4,
      );
    }
    const ticks = Math.min(n - 1, w < 480 ? 2 : 5);
    for (let a = 0; a <= ticks; a++) {
      const i = Math.round(((n - 1) * a) / (ticks || 1));
      g.textAlign = a === 0 ? "left" : a === ticks ? "right" : "center";
      g.fillText(
        dates[i].includes(" ") ? dates[i].slice(5, 16) : dates[i],
        x(i),
        h - 9,
      );
    }
    for (const [, a, k] of lines) {
      g.lineWidth = k === 2 ? 2.3 : 1.8;
      g.strokeStyle = color[k];
      g.fillStyle = color[k];
      g.setLineDash(dash[k]);
      g.beginPath();
      let last = false;
      a.forEach((v, i) => {
        if (v == null) {
          last = false;
          return;
        }
        if (!last) g.moveTo(x(i), y(v));
        else g.lineTo(x(i), y(v));
        if (
          id === "flights" ||
          (!last && a[i + 1] == null) ||
          (k === 0 && i % Math.ceil(n / 35) === 0)
        )
          g.fillRect(x(i) - 3, y(v) - 3, 6, 6);
        last = true;
      });
      g.stroke();
    }
    g.setLineDash([]);
    g.strokeStyle = "#748b92";
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(x(j), 8);
    g.lineTo(x(j), h - 33);
    g.stroke();
    for (const [, a, k] of lines)
      if (a[j] != null) {
        g.fillStyle = color[k];
        g.beginPath();
        g.arc(x(j), y(a[j]), 3, 0, 2 * Math.PI);
        g.fill();
      }
    value.textContent =
      dates[j] +
      "   ·   " +
      lines.map(([name, a]) => name + " " + fmt(a[j], digits)).join("   ·   ");
  }
  function move(i) {
    j = Math.min(n - 1, Math.max(0, i));
    draw();
  }
  c.onpointermove = c.onpointerdown = (e) =>
    move(
      Math.round(
        ((e.clientX - c.getBoundingClientRect().left - 55) * (n - 1)) /
          (w - 66),
      ),
    );
  c.onkeydown = (e) => {
    if (["ArrowRight", "ArrowLeft", "Home", "End"].includes(e.key)) {
      e.preventDefault();
      move(
        e.key === "Home"
          ? 0
          : e.key === "End"
            ? n - 1
            : j + (e.key === "ArrowLeft" ? -1 : 1),
      );
    }
  };
  c.draw = draw;
  draw();
}
window.onresize = () =>
  document.querySelectorAll("canvas").forEach((c) => c.draw());
const models = () =>
  ["legacy", "phase", "pack", "both"].map((c) => state.mode + "-" + c);
const name = (k) =>
  k === "F"
    ? "wepp_260430"
    : keyNames[k.slice(2)] +
      (data.account.some(
        (a) => a.basin === state.basin && a.model === k && a.retry,
      )
        ? " *"
        : "");
const active = () => state.mode + "-" + $("candidate").value;
const rows = (key, k) =>
  data[key].filter(
    (r) =>
      r.model === k &&
      (!r.period || r.period === state.period) &&
      (!r.basin || r.basin === state.basin),
  );
function skill() {
  const step = $("step").value,
    sel = $("selection").value;
  const fit = (k, s = step, m = sel) =>
    rows("skill", k).find((r) => r.selection === m && r.step === s);
  const a = fit(state.mode + "-legacy", "day", "all"),
    b = fit(active(), "day", "all");
  $("cards").innerHTML = [
    ["Daily KGE", a.kge, b.kge, 3],
    ["Daily NSE", a.nse, b.nse, 3],
    ["Volume bias (%)", a.bias_pct, b.bias_pct, 1],
    ["RMSE (m³/s)", a.rmse_m3_s, b.rmse_m3_s, 2],
  ]
    .map(
      ([label, x, y, d]) =>
        `<div class="card">${label}<b>${fmt(x, d)} → ${fmt(y, d)}</b><small>All days · legacy to selected</small></div>`,
    )
    .join("");
  table(
    "fit",
    [
      "Treatment",
      "n",
      "KGE",
      "NSE",
      "r",
      "SD ratio",
      "Mean ratio",
      "RMSE (m³/s)",
      "Δ volume (Mm³)",
    ],
    [...models(), ...(state.black ? ["F"] : [])].map((k) => {
      const r = fit(k);
      return [
        name(k),
        r.n,
        ...[
          r.kge,
          r.nse,
          r.r,
          r.sd_ratio,
          1 + r.bias_pct / 100,
          r.rmse_m3_s,
        ].map((x) => fmt(x, 3)),
        fmt(r.volume_Mm3, 2),
      ];
    }),
    name(active()),
  );
  const ci = rows("paired", active()).find(
    (r) => r.metric === "kge" && r.step === step,
  );
  $("ci").textContent =
    sel === "all"
      ? `Paired 95% interval for the change in ${step === "day" ? "daily" : "monthly"} KGE from legacy to ${name(active())} is ${fmt(ci.lo, 3)} to ${fmt(ci.hi, 3)}. Resampled years describe sampling variability. Monthly means have equal weight. Volume always uses eligible daily means.`
      : "Sensitivity excludes estimated means" +
        (sel === "clean" && state.black ? " and native flags." : ".") +
        " Cards above retain the complete sample.";
}
function windowData() {
  const { obs, base, trial, black } = state;
  const begin = Date.parse($("start").value) || Date.parse(state.initial);
  const i = Math.max(
    0,
    Math.min(
      obs.obs.length - Number($("span").value),
      Math.round((begin - Date.UTC(1980, 0, 1)) / day),
    ),
  );
  const end = i + Number($("span").value),
    dates = Array.from({ length: end - i }, (_, j) =>
      date(Date.UTC(1980, 0, 1) + (i + j) * day),
    );
  $("start").value = dates[0];
  $("curves").replaceChildren();
  const pick = (v, k) =>
    k === "rain"
      ? v.precip.slice(i, end).map((p, j) => Math.max(0, p - v.snow[i + j]))
      : v[k].slice(i, end);
  const pair = (k) => [
    [name(state.mode + "-legacy"), pick(base, k), 1],
    [name(active()), pick(trial, k), 2],
  ];
  const lines = [["USGS", obs.obs.slice(i, end), 0], ...pair("q")];
  if (black && $("native").checked)
    lines.push(["wepp_260430", obs.F.slice(i, end), 3]);
  plot("curves", "Discharge · m³/s", dates, lines, 3);
  const m = $("measure").value,
    other = pair(m);
  const flights = new Map(
    data.grids
      .filter((r) => r.source === "ASO" && r.close === r.end)
      .map((r) => [r.end, r]),
  );
  if (
    black &&
    ["depth", "swe"].includes(m) &&
    dates.some((d) => flights.has(d))
  ) {
    const series = dates.map(
      (d) => flights.get(d)?.[m === "swe" ? "grid_mm" : "grid_depth_m"] ?? null,
    );
    other.push(["ASO footprint", series, 0]);
  }
  plot(
    "curves",
    $("measure").selectedOptions[0].textContent,
    dates,
    other,
    m === "depth" ? 3 : 2,
  );
  $("support").textContent =
    `${obs.obs.slice(i, end).filter(Number.isFinite).length} gauge means, including ${obs.estimated.slice(i, end).filter(Boolean).length} estimates. The snow and soil series are hillslope area means. Survey markers use the ASO footprint. See the survey table for exact spatial matches.`;
  const cols = {
    date: dates,
    observed_m3_s: obs.obs.slice(i, end),
    estimated: obs.estimated.slice(i, end),
  };
  if (black) {
    cols.wepp_260430 = obs.F.slice(i, end);
    cols.aso_swe_mm = dates.map((d) => flights.get(d)?.grid_mm ?? null);
    cols.aso_depth_m = dates.map((d) => flights.get(d)?.grid_depth_m ?? null);
  }
  for (const [key, v] of [
    [state.mode + "-legacy", base],
    [active(), trial],
  ]) {
    for (const f of Object.keys(v)) cols[key + "_" + f] = v[f].slice(i, end);
    cols[key + "_rain"] = pick(v, "rain");
  }
  $("csv").onclick = () => {
    const csv = [
      Object.keys(cols).join(","),
      ...dates.map((_, j) =>
        Object.values(cols)
          .map((c) => c[j] ?? "")
          .join(","),
      ),
    ].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = state.basin + "-" + active() + "-" + dates[0] + ".csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  };
}
function season() {
  table(
    "spring",
    [
      "Treatment",
      "Snowfall",
      "Liquid release",
      "Δ SWE",
      "Δ soil",
      "ET",
      "Lateral",
      "Surface",
      "Base",
      "Outlet",
      "Observed",
    ],
    models().map((k) => {
      const r = rows("seasonal_water", k).find((x) => x.months === "4-7");
      return [
        name(k),
        ...[
          r.snow,
          r.liquid,
          r.swe_change,
          r.soil_change,
          r.et,
          r.lateral,
          r.surface,
          r.base,
          r.export,
          r.observed,
        ].map((v) => fmt(v)),
      ];
    }),
    name(active()),
  );
  const k = active(),
    l = state.mode + "-legacy",
    s = (m) => rows("season", m);
  $("months").replaceChildren();
  plot(
    "months",
    "Monthly climatology · m³/s",
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" "),
    [
      ["Gauge", s(k).map((x) => x.observed), 0],
      [name(l), s(l).map((x) => x.sim), 1],
      [name(k), s(k).map((x) => x.sim), 2],
    ],
    3,
  );
  table(
    "lags",
    [
      "April–July",
      "Years",
      "Centroid lag (d)",
      "Centroid MAE (d)",
      "Half-volume lag (d)",
      "Half-volume MAE (d)",
    ],
    models().map((m) => {
      const a = rows("timing", m);
      return [
        name(m),
        a.length,
        ...["centroid_lag", "half_lag"].flatMap((f) => [
          fmt(mean(a.map((r) => r[f]))),
          fmt(mean(a.map((r) => Math.abs(r[f])))),
        ]),
      ];
    }),
    name(k),
  );
}
function floods() {
  const modelKeys = [...models(), ...(state.black ? ["F"] : [])];
  table(
    "floodtable",
    [
      "Treatment",
      "Same day %",
      "Best ±1 d %",
      "Misses",
      "Mean lag (d)",
      "7 days %",
      "Tail %",
    ],
    modelKeys.map((k) => {
      const r = rows("floods", k).find(
        (r) => r.pool === $("pool").value && r.n === +$("top").value,
      );
      return [
        name(k),
        fmt(r.same_pct),
        fmt(r.best_pct),
        r.missed,
        fmt(r.lag, 2),
        fmt(r.week_pct),
        fmt(r.tail_pct),
      ];
    }),
    name(active()),
  );
  $("stormPanel").hidden = !state.black;
  if (!state.black) return;
  const evt = $("storm").value,
    run = (k) => rows("storms", k).filter((r) => r.event === evt),
    o = run(active());
  const q = o.map((r) => r.observed),
    peak = (a) => a.indexOf(Math.max(...a));
  const l = state.mode + "-legacy",
    k = active(),
    index = (Date.parse(evt) - Date.UTC(1980, 0, 1)) / day;
  $("blocks").replaceChildren();
  plot(
    "blocks",
    "Half-hour mean discharge · m³/s",
    o.map((r) => r.start.slice(0, 16)),
    [
      ["USGS", q, 0],
      [name(l), run(l).map((r) => r.sim), 1],
      [name(k), o.map((r) => r.sim), 2],
    ],
  );
  table(
    "stormTable",
    ["48 hours", "Peak (m³/s)", "Peak lag (h)", "Volume (Mm³)", "RMSE (m³/s)"],
    ["obs", ...models()].map((m) => {
      const a = m === "obs" ? q : run(m).map((r) => r.sim);
      return [
        m === "obs" ? "USGS" : name(m),
        fmt(Math.max(...a), 2),
        fmt((peak(a) - peak(q)) / 2),
        fmt(sum(a) * 0.0018, 3),
        fmt(Math.sqrt(mean(a.map((x, i) => (x - q[i]) ** 2))), 2),
      ];
    }),
    name(k),
  );
  table(
    "partition",
    [
      "Hillslopes · mm",
      "Received",
      "Rain",
      "Snow",
      "Opening SWE",
      "Closing SWE",
      "Liquid release",
    ],
    [
      [l, state.base],
      [k, state.trial],
    ].map(([m, v]) => {
      const p = sum(v.precip.slice(index, index + 2)),
        snow = sum(v.snow.slice(index, index + 2));
      return [
        name(m),
        ...[
          p,
          p - snow,
          snow,
          v.swe[index - 1],
          v.swe[index + 1],
          sum(v.liquid.slice(index, index + 2)),
        ].map((x) => fmt(x)),
      ];
    }),
    name(k),
  );
}
$("surveyField").onchange = $("interval").onchange = survey;
function survey() {
  $("snow").hidden = !state.black;
  if (!state.black) return;
  const x = data.grids.filter((r) => r.source === "ASO" && r.end === r.close);
  const columns = ["grid", ...models(), "F"];
  const depth = $("surveyField").value === "depth",
    code = depth ? "_depth_m" : "";
  const labels = x.map((r) => r.end);
  const series = ["grid", state.mode + "-legacy", active()].map((k, c) => {
    const a = x.map((row) => row[k + (k === "grid" && !depth ? "_mm" : code)]);
    return [c ? name(k) : "ASO", a, c];
  });
  $("flights").replaceChildren();
  plot(
    "flights",
    depth ? "Survey footprint · depth (m)" : "Survey footprint · SWE (mm)",
    labels,
    series,
    depth ? 3 : 1,
  );

  table(
    "retention",
    [
      "Hillslopes · mm",
      "Opening SWE",
      "Precipitation",
      "Rain",
      "Snow",
      "Net pack loss",
      "Release",
      "Closing SWE",
    ],
    models().map((k) => {
      const v = data.retention.find(
        (r) => r.model === k && r.start + "/" + r.end === $("interval").value,
      );
      return [
        name(k),
        ...[
          v.open_swe,
          v.precip,
          v.rain,
          v.snow,
          v.net_pack_loss,
          v.liquid,
          v.close_swe,
        ].map((x) => fmt(x)),
      ];
    }),
    name(active()),
  );
  table(
    "grid",
    ["Survey close", ...columns.map((k) => (k === "grid" ? "ASO" : name(k)))],
    x.flatMap((r) =>
      [
        ["SWE (mm)", "", 1],
        ["Depth (m)", "_depth_m", 2],
      ].map(([label, field, d]) => [
        r.end + " · " + label,
        ...columns.map((k) =>
          fmt(r[k + (k === "grid" && !field ? "_mm" : field)], d),
        ),
      ]),
    ),
  );
}
function costs() {
  const a = (k) => rows("account", k)[0];
  table(
    "water",
    [
      "Annual means",
      "Snow %",
      "Cover (d)",
      "SWE (mm)",
      "Ice (mm)",
      "ET (mm)",
      "Deep (mm)",
      "Outlet (mm)",
    ],
    models().map((k) => {
      const r = a(k),
        n = state.black ? 46 : 24;
      return [
        name(k),
        ...[
          r.snow_pct,
          r.cover_days,
          r.mean_swe,
          r.ice_mm,
          r.et / n,
          r.deep / n,
          r.export_mm / n,
        ].map((v) => fmt(v, 2)),
      ];
    }),
    name(active()),
  );
  $("budgetnote").textContent =
    "Full histories include warmup. Cover is equivalent full-cover days per year. SWE and ice are daily means. Maximum absolute daily residuals are shown below. CPU hours cover successful hillslopes and the first accepted route. The full water audit applies to distributed hydrology.";
  table(
    "cost",
    ["Treatment", "Hill audit (m³)", "Snow (mm)", "Routing (m³)", "CPU h"],
    models().map((k) => {
      const r = a(k);
      return [
        name(k),
        ...[r.audit_max_m3, r.max_snow_gap, r.max_water_residual_m3].map((v) =>
          v == null ? "—" : v.toExponential(2),
        ),
        fmt((r.hill_cpu_s + r.route_cpu_s) / 3600, 2),
      ];
    }),
    name(active()),
  );
}
async function site(reset) {
  const serial = ++siteVersion,
    id = +$("station").value,
    info = data.stations.find((s) => s.id === id);
  if (reset) {
    const first = +info.start.slice(0, 4) + 1,
      last = +info.end.slice(0, 4);
    options(
      "wy",
      Array.from({ length: last - first + 1 }, (_, i) => [last - i, last - i]),
      $("wy").value || 2022,
    );
  }
  const v = await openBlock(id);
  if (serial !== siteVersion) return;
  const y = +$("wy").value,
    start = Date.UTC(y - 1, 9, 1),
    end = Date.UTC(y, 9, 1),
    i = (start - Date.parse(info.start)) / day,
    n = (end - start) / day;
  const keys = ["obs", state.mode + "-legacy", active()];
  $("siteChart").replaceChildren();
  for (const [m, label] of [
    ["swe", "SWE · mm"],
    ["depth", "Depth · m"],
  ]) {
    plot(
      "siteChart",
      info.name + " · " + label,
      Array.from({ length: n }, (_, j) => date(start + j * day)),
      keys.map((k, c) => [
        c ? keyNames[k.slice(2)] : "SNOTEL",
        v[k][m].slice(i, i + n),
        c,
      ]),
      m === "depth" ? 2 : 1,
    );
  }
  table(
    "siteTable",
    [
      "Site",
      "Group",
      "Legacy SWE (mm)",
      "Selected SWE (mm)",
      "Legacy depth (m)",
      "Selected depth (m)",
      "Legacy timing (d)",
      "Selected timing (d)",
    ],
    data.stations.map((s) => {
      const score = (m) =>
        data.sites.find(
          (r) => r.id === s.id && r.mode === state.mode && r.case === m,
        );
      return [
        s.name,
        s.group,
        ...["swe", "depth", "peak_days"].flatMap((f) =>
          ["legacy", $("candidate").value].map((m) =>
            fmt(score(m)[f], f === "depth" ? 2 : 1),
          ),
        ),
      ];
    }),
    info.name,
  );
}
async function render(changed) {
  const token = ++generation,
    period = $("period").value,
    black = period === "full",
    basin = black ? "blackwood" : "cedar",
    mode = $("mode").value;
  $("status").textContent = "Reading embedded daily series…";
  const [obs, base, trial] = await Promise.all(
    [
      basin,
      basin + "/" + mode + "-legacy",
      basin + "/" + mode + "-" + $("candidate").value,
    ].map(openBlock),
  );
  if (token !== generation) return;
  const initial = black
    ? "2021-10-01"
    : period === "fit"
      ? "1990-10-01"
      : "1995-10-01";
  state = { period, black, basin, mode, obs, base, trial, initial };
  $("hist").hidden = !black;
  if (changed) {
    $("start").value = initial;
    $("start").min = "1980-01-01";
    $("start").max = black ? "2025-12-31" : "2003-12-31";
    options(
      "pool",
      black
        ? [
            ["all", "All months"],
            ["Nov-Dec", "November–December"],
            ["Apr-Jul", "April–July"],
          ]
        : [[period, "All months"]],
    );
  }
  $("gauge").textContent = black
    ? "Blackwood Creek · USGS 10336660"
    : "Cedar Creek · USGS 14139700";
  $("status").textContent = black
    ? "Precipitation ×1.20 · RST −1.5 °C · S12 controls · Previously studied years"
    : "Local forcing · RST −2 °C · Frost enabled · Calibrated base0.12";
  $("warning").textContent =
    "* Blackwood’s distributed legacy run needed a separate numerical replay for one minute on hill 180. The standard run completed without intervention. See the numerical check for details.";
  const focus = data.skill.filter(
    (x) => x.selection === "all" && x.step === "day" && x.model === active(),
  );
  $("finding").textContent =
    "Daily KGE for " +
    keyNames[$("candidate").value] +
    " relative to legacy is " +
    focus
      .filter((x) => x.period !== "fit")
      .map((x) => {
        const a = data.skill.find(
          (y) =>
            y.step === "day" &&
            y.selection === "all" &&
            y.period === x.period &&
            y.model === mode + "-legacy",
        );
        return (
          fmt(x.kge, 3) +
          " versus " +
          fmt(a.kge, 3) +
          " at " +
          (x.period === "full" ? "Blackwood" : "Cedar Creek in validation")
        );
      })
      .join(" and ") +
    ".";
  skill();
  windowData();
  season();
  floods();
  survey();
  costs();
  await site(false);
}
function move(sign) {
  $("start").value = date(
    Date.parse($("start").value) + sign * day * +$("span").value,
  );
  windowData();
}
options(
  "storm",
  [...new Set(data.storms.map((x) => x.event))].map((x) => [x, x]),
  "2017-01-08",
);
options(
  "station",
  data.stations.map((x) => [x.id, x.name]),
  724,
);
for (const id of ["mode", "period", "candidate"])
  $(id).onchange = () => render(id === "period");
for (const id of ["step", "selection"]) $(id).onchange = skill;
for (const id of ["span", "start", "measure", "native"])
  $(id).onchange = windowData;
for (const id of ["pool", "top", "storm"]) $(id).onchange = floods;
$("earlier").onclick = () => move(-1);
$("later").onclick = () => move(1);
$("jump").onclick = () => {
  $("span").value = "21";
  $("measure").value = "snow";
  $("start").value = date(Date.parse($("storm").value) - 8 * day);
  windowData();
  location.hash = "hydro";
};
$("wy").onchange = () => site(false);
$("station").onchange = () => site(true);
const first = data.stations.find((s) => s.id === +$("station").value);
options(
  "wy",
  Array.from(
    { length: +first.end.slice(0, 4) - Number(first.start.slice(0, 4)) },
    (_, i) => [+first.end.slice(0, 4) - i, +first.end.slice(0, 4) - i],
  ),
  2022,
);
render(true).catch((e) => {
  $("status").textContent = "Could not load this comparison. " + e.message;
  throw e;
});
