"use strict";
const $ = (id) => document.getElementById(id),
  val = (id) => $(id).value,
  D = Object.fromEntries(
    Object.entries(JSON.parse($("studyData").textContent)).map(
      ([k, [fields, ...rows]]) => [
        k,
        rows.map((row) =>
          Object.fromEntries(fields.map((f, i) => [f, row[i]])),
        ),
      ],
    ),
  );
const fixed = (x, n = 2) =>
    x == null || !Number.isFinite(x)
      ? "—"
      : x.toLocaleString("en-US", {
          minimumFractionDigits: n,
          maximumFractionDigits: n,
        }),
  sign = (x, n = 2) => (x > 0 ? "+" : "") + fixed(x, n),
  sum = (xs) => xs.reduce((s, x) => s + x, 0),
  avg = (xs) => sum(xs) / xs.length,
  uniq = (a) => [...new Set(a)],
  html = (id, s) => ($(id).innerHTML = s),
  name = (b) => (b === "cedar" ? "Cedar" : "Blackwood"),
  options = (id, pairs) => {
    const old = val(id);
    $(id).replaceChildren(...pairs.map(([v, t]) => new Option(t, v)));
    if (pairs.some(([v]) => String(v) === old)) $(id).value = old;
  },
  cards = (id, data) =>
    html(
      id,
      data
        .map(
          ([title, value, note]) =>
            "<div><span>" +
            title +
            "</span><b>" +
            value +
            "</b>" +
            note +
            "</div>",
        )
        .join(""),
    ),
  table = (id, cols, rows, pick = -1) =>
    html(
      id,
      '<div class="scroll"><table><thead><tr>' +
        cols.map((c) => '<th scope="col">' + c + "</th>").join("") +
        "</tr></thead><tbody>" +
        rows
          .map(
            (r, i) =>
              '<tr class="' +
              (i === pick ? "sel" : "") +
              '"><th scope="row">' +
              r[0] +
              "</th>" +
              r
                .slice(1)
                .map((v) => "<td>" + v + "</td>")
                .join("") +
              "</tr>",
          )
          .join("") +
        "</tbody></table></div>",
    ),
  values = (rows, k) => rows.map((r) => r[k]),
  keys = Object.entries,
  old = "#aa4808",
  green = "#00745d",
  blue = "#3e54a9",
  ink = "#344956";
const colors = [old, green, blue, ink],
  dash = ["6 4", "", "2 4", "10 3 2 3"];
