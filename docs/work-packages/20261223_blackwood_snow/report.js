const $ = (id) => document.getElementById(id);
let data,
  view = "trial",
  exportRows = [],
  exportName,
  panels = [];
const state = {
  trialMode: "D",
  trialPage: "outlet",
  trialPeriod: "all",
  trialYear: "2022",
  trialSample: "S13",
  trialStorm: "2017-01-08",
  trialStock: "swe",
  trialPool: "all",
  period: "all",
  pair: "848-195",
  wy: "peaks",
  measure: "swe",
  filter: "all",
  lag: "0",
  months: "NM",
  storm: "2017-01-08/1",
  phase: "wet",
  area: "all",
  quantity: "swe",
  close: "last",
  budgetMode: "D",
  gridStorm: "2017-01-07",
  clock: "later",
};
const models = ["D", "S", "F"],
  modes = ["obs", ...models],
  colors = { obs: "var(--obs)", D: "var(--rust)", S: "var(--amber)", F: "var(--native)" },
  labels = { obs: "Observed", D: "Distributed", S: "Standard", F: "wepp_260430" };
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const num = (n, d = 2) =>
  n == null
    ? "—"
    : n.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const sign = (n, d = 2) => (n == null ? "—" : (n > 0 ? "+" : "") + num(n, d));
const sum = (x) => x.reduce((a, b) => a + b, 0),
  mean = (x) => sum(x) / x.length;
const pairID = (p) => p.site + "-" + p.hill;
const active = () => data.pairs.find((p) => pairID(p) === state.pair);
const paired = (r) => pairID(r) === state.pair;
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

const siteName = (p) =>
  p.name
    .replace(" Creek #3", "")
    .replace(" City Cross", "")
    .replace(" #2", "")
    .replace(" Tahoe", "");
const when = (d) => months[+d.slice(5, 7) - 1] + " " + Number(d.slice(8));
const labelDay = (d) => when(d) + ", " + d.slice(0, 4);
const hiddenLines = new Set();
const key = (available = modes, names = labels) =>
  `<div class="legend">${available.map((k) => `<button class="${k}" data-line="${k}" title="Toggle ${names[k]} line" aria-pressed="${!hiddenLines.has(k)}"><i></i>${names[k]}${names !== labels || k === "obs" ? "" : " (" + k + ")"}</button>`).join("")}</div>`;
const select = (name, title, options) =>
  `<label>${title}<select id="${name}">${options.map(([value, text]) => `<option value="${value}" ${String(value) === state[name] ? "selected" : ""}>${text}</option>`).join("")}</select></label>`;
const choosePair = () =>
  select(
    "pair",
    "Station / hill",
    data.pairs.map((p) => [pairID(p), p.name + " / H" + p.hill]),
  );