function chart(id, labels, series, start = 0, zero = false, limit = -Infinity) {
  const box = $(id),
    width = Math.max(240, box.clientWidth),
    h = 224,
    L = 58,
    R = 14,
    T = 16,
    B = 32;
  const numbers = series.flatMap((s) => s[1]).filter(Number.isFinite);
  let min = Math.min(...numbers),
    max = Math.max(limit, ...numbers);
  if (zero) min = Math.min(min, 0);
  let extra = (max - min || Math.abs(max) || 1) * 0.09;
  if (min !== 0) min -= extra;
  max += extra;
  const x = (i) =>
      L +
      (width - L - R) * (labels.length === 1 ? 0.5 : i / (labels.length - 1)),
    y = (v) => T + ((h - T - B) * (max - v)) / (max - min),
    digits = Math.min(6, Math.max(0, 1 - Math.floor(Math.log10(max - min))));
  let svg = "",
    legend = "";
  for (let j = 0; j <= 4; j++) {
    let tick = min + ((max - min) * j) / 4;
    svg +=
      '<path stroke="#dde6e9" d="M' +
      L +
      " " +
      y(tick) +
      " H" +
      (width - R) +
      '"/><text x="' +
      (L - 7) +
      '" y="' +
      (y(tick) + 4) +
      '" text-anchor="end">' +
      fixed(tick, digits) +
      "</text>";
  }
  const stride = Math.max(
    1,
    Math.ceil(((labels.length - 1) * 49) / (width - L - R)),
  );
  labels.forEach((l, i) => {
    if (
      i === labels.length - 1 ||
      (i % stride === 0 && labels.length - 1 - i >= stride)
    )
      svg +=
        '<text x="' +
        x(i) +
        '" y="' +
        (h - 9) +
        '" text-anchor="' +
        (i === labels.length - 1 ? "end" : "middle") +
        '">' +
        l +
        "</text>";
  });
  series.forEach(([title, data], j) => {
    legend +=
      '<span class="leg"><i style="--c:' +
      colors[j] +
      ";border-top-style:" +
      (dash[j] ? "dashed" : "solid") +
      '"></i>' +
      title +
      "</span>";
    let d = "",
      marks = "";
    data.forEach((v, i) => {
      if (Number.isFinite(v)) {
        d +=
          (i === 0 || !Number.isFinite(data[i - 1]) ? "M" : "L") +
          x(i) +
          " " +
          y(v) +
          " ";
        if (labels.length < 25)
          marks +=
            j % 2
              ? '<circle cx="' + x(i) + '" cy="' + y(v) + '" r="3"/>'
              : '<rect x="' +
                (x(i) - 3) +
                '" y="' +
                (y(v) - 3) +
                '" width="6" height="6"/>';
      }
    });
    svg +=
      '<g fill="' +
      colors[j] +
      '"><path stroke="' +
      colors[j] +
      '" stroke-width="2.3" fill="none" stroke-dasharray="' +
      dash[j] +
      '" d="' +
      d +
      '"/>' +
      marks +
      "</g>";
  });
  box.innerHTML =
    '<div class="legend">' +
    legend +
    '</div><svg viewBox="0 0 ' +
    width +
    " " +
    h +
    '" role="slider" aria-label="' +
    series.map((s) => s[0]).join(" versus ") +
    ', use arrow keys" tabindex="0" aria-valuemin="1" aria-valuemax="' +
    labels.length +
    '">' +
    svg +
    '<path class="cursor" stroke="#374d56" stroke-dasharray="2 3"/></svg><div class="readout"></div>';
  const plot = box.querySelector("svg");
  let index = 0;
  function show(i) {
    index = Math.max(0, Math.min(labels.length - 1, i));
    const msg =
      labels[index] +
      "  ·  " +
      series
        .map(([n, data]) => n + " " + fixed(data[index], Math.max(3, digits)))
        .join("  ·  ");
    plot
      .querySelector(".cursor")
      .setAttribute("d", "M" + x(index) + " " + T + " V" + (h - B));
    plot.setAttribute("aria-valuenow", index + 1);
    plot.setAttribute("aria-valuetext", msg);
    box.querySelector(".readout").textContent = msg;
  }
  show(start);
  plot.onpointermove = plot.onpointerdown = (e) => {
    let b = plot.getBoundingClientRect();
    show(
      Math.round(
        ((((e.clientX - b.left) * width) / b.width - L) * (labels.length - 1)) /
          (width - L - R),
      ),
    );
  };
  plot.onkeydown = (e) => {
    let i = {
      ArrowRight: index + 1,
      ArrowUp: index + 1,
      ArrowLeft: index - 1,
      ArrowDown: index - 1,
      Home: 0,
      End: labels.length - 1,
    }[e.key];
    if (i != null) {
      e.preventDefault();
      show(i);
    }
  };
}
function boundary() {
  const n = +val("count"),
    rows = D.spacing
      .filter(
        (r) =>
          r.basin === val("site") &&
          r.arm === val("law") &&
          r.mode === val("hydro"),
      )
      .sort((a, b) => a.n - b.n);
  const i = rows.findIndex((r) => r.n === n),
    base = rows[0],
    end = rows.at(-1),
    sel = rows[i];
  const cuts = (count, start, stroke) =>
    Array.from(
      { length: count + 1 },
      (_, i) =>
        '<path d="M' +
        (24 + (652 * i) / count) +
        " " +
        start +
        'v32" stroke="' +
        stroke +
        '" stroke-width="1.6"/>',
    ).join("");
  html(
    "profile",
    '<svg viewBox="0 0 700 156" role="img" aria-label="' +
      n +
      ' management elements above forty fixed soil cells"><text x="24" y="16">Management · ' +
      n +
      " × " +
      fixed(80 / n, 1) +
      ' m</text><rect x="24" y="23" width="652" height="32" fill="#ffead2"/>' +
      cuts(n, 23, old) +
      '<text x="24" y="81">Soil · 40 × 2 m</text><rect x="24" y="88" width="652" height="32" fill="#c4e6db"/>' +
      cuts(40, 88, green) +
      '<text x="24" y="142">Crest</text><path d="M70 138H620l-9 -5m9 5l-9 5" fill="none" stroke="#617980"/><text x="674" y="142" text-anchor="end">Toe</text></svg>',
  );
  cards("mstats", [
    ["Column length", fixed(80 / n, 1) + " m", "OFE-based grid"],
    ...["et", "lateral", "delivery"].map((k, j) => [
      ["ET", "Lateral export", "Delivery"][j],
      sign(sel[k] - base[k]),
      "mm/year vs one OFE",
    ]),
  ]);
  for (const [key, id] of [
    ["et", "etplot"],
    ["lateral", "sideplot"],
  ])
    chart(
      id,
      values(rows, "n"),
      [
        ["OFE-based grid", values(rows, key)],
        ["Fixed 2 m", rows.map(() => end[key])],
      ],
      i,
    );
  table(
    "original",
    ["Original Cedar", "OFEs", "ET", "Surface", "Lateral", "Delivery"],
    D.uniform.map((r) => [
      r.arm === "top" ? "Upper 200 mm" : "Same depth",
      r.n,
      ...["et", "surface", "lateral", "delivery"].map((k) => fixed(r[k])),
    ]),
  );
}
function et() {
  let basin = val("es"),
    k = val("ef"),
    pair = [1, 40].map((n) =>
      D.season.filter((r) => r.basin === basin && r.n === n),
    ),
    rows = D.gradient.filter((r) => r.basin === basin);
  chart(
    "season",
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" "),
    pair.map((s, j) => [j ? "40 cells" : "1 cell", values(s, k)]),
    7,
    true,
  );
  chart(
    "gradient",
    values(rows, "band_m"),
    [
      ["Demand", values(rows, "demand_mm")],
      ["Uptake", values(rows, "uptake_mm")],
    ],
    0,
  );
  cards(
    "estats",
    ["et", "uptake", "lateral", "delivery"].map((key, i) => [
      ["ET", "Root uptake", "Lateral export", "Delivery"][i],
      sign(sum(values(pair[1], key)) - sum(values(pair[0], key))),
      "mm/year · 40 minus 1",
    ]),
  );
  $("etnote").textContent =
    "The upper 20 m took up " +
    fixed(rows.at(-1).uptake_mm - rows[0].uptake_mm) +
    " mm less than the bottom 20 m during summer.";
  table(
    "kcb",
    ["Kcb", "Annual ET", "Summer uptake", "Annual delivery"],
    D.kcb
      .filter((r) => r.basin === basin)
      .map((r) => [
        r.kcb,
        fixed(r.annual_et),
        fixed(r.jas_uptake),
        fixed(r.annual_delivery),
      ]),
  );
}
function soil() {
  let d = +val("depth"),
    printed = Math.ceil(Math.max(210, d) / 200) * 200,
    active = Math.min(1800, printed + 200);
  html(
    "depths",
    [
      ["Survey", d],
      ["V7778 bottom", printed],
      ["Forest bottom", active],
    ]
      .map(
        ([label, v], i) =>
          '<div style="margin:10px 0">' +
          label +
          " · <b>" +
          v +
          ' mm</b><div style="height:15px;background:#e4edef"><div style="width:' +
          v / 18 +
          "%;height:100%;background:" +
          colors[[1, 0, 3][i]] +
          '"></div></div></div>',
      )
      .join(""),
  );
  $("depthNote").textContent =
    "The modeled profile gains " +
    (active - d) +
    " mm of soil. Water capacity also depends on the last horizon’s properties.";
  const labs = {
    active: "Both extensions",
    listed: "Listed depth",
    partial: "Partial bottom",
    water: "Retention trial",
    pores: "Pore trial",
  };
  table(
    "capacity",
    ["Soil", "Depth", "Upper limit", "FC"],
    D.storage
      .filter((r) => r.basin === val("soilSite"))
      .map((r) => [
        labs[r.arm],
        fixed(r.depth, 0),
        fixed(r.cap, 0),
        fixed(r.fc, 0),
      ]),
    2,
  );
}
function threshold() {
  const s = +val("sat"),
    wet = +val("wet"),
    power = (v) => 32.4 * Math.max(0.002, (v / 100) ** 5.697),
    effective = (v) => (v >= 95 || wet >= 95 ? 32.4 : power(v));
  cards("kstats", [
    ["Donor", s.toFixed(1) + "%", "of upper limit"],
    ["Receiver", wet.toFixed(3) + "%", "after lower update"],
    ["Power alone", fixed(power(s), 3), "mm/h"],
    ["Both switches", fixed(effective(s), 3), "mm/h"],
  ]);
  let ticks = Array.from({ length: 201 }, (_, i) => i / 2);
  chart(
    "kplot",
    ticks,
    [
      ["Inherited", ticks.map(effective)],
      ["Power only", ticks.map(power)],
    ],
    Math.round(2 * s),
    true,
  );
  chart(
    "jump",
    values(D.switches, "rate"),
    [
      ["Both", values(D.switches, "both")],
      ["Power only", values(D.switches, "power")],
      ["Donor", values(D.switches, "donor")],
      ["Receiver", values(D.switches, "receiver")],
    ],
    5,
  );
}
function ledger() {
  const w = +val("opening"),
    q = +val("supply"),
    s = +val("grade") / 100,
    dt = 1 / +val("steps"),
    kv = 32.4 / 30,
    kh = (221.94 * 0.2 * s) / Math.hypot(1, s) / 30,
    k = kv + kh;
  const series = Array.from({ length: 25 }, (_, i) => {
    let t = (i * dt) / 24,
      a = w >= 0 ? t : q ? Math.max(0, t + w / q) : 0;
    let end =
      a === 0
        ? w + q * t
        : Math.max(0, w) * Math.exp(-k * a) - (q * Math.expm1(-k * a)) / k;
    let loss = Math.max(0, w + q * t - end);
    return { t: fixed(t * 60, 2), end, v: (loss * kv) / k, h: (loss * kh) / k };
  });
  const e = series.at(-1);
  $("lawNote").textContent =
    `Step duration ${dt * 60} min · supply ${q} mm/h · grade ${Math.round(s * 100)}% · all amounts below in mm`;
  $("stepRates").textContent =
    `Current example at ${Math.round(s * 100)}% grade · kᵥ = ${fixed(kv, 3)}/h · kₕ = ${fixed(kh, 3)}/h`;
  const drainage = e.v + e.h;
  $("stepResult").textContent = drainage > 0
    ? `Of the ${fixed(drainage, 4)} mm that drained, ${fixed(100 * e.v / drainage, 1)}% went down and ${fixed(100 * e.h / drainage, 1)}% went downslope.`
    : "The water in this cell never exceeded field capacity during the step. Neither path carried water.";
  cards("ledger", [
    ["Start", fixed(w, 4), "relative to field capacity"],
    ["+ Supply", fixed(q * dt, 4), "water added"],
    ["− Percolation", fixed(e.v, 4), "down"],
    ["− Lateral flow", fixed(e.h, 4), "downslope"],
    ["= End", fixed(e.end, 4), "relative to field capacity"],
  ]);
  chart(
    "lossPlot",
    values(series, "t"),
    [
      ["Down", values(series, "v")],
      ["Lateral", values(series, "h")],
      ["Water relative to field capacity", values(series, "end")],
    ],
    24,
    true,
  );
}
$("resetStep").addEventListener("click", () => {
  for (const id of ["opening", "supply", "grade"]) {
    $(id).value = $(id).defaultValue;
  }
  $("steps").value = $("steps").querySelector("[selected]").value;
  ledger();
});
function equilibrium() {
  table(
    "steady",
    ["Method", "Opening mm", "Closing mm", "Change mm"],
    D.wave
      .filter((r) => r.test === "steady" && r.case === val("equilibrium"))
      .map((r) => [
        {
          Raw: "Raw moisture",
          Flux: "Discharge",
          Cascade: "Cascade",
          Balanced: "Extra storage bound",
        }[r.method],
        fixed(r.scale, 4),
        fixed(r.diagnostic, 4),
        sign(r.diagnostic - r.scale, 4),
      ]),
    2,
  );
}
function resolution() {
  const b = val("gs"),
    a = val("axis"),
    date = b === "cedar" ? "1999-11-25" : "1997-01-01";
  const [filter, key, note] = {
    soil: [
      (r) => r.target === 0.5 && r.steps === 8,
      "soil_m",
      "Surface 0.5 m · 8 intervals/h · soil length in m",
    ],
    time: [
      (r) => r.target === 0.5 && r.soil_m === 0.5,
      "steps",
      "Surface 0.5 m · soil 0.5 m · intervals/h",
    ],
    surface: [
      (r) => r.steps === 8 && r.soil_m === 2,
      "target",
      "Soil 2 m · 8 intervals/h · surface target in m",
    ],
  }[a];
  const rows = D.clock
    .filter((r) => r.basin === b && filter(r))
    .map((r) => ({
      ...r,
      storm: D.storm.find((s) => s.date === date && s.run === r.run),
    }))
    .sort((a, b) => a[key] - b[key]);
  $("held").textContent = note;
  const i = rows.findIndex(
    (r) => r[key] === { soil: 1, time: 8, surface: 0.5 }[a],
  );
  chart(
    "refine",
    values(rows, key),
    [["Integrated D5", rows.map((r) => r.storm.surface)]],
    i,
  );
  chart(
    "cost",
    values(rows, key),
    [["CPU seconds", values(rows, "cpu_s")]],
    i,
    true,
  );
  table(
    "resolution",
    [
      "Soil m",
      "Surface m",
      "Steps/h",
      "Opening mm",
      "Surface mm",
      "Peak mm/h",
      "Annual ET mm",
      "CPU s",
    ],
    rows.map((r) => [
      r.soil_m,
      r.target,
      r.steps,
      fixed(r.storm.opening),
      fixed(r.storm.surface, 4),
      fixed(r.storm.surface_peak, 3),
      fixed(r.et, 3),
      fixed(r.cpu_s, 0),
    ]),
    i,
  );
  table(
    "uncertainty",
    [
      "Annual difference · mm",
      "Mean",
      "Mean absolute",
      "P95 absolute",
      "Max absolute",
    ],
    D.errors
      .filter((r) => r.basin === b && r.quantity !== "relative_pct")
      .map((r) => [
        r.quantity,
        sign(r.signed_mean, 3),
        fixed(r.mean_abs, 3),
        fixed(r.p95_abs, 3),
        fixed(r.maximum, 3),
      ]),
  );
}
const labels = {
  surface: "Surface runoff",
  lateral: "Lateral export",
  base: "Groundwater discharge",
  delivery: "Total delivery",
  basal: "Basal leakage",
  et: "Total ET",
  jas_et: "Summer ET",
  sept_stock: "September stock",
};
// Blackwood 581 has five equal-area OFEs with the same four depth intervals.
// Each row reports vertical transfers at its lower contact, in local mm.
function flowSection() {
  const arm = val("sectionModel");
  const d6 = arm === "candidate";
  const event = (r) =>
    r.basin === "blackwood" && r.hill === 581 && r.date === "1997-01-01";
  D.sectionRows = D.selected.filter(event);
  const rows = D.sectionRows.filter((r) => r.arm === arm);
  const columns = uniq(values(rows, "cell"))
    .sort((a, b) => a - b)
    .map((i) => rows.filter((r) => r.cell === i).sort((a, b) => a.top - b.top));
  const name = d6 ? "D6" : "Inherited";
  const lateral = d6 ? "#00745d" : "#aa4808",
    down = "#3459aa",
    up = "#85376d";
  const ink = "#172f39",
    muted = "#49636b";
  const x = (i) => 148 + 176 * i,
    y = (j) => 145 + 84 * j;
  const total = (col, key) => sum(values(col, key));
  const toe =
    (total(columns.at(-1), "lateral") * columns.at(-1)[0].area) /
    sum(columns.map((c) => c[0].area));
  const story = d6
    ? "In OFE 2, 21.08 mm percolated through 200 mm. In OFE 3, water crossed that depth in the opposite direction. The 200–400 mm cell received 32.16 mm from upslope and 2.83 mm from below. It sent 24.66 mm downslope and 10.33 mm upward."
    : "All five OFEs drew lateral water from the top 100 mm. The next OFE split the incoming water equally between its top two cells. Across 400 mm in OFE 3, 2,149.53 mm went down and 2,149.29 mm came back up. The net downward transfer was only 0.24 mm.";
  $("sectionNote").textContent = story;
  table(
    "sectionLedger",
    [
      "OFE",
      "Depth · mm",
      "Lateral in",
      "Lateral out",
      "Down",
      "Up",
      "Net down",
      "Basal",
    ],
    columns
      .flat()
      .map((r) => [
        r.cell,
        r.top + "–" + r.bottom,
        fixed(r.received),
        fixed(r.lateral),
        fixed(r.down),
        fixed(r.up),
        sign(r.down - r.up),
        fixed(r.basal),
      ]),
  );
  const text = (
    px,
    py,
    label,
    color = ink,
    size = 14,
    weight = 600,
    anchor = "middle",
  ) =>
    `<text x="${px}" y="${py}" text-anchor="${anchor}" style="fill:${color};font:${weight} ${size}px system-ui,sans-serif;font-variant-numeric:tabular-nums">${label}</text>`;
  // Thickness varies with the square root of depth on one scale for both arms.
  function line(x1, y1, x2, y2, amount, color, head = true) {
    if (!amount) return "";
    const w = 1 + 1.35 * Math.sqrt(amount);
    const a = (Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI;
    const length = Math.hypot(y2 - y1, x2 - x1);
    const tip = head ? 7 + w * 0.65 : 0;
    return `<g transform="translate(${x1} ${y1}) rotate(${a})">
      <path d="M0 0 H${length - tip + 0.25}" stroke="${color}" stroke-width="${w}"/>
      ${head ? `<path d="M${length} 0 l-${tip} -${tip * 0.72} v${tip * 1.44} Z" fill="${color}"/>` : ""}
    </g>`;
  }
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 506" width="1040" height="506" role="img" aria-labelledby="fluxTitle fluxDescription">
    <title id="fluxTitle">Blackwood 581 · ${name} drainage · 1 January 1997</title>
    <desc id="fluxDescription">Five equal-area OFEs from divide to toe. Transfers in millimetres over each OFE. ${story} Lateral export over the whole hill was ${fixed(toe)} mm.</desc>
    <rect width="1040" height="506" fill="white"/>`;
  svg += text(
    8,
    20,
    "Blackwood 581  ·  1 Jan 1997  ·  " + name,
    ink,
    16,
    700,
    "start",
  );
  svg +=
    text(445, 20, "→ Lateral", lateral) +
    text(600, 20, "↓ Net percolation", down) +
    text(788, 20, "↑ Net redistribution", up) +
    text(1025, 20, "mm / OFE", muted, 13, 600, "end");
  svg +=
    text(8, 53, "Depth", muted, 13, 600, "start") +
    text(8, 71, "(mm)", muted, 13, 500, "start");
  svg +=
    text(990, 53, "Toe", ink, 15, 700) +
    text(990, 74, "export", muted, 13, 500);
  columns[0].forEach((r, j) => {
    svg += `<rect x="0" y="${y(j) - 42}" width="1040" height="84" fill="${["#f4f8f9", "#ebf2f4", "#e2ecef", "#d9e6ea"][j]}"/>`;
    svg += text(8, y(j) + 5, r.top + "–" + r.bottom, muted, 13, 600, "start");
  });
  columns.forEach((col, i) => {
    const px = x(i);
    svg += text(px, 53, "OFE " + col[0].cell, ink, 15, 700);
    svg += text(
      px,
      73,
      "Intake  " + fixed(total(col, "intake")),
      muted,
      13,
      500,
    );
    const ret = total(col, "returned");
    svg += text(
      px,
      91,
      "Return  " + fixed(ret),
      ret ? up : muted,
      13,
      ret ? 700 : 500,
    );
    if (i < columns.length - 1)
      svg += `<path d="M${px + 88} 38 V439" stroke="#a8bfc6" stroke-dasharray="3 4"/>`;
    col.forEach((r, j) => {
      const py = y(j);
      const net = r.down - r.up,
        amount = r.lateral;
      svg += `<circle cx="${px}" cy="${py}" r="6" fill="white" stroke="#385765" stroke-width="2"/>`;
      if (amount) {
        const split = !d6 && i < columns.length - 1;
        const end = i === columns.length - 1 ? 995 : x(i + 1) - 10;
        if (split) {
          svg += line(px + 10, py, px + 88, py, amount, lateral, false);
          for (const k of [0, 1]) {
            svg += line(
              px + 88,
              py,
              end,
              y(k),
              columns[i + 1][k].received,
              lateral,
            );
          }
        } else svg += line(px + 10, py, end, py, amount, lateral);
        svg += text(
          px + (split ? 49 : (end - px) / 2 + 4),
          py - 13,
          fixed(amount),
          lateral,
          14,
          700,
        );
      }
      if (net) {
        const color = net > 0 ? down : up;
        const low = py + 10,
          high = y(j + 1) - 10;
        svg += line(
          px,
          net > 0 ? low : high,
          px,
          net > 0 ? high : low,
          Math.abs(net),
          color,
        );
        svg += text(
          px + 11,
          py + 47,
          fixed(Math.abs(net)),
          color,
          14,
          700,
          "start",
        );
      }
      if (r.basal) {
        svg += line(px, py + 10, px, 449, r.basal, muted);
        svg += text(px, 466, "Basal  " + fixed(r.basal), muted, 13, 600);
      }
    });
  });
  svg += text(
    8,
    495,
    "Net vertical transfers  ·  Schematic depths  ·  59.64 m per OFE",
    muted,
    13,
    500,
    "start",
  );
  svg += text(
    1025,
    495,
    "Lateral export over the whole hill   " + fixed(toe) + " mm",
    lateral,
    14,
    700,
    "end",
  );
  html("sectionFigure", svg + "</svg>");
}
$("saveSection").onclick = () => {
  const source = new XMLSerializer().serializeToString(
    $("sectionFigure").querySelector("svg"),
  );
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([source], { type: "image/svg+xml" }),
  );
  link.download = "blackwood-581-1997-01-01-" + val("sectionModel") + ".svg";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
function flood() {
  const hill = Number(val("floodHill"));
  const pair = (rows) =>
    ["legacy", "candidate"].map((arm) =>
      rows.filter((r) => r.hill === hill && r.arm === arm),
    );
  const [[old], [next]] = pair(D.floodEvents);
  const [a, b] = pair(D.floodHours);
  const [before, after] = pair(D.floodContacts);
  const effect = D.floodEffects.find(
    (r) => r.hill === hill && r.metric === "surface",
  );
  const deep = hill === 101;
  $("stormStory").textContent = deep
    ? "The 970 mm profile began the day 11.62 mm drier under D6. All of that extra space was in the upper 400 mm. In hour 7, D6 accepted 15.96 mm while the inherited soil accepted 5.81 mm. By the peak in hour 10 the two intake rates were close again."
    : "The 380 mm profile filled early. In hours 6–10 lateral drainage freed about 5.64 mm each hour under D6, compared with 5.94 mm under inherited drainage. Less water entered the soil. Extra surface runoff almost cancelled the drop in lateral export.";
  cards("stormTotals", [
    ["Surface runoff", sign(effect.change) + " mm", "D6 minus inherited"],
    ["Starting soil water", sign(effect.liquid) + " mm", "effect on runoff"],
    ["Other differences", sign(effect.other) + " mm", "effect on runoff"],
    [
      "Total delivery",
      sign(next.delivery - old.delivery) + " mm",
      "all paths at the toe",
    ],
  ]);
  for (const [id, key] of [
    ["intakePlot", "intake"],
    ["directPlot", "direct"],
  ]) {
    chart(
      id,
      values(a, "hour"),
      [
        ["Inherited · mm/h", values(a, key)],
        ["D6 · mm/h", values(b, key)],
      ],
      deep ? 6 : 1,
      true,
      30,
    );
  }
  table(
    "stormBudget",
    ["1 January", "Inherited", "D6", "Change"],
    [
      ["net", "Net supply · mm"],
      ["intake", "Infiltration · mm"],
      ["surface", "Surface runoff · mm"],
      ["lateral", "Lateral export · mm"],
      ["delivery", "Total delivery · mm"],
      ["peak", "Hourly peak · mm/h"],
      ["peak5", "Five-minute direct peak · mm/h"],
    ].map(([key, title]) => [
      title,
      fixed(old[key]),
      fixed(next[key]),
      sign(next[key] - old[key]),
    ]),
    2,
  );
  table(
    "stormDepth",
    [
      "Layer · mm",
      "Inherited lateral",
      "D6 lateral",
      "Inherited down",
      "D6 down",
      "Inherited up",
      "D6 up",
    ],
    before.map((r) => {
      const s = after.find((x) => x.top === r.top && x.bottom === r.bottom);
      return [
        r.top + "–" + r.bottom,
        ...["lateral", "down", "up"].flatMap((k) => [fixed(r[k]), fixed(s[k])]),
      ];
    }),
  );
  $("depthStory").textContent = deep
    ? "At 600 mm depth, inherited drainage sent 2,419.20 mm down and 2,419.18 mm back up. Repeated redistribution left just 0.019 mm net downward. D6 moved 6.33 mm down with no upward return at that contact."
    : "The deepest layer generated 67.58 mm of inherited lateral demand but supplied none of the water. Under D6 that layer supplied 67.58 mm, replenished from above. The upper 100 mm supplied 17.19 mm instead of 97.93 mm.";
}
function timings() {
  table(
    "costTable",
    [
      "Distributed histories",
      "Hills",
      "Original D6 · s",
      "Compact D6 · s",
      "Time saved",
      "Peak memory · MiB, original → compact",
    ],
    [
      ["all", "All hills"],
      ["single", "Single OFE"],
      ["multi", "Multiple OFEs"],
      ["cedar", "Cedar"],
      ["blackwood", "Blackwood"],
    ].map(([group, title]) => {
      const [a, b] = ["base", "fast"].map((arm) =>
        D.timings.find((r) => r.group === group && r.arm === arm),
      );
      return [
        title,
        a.hills,
        fixed(a.wall_sum_s),
        fixed(b.wall_sum_s),
        fixed(100 * (1 - b.wall_relative), 1) + "%",
        [a, b].map((r) => fixed(r.rss_max_kib / 1024, 1)).join(" → "),
      ];
    }),
    0,
  );
}
function field() {
  const b = val("fs"),
    m = val("fm"),
    k = val("ff"),
    rows = ["legacy", "candidate"].map((a) =>
      D.years.filter((r) => r.basin === b && r.mode === m && r.arm === a),
    );
  chart("fieldplot", values(rows[0], "year"), [
    ["Inherited · mm", values(rows[0], k)],
    ["D6 · mm", values(rows[1], k)],
  ]);
  const pairs = keys(labels);
  table(
    "annual",
    ["Sample means · mm", "Inherited", "D6", "D6 − inherited"],
    pairs.map(([f, label]) => {
      const [x, y] = rows.map((r) => avg(values(r, f)));
      return [label, fixed(x, 3), fixed(y, 3), sign(y - x, 3)];
    }),
    pairs.findIndex((r) => r[0] === k),
  );
  $("modelNote").textContent =
    "Area-weighted calendar years. Summer spans July to September. Stocks are snapshots. " +
    (m === "D"
      ? "Distributed hydrology · synchronized soil steps."
      : "Standard hydrology · sequential cascade with single-precision exchanges.");
}
const trials = {
  halfequal: "Equality · ½ m · 8/h",
  equal: "Equality · 1 m · 8/h",
  flux: "Discharge · 1 m · 8/h",
  clock: "Discharge · 1 m · 16/h",
  half: "Discharge · ½ m · 8/h",
  halfclock: "Discharge · ½ m · 16/h",
  strip: "¼ m surface · 1 m soil · 16/h",
  halfstrip: "¼ m surface · ½ m soil · 16/h",
  quarter: "¼ m surface · ¼ m soil · 16/h",
  redundant: "Collinear knots",
  repeat: "Repeat",
};
const locationKey = (r) => r.basin + " " + r.hill;
function tests() {
  const which = val("testHill"),
    k = val("testField"),
    rows = D.faceMeans.filter((r) => locationKey(r) === which),
    q = D.faceAnnual.filter((r) => locationKey(r) === which);
  const order = ["equal", "flux", "half", "halfequal"];
  let lines = order.map((a) => q.filter((r) => r.trial === a));
  chart(
    "testSeries",
    values(lines[0], "year"),
    lines.map((l, i) => [
      [
        "Equality · 1 m",
        "Discharge · 1 m",
        "Discharge · ½ m",
        "Equality · ½ m",
      ][i],
      values(l, k),
    ]),
    0,
  );
  table(
    "testMeans",
    [
      "Mean annual · mm",
      "Surface",
      "Lateral",
      "Groundwater",
      "Delivery",
      "ET",
      "Peak mm/h",
    ],
    rows.map((r) => [
      trials[r.trial],
      ...["surface", "lateral", "base", "delivery", "et", "peak"].map((x) =>
        fixed(r[x], 3),
      ),
    ]),
    1,
  );
  const diff = D.changes.find(
    (r) => locationKey(r) === which && r.field === k && r.trial === "equal",
  );
  const unit = k === "peak" ? " mm/h" : " mm";
  $("worst").textContent =
    "The table averages annual totals and each year’s maximum hourly surface export. " +
    (diff.first
      ? "Largest daily difference from the equality trial across the complete history occurred on " +
        diff.worst +
        ". Discharge reconstruction gave " +
        fixed(diff.flux, 4) +
        unit +
        " and equality gave " +
        fixed(diff.other, 4) +
        unit +
        "."
      : "The two 1 m trials have identical daily values for this quantity.");
  const date = which.startsWith("cedar") ? "1999-11-25" : "1997-01-01";
  const event = D.faceEvents.filter(
    (r) => locationKey(r) === which && r.start === date && r.days === 1,
  );
  table(
    "testEvent",
    [
      date + " · mm",
      "Prior soil water",
      "Surface",
      "Lateral",
      "Peak mm/h",
      "Peak hour",
    ],
    event.map((r) => [
      trials[r.trial],
      ...["opening", "surface", "lateral", "peak"].map((x) => fixed(r[x], 3)),
      r.hour || "—",
    ]),
    1,
  );
  const increments = D.refinement.filter(
    (r) => locationKey(r) === which && r.field === k,
  );
  table(
    "increments",
    [
      $("testField").selectedOptions[0].textContent +
        (k === "peak" ? "" : " · mm"),
      "Mean annual Δ",
      "Mean |daily Δ|",
      "Largest |Δ| date",
      "Coarse",
      "Fine",
      "Signed Δ",
    ],
    increments.map((r) => [
      trials[r.coarse] + " → " + (r.fine === "quarter" ? "¼ m" : "½ m"),
      sign(r.annual_delta, 4),
      fixed(r.daily_abs, 5),
      r.worst || "—",
      fixed(r.value_coarse, 4),
      fixed(r.value_fine, 4),
      sign(r.gap, 4),
    ]),
    1,
  );
  const d = D.faceMeans.filter((r) => r.hill === 61);
  $("limits").textContent =
    "Blackwood 61 is a separate start-up check. In 1980 the continuous correction changed annual surface export by " +
    sign(d[1].surface - d[0].surface) +
    " mm and lateral export by " +
    sign(d[1].lateral - d[0].lateral) +
    " mm. Its long runs stopped at the sediment check. This hill is excluded from the multidecade comparison.";
}
const measures = {
  down: "Downward percolation",
  up: "Upward redistribution",
  net: "Net downward",
  lateral: "Actual lateral withdrawal",
  received: "Lateral received",
  request: "Requested lateral",
  basal: "Basal leakage",
  returned: "Surface return",
  opening: "Opening liquid",
  closing: "Closing liquid",
  root: "Root extraction",
  soil_evap: "Soil evaporation",
  intake: "Intake",
};
function layers() {
  const source = val("study") === "source",
    sp = source ? D.selected : D.faceSpace,
    hr = source ? D.timeline : D.faceTime;
  const names = source ? ["Inherited", "D6"] : ["Equality", "Discharge"],
    arms = source ? ["legacy", "candidate"] : ["equal", "flux"];
  const group = (r) => (source ? r.arm : r.grid);
  const locs = uniq(sp.map(locationKey));
  const prior = val("hill");
  options(
    "hill",
    locs.map((t) => [t, t[0].toUpperCase() + t.slice(1)]),
  );
  if (!prior) $("hill").value = "blackwood 581";
  const hill = val("hill"),
    subset = sp.filter((r) => locationKey(r) === hill);
  const days = uniq(values(subset, "date")).sort(),
    priorDate = val("day");
  options(
    "day",
    days.map((t) => [t, t]),
  );
  if (!days.includes(priorDate)) $("day").value = days.at(-1);
  const day = val("day"),
    all = subset.filter((r) => r.date === day),
    profile = hr.filter((r) => locationKey(r) === hill && r.date === day);
  const depth = (r) => r.top + "–" + r.bottom;
  const before = val("layer"),
    depths = uniq(profile.map(depth));
  options(
    "layer",
    depths.map((t) => [t, t]),
  );
  if (!before && depths.includes("200–400")) $("layer").value = "200–400";
  const layer = val("layer"),
    selected = all.filter((r) => depth(r) === layer),
    pos = uniq(values(selected, "cell")).sort((a, b) => a - b);
  options(
    "position",
    pos.map((i) => [i, "Column " + i]),
  );
  const rows = arms.map((a) =>
    profile.filter((r) => group(r) === a && depth(r) === layer),
  );
  const byCell = arms.map((a) =>
    selected.filter((r) => group(r) === a).sort((r, s) => r.cell - s.cell),
  );
  const k = val("quantity"),
    read = (r) => (k === "net" ? r.down - r.up : r[k]);
  const col = +val("position");
  D.hourlyView = profile;
  D.spatialView = all;
  const headings = [
    "Hill basis · mm",
    "Opening",
    "Down",
    "Up",
    "Net ↓",
    "Lateral out",
    "Lateral in",
    "Toe",
    "Basal",
    "Closing",
  ];
  table(
    "budgets",
    headings,
    rows.map((series, i) => {
      let total = (k) => sum(values(series, k));
      return [
        names[i],
        ...[
          series[0].opening,
          total("down"),
          total("up"),
          total("down") - total("up"),
          total("lateral"),
          total("received"),
          total("toe"),
          total("basal"),
          series.at(-1).closing,
        ].map((v) => fixed(v, 3)),
      ];
    }),
  );
  $("hourTitle").textContent = measures[k] + " · mm by hour";
  $("localTitle").textContent = measures[k] + " · mm by column";
  chart(
    "hours",
    values(rows[0], "hour"),
    rows.map((r, i) => [names[i], r.map(read)]),
    0,
    true,
  );
  chart(
    "local",
    pos,
    byCell.map((r, i) => [names[i], r.map(read)]),
    pos.indexOf(col),
    true,
  );
  table(
    "localBudget",
    [
      "Local mm",
      "Intake",
      "Received",
      "Requested",
      "Withdrawn",
      "Down",
      "Up",
      "Return",
      "Roots",
      "Soil evap.",
      "95% hours",
    ],
    byCell.map((series, i) => {
      const r = series.find((v) => v.cell === col);
      return [
        names[i],
        ...[
          "intake",
          "received",
          "request",
          "lateral",
          "down",
          "up",
          "returned",
          "root",
          "soil_evap",
        ].map((k) => fixed(r[k], 3)),
        source && i === 0 ? r.switches : "—",
      ];
    }),
  );
  const checks = (source ? D.closure : D.faceClosure).filter(
    (r) => locationKey(r) === hill,
  );
  $("layerAudit").textContent =
    "Largest absolute layer residual, all traced dates · " +
    checks
      .map(
        (r) =>
          names[arms.indexOf(group(r))] +
          " " +
          r.worst_m.toExponential(2) +
          " m",
      )
      .join(" · ") +
    ". Column numbers run from crest to toe. Depth coverage " +
    pos.length +
    " of " +
    checks[0].columns +
    " columns.";
}
function diagnostic() {
  const how = val("exchange"),
    span = +val("span"),
    names = ["1 m", "½ m"];
  const ids =
    how === "flat" ? ["flux", "half_flat"] : ["flux" + how, "half" + how];
  const lines = (key, field) =>
    ids.map((id, i) => [
      names[i],
      values(
        D[key].filter((r) => r.trial === id),
        field,
      ).slice(0, key === "positionData" ? 26 : span),
    ]);
  chart(
    "stormHours",
    Array.from({ length: span }, (_, i) => i + 1),
    lines("hydrograph", "rate"),
    span === 24 ? 9 : 28,
    true,
  );
  chart(
    "toeChart",
    Array.from({ length: 26 }, (_, i) => i + 1),
    lines("positionData", "returned"),
    22,
    true,
  );
  table(
    "crossTotals",
    [
      "Grid",
      "Opening change · mm",
      "Jan 1 · mm",
      "Jan 1 peak · mm/h",
      "Week · mm",
      "Week peak · mm/h",
    ],
    ids.map((id, i) => {
      const r = D.exchangeRuns.find((row) => row.trial === id);
      return [
        names[i],
        ...[
          "delta_liquid_mm",
          "surface",
          "peak",
          "week_surface",
          "week_peak",
        ].map((key) => fixed(r[key], 3)),
      ];
    }),
  );
  table(
    "factors",
    ["Fine − coarse", "Liquid", "Grid", "Detail", "Total"],
    D.effects
      .slice(0, 4)
      .map((r, i) => [
        ["Jan 1 · mm", "Peak · mm/h", "Week · mm", "Peak · mm/h"][i],
        ...[
          "inherited",
          "grid_and_other_state",
          "subcell_detail",
          "fine_minus_coarse",
        ].map((k) => sign(r[k], 3)),
      ]),
  );
  table(
    "finer",
    [
      "Soil spacing",
      "Jan 1 · mm",
      "Jan 1 peak · mm/h",
      "Week · mm",
      "Week peak · mm/h",
    ],
    D.diagnosticGrids
      .filter((r) => r.days === 1)
      .map((r, i) => {
        const e = D.diagnosticGrids.find(
          (x) => x.trial === r.trial && x.days === 7,
        );
        return [
          ["1 m", "½ m", "¼ m"][i],
          ...[r.surface, r.peak, e.surface, e.peak].map((t) => fixed(t, 3)),
        ];
      }),
  );
  const hill = +val("shortHill"),
    groups = ["strip", "halfstrip", "quarter", "eighth"],
    grids = ["1 m", "½ m", "¼ m", "⅛ m"],
    bands = groups.map((t) =>
      D.cedarBands.filter((r) => r.hill === hill && r.trial === t),
    );
  chart(
    "basalBands",
    values(bands[0], "band"),
    bands.map((a, i) => [grids[i], values(a, "basal")]),
    0,
    true,
  );
  const changes = D.cedarDeltas.filter(
    (r) =>
      r.hill === hill && ["strip", "halfstrip", "quarter8"].includes(r.coarse),
  );
  table(
    "basalSteps",
    ["Spacing", "Basal", "Lateral", "Groundwater", "Delivery"],
    changes.map((r, i) => [
      grids[i] + " → " + grids[i + 1],
      ...["basal", "lateral", "base", "delivery"].map((k) => sign(r[k], 3)),
    ]),
  );
  $("cedarInterpret").textContent =
    "The first band accounts for " +
    fixed(100 * changes[0].first_share, 1) +
    "% of the net basal difference between the 1 m and half grids. The coarse grid produces more basal drainage in " +
    changes[0].higher_basal +
    " of 21 years. The shift is persistent even when total delivery changes little.";
}