const pairNote = () => {
  const p = active();
  return `${p.name} · ${num(p.station_m, 0)} m &nbsp; / &nbsp; H${p.hill} · ${num(p.hill_m, 0)} m · aspect ${num(p.aspect, 0)}° · ${p.hill === 417 ? "shrub and forest" : "forest"} &nbsp; / &nbsp; ${num(p.km, 1)} km apart`;
};
function table(head, rows, caption) {
  return `<div class="scroll" tabindex="0" role="region" aria-label="${caption}"><table aria-label="${caption}"><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows
    .map(
      (r) =>
        `<tr><th scope="row">${r[0]}</th>${r
          .slice(1)
          .map((c) => `<td>${c}</td>`)
          .join("")}</tr>`,
    )
    .join("")}</tbody></table></div>`;
}
function bars(title, values, max, units = "mm", ref = "Observed", digits = 2, names = labels) {
  return `<div class="band"><div class="row"><strong>${title}</strong><b class="D">${sign(values.D - values.obs, digits)} ${units}</b></div>${modes.map((k) => `<div class="bar ${k}"><span>${k === "obs" ? ref : names[k]}</span><div class="rail ${k}"><i style="width:${(100 * (values[k] ?? 0)) / max}%"></i></div><span>${num(values[k], digits)}</span></div>`).join("")}</div>`;
}
function save(rows, name, what) {
  exportRows = rows;
  exportName = "blackwood-" + name + ".csv";
  $("export").disabled = !rows.length;
  $("export").querySelector("span").textContent = "Download " + what + " CSV";
}
$("export").onclick = () => download(exportRows, exportName);
function download(exportRows, exportName) {
  const cols = Object.keys(exportRows[0]);
  const escape = (v) => (v == null ? "" : '"' + String(v).replaceAll('"', '""') + '"');
  const text =
    [cols.join(","), ...exportRows.map((r) => cols.map((k) => escape(r[k])).join(","))].join(
      "\r\n",
    ) + "\r\n";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  a.download = exportName;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const help = "Hover, tap or use ← → to inspect. Select a legend label to toggle a line.";
function chart(id, name, short = false) {
  return `<div class="chart ${short ? "short" : ""}"><svg id="${id}" class="plot" tabindex="0" role="img" aria-label="${name}. ${help}"></svg><div id="${id}Read" class="read" aria-live="polite"></div></div>`;
}
// Dates share integer positions. Missing observations split paths instead of spanning gaps.
function plot(id, rows, units, focus, opts = {}) {
  const svg = $(id),
    read = $(id + "Read"),
    n = rows.length;
  let width,
    height,
    left,
    right,
    top = 14,
    bottom = 30,
    ys,
    xs;
  const digits = opts.digits ?? 2;
  const values = rows.flatMap((r) => modes.map((k) => r[k])).filter(Number.isFinite);
  const low = Math.min(0, ...values),
    high = Math.max(0, ...values);
  const rough = (high - low || 1) / 4,
    base = Math.pow(10, Math.floor(Math.log10(rough)));
  const step = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((k) => k * base).find((s) => s >= rough);
  const floor = Math.floor(low / step),
    ceil = Math.ceil(high / step) || (low < 0 ? 0 : 1);
  const dot = (k, i, r = 3) =>
    hiddenLines.has(k) || rows[i][k] == null
      ? ""
      : `<circle cx="${xs(i)}" cy="${ys(rows[i][k])}" r="${r}" fill="${colors[k]}" stroke="white" stroke-width="1.3"/>`;
  const panel = { index: focus, draw, inspect };
  function inspect(index) {
    panel.index = index;
    const r = rows[index],
      x = xs(index);
    svg.querySelector(".cursor").innerHTML =
      `<path stroke="#6c858c" stroke-dasharray="3 3" d="M${x} ${top}V${height - bottom}"/>` +
      dot("F", index, 8) +
      dot("obs", index, 5) +
      dot("S", index, 6) +
      dot("D", index, 4);
    read.innerHTML =
      `<strong>${r.label}</strong>` +
      modes
        .map((k) => `<b class="${k}"><span>${(opts.names ?? labels)[k]}</span> ${num(r[k], digits)}</b>`)
        .join("") +
      `<span>${units}</span>`;
    if (opts.detail) opts.detail(r, index);
  }
  function draw() {
    width = svg.clientWidth;
    height = svg.clientHeight;
    left = width < 450 ? 43 : 53;
    right = width < 450 ? 21 : 29;
    xs = (i) => left + (i * (width - left - right)) / (n - 1);
    ys = (v) => top + ((ceil - v / step) / (ceil - floor)) * (height - top - bottom);
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    let out = "";
    if (opts.band) {
      const [i, j] = opts.band;
      out += `<rect x="${xs(i - 0.5)}" y="${top}" width="${xs(j + 0.5) - xs(i - 0.5)}" height="${height - top - bottom}" fill="#e5f1ed"/>`;
    }
    for (let i = floor; i <= ceil; i++) {
      const y = ys(i * step);
      out += `<path class="axis" d="M${left} ${y}H${width - right}"/><text x="${left - 9}" y="${y + 4}" text-anchor="end">${Number((step * i).toPrecision(6)).toLocaleString("en-US", { maximumSignificantDigits: 5 })}</text>`;
    }
    const ticks = rows.map((r, i) => (r.tick ? i : null)).filter((i) => i != null);
    const every = Math.max(
      1,
      Math.ceil((ticks.length * (opts.tickWidth || 42)) / (width - left - right)),
    );
    ticks.forEach((i, j) => {
      if (j % every === 0)
        out += `<text x="${xs(i)}" y="${height - 8}" text-anchor="middle">${rows[i].tick}</text>`;
    });
    for (const k of modes) {
      if (hiddenLines.has(k)) continue;
      const color = colors[k];
      let d = "",
        line = false;
      rows.forEach((r, i) => {
        if (r[k] == null) {
          line = false;
          return;
        }
        d += (line ? "L" : "M") + xs(i).toFixed(2) + " " + ys(r[k]).toFixed(2);
        line = true;
      });
      if (opts.fill && ["obs", "D"].includes(k) && rows.every((r) => r[k] != null)) {
        out += `<path fill="${color}" fill-opacity=".055" d="${d}L${xs(n - 1)} ${ys(0)}H${xs(0)}Z"/>`;
      }
      out += `<path fill="none" stroke="${color}" stroke-width="${k === "S" ? 1.8 : n > 100 ? 1.75 : 2.7}" stroke-linecap="round" stroke-linejoin="round" ${k === "S" ? 'stroke-dasharray="5 6"' : k === "F" ? 'stroke-dasharray="1 5"' : ""} d="${d}"/>`;
      if (["obs", "D"].includes(k))
        rows.forEach((r, i) => {
          if (n < 55 || (rows[i - 1]?.[k] == null && rows[i + 1]?.[k] == null))
            out += dot(k, i, n < 25 ? 4 : 2.5);
        });
    }
    svg.innerHTML = out + '<g class="cursor"></g>';
    inspect(panel.index);
  }
  function move(i) {
    const target = Math.max(0, Math.min(n - 1, i));
    for (const p of panels) if (panel === p || opts.link) p.inspect(target);
  }
  svg.onkeydown = (e) => {
    const next = { ArrowLeft: panel.index - 1, ArrowRight: panel.index + 1, Home: 0, End: n - 1 }[
      e.key
    ];
    if (next != null) {
      e.preventDefault();
      move(next);
    }
  };
  svg.onpointermove = svg.onclick = (e) =>
    move(
      Math.round(
        ((e.clientX - svg.getBoundingClientRect().left - left) * (n - 1)) / (width - left - right),
      ),
    );
  panels.push(panel);
  draw();
}
window.addEventListener("resize", () => panels.forEach((p) => p.draw()));
function flowRow(i) {
  const f = data.flow,
    d = f.date[i];
  return {
    label: labelDay(d),
    tick: d.endsWith("-01") ? when(d).split(" ")[0] : "",
    obs: f.obs[i],
    D: f.D[i],
    S: f.S[i],
    F: f.F[i],
    F_flag: f.F_flag[i],
    estimated: f.estimated[i],
    date: d,
  };
}
function stats(rows, units, precision = 2) {
  const good = rows.filter((r) => r.obs != null && r.D != null);
  if (!good.length)
    return '<div class="callout">No paired measurements in this period. Missing observations remain blank.</div>';
  return table(
    ["Model", "Days", "Bias · " + units, "RMSE · " + units],
    models.map((k) => {
      const gap = rows.filter((r) => r.obs != null && r[k] != null).map((r) => r[k] - r.obs);
      return [
        `<span class="${k}">${labels[k]}</span>`,
        num(gap.length, 0),
        gap.length ? sign(mean(gap), precision) : "—",
        gap.length ? num(Math.sqrt(mean(gap.map((v) => v * v))), precision) : "—",
      ];
    }),
    "Model minus observations on paired dates",
  );
}
function siteList() {
  const rows = data.pairs.map((p) => {
    const a = data.years.filter((r) => pairID(r) === pairID(p));
    return {
      p,
      obs: mean(a.map((r) => r.obs_peak)),
      D: mean(a.map((r) => r.D_peak)),
      F: mean(a.map((r) => r.F_peak)),
    };
  });
  const scale = 100 / Math.max(...rows.flatMap((r) => [r.obs, r.D, r.F]));
  return (
    `<div class="compare head"><span>Station / hill</span><span></span><span>Obs.</span><span>D</span><span>F</span><span>D − obs.</span></div>` +
    rows
      .map(
        ({ p, obs, D, F }) =>
          `<button class="compare" data-pair="${pairID(p)}"><span>${siteName(p)} <small>H${p.hill}</small></span><span class="track"><i style="left:${Math.min(obs, D) * scale}%;width:${Math.abs(obs - D) * scale}%"></i><b style="left:${obs * scale}%"></b><em style="left:${D * scale}%"></em><u style="left:${F * scale}%"></u></span><span>${num(obs, 0)}</span><span class="D">${num(D, 0)}</span><span class="F">${num(F, 0)}</span><span>${sign(D - obs, 0)}</span></button>`,
      )
      .join("")
  );
}
const highlights = [
  ["2002-11-06/7", "Wet start, little snow gain", "6–12 Nov 2002"],
  ["1996-12-29/7", "Water held before the crest", "29 Dec 1996 – 4 Jan 1997"],
  ["2017-01-08/1", "No new liquid released", "8 Jan 2017"],
  ["2018-04-06/3", "Soil water rose sharply", "6–8 Apr 2018"],
];
const eventID = (r) => r.event + "/" + r.wet_days;
function flow() {
  const all = state.period === "all",
    f = data.flow;
  const dates = range(0, f.date.length - 1).filter(
    (i) => all || f.date[i].startsWith(state.period),
  );
  const rows = all
    ? [9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8].map((m) => {
        const ii = dates.filter((i) => Number(f.date[i].slice(5, 7)) === m + 1);
        return {
          label: months[m],
          tick: months[m],
          ...Object.fromEntries(modes.map((k) => [k, mean(ii.map((i) => f[k][i]))])),
          days: ii.length,
          F_flag: ii.filter((i) => f.F_flag[i]).length,
          estimated: ii.filter((i) => f.estimated[i]).length,
        };
      })
    : dates.map(flowRow);
  const seasons = ["Nov-Dec", "Jan-Mar", "Apr-Jul"].map((name) => {
    const get = (mode) =>
      (all ? data.means : data.seasons).find(
        (r) => r.period === name && r.mode === mode && (all || r.year === +state.period),
      );
    const r = get("D");
    return { name, obs: r.gauge, D: r.outlet, S: get("S").outlet, F: get("F").outlet };
  });
  const max = Math.max(...seasons.flatMap((r) => modes.map((k) => r[k])));
  const daily = dates.map(flowRow);
  $("content").innerHTML = `<div class="grid">
 <section><div class="row"><div><h2>${all ? "Mean seasonal streamflow" : "Daily streamflow"} · m³/s</h2><p>USGS 10336660 · ${all ? "Daily means grouped by month" : state.period + " daily means"}</p></div>
 ${select("period", "Calendar period", [
   ["all", "1982–2025 · All years"],
   ...range(1982, 2025)
     .reverse()
     .map((y) => [y, y]),
 ])}</div>
 <div id="modelKey">${key()}</div>${chart("hydro", "Gauge and model discharge")}
 <div class="note" id="quality"></div>
 ${stats(daily, "m³/s", 3)}</section>
 <section><h2>Seasonal volumes · mm</h2><p>${all ? "Mean per season" : "Calendar year " + state.period} · Signed difference is distributed minus gauge.</p>
 ${seasons.map((r) => bars(r.name.replace("-", "–"), r, max)).join("")}
 <div class="callout">${all ? "<b>40 of 44 springs</b> fell short in D. Its mean deficit was 204.02 mm, compared with 226.68 mm in F. April and May account for 163.54 mm of the D deficit." : "All volumes use the modeled area. The three windows omit August through October."}</div></section>
 </div>
 <section class="block"><div class="row"><h2>Airborne snow surveys · 2022</h2><button data-view="storage">Explore the three flights →</button></div>
 <p>By March 11, distributed was 219.88 mm below the airborne SWE estimate. The deficit reached 272.87 mm by April 9. Lidar depth also shows a shortfall.</p></section>
 <div class="grid block"><section><h2>Mean peak snow water equivalent · mm</h2>
 <p>Circles show observations, squares distributed (D) and diamonds wepp_260430 (F). Choose a pair to inspect individual years.</p>${siteList()}
 <p class="note">Complete water years ending 1983–2025, CSS Lab 1984–2024. Each series uses its own peak.</p>
 </section><section><h2>Storms with contrasting responses</h2><p>Distributed minus gauge volume · mm</p>
 ${highlights.map(([id, title, date]) => `<button class="case" data-case="${id}"><span>${title}<small>${date}</small></span><strong>${sign(data.events.find((r) => r.mode === "D" && r.phase === "wet" && eventID(r) === id).error)}</strong><span aria-hidden="true">→</span></button>`).join("")}
 <div class="callout"><b>Station choice changes the sign.</b> H195 averages 346 mm below Ward and 216 mm above Tahoe City Cross in D. In F the differences are −387 and +175 mm. Check in-basin measurements before fitting.</div></section></div>
 <section><h2>Outlet performance · full record</h2>
 ${table(
   ["Series", "Days", "Mean · m³/s", "NSE", "KGE", "Bias", "RMSE · m³/s"],
   [
     ["USGS", num(f.date.length, 0), num(mean(f.obs), 3), "—", "—", "—", "—"],
     ...models.map((m) => {
       const s = data.scores.find((r) => r.period === "daily" && r.model === m);
       return [
         labels[m],
         num(s.n, 0),
         num(s.mean_m3_s, 3),
         num(s.nse, 4),
         num(s.kge, 4),
         sign(s.bias_pct) + "%",
         num(s.rmse_m3_s, 3),
       ];
     }),
   ],
   "S12 daily scores",
 )}
 <p>Nash–Sutcliffe efficiency and original Kling–Gupta efficiency use all daily means. Eight dates with Fortran peak warnings remain in the record. Flow uses daily volume divided by 86,400 seconds. Instantaneous Fortran peaks are unreliable.</p></section>`;
  plot(
    "hydro",
    rows,
    "m³/s",
    rows.findIndex((r) => r.obs === Math.max(...rows.map((v) => v.obs))),
    {
      fill: true,
      digits: 3,
      detail: (r) =>
        ($("quality").textContent =
          (all
            ? num(r.days, 0) +
              " dates · " +
              num(r.estimated, 0) +
              " gauge estimates · " +
              r.F_flag +
              " F warnings. "
            : r.estimated
              ? "Estimated gauge value. "
              : "") +
          (!all && r.F_flag ? "Fortran peak warning. " : "") +
          help),
    },
  );
  save(
    daily.map((r) => ({
      date: r.date,
      USGS_m3_s: r.obs,
      distributed_m3_s: r.D,
      standard_m3_s: r.S,
      wepp_260430_m3_s: r.F,
      F_peak_flag: r.F_flag,
      estimated: r.estimated,
    })),
    "flow-" + state.period,
    "daily flow",
  );
}

const measures = {
  swe: ["Snow water equivalent", "mm"],
  depth: ["Snow depth", "m"],
  density: ["Bulk density", "kg/m³"],
  p: ["Precipitation", "mm"],
  change: ["Change in SWE", "mm"],
  low: ["Minimum air temperature", "°C"],
  high: ["Maximum air temperature", "°C"],
};
function snowRow(i, k) {
  const p = active(),
    o = data["site" + p.site],
    h = data["hill" + p.hill],
    d = data.flow.date[i];
  const model = (m) => h[["low", "high"].includes(k) ? k : m + "_" + k]?.[i] ?? null;
  const flags = {
    swe: ["WTEQ"],
    p: ["PREC"],
    change: ["WTEQ"],
    depth: ["SNWD"],
    density: ["WTEQ", "SNWD"],
    low: ["TMIN"],
    high: ["TMAX"],
  };
  return {
    date: d,
    label: labelDay(d),
    tick: d.endsWith("-01") ? months[+d.slice(5, 7) - 1] : "",
    obs: o["obs_" + k][i],
    D: model("D"),
    S: model("S"),
    F: model("F"),
    qc: flags[k].map((f) => f + " " + o[f][i]).join(" · "),
    strict: o.strict[i],
    excess: o.gain_gt_p[i],
    decrease: o.p_down[i],
    D_rm: h.D_rm[i],
    S_rm: h.S_rm[i],
    F_rm: h.F_rm[i],
  };
}
function yearsTable(y) {
  const fields = [
    ["Peak SWE · mm", "peak"],
    ["First peak", "peak_date"],
    ["P through station peak · mm", "pre_p"],
    ["Zero-loss margin · mm", "margin"],
    ["SWE on station peak date · mm", "on_peak"],
    ["31 March SWE · mm", "mar"],
    ["Disappearance", "gone"],
    ["Dry-day ΔSWE · mm", "dry_change"],
    ["Apr–Jul P · mm", "spring_p"],
    ["Apr–Jul ΔSWE · mm", "spring_change"],
    ["Apr–Jul liquid · mm", "spring_rm"],
  ];
  return table(
    ["Measure", "Station", ...models.map((m) => labels[m])],
    fields.map(([name, k]) => [
      name,
      ...modes.map((m) => {
        const v = y[m + "_" + k];
        return typeof v === "string" ? v : num(v);
      }),
    ]),
    "Water year " + y.wy + " observations and controls",
  );
}
function snow() {
  const years = data.years.filter(paired),
    all = state.wy === "peaks";
  const y = years.find((r) => r.wy === +state.wy) || years.at(-1);
  const k = state.measure,
    [name, unit] = measures[k];
  const rows = all
    ? years.map((r) => ({
        label: "WY " + r.wy,
        tick: r.wy,
        obs: r.obs_peak,
        D: r.D_peak,
        S: r.S_peak,
        F: r.F_peak,
        year: r,
      }))
    : range(
        data.flow.date.indexOf(y.wy - 1 + "-10-01"),
        data.flow.date.indexOf(y.wy + "-09-30"),
      ).map((i) => snowRow(i, k));
  const start = all ? years.length - 1 : rows.findIndex((r) => r.date === y.obs_peak_date);
  const available = modes.filter((m) => rows.some((r) => r[m] != null));
  if (available.every((k) => hiddenLines.has(k))) hiddenLines.delete("D");
  $("content").innerHTML =
    `<div class="tools control">${choosePair()}${select("wy", "Water year ending", [["peaks", "All years · Peaks"], ...years.map((r) => [r.wy, r.wy]).reverse()])}
 ${
   all
     ? ""
     : select(
         "measure",
         "Daily measure",
         Object.entries(measures).map(([k, v]) => [k, v[0]]),
       )
 }</div>
 <section><div class="row"><h2>${all ? "Annual peak SWE · mm" : name + " · " + unit}</h2>${key(available)}</div><p>${pairNote()}</p>${!all && ["depth", "density"].includes(k) ? "<p>Fortran depth and density were not archived. Dashes indicate missing data.</p>" : ""}
 ${chart("pack", "Station and model snow record")}
 <div id="snowDetail" class="note"></div>
 ${
   all
     ? table(
         ["Peak SWE", "Years below station", "Mean bias · mm", "MAE · mm", "Negative margins"],
         models.map((m) => {
           const diff = years.map((r) => r[m + "_peak"] - r.obs_peak);
           return [
             `<span class="${m}">${labels[m]}</span>`,
             diff.filter((x) => x < 0).length + " / " + diff.length,
             sign(mean(diff)),
             num(mean(diff.map(Math.abs))),
             years.filter((r) => r[m + "_margin"] < 0).length + " / " + years.length,
           ];
         }),
         "Peak snow water comparison",
       )
     : stats(rows, unit, k === "depth" ? 3 : 2)
 }
 </section><div class="grid block"><section><div class="row"><h2 id="yearTitle"></h2><button id="expand">${all ? "Inspect daily values →" : "← All peak years"}</button></div><div id="yearTable"></div></section>
 <section><h2>Could the inputs supply the peak?</h2><div id="ceiling"></div>
 <p>The zero-loss margin adds all precipitation through the station peak to opening SWE and subtracts the observed peak. A negative margin means even retaining every drop would fall short.</p>
 <p>Disappearance is the first zero after the final positive stock before October. A blank can indicate a censored date. Nearly level peaks can shift the reported day between modes.</p>
 <p>Daily SWE, depth and density describe different properties. Density uses positive SWE and depth. P is received precipitation. Hill temperatures are CLIGEN inputs shared by all three runs. Fortran precipitation uses its historical timing. Dry days use the station and D mask.</p></section></div>
 <section><h2>Station sensitivity · peak SWE in mm</h2>${siteList()}<p>Peaks use complete October–September years. The station and each mode may reach a maximum on different dates. CSS Lab provides regional context.</p></section>`;
  let focusYear = y.wy;
  function detail(z) {
    focusYear = z.wy;
    $("yearTitle").textContent = "Water year " + z.wy;
    $("yearTable").innerHTML = yearsTable(z);
    $("ceiling").innerHTML =
      `<div class="callout">Distributed margin <b>${sign(z.D_margin)} mm</b> on ${labelDay(z.obs_peak_date)}. Through that date D released ${num(z.D_pre_rm)} mm and F released ${num(z.F_pre_rm)} mm.</div><p class="note">Station peak flag ${z.peak_flag} · ${z.strict} days with V endpoints · ${z.gain_gt_p} days with SWE gain above P.</p>`;
  }
  detail(y);
  $("expand").onclick = () => {
    state.wy = all ? String(focusYear) : "peaks";
    render();
    $("wy").focus();
  };
  plot("pack", rows, all ? "mm" : unit, start, {
    digits: !all && k === "depth" ? 3 : 2,
    detail: (r) => {
      if (all) detail(r.year);
      $("snowDetail").textContent = all
        ? help + " The year table follows the chart."
        : r.qc +
          " (QC/QA) · " +
          (r.strict ? "V endpoints" : "Includes non-V or missing endpoints") +
          (r.excess ? " · SWE gain above P" : "") +
          (r.decrease ? " · Gauge decrease" : "") +
          ". " +
          help;
    },
  });
  if (all) save(years, "snow-" + state.pair, "site-year");
  else
    save(
      rows.map((r) => ({
        date: r.date,
        pair: state.pair,
        measure: k,
        unit,
        observed: r.obs,
        distributed: r.D,
        standard: r.S,
        wepp_260430: r.F,
        flags: r.qc,
        V_endpoints: r.strict,
        gain_gt_p: r.excess,
        gauge_decrease: r.decrease,
        distributed_liquid_mm: r.D_rm,
        standard_liquid_mm: r.S_rm,
        wepp_260430_liquid_mm: r.F_rm,
      })),
      "snow-" + state.pair + "-" + state.wy + "-" + k,
      "snow",
    );
}
const kinds = { bare: "Wet · bare start", dry: "Dry · pack", pack: "Wet · pack" };
function conditions() {
  const subset = data.samples.filter(
    (r) => paired(r) && r.period === state.months && r.lag === +state.lag,
  );
  const choices = {
    all: "All reported",
    V: "V endpoints",
    consistent: "No gain above P",
    nearP: "P within 2.54 mm",
    nearPconsistent: "Close P and gain ≤ P",
    sameStock: "Opening SWE within 2.54 mm",
    dryInterior: "Dry neighbors",
    interiorV: "Dry neighbors, V, gain ≤ 0",
    cold: "Cold",
    mixed: "Mixed",
    warm: "Warm",
    warmV: "Warm, V endpoints",
    bothWarm: "Both warm",
    varyingT: "Varying extrema",
    unknown: "Unknown temperature",
  };
  for (const band of ["obs20", "obs50", "any20", "any50"]) {
    const title = (band.startsWith("obs") ? "gauge " : "union ") + band.slice(-2);
    choices["out_" + band] = "Outside " + title;
    choices["in_" + band] = "Inside " + title;
  }
  const options = Object.entries(choices).filter(([k]) => subset.some((r) => r.sample === k));
  if (!options.some(([k]) => k === state.filter)) state.filter = "all";
  const rows = subset.filter((r) => r.sample === state.filter);
  const abs =
    Math.max(...rows.flatMap((r) => modes.map((m) => Math.abs(r[m + "_change"] / r.days)))) || 1;
  const sets = rows
    .map(
      (r) =>
        `<div class="band"><div class="row"><strong>${kinds[r.kind]}</strong><small>${num(r.days, 0)} days · ${r.strict} with V endpoints</small></div>${modes
          .map((k) => {
            const value = r[k + "_change"] / r.days,
              size = (Math.abs(value) / abs) * 50;
            return `<div class="bar ${k}"><span>${labels[k]}</span><div class="rail"><i style="left:${value < 0 ? 50 - size : 50}%;width:${size}%"></i><b style="position:absolute;left:50%;top:-3px;height:13px;border-left:1px solid #617a81"></b></div><span>${sign(value)}</span></div>`;
          })
          .join("")}</div>`,
    )
    .join("");
  const spells = data.spells.filter(paired);
  $("content").innerHTML = `<div class="tools control">${choosePair()}${select("months", "Period", [
    ["NM", "Nov–Mar"],
    ["ND", "Nov–Dec"],
  ])}
 ${select("lag", "Station day", [
   ["0", "Same date"],
   ["-1", "Previous day"],
   ["1", "Next day"],
 ])}${select("filter", "Sample", options)}</div>
 <div class="grid"><section><h2>Mean daily change in SWE · mm/day</h2><p>${pairNote()}</p>
 ${sets}<p class="note">Loss to the left · gain to the right. Only classes with matching dates appear. Each bar divides the signed total by the number of days in that class.</p></section>
 <section><h2>How the comparison works</h2><p>The station and distributed hill must agree on wet or dry and on opening snow cover. All models use those dates. F mismatches count days when wepp_260430 differs from D in either condition. Temperatures refer to measured daily extrema. Warm means minimum above 0 °C, cold means maximum below 0 °C and mixed includes freezing.</p>
 <p>V requires verified precipitation and SWE at both endpoints. The peak masks use centered seven-day windows ranked on the gauge or the union of observed and modeled weeks.</p>
 <div class="callout">Across all seven pairs, distributed gained less on wet bare days and lost more on dry packed days in the primary sample. The stricter dry sample reverses at Palisades.</div></section></div>
 <section><h2>Water summed over the selected dates · mm</h2>
 ${table(
   [
     "Class",
     "Days",
     "Station P",
     "D P",
     "F P",
     "F mismatches",
     "Obs. ΔSWE",
     "D ΔSWE",
     "S ΔSWE",
     "F ΔSWE",
     "D liquid",
     "S liquid",
     "F liquid",
     "Gain > P days",
   ],
   rows.map((r) => [
     kinds[r.kind],
     r.days,
     num(r.obs_p),
     num(r.D_p),
     num(r.F_p),
     r.F_mismatch,
     ...[r.obs_change, r.D_change, r.S_change, r.F_change, r.D_rm, r.S_rm, r.F_rm].map((x) =>
       num(x),
     ),
     r.gain_gt_p,
   ]),
   "Snow class totals",
 )}
 <p>Liquid is modeled rain plus melt before interception. Gauge precipitation minus pillow gain cannot directly measure drainage. Archived gauge decreases and gains above precipitation are retained in the primary record.</p></section>
 <details><summary>Whole spells · fixed November–March sample, same date, all flags</summary>
 <p>These totals group consecutive matched days before classifying their full temperature range. They use the selected station and hill. The day filters above apply only to the daily analysis.</p>
 ${table(
   ["Class", "Temperature", "Spells", "Days", "Station ΔSWE", "D ΔSWE", "S ΔSWE", "F ΔSWE"],
   spells.map((r) => [
     kinds[r.kind],
     r.temp,
     r.spells,
     r.days,
     num(r.obs_change),
     num(r.D_change),
     num(r.S_change),
     num(r.F_change),
   ]),
   "Whole-spell SWE change in mm",
 )}</details>`;
  save(
    rows,
    "conditions-" + state.pair + "-" + state.months + "-" + state.filter + "-" + state.lag,
    "sample",
  );
}

const phaseLabel = { wet: "Event", next2: "Following 2 days", next7: "Following 7 days" };
const stories = {
  "2017-01-08/1":
    "All 192.11 mm of basin precipitation stayed in snow. Ward gained 25.40 mm while H195 gained 192.60 mm and its physical depth fell.",
  "2017-01-08/2":
    "No new liquid arrived on the first day. The following day had new liquid as well as water carried over from earlier storms.",
  "1996-12-29/7":
    "H195 stored all 212.28 mm received in the final three days of 1996. On 1 January it released 231.51 mm, 19.11 mm more than it received.",
  "1997-01-01/2":
    "On 1 January the basin received 212.25 mm of liquid, yet its soil gained 123.56 mm. This was the largest daily discharge miss.",
  "2005-12-31/2":
    "In the separate S9 timing experiment, station timing cut 48-hour RMSE from 41.67 to 12.91 m³/s but increased the seven-day excess. This view keeps the original timing.",
  "2002-11-06/7":
    "Ward gained 121.92 mm while H195 released all 324.96 mm. On 8 November, lateral export alone was 22.34 mm against 1.60 mm at the gauge.",
  "2014-11-29/3":
    "Ward gained 50.80 mm while H195 gained zero. The following week received another 140.46 mm of basin liquid.",
  "2018-04-06/3":
    "Ward and H195 had similar precipitation and SWE change. Basin liquid exceeded gauge depth but the soil gained 88.79 mm. Use the 7–8 April window for direct hill comparisons.",
  "2018-04-07/2":
    "H14 and H16 received about 58 mm each. The deeper H16 stored 47.68 mm and delivered 4.48 mm, compared with 31.02 mm from H14.",
  "2021-10-24/2":
    "Reach storage increased by 11.85 mm, then dropped by 10.91 mm in the following two days. A further 33.18 mm arrived laterally.",
};
function events() {
  const all = data.events
    .filter((r) => r.mode === "D" && r.phase === "wet")
    .sort((a, b) => a.start.localeCompare(b.start));
  const event = all.find((r) => eventID(r) === state.storm);
  const budget = data.events.filter((r) => eventID(r) === state.storm && r.phase === state.phase);
  const d = budget.find((r) => r.mode === "D"),
    s = budget.find((r) => r.mode === "S"),
    f = budget.find((r) => r.mode === "F");
  const hills = data.soil.filter(
    (r) =>
      r.start === event.start &&
      r.length === event.wet_days &&
      r.phase === (state.phase === "wet" ? "event" : state.phase),
  );
  const a = data.flow.date.indexOf(event.start) - 7,
    b = data.flow.date.indexOf(event.end) + 7;
  const ii = range(a, b),
    flow = ii.map(flowRow),
    snow = ii.map((i) => snowRow(i, "swe"));
  for (const rows of [flow, snow]) rows.forEach((r) => (r.tick = when(r.date)));
  const match = data.storm.find((r) => paired(r) && r.start === event.start && r.end === event.end);
  const bounds = [data.flow.date.indexOf(d.start) - a, data.flow.date.indexOf(d.end) - a];
  const print = (v) => num(v);
  const paths = [
    "precip",
    "d_swe",
    "snow_rem",
    "liquid",
    "d_soil",
    "et",
    "surface",
    "lateral",
    "base",
    "net_route",
    "outlet",
    "gauge",
    "error",
  ];
  const terms = [
    "Precipitation",
    "Snow storage change",
    "Snow residual",
    "Liquid supply",
    "Soil storage change",
    "Evapotranspiration",
    "Surface export",
    "Lateral export",
    "Baseflow",
    "Net channel effect",
    "Outlet",
    "USGS gauge",
    "Outlet − gauge",
  ];
  const basin = table(
    ["Basin · mm", "D", "S", "F"],
    paths.map((k, i) => [terms[i], print(d[k]), print(s[k]), print(f[k])]),
    "Storm water budget",
  );
  const trace = data.trace.filter((r) => r.date >= d.start && r.date <= d.end);
  const full = trace.length === d.days;
  const extra = full
    ? `<p>Direct D trace · Gross soil entry ${num(sum(trace.map((r) => r.entry)))} mm, return ${num(sum(trace.map((r) => r.returns)))} mm, interception ${num(sum(trace.map((r) => r.interception)))} mm.</p>`
    : "";
  const fluxes = [
    ["rm", "Liquid"],
    ["delivery", "Delivery"],
  ];
  const largest = Math.max(...hills.flatMap((r) => [r.rm, r.delivery]));
  hills.sort((a, b) => a.hill - b.hill || models.indexOf(a.mode) - models.indexOf(b.mode));
  const comparison = hills
    .filter((r) => r.mode === "D")
    .map(
      (r) =>
        `<div class="hill"><strong>H${r.hill}</strong>${hills
          .filter((h) => h.hill === r.hill)
          .map((h) =>
            fluxes
              .map(
                ([k, title]) =>
                  `<div class="bar ${h.mode}"><span>${h.mode} · ${title}</span><div class="rail"><i style="width:${largest ? (100 * h[k]) / largest : 0}%;opacity:${k === "rm" ? 0.55 : 1}"></i></div><span>${num(h[k])}</span></div>`,
              )
              .join(""),
          )
          .join("")}</div>`,
    )
    .join("");
  const donor = hills.length
    ? `<section><h2>Soil and terminal delivery · mm over each hill</h2><p>H14 and H16 are near neighbors. H417 and H572 differ in exposure, slope and travel distance. Only terminal surface, lateral and baseflow count toward delivery. Bars compare distributed (D), standard (S) and wepp_260430 (F) on a common depth scale. Delivery can exceed liquid supply when earlier storage drains.</p>
 <div class="hills">${comparison}</div>
 ${table(
   [
     "Hill",
     "Mode",
     "Opening soil",
     "Liquid",
     "Δsoil",
     "ET",
     "Deep",
     "Lateral",
     "Surface",
     "Base",
     "Delivery",
   ],
   hills.map((r) => [
     "H" + r.hill,
     labels[r.mode],
     ...[r.soil0, r.rm, r.d_soil, r.et, r.deep, r.lateral, r.surface, r.base, r.delivery].map(
       print,
     ),
   ]),
   "Donor hills",
 )}
 <p>No measured individual hill discharges are available. Following windows can include new inputs. The seven-day window includes the first two days.</p><button id="hillsCSV">Download hills CSV</button></section>`
    : `<section><h2>Matched donors</h2><p>The extra 6 April lead day is available for basin accounting. <button data-case="2018-04-07/2">Show the four hills on 7–8 April →</button></p></section>`;
  $("content").innerHTML = `<div class="tools control">
 ${select(
   "storm",
   "Storm window",
   all.map((r) => [eventID(r), r.start === r.end ? r.start : r.start + " – " + r.end]),
 )}
 ${select("phase", "Budget interval", Object.entries(phaseLabel))}${choosePair()}</div>
 <div class="grid"><section class="short">
 <div class="row"><h2>Daily discharge · m³/s</h2>${key()}</div>
 <p>Shading marks ${d.start === d.end ? d.start : d.start + " to " + d.end}. Both charts follow the same date.</p>
 ${chart("q", "Storm discharge")}
 <h2 class="chart-head">Snow water equivalent · mm</h2><p>${pairNote()}</p>
 ${chart("snow", "Storm SWE")}
 <div id="stormDetail" class="note"></div><p class="note">${help}</p>
 </section><section><h2>${phaseLabel[state.phase]} · basin water</h2>
 <p>${d.start} to ${d.end} · ${d.estimated} estimated gauge days</p>
 ${basin}${extra}
 <p>All depths use the same hillslope area. Storage gain is positive. Snow residual is P minus liquid and snow gain. The Fortran liquid budget leaves ${sign(f.unassigned)} mm after soil change, ET, deep drainage, lateral and surface export. Interception carry was unavailable for F.</p>
 </section></div>
 <section><h2>Snow during the original event · ${event.start} to ${event.end}</h2>
 <div class="callout"><b>Distributed control.</b> ${stories[state.storm]}</div>
 ${table(
   [
     "Location",
     "P · mm",
     "Opening SWE",
     "Closing SWE",
     "ΔSWE",
     "Liquid · mm",
     "Depth · m",
     "Density · kg/m³",
   ],
   modes.map((m) => [
     m === "obs" ? active().name : labels[m] + " H" + active().hill,
     ...["p", "open", "swe", "change", "rm", "depth", "density"].map((k) =>
       num(match[m + "_" + k], k === "depth" ? 3 : 2),
     ),
   ]),
   "Event snow",
 )}
 <p>${match.strict} of ${event.days} days have verified P and SWE at both endpoints. Blank values are unavailable. Liquid is simulated before interception.</p><button id="stormCSV">Download paired daily CSV</button></section>
 ${donor}
 <details><summary>How quickly does discharge fall after liquid input stops?</summary>
 <p>Across 45 November–December spells outside the 20 largest observed weeks, all three S12 models received no new liquid for seven days. The gauge averaged 0.73 mm on the last input day and 4.02 mm over the next week. Distributed averaged 2.82 and 8.76 mm. Median day-seven to day-zero discharge ratios were 0.848 observed, 0.523 distributed, 0.524 standard and 0.561 wepp_260430. The model receded faster in relative terms from a higher starting flow. Actual basin input is unknown.</p></details>
 <details><summary>Ward soil observations · November–March 2003–2025</summary><p>Station measurements offer field context. S12 disabled frost on all hills and retained channel frost. Moisture is the median of available dates at each depth.</p>
 ${table(
   [
     "Depth · inches",
     "QC",
     "Temperature days",
     "Below 0 °C",
     "At 0 °C",
     "Moisture days",
     "Median moisture",
   ],
   data.ward.map((r) => [
     r.inches,
     r.subset,
     r.n_temp,
     r.below_zero,
     r.at_zero,
     r.n_sms,
     num(r.median_pct, 1) + "%",
   ]),
   "Ward soil observations",
 )}</details>`;
  const opts = { link: true, band: bounds, tickWidth: 56 };
  plot("q", flow, "m³/s", bounds[0], { ...opts, digits: 3 });
  plot("snow", snow, "mm", bounds[0], {
    ...opts,
    detail: (r, i) => {
      const ledger = data.daily.find((t) => t.date === r.date && t.mode === "D");
      $("stormDetail").textContent =
        `${r.qc} (QC/QA) · ${flow[i].estimated ? "Estimated gauge" : "Gauge reported"} · D basin liquid ${num(ledger.liquid)} mm · Δsoil ${sign(ledger.d_soil)} mm`;
    },
  });
  const daily = flow.map((r, i) => ({
    date: r.date,
    site: active().site,
    hill: active().hill,
    USGS_m3_s: r.obs,
    distributed_m3_s: r.D,
    standard_m3_s: r.S,
    wepp_260430_m3_s: r.F,
    F_peak_flag: r.F_flag,
    estimated: r.estimated,
    station_SWE_mm: snow[i].obs,
    distributed_SWE_mm: snow[i].D,
    standard_SWE_mm: snow[i].S,
    wepp_260430_SWE_mm: snow[i].F,
    station_flag: snow[i].qc,
    D_hill_liquid_mm: snow[i].D_rm,
    S_hill_liquid_mm: snow[i].S_rm,
    F_hill_liquid_mm: snow[i].F_rm,
  }));
  $("stormCSV").onclick = () =>
    download(daily, "storm-" + state.pair + "-" + event.start + "-" + event.days + ".csv");
  if (hills.length)
    $("hillsCSV").onclick = () =>
      download(hills, "hills-" + event.start + "-" + event.days + "-" + state.phase + ".csv");
  save(budget, "budget-" + event.start + "-" + event.days + "-" + state.phase, "basin");
}
function surveyControls(){
  return `  ${select("area", "Mapped area", [
    ["all", "All shared hillslopes"],
    ["below_2100", "Below 2,100 m"],
    ["2100_to_2300", "2,100 to below 2,300 m"],
    ["above_or_at_2300", "2,300 m and above"],
    ...["H195", "H149", "H210", "H417"].map((h) => [h, h]),
  ])}
  ${select("quantity", "Measure", [
    ["swe", "Snow water equivalent (mm)"],
    ["depth", "Snow depth (m)"],
    ["positive", "Area with positive SWE (%)"],
  ])}
  ${select("close", "Model close", [
    ["last", "Last flight day"],
    ["first", "First flight day"],
    ["prior", "Day before survey"],
  ])}
`;
}
function storage() {
  const surveys = data.grids.filter(
    (r) =>
      r.source === "ASO" &&
      r.group === state.area &&
      (state.close === "prior"
        ? r.close < r.start
        : r.close === (state.close === "last" ? r.end : r.start)),
  );
  const [suffix, unit, digits] = {
    swe: ["", "mm", 2],
    depth: ["_depth_m", "m", 3],
    positive: ["_positive_pct", "percentage points", 2],
  }[state.quantity];
  const flights = surveys.map((r) => ({
    title: when(r.start) + (r.start === r.end ? "" : "–" + Number(r.end.slice(-2))),
    close: when(r.close),
    obs: r["grid" + (suffix || "_mm")],
    ...Object.fromEntries(models.map((k) => [k, r[k + suffix]])),
  }));
  const step = state.quantity === "depth" ? 0.1 : 10;
  const high = Math.max(...flights.flatMap((r) => modes.map((k) => r[k])).filter(Number.isFinite));
  const top = state.quantity === "positive" ? 100 : Math.max(1, Math.ceil(high / step)) * step;
  const water = data.water.filter((r) => r.mode === state.budgetMode);
  const jan = state.gridStorm.startsWith("2017");
  const grids = data.grids.filter(
    (r) =>
      r.source === "SNODAS" &&
      r.group === "all" &&
      r.start.startsWith(state.gridStorm.slice(0, 7)) &&
      (Date.parse(r.start) - Date.parse(r.close)) / 86400000 === (state.clock === "later" ? 1 : 2),
  );
  const [i, j] = jan ? [1, 2] : [0, 3];
  const delta = (k) => sign(grids[j][k] - grids[i][k]);
  const peaks = data.peaks.filter((r) => r.start === state.gridStorm);
  const peak = peaks[0];
  $("content").innerHTML = `<div class="control tools">
  ${surveyControls()}
  </div>
  <section><div class="row"><h2>2022 airborne snow surveys</h2><button id="coverageCSV">Grid coverage CSV</button></div>
  <p>${num(surveys[0].cells, 0)} mapped cells · Common scale 0–${+top.toFixed(1)} ${state.quantity === "positive" ? "%" : unit} · Signed difference is distributed minus ASO.</p>
  <div id="flights" aria-live="polite">${flights.map((r) => bars(r.title + "<br><small>Model close · " + r.close + "</small>", r, top, unit, "ASO", digits)).join("")}</div>
  <p>ASO estimated snow water equivalent (SWE) from lidar depth and modeled density. The April survey report cites ±0.08 m long-term depth uncertainty. Fortran depth was unavailable. Change the model close to check flight timing.</p>
  <p class="note">All three surveys share ${num(data.coverage[0].shared, 0)} hillslope cells with valid SWE and depth, including snow-free cells. Nearby 30 m cells may share a 50 m pixel. Positive SWE does not imply complete snow cover.</p>
  <div class="callout"><b>Across all shared hillslopes</b>, the distributed SWE deficit grew from 219.88 mm on March 11 to 272.87 mm on April 9. Over those 29 days the model delivered 155.71 mm against 152.46 mm at the gauge. Check accumulation and early release before March 10. May 2023 grids are still needed for a wet-year comparison.</div></section>
  <section><div class="row"><h2>Water budgets · all hills · mm</h2><div class="tools">
  ${select(
    "budgetMode",
    "Model",
    models.map((k) => [k, labels[k]]),
  )}<button id="waterCSV">All budgets CSV</button></div></div>
  ${table(
    [
      "Interval",
      "Precip.",
      "Rain + melt",
      "ΔSWE",
      "Δsoil",
      "ET",
      "Lateral",
      "USGS",
      "Outlet",
      "Outlet − USGS",
    ],
    water.map((r) => [
      when(r.start) + (r.start.startsWith("2021") ? " 2021" : "") + " – " + when(r.end),
      num(r.precip),
      num(r.liquid),
      sign(r.closing_swe - r.opening_swe),
      sign(r.d_soil),
      num(r.et),
      num(r.lateral),
      num(r.gauge),
      num(r.outlet),
      sign(r.outlet - r.gauge),
    ]),
    "2022 water budget",
  )}
  <p>April–July overlaps the survey intervals. Gauge and model volumes use the original 26.58 km² model area, 8.12% smaller than the gauge catchment. The budget export includes deep drainage, surface flow, base flow, routing and residuals.</p></section>
  <section><div class="row"><h2>Snow storage during the missed floods · mm of SWE</h2><button id="peaksCSV">USGS peaks CSV</button></div>
  <p>NOAA SNODAS assimilates observations into a snow model. Its 06:00 UTC snapshot falls at 22:00 on the previous fixed UTC−8 day. Compare the daily closes on either side of that time over ${num(grids[0].cells, 0)} hillslope cells.</p>
  <div class="tools chart-head">
  ${select("gridStorm", "Storm", [
    ["2017-01-07", "January 7–9, 2017"],
    ["2018-04-06", "April 6–8, 2018"],
  ])}
  ${select("clock", "Model timing", [
    ["later", "2 hours later"],
    ["earlier", "22 hours earlier"],
  ])}
  </div>
  ${table(
    [
      "Grid date UTC",
      "Model day UTC−8",
      "SNODAS",
      ...models.map((k) => labels[k]),
      "Distributed − grid",
    ],
    grids.map((r) => [
      r.start,
      r.close,
      num(r.grid_mm),
      ...models.map((k) => num(r[k])),
      sign(r.D_minus_grid),
    ]),
    "Storm SWE",
  )}
  <div id="change" class="callout" aria-live="polite">SNODAS changed by <b>${delta("grid_mm")} mm</b> between ${when(grids[i].start)} and ${when(grids[j].start)} UTC. Distributed changed by <b>${delta("D")} mm</b> between the ${when(grids[i].close)} and ${when(grids[j].close)} closes. Neither series measures pack drainage.</div>
  <p id="peaks">USGS 10336660 reached ${num(peak.peak_cfs, 0)} ft³/s on ${when(peak.fixed.slice(0, 10))} at ${peaks.map((r) => r.fixed.slice(11, 16)).join(" and ")} UTC−8 (flags ${peak.flags}). The three-day mean from 15-minute samples was ${num(peak.three_day_mean_m3_s)} m³/s.</p></section>`;
  for (const name of ["coverage", "water", "peaks"]) {
    $(name + "CSV").onclick = () => download(data[name], "blackwood-" + name + ".csv");
  }
  save(data.grids, "grids", "all grids");
}

function render() {
  panels = [];
  document.querySelectorAll("nav [data-view]").forEach((button) => {
    if (button.dataset.view === view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (!data.years.some((r) => paired(r) && r.wy === +state.wy)) state.wy = "peaks";
  $("archive").hidden = view === "trial";
  ({ trial, flow, snow, storage, conditions, events })[view]();
  $("content").setAttribute("aria-busy", "false");
}
document.addEventListener("click", (e) => {
  const el = e.target.closest("button");
  if (!el || !data) return;
  const link = el.dataset;
  if (link.line) {
    if (hiddenLines.has(link.line)) hiddenLines.delete(link.line);
    else if (document.querySelectorAll('[data-line][aria-pressed="true"]').length > 1)
      hiddenLines.add(link.line);
    document
      .querySelectorAll("[data-line]")
      .forEach((b) => b.setAttribute("aria-pressed", !hiddenLines.has(b.dataset.line)));
    panels.forEach((p) => p.draw());
    return;
  }
  if (link.view) {
    if ((view === "trial") !== (link.view === "trial")) hiddenLines.clear();
    view = link.view;
  }
  else if (link.pair) {
    view = "snow";
    state.pair = link.pair;
    state.wy = "peaks";
  } else if (link.case) {
    view = "events";
    state.storm = link.case;
    state.phase = "wet";
  } else return;
  render();
  if (!el.closest("nav")) {
    document.querySelector("nav [aria-current]").focus();
    document.querySelector("nav").scrollIntoView({ block: "start" });
  }
});
$("content").onchange = (e) => {
  const id = e.target.id;
  state[id] = e.target.value;
  render();
  $(id).focus({ preventScroll: true });
};
document.addEventListener("DOMContentLoaded", async () => {
  if (location.protocol === "file:") {
    $("links").hidden = true;
    document.querySelectorAll(".study-trail,.study-context").forEach((el) => (el.hidden = true));
  }
  try {
    const compressed = Uint8Array.from(atob($("data").textContent), (c) => c.charCodeAt(0));
    const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
    data = await new Response(stream).json();
    const gaps = [...new Set(data.gaps.map((r) => r.hill))].map((h) => {
      const entries = data.gaps.filter((r) => r.hill === h);
      const r = entries.reduce((a, b) => (Math.abs(a.gap) > Math.abs(b.gap) ? a : b));
      return [
        "H" + h,
        entries.length,
        r.ofe,
        r.date,
        ...[r.opening, r.p, r.rm, r.closing, r.gap].map((v) => num(v)),
      ];
    });
    $("gapTable").innerHTML = table(
      ["Hill", "OFE-days", "OFE", "Date", "Opening", "P", "Liquid", "Closing", "Gap"],
      gaps,
      "Largest Fortran snow gaps in mm",
    );
    $("gapCSV").onclick = () => download(data.gaps, "wepp_260430-snow-gaps-mm.csv");
    render();
  } catch (error) {
    $("content").textContent =
      "Could not open the embedded record. Use a browser with DecompressionStream support. " +
      error.message;
    throw error;
  }
});