function grouping() {
  table(
    "planeMode",
    ["Fixed plane", "Surface", "Lateral", "Baseflow", "Delivery", "Max passes"],
    D.groupPlanes.map((r) => [
      name(r.basin) + (r.mode === "S" ? " standard" : " distributed"),
      ...["surface", "lateral", "base", "delivery"].map((k) => fixed(r[k], 3)),
      fixed(r.max_passes, 0),
    ]),
  );
  const hill = Number(val("groupHill")),
    mode = val("groupMode");
  const rows = D.groupField.filter((r) => r.hill === hill && r.mode === mode);
  const find = (trial) => rows.find((r) => r.trial === trial);
  const base = find("field"),
    changed = find("group4"),
    restored = find("joined");
  cards("groupCards", [
    ["Single reach", base.columns + " cells", "Reference geometry"],
    [
      "Four independent reaches",
      changed.columns + " cells",
      sign(100 * (changed.et / base.et - 1), 3) + "% mean annual ET",
    ],
    [
      "After rejoining",
      restored.columns + " cells",
      restored.equal_files + " files identical to reference",
    ],
  ]);
  table(
    "groupTable",
    [
      "Equivalent management",
      "Cells",
      "ET",
      "Jul–Sep ET",
      "Basal",
      "Lateral",
      "Surface",
      "Peak",
    ],
    [
      ["One reach", "field"],
      ["Two reaches", "group2"],
      ["Four reaches", "group4"],
      ["Four rejoined", "joined"],
    ].map(([label, t]) => {
      const r = find(t);
      return [
        label,
        r.columns,
        ...["et", "jas", "basal", "lateral", "surface", "peak"].map((k) =>
          fixed(r[k], 3),
        ),
      ];
    }),
    2,
  );
  $("groupResult").textContent =
    "Fluxes in mm/year, summer ET in mm per summer and maximum hourly export in mm/h. " +
    (hill === 101 ? "Blackwood 1982–2025." : "Cedar 1982–2002.") +
    " Four full histories in the selected mode. Rejoining was also verified in the other mode.";
  table(
    "planeChecks",
    [
      "Fixed plane",
      "Layouts",
      "ET comparisons",
      "Largest ET change (%)",
      "Largest stock change (mm)",
    ],
    D.groupPlanes.map((p) => {
      const a = D.groupChecks.filter(
        (r) => r.basin === p.basin && r.mode === p.mode,
      );
      return [
        name(p.basin) + (p.mode === "S" ? " standard" : " distributed"),
        a.length,
        sum(values(a, "windows")),
        Math.max(...values(a, "et_worst_pct")).toExponential(2),
        Math.max(...values(a, "stock_worst_mm")).toExponential(2),
      ];
    }),
  );
}

function pairStudy() {
  const h = Number(val("pairHill")),
    a = D.groupField.filter((r) => r.hill === h);
  const order = [
    ["Distributed", "D", "field"],
    ["Standard · local fallback", "S", "field"],
    ["Standard · whole hill fallback", "S", "wide"],
    ["Standard · cascade throughout", "S", "cascade"],
    ["Standard · local melt schedule", "S", "season"],
  ];
  const profiles = order
    .map(([label, m, t]) => [
      label,
      a.find((r) => r.mode === m && r.trial === t),
    ])
    .filter((r) => r[1]);
  table(
    "pairTable",
    [
      "History",
      "ET",
      "Surface",
      "Lateral",
      "Baseflow",
      "Delivery",
      "Peak",
      "Cycle days",
      "Max passes",
    ],
    profiles.map(([name, r]) => [
      name,
      ...["et", "surface", "lateral", "base", "delivery", "peak"].map((k) =>
        fixed(r[k], 3),
      ),
      fixed(r.cycle_days, 0),
      fixed(r.max_passes, 0),
    ]),
    1,
  );
  const d = profiles[0][1],
    s = profiles[1][1];
  $("pairMeaning").textContent =
    "Compared with distributed, standard with the local fallback changes annual delivery by " +
    sign(s.delivery - d.delivery, 3) +
    " mm/year. Surface export changes by " +
    sign(s.surface - d.surface, 3) +
    " and lateral export by " +
    sign(s.lateral - d.lateral, 3) +
    " mm/year. " +
    (d.basin === "cedar"
      ? "Neither original run produced surface export on this short hill."
      : "Both histories use the same physical grid.");
}

function dayClocks() {
  const shared = val("groupClock") === "common";
  const keys = shared ? ["all", "two"] : ["wide", "local"];
  const labels = ["Whole hill", "Faces 16–17"];
  const hours = D.groupHydro.slice(24);
  const cell = keys.map((k) => D.groupLocal.filter((r) => r.trial === k));
  const peaks = keys.map((k) => Math.max(...values(hours, k)));
  const delta = (i) => Math.abs(cell[1][i].intake - cell[0][i].intake);
  cards("clockCards", [
    [
      "Cell 17 daily input",
      fixed(cell[0][0].fin, 2) + " mm",
      "Local input in both runs",
    ],
    ["First hour gap", fixed(delta(0), 2) + " mm", "Local intake"],
    [
      "Peak gap",
      fixed(Math.abs(peaks[1] - peaks[0]), 3) + " mm/h",
      "Hill surface export",
    ],
  ]);
  const bins = hours.map((r) => String(r.hour - 24));
  chart(
    "clockIntake",
    bins,
    cell.map((r, i) => [labels[i], values(r, "intake")]),
    0,
    true,
  );
  chart(
    "clockExport",
    bins,
    [
      ...keys.map((k, i) => [labels[i], values(hours, k)]),
      ["Distributed", values(hours, "distributed")],
      ["Local since 1980", values(hours, "season")],
    ],
    4,
    true,
    Math.max(
      ...["wide", "local", "all", "two"].flatMap((k) => values(hours, k)),
    ),
  );
  $("clockMeaning").textContent = shared
    ? "Holding local timing fixed brings the two peaks close together. With all eligible faces integrated, the same day converged in 15 passes without a fallback and peaked at 8.791 mm/h."
    : "At hour 5, the local fallback peaks at " +
      fixed(peaks[1], 3) +
      " mm/h and the whole hill fallback at " +
      fixed(peaks[0], 3) +
      " mm/h. Switch to common timing to keep local intake independent of surface connection.";
}
const uNames = {
  localwide: "Original · whole hill",
  local: "Original · two faces",
  localtwo: "Fixed day · two faces",
  localall: "Fixed day · all faces",
  localfree: "Fixed day · no exclusions",
  history: "Local since 1980",
  distributed: "Distributed",
};
function winterClock() {
  const trial = val("uTrial"),
    i = +val("uCell"),
    wave = trial === "distributed";
  const rows = (
    wave ? D.uDistributed : D.uLedger.filter((r) => r.trial === trial)
  ).filter((r) => r.cell === i);
  const mm = (k) => values(rows, k).map((v) => 1000 * v);
  const gross = mm("release"),
    local = mm("prescribed"),
    entry = mm("intake");
  const q = D.uHydro,
    toe = values(q, trial),
    peak = Math.max(...toe.slice(24));
  cards("uCards", [
    [
      "Gross release",
      fixed(sum(gross), 3) + " mm",
      "Cell " + i + " · 24 hours",
    ],
    ["Local supply", fixed(sum(local), 3) + " mm", "After canopy storage"],
    [
      "First hour intake",
      fixed(entry[0], 3) + " mm",
      wave ? "All infiltrating water" : "Local component",
    ],
    [
      "January 2 peak",
      fixed(peak, 3) + " mm/h",
      "Toe · hour " + (toe.indexOf(peak, 24) - 23),
    ],
  ]);
  chart(
    "uLocal",
    rows.map((r) => String(r.hour)),
    [
      ["Gross release", gross],
      ["Prescribed supply", local],
      [wave ? "Infiltration" : "Local intake", entry],
    ],
    0,
    true,
    20,
  );
  const hydro = [
    ["Original · two faces", values(q, "local")],
    ["Distributed", values(q, "distributed")],
  ];
  if (!["local", "distributed"].includes(trial))
    hydro.push([uNames[trial], toe]);
  chart(
    "uToe",
    q.map((r) => String(r.hour)),
    hydro,
    28,
    true,
    9,
  );
  const message = wave
    ? "Distributed keeps upstream water separate from local supply. Infiltration can draw on water already stored or received from upslope."
    : trial === "history"
      ? "With the local rule active since 1980, cell 17 opened with 12.887 mm less liquid. The January 1 pulse changed before the January 2 comparison began."
      : ["local", "localwide"].includes(trial)
        ? rows[0].connected === "True"
          ? "The connected branch distributes local water in proportion to winter release."
          : "The isolated branch fits a storm shape. Intake can move to a different hour even though the pack released the same water."
        : "Only January 2 uses the distributed allocation. With the same opening stocks, the two fallback peaks now differ by 0.065 mm/h.";
  $("uFinding").textContent = message;
  table(
    "uSwitch",
    [
      "Standard trial",
      "Cell 17 opening (mm)",
      "Hour 1 intake (mm)",
      "Passes",
      "Toe (mm)",
      "Peak (mm/h)",
    ],
    D.uSwitchData.map((r) => [
      uNames[r.trial],
      fixed(r.opening_mm, 3),
      fixed(r.h1_mm, 3),
      r.passes,
      fixed(r.surface_mm, 3),
      fixed(r.peak_mm_h, 3),
    ]),
    D.uSwitchData.findIndex((r) => r.trial === trial),
  );
}
function winterHistory() {
  const pick = (r) => r.basin + r.hill === val("uSite");
  const x = D.uHistories.filter(pick),
    a = x.find((r) => r.mode === "S"),
    d = x.find((r) => r.mode === "D");
  const row = (label, r, pre = "") => [
    label,
    ...["et", "surface", "lateral", "basal", "base", "delivery", "peak"].map(
      (k) => fixed(r[pre + k], 3),
    ),
  ];
  table(
    "uResults",
    [
      "History",
      "ET",
      "Surface",
      "Lateral",
      "Basal",
      "Baseflow",
      "Delivery",
      "Peak",
    ],
    [
      row("Distributed", d),
      row("Prior standard", a, "prior_"),
      row("Local standard", a),
    ],
    2,
  );
  const diff = D.uDiff.find((r) => pick(r) && r.field === "surface");
  $("uHistoryText").textContent =
    "Distributed reproduced all " +
    d.matched_files +
    " output files. Standard cycles occurred on " +
    a.prior_days +
    " days before and " +
    a.cycle_days +
    " days after the change, with " +
    a.common +
    " dates in common. " +
    (a.shared_wet
      ? "Peak hour shifted on " +
        a.shifted +
        " of " +
        a.shared_wet +
        " shared runoff days. "
      : "") +
    (diff.worst
      ? "The largest daily change in surface export was " +
        sign(diff.worst, 3) +
        " mm on " +
        diff.date +
        "."
      : "Both standard histories had identical daily surface export.");
}
function winterPulses() {
  const rows = D.uPulses.filter((r) => r.case === val("uCase"));
  table(
    "uPulseTable",
    [
      "Arrival (s)",
      "Prior changed",
      "Fixed window changed",
      "Tiny pulse Δ (mm/h)",
    ],
    rows
      .filter((r) => r.test === "d6")
      .map((r) => {
        const u = rows.find((x) => x.sec === r.sec && x.test === "bound");
        return [
          fixed(r.sec, 0),
          r.changed + " / " + r.count,
          u.changed + " / " + u.count,
          fixed(u.tiny_export_mm, 6),
        ];
      }),
  );
}
function passes() {
  const n = Number(val("groupPass")),
    rows = D.groupIter.filter(
      (r) => r.trial === "local" && r.iteration === n && r.cell >= 16,
    );
  $("passNumber").textContent =
    n + " of 39 · " + rows[0].blocked + " faces on cascade after cycling";
  table(
    "groupCycle",
    [
      "Cell",
      "Connected",
      "Gross arriving (mm)",
      "Gross return (mm)",
      "Largest mismatch (mm/h)",
    ],
    rows.map((r) => [
      r.cell,
      r.connected === "True" ? "Yes" : "No",
      fixed(r.gross_arriving_mm, 3),
      fixed(r.gross_return_mm, 3),
      r.cell === 26 ? "Toe" : fixed(r.error_mm, 5),
    ]),
    rows.findIndex((r) => r.error_mm > 0 && r.cell < 26),
  );
}

function edgeStudy() {
  const t = Number(val("pulseDay")),
    suffix = val("pulseStock");
  const histories = ["flux", "half"].map((tag) =>
    D.surfaceLedger.filter(
      (r) => r.trial === tag + suffix && Math.ceil(r.hour / 24) === t,
    ),
  );
  const delta = (k) => histories[1].map((r, i) => r[k] - histories[0][i][k]);
  const depths = [
    delta("returned"),
    delta("intake").map((x) => -x),
    delta("store").map((x) => -x),
    delta("travel").map((x, i) => -x - delta("waiting")[i]),
    delta("export"),
  ];
  const time = values(histories[0], "hour").map((h) => ((h - 1) % 24) + 1);
  chart(
    "pulsePlot",
    time,
    ["Return", "− Intake", "− Surface stock change", "Export"].map(
      (label, i) => [label, depths[i === 3 ? 4 : i]],
    ),
    t === 1 ? 9 : 4,
    true,
  );
  const peak = histories[0].findIndex(
    (r) => r.export === Math.max(...values(histories[0], "export")),
  );
  table(
    "pulseBudget",
    ["Fine − coarse", "Day", "Hour " + (peak + 1)],
    [
      "Soil return",
      "− Intake",
      "− Surface stock change",
      "− Transit change",
      "Surface export",
    ].map((k, i) => [k, sign(sum(depths[i]), 4), sign(depths[i][peak], 4)]),
    4,
  );
  const hill = Number(val("edgeHill")),
    beta = Number(val("edgeSupply"));
  const series = ["flux", "reflected", "cascade"].map((mode) =>
    D.divideTest.filter(
      (r) =>
        r.hill === hill && r.mode === mode && r.inlet === beta && r.steps === 8,
    ),
  );
  chart(
    "dividePlot",
    series[0].map((r) => fixed(r.dx_m, 3)),
    series.map((rows, i) => [
      ["Current", "Reflected", "Cascade"][i],
      rows.map((r) => 100 * (r.crest / r.crest_exact - 1)),
    ]),
    0,
    true,
  );
  const list = D.dividePairs.filter(
    (r) => r.hill === hill && r.mode === "flux",
  );
  table(
    "divideBudget",
    ["Spacing · target", "Current", "Reflected"],
    list.map((r, i) => [
      ["1 → ½ m · 8/h", "1 → ½ m · 16/h", "½ → ¼ m · 16/h"][i],
      sign(r.basal, 3),
      sign(
        D.dividePairs.find(
          (x) =>
            x.hill === hill && x.mode === "reflected" && x.coarse === r.coarse,
        ).basal,
        3,
      ),
    ]),
  );
}

function init() {
  const first = !val("ff");
  options("ff", keys(labels));
  if (first) $("ff").value = "lateral";
  options(
    "testField",
    keys({ ...labels, peak: "Annual maximum · mm/h" }).filter(
      ([k]) => !["jas_et", "sept_stock"].includes(k),
    ),
  );
  options(
    "testHill",
    uniq(D.faceMeans.filter((r) => r.hill !== 61).map(locationKey)).map((t) => [
      t,
      t[0].toUpperCase() + t.slice(1),
    ]),
  );
  if (first) $("testHill").value = "blackwood 101";
  options("quantity", keys(measures));
  const sample = D.records.filter((r) => r.mode === "D");
  table(
    "audit",
    ["Original OFEs · ledger", "Max daily |m³|", "Max drift |m³|"],
    ["hill", "surface", "soil", "link", "lateral"].map((k) => [
      k,
      ...["_worst", "_drift"].map((s) =>
        Math.max(...values(sample, k + s).map(Math.abs)).toExponential(3),
      ),
    ]),
  );
  chart(
    "thawPeak",
    values(
      D.melt.filter((r) => r.arm === "parent"),
      "date",
    ).map((d) => d.slice(-2)),
    ["parent", "trial"].map((a, i) => [
      i ? "Upper heat" : "Earlier thaw",
      values(
        D.melt.filter((r) => r.arm === a),
        "peak",
      ),
    ]),
    2,
    true,
  );
  chart(
    "thawDay",
    values(
      D.melt.filter((r) => r.arm === "parent"),
      "date",
    ).map((d) => d.slice(-2)),
    ["parent", "trial"].map((a, i) => [
      i ? "Upper heat" : "Earlier thaw",
      values(
        D.melt.filter((r) => r.arm === a),
        "surface",
      ),
    ]),
    2,
    true,
  );
  [
    boundary,
    et,
    soil,
    threshold,
    ledger,
    equilibrium,
    resolution,
    field,
    flowSection,
    flood,
    timings,
    tests,
    diagnostic,
    edgeStudy,
    grouping,
    pairStudy,
    dayClocks,
    winterClock,
    winterHistory,
    winterPulses,
    passes,
    layers,
  ].forEach((f) => f());
}
for (const [handler, ids] of [
  [boundary, "site count law hydro"],
  [et, "es ef"],
  [soil, "depth soilSite"],
  [threshold, "sat wet"],
  [ledger, "opening supply grade steps"],
  [equilibrium, "equilibrium"],
  [resolution, "gs axis"],
  [field, "fs fm ff"],
  [flowSection, "sectionModel"],
  [flood, "floodHill"],
  [tests, "testHill testField"],
  [diagnostic, "exchange span shortHill"],
  [grouping, "groupHill groupMode"],
  [pairStudy, "pairHill"],
  [dayClocks, "groupClock"],
  [winterClock, "uTrial uCell"],
  [winterHistory, "uSite"],
  [winterPulses, "uCase"],
  [passes, "groupPass"],
  [edgeStudy, "pulseDay pulseStock edgeHill edgeSupply"],
  [layers, "study hill day layer quantity position"],
]) {
  for (const id of ids.split(" ")) $(id).addEventListener("input", handler);
}
document.querySelectorAll("[data-save]").forEach(
  (btn) =>
    (btn.onclick = () => {
      const table = btn.dataset.save,
        rows = D[table],
        columns = Object.keys(rows[0]),
        csv = (r) =>
          r
            .map((x) => '"' + String(x ?? "").replaceAll('"', '""') + '"')
            .join(",");
      const text = [
        csv(columns),
        ...rows.map((r) => csv(columns.map((k) => r[k]))),
      ].join("\r\n");
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
      link.download = table + ".csv";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }),
);
let resize;
window.addEventListener("resize", () => {
  clearTimeout(resize);
  resize = setTimeout(init, 150);
});
function mark() {
  let a = [...document.querySelectorAll("main > article")]
    .filter((el) => el.getBoundingClientRect().top < 120)
    .at(-1);
  document.querySelectorAll(".rail a").forEach((link) => {
    const active = link.hash === "#" + (a?.id || "field");
    if (active && !link.classList.contains("current")) {
      const row = link.parentElement;
      const offset =
        link.getBoundingClientRect().left - row.getBoundingClientRect().left;
      if (offset < 0 || offset + link.offsetWidth > row.clientWidth)
        row.scrollLeft += offset + (link.offsetWidth - row.clientWidth) / 2;
    }
    link.classList.toggle("current", active);
  });
}
window.addEventListener("scroll", mark, { passive: true });
// Preserve links into the earlier experiments and size their graphs on reveal.
function revealStudy() {
  const target = $(location.hash.slice(1));
  if (!target?.closest(".supplement")) return;
  for (let el = target.parentElement; el; el = el.parentElement)
    if (el.tagName === "DETAILS") el.open = true;
  requestAnimationFrame(() => target.scrollIntoView());
}
for (const el of document.querySelectorAll(".supplement"))
  el.addEventListener("toggle", () => {
    if (el.open) init();
  });
window.addEventListener("hashchange", revealStudy);
revealStudy();
init();
mark();
