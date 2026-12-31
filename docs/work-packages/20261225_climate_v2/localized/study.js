"use strict";
const $ = (id) => document.getElementById(id);
const { names, scores, days } = JSON.parse($("data").textContent);
const num = (n, k = 2) =>
  n
    .toFixed(k)
    .replace(/^-0\.00$/, "0.00")
    .replace("-", "−");
const pct = (x) => num(x, 1) + "%";
const count = (n) => n.toLocaleString("en-US");
const option = (v, s) => '<option value="' + v + '">' + s + "</option>";
const timingStudy = !!$("candidate");
const series = timingStudy ? Object.keys(days[0].t) : ["observed", "forest", "daylight", "stretched", "local2", "local3", "local4"];
const labels = timingStudy ? [
  "Observed", "Forest HRTMP", "Daylight", "Local ±3 h", "Open edges",
  "Weather pair", "Smooth local", "Smooth pair", "Analogue", "ERA5-Land times",
  "ERA5-Land shape", "Smooth ERA5-Land", "Known times¹",
] : [
  "Observed",
  "Forest HRTMP",
  "Daylight",
  "Full stretch",
  "Local ±2 h",
  "Local ±3 h",
  "Local ±4 h",
];
const nameOf = (id) => labels[series.indexOf(id)];
const badge = (code) => (code === 1 ? "Snow" : code === 0 ? "Rain" : "Unclear");
const formatDate = (iso) =>
  new Date(iso + "T12:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const hh = (i) => String(i).padStart(2, "0") + ":00";
const table = (header, rows, highlight = -1) =>
  "<table><thead><tr>" +
  header.map((cell) => "<th scope='col'>" + cell + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r, i) =>
        '<tr class="' +
        (i === highlight ? "focusRow" : "") +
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
  "</tbody></table>";
const airports = Object.entries(names)
  .map(([id, label]) => option(id, label))
  .join("");
$("site").innerHTML = airports;
$("group").innerHTML = option("ALL", "All six airports") + airports;
let local = timingStudy ? "era_smooth" : "local3",
  metric = "phase",
  list = [],
  day,
  hour = 6,
  geometry;
const reference = timingStudy ? "local3" : "stretched";
const hidden = new Set([timingStudy ? "forest" : reference]);
const lineStyle = (k) =>
  ({
    observed: ["#22343c", "", 2.25],
    forest: ["#ab4606", "3 5", 2],
    daylight: ["#725590", "8 4", 2.4],
    [reference]: ["#436e96", "9 3 2 3", 2],
  })[k] || ["#00745d", "", 3.2];
const lines = () => ["observed", "forest", "daylight", reference, local];
const at = (m, h) => day.t[m][h] / 1000;
function fraction(m, i) {
  if (i < 0 || m === "observed") return "—";
  const f = day.f[m][i];
  return (f < 5000 && f >= 4995 ? "&lt;50" : num(f / 100, 1)) + "%";
}
function changeDay(wanted, keepHour = false) {
  const filter = $("filter").value;
  list = days.filter(
    (d) =>
      d.s === $("site").value &&
      (filter === "all" ||
        (filter === "reverse" && d.t.observed.lastIndexOf(Math.max(...d.t.observed)) < d.times.observed[0]) ||
        (filter === "edge" && d.times.observed.some((h, i) => !d.t.observed.slice(1, 23).includes(d.t.observed[h]))) ||
        (filter === "miss" && d.miss) ||
        (filter === "both" && d.p.includes(0) && d.p.includes(1)) ||
        (filter === "flip" && d.h.some((h, i) => d.f.daylight[i] >= 5000 !== d.f[local][i] >= 5000))),
  );
  $("day").innerHTML = list.map((d) => option(d.d, formatDate(d.d))).join("");
  $("detail").hidden = !list.length;
  $("empty").hidden = !!list.length;
  for (const id of ["day", "prev", "next", "exportDay"]) $(id).disabled = !list.length;
  if (!list.length) {
    $("count").textContent = "0 days";
    day = null;
    return;
  }
  pick(
    Math.max(
      0,
      list.findIndex((d) => d.d === wanted),
    ),
    keepHour && day?.d === wanted,
  );
}
function pick(index, keepHour = false) {
  day = list[index];
  $("day").value = day.d;
  $("count").textContent = index + 1 + " / " + list.length;
  $("prev").disabled = index === 0;
  $("next").disabled = index === list.length - 1;
  if (timingStudy && day.s === "TVL" && day.d === "2024-01-22" && !keepHour) hour = 5;
  else if (!keepHour) {
    const reported = day.h.filter((h, i) => day.p[i] >= 0);
    hour = (reported.length ? reported : day.h)
      .slice()
      .sort(
        (a, b) => Math.abs(at(local, b) - at("daylight", b)) - Math.abs(at(local, a) - at("daylight", a)),
      )[0];
  }
  const rangeRows = lines()
    .filter((m) => m !== reference)
    .map((m) => {
      const lo = Math.min(...day.t[m]) / 1000,
        hi = Math.max(...day.t[m]) / 1000;
      return [nameOf(m), num(lo, 2), num(hi, 2), num(hi - lo, 2)];
    });
  $("ranges").innerHTML = table(["Air °C", "Low", "High", "Span"], rangeRows, 3);
  const span = (m) => (Math.max(...day.t[m]) - Math.min(...day.t[m])) / 1000;
  const change = span("observed") - span("daylight");
  const lowTime = (m) => hh(day.times?.[m][0] ?? day.t[m].indexOf(Math.min(...day.t[m])));
  const highTime = (m) => hh(day.times?.[m][1] ?? day.t[m].indexOf(Math.max(...day.t[m])));
  $("dayNote").textContent =
    (day.miss ? "Daylight missed the 0°C crossing. " : "") +
    "The correction restores " +
    num(change) +
    "°C of range. " +
    day.h.length +
    " wet hours, " +
    day.p.filter((x) => x === 1).length +
    " snow and " +
    day.p.filter((x) => x === 0).length +
    " rain reports.";
  $("timing").textContent =
    "First low / high · Observed " +
    lowTime("observed") +
    " / " +
    highTime("observed") +
    (timingStudy ? " · " + nameOf(local) + " " : " · Corrected ") +
    lowTime(local) +
    " / " +
    highTime(local);
  const header = [
    "Hour",
    "Report",
    ...lines().map((m) => nameOf(m) + " °C"),
    ...lines()
      .slice(1)
      .map((m) => nameOf(m) + " snow"),
  ];
  $("fullDay").innerHTML = table(
    header,
    day.t.observed.map((_, h) => {
      const i = day.h.indexOf(h);
      return [
        hh(h),
        i === -1 ? "Dry / no gauge" : badge(day.p[i]),
        ...lines().map((m) => num(at(m, h))),
        ...lines()
          .slice(1)
          .map((m) => fraction(m, i)),
      ];
    }),
  );
  draw();
}
const text = (x, y, s, anchor = "middle", cls = "") =>
  '<text x="' + x + '" y="' + y + '" class="' + cls + '" text-anchor="' + anchor + '">' + s + "</text>";
const path = (d, color, w, dash = "") =>
  '<path d="' +
  d +
  '" stroke="' +
  color +
  '" stroke-width="' +
  w +
  '" fill="none" stroke-dasharray="' +
  dash +
  '" stroke-linejoin="round"/>';
function draw() {
  if (!day) return;
  $("legend").innerHTML = lines()
    .map((m) => {
      const [c, d, w] = lineStyle(m);
      return (
        '<button data-line="' +
        m +
        '" aria-pressed="' +
        !hidden.has(m) +
        '"><svg width="24" height="12" aria-hidden="true">' +
        path("M0 6H24", c, w, d) +
        (m === "observed" ? '<circle cx="12" cy="6" r="3" fill="' + c + '"/>' : "") +
        "</svg>" +
        nameOf(m) +
        "</button>"
      );
    })
    .join("");
  const W = Math.floor($("chart").clientWidth),
    small = W < 535,
    L = small ? 34 : 42,
    R = 10,
    T = 27,
    B = small ? 232 : 246,
    F = B + 84,
    E = F + 57,
    H = E + 24;
  const step = (W - L - R) / 24,
    X = (h) => L + (h + 0.5) * step;
  const values = lines().flatMap((m) => day.t[m].map((v) => v / 1000));
  const span = Math.max(...values) - Math.min(...values);
  const tick = [0.2, 0.5, 1, 2, 3, 4, 5, 10, 20].find((v) => span / v <= 6) || 20;
  const bottom = Math.floor(Math.min(...values) / tick - 0.15) * tick,
    top = Math.ceil(Math.max(...values) / tick + 0.15) * tick;
  const Y = (v) => B - ((v - bottom) * (B - T)) / (top - bottom);
  geometry = { X, Y, L, step, T, E };
  let svg = text(L, 15, "Air temperature (°C)", "start", "axisTitle") + text(W - R, 15, "Local time", "end");
  for (let h = 0; h < 24; h++) {
    if (!timingStudy && at(local, h) !== at("daylight", h))
      svg +=
        '<rect x="' +
        (X(h) - step / 2) +
        '" y="' +
        T +
        '" width="' +
        (step + 0.1) +
        '" height="' +
        (B - T) +
        '" fill="#e0f3ec"/>';
  }
  for (let v = bottom; v <= top + 0.001; v += tick) {
    const zero = Math.abs(v) < 0.00001;
    svg +=
      path(
        "M" + L + " " + Y(v) + "H" + (W - R),
        zero ? "#70929c" : "#dae3e6",
        zero ? 1.4 : 1,
        zero ? "4 3" : "",
      ) + text(L - 7, Y(v) + 4, zero ? "0" : num(v, tick < 1 ? 1 : 0), "end");
  }
  for (const m of ["forest", reference, "daylight", "observed", local]) {
    if (hidden.has(m)) continue;
    const [c, d, w] = lineStyle(m);
    svg += path(day.t[m].map((v, i) => (i ? "L" : "M") + X(i) + " " + Y(v / 1000)).join(" "), c, w, d);
    if (m === "observed")
      svg += day.t[m]
        .map((v, h) => '<circle cx="' + X(h) + '" cy="' + Y(v / 1000) + '" r="2.6" fill="' + c + '"/>')
        .join("");
  }
  svg +=
    text(L, B + 28, "Reported phase", "start", "axisTitle") + text(W - R, B + 28, "S snow  ·  R rain", "end");
  svg += text(L, B + 73, nameOf(local) + " · Snow fraction", "start", "axisTitle");
  svg += text(W - R, B + 73, "◆ Daylight", "end");
  for (const pct of [0, 50, 100]) {
    const y = E - ((E - F) * pct) / 100;
    svg +=
      text(L - 5, y + 4, pct + "%", "end") +
      path("M" + L + " " + y + "H" + (W - R), "#bccdd0", 1, pct === 50 ? "4 3" : "");
  }
  for (let h = 0; h < 24; h++) {
    const x = X(h),
      i = day.h.indexOf(h),
      w = step * 0.76;
    if (i !== -1) {
      const code = day.p[i],
        height = ((E - F) * day.f[local][i]) / 10000;
      svg +=
        '<rect x="' +
        (x - w / 2) +
        '" y="' +
        (B + 34) +
        '" width="' +
        w +
        '" height="18" rx="2" fill="#e3eaed"/>' +
        text(x, B + 47, code === 1 ? "S" : code === 0 ? "R" : "·", "middle", "code");
      svg +=
        '<rect x="' +
        (x - w / 2) +
        '" y="' +
        F +
        '" width="' +
        w +
        '" height="' +
        (E - F) +
        '" fill="#edf1f2"/><rect x="' +
        (x - w / 2) +
        '" y="' +
        (E - height) +
        '" width="' +
        w +
        '" height="' +
        height +
        '" fill="#00745d"/>';
    }
    if (i !== -1) {
      const py = E - ((E - F) * day.f.daylight[i]) / 10000;
      svg +=
        '<path d="M' + x + " " + (py - 4.5) + 'l4.5 4.5 -4.5 4.5 -4.5 -4.5Z" fill="#644184" stroke="white"/>';
    }
    if (h % (small ? 6 : 3) === 0 || h === 23) {
      const label = small ? String(h).padStart(2, "0") : hh(h);
      svg +=
        text(x, E + 18, label, h === 23 ? "end" : "middle") +
        text(x, B + 13, label, h === 23 ? "end" : "middle");
    }
  }
  $("chart").innerHTML =
    '<svg role="img" aria-label="Hourly temperature profiles, reported precipitation and modeled snow fraction. Use the hour slider or hourly table for values." width="' +
    W +
    '" height="' +
    H +
    '" viewBox="0 0 ' +
    W +
    " " +
    H +
    '">' +
    svg +
    '<g id="cursor"></g></svg>';
  inspect(hour);
}
function inspect(h) {
  if (!day) return;
  hour = h;
  $("hour").value = h;
  const { X, Y, T, E } = geometry,
    i = day.h.indexOf(h),
    x = X(h);
  $("time").textContent = hh(h) + " local";
  $("weather").textContent = i < 0 ? "No measured precip." : badge(day.p[i]) + " report";
  $("hour").setAttribute("aria-valuetext", hh(h) + " local");
  $("cursor").innerHTML =
    path("M" + x + " " + T + "V" + E, "#526971", 1, "2 4") +
    lines()
      .filter((m) => !hidden.has(m))
      .map(
        (m) =>
          '<circle cx="' +
          x +
          '" cy="' +
          Y(at(m, h)) +
          '" r="4" stroke="' +
          lineStyle(m)[0] +
          '" stroke-width="2.5" fill="white"/>',
      )
      .join("");
  $("readout").innerHTML = table(
    ["Profile", "Air °C", "Snow"],
    lines().map((m) => [nameOf(m), num(at(m, h)), fraction(m, i)]),
    4,
  );
}
function score(m, s = $("group").value) {
  return scores.find((v) => v.method === m && v.site === s);
}
function results() {
  const base = score("observed"),
    site = base.site;
  $("sample").textContent =
    (names[site] || "All airports") +
    " · " +
    count(base.days) +
    " wet days · " +
    count(base.wet) +
    " wet hours from −3 to +5°C · " +
    count(base.labels) +
    " phase reports. The day filter above applies only to the hourly explorer.";
  const views = {
    timing: [
      ["Low MAE h", "High MAE h", "Low within 2 h", "High within 2 h", "Order correct", "First crossing MAE h", "Days compared"],
      (s) => [num(s.low_h), num(s.high_h), pct(s.low_within2), pct(s.high_within2),
        s.order_hits + " / " + s.order_days, num(s.first_cross_h), s.both_cross],
      "Compare the first modeled extreme to the nearest tied observation that day. Order excludes overlapping ties. First crossing compares the first change across 0°C in either direction on days when both profiles cross. Check the count before comparing errors.",
    ],
    phase: [
      ["Wet MAE °C", "Correct", "Snow hits", "Rain hits", "Fraction MSE"],
      (s) => [
        num(s.mae, 3),
        num(s.accuracy, 2) + "%",
        s.snow_hit + " / " + s.snow,
        s.rain_hit + " / " + s.rain,
        num(s.mse, 4),
      ],
      "Wet MAE measures air temperature error in the transition hours above. Classify snow at 50% or more. Mean squared error compares predicted snow fraction with a binary weather report. Measured air still uses H4 humidity.",
    ],
    frost: [
      ["Missed / spanning", "Bias h", "MAE h", "Freezing °C·h", "Thawing °C·h"],
      (s) => [s.miss + " / " + s.cross, num(s.freeze), num(s.abs_freeze), num(s.fdh), num(s.pdh)],
      "Days spanning freezing have a low ≤ 0°C and a high > 0°C. Bias and MAE measure daily hours at or below freezing. Degree-hour columns give daily MAE in the total degrees below and above zero. These are indicators of thermal exposure.",
    ],
    range: [
      ["Range °C", "Low bias °C", "High bias °C", "24 h MAE °C", "Step P95 °C", "Midnight °C"],
      (s) =>
        [s.range, s.min_bias, s.max_bias, s.air, s.step, s.midnight].map((v) =>
          num(Math.abs(v) < 1e-8 ? 0 : v),
        ),
      "Mean daily range and modeled minus observed low and high. Step P95 gives the 95th percentile of absolute within-day changes. Midnight is the mean absolute jump across " +
        count(base.junctions) +
        " consecutive wet-day pairs." + (timingStudy ? "" : " The correction preserves the daylight jump."),
    ],
  };
  const [cols, values, note] = views[metric];
  $("matrix").innerHTML = table(
    ["Profile", ...cols],
    series.map((m) => [
      m === "observed" && metric === "phase" ? "Measured air" : nameOf(m),
      ...values(score(m)),
    ]),
    series.indexOf(local),
  );
  $("notes").textContent = note;
}
function stationBars() {
  if (timingStudy) {
    $("barMethod").textContent = nameOf(local);
    $("bars").innerHTML = Object.entries(names).map(([c, n]) => {
      const a = score("daylight", c), b = score(local, c);
      const delta = b.accuracy - a.accuracy;
      const marker = (x) => ((x - 60) / 40 * 100) + "%";
      return `<button class="bar" data-site="${c}"><span>${n}</span>
        <span class="track"><i style="left:${marker(a.accuracy)}"></i><i style="left:${marker(b.accuracy)}"></i></span>
        <small>${pct(a.accuracy)} → ${pct(b.accuracy)}</small><strong>${delta > 0 ? "+" : ""}${num(delta)} pp</strong></button>`;
    }).join("");
    return;
  }
  const max = Math.ceil(Math.max(...Object.keys(names).map((c) => score("observed", c).range)));
  $("bars").innerHTML = Object.entries(names)
    .map(([c, n]) => {
      const full = score("observed", c).range,
        base = score("daylight", c).range;
      return (
        '<button class="bar" data-site="' +
        c +
        '"><span>' +
        n +
        '</span><span class="track"><i style="width:' +
        (base / max) * 100 +
        '%"></i><i class="recover" style="width:' +
        ((full - base) / max) * 100 +
        '%"></i></span><small>' +
        num(base) +
        " → " +
        num(full) +
        "°C</small><strong>" +
        pct((1 - base / full) * 100) +
        " loss</strong></button>"
      );
    })
    .join("");
}
function download(file, rows) {
  const blob = new Blob([rows.map((r) => r.join(",")).join("\r\n") + "\r\n"], {
    type: "text/csv;charset=utf-8",
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = file;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
$("exportDay").onclick = () => {
  const rows = [
    [
      "station",
      "local_date",
      "local_hour",
      "measurable_precip",
      "reported_phase",
      ...series.map((m) => m + "_c"),
      ...series.slice(1).map((m) => m + "_snow_fraction"),
    ],
  ];
  for (let h = 0; h < 24; h++) {
    const i = day.h.indexOf(h);
    rows.push([
      day.s,
      day.d,
      hh(h),
      Number(i >= 0),
      i < 0 ? "" : badge(day.p[i]),
      ...series.map((m) => at(m, h)),
      ...series.slice(1).map((m) => (i < 0 ? "" : day.f[m][i] / 10000)),
    ]);
  }
  download(day.s + "-" + day.d + ".csv", rows);
};
$("exportScores").onclick = () =>
  download("temperature-" + $("group").value + ".csv", [
    Object.keys(scores[0]),
    ...series.map((m) => Object.values(score(m))),
  ]);
$("group").onchange = results;
$("site").onchange = () => {
  changeDay(day?.d);
  $("group").value = $("site").value;
  results();
};
$("day").onchange = () => pick($("day").selectedIndex);
$("filter").onchange = () => changeDay(day?.d);
$("prev").onclick = () => pick($("day").selectedIndex - 1);
$("next").onclick = () => pick($("day").selectedIndex + 1);
$("hour").oninput = (e) => inspect(Number(e.target.value));
$("chart").onpointermove = $("chart").onpointerdown = (e) => {
  const h = Math.max(
    0,
    Math.min(
      23,
      Math.floor((e.clientX - $("chart").getBoundingClientRect().left - geometry.L) / geometry.step),
    ),
  );
  if (h !== hour) inspect(h);
};
$("legend").onclick = (e) => {
  const m = e.target.closest("button")?.dataset.line;
  if (!m) return;
  if (hidden.has(m)) hidden.delete(m);
  else if (lines().some((k) => k !== m && !hidden.has(k))) hidden.add(m);
  draw();
  $("legend")
    .querySelector('[data-line="' + m + '"]')
    .focus({ preventScroll: true });
};
$("bars").onclick = (e) => {
  const s = e.target.closest("button")?.dataset.site;
  if (!s) return;
  $("site").value = s;
  $("filter").value = timingStudy ? "all" : "miss";
  $("site").onchange();
  $("explore").scrollIntoView();
  $("site").focus({ preventScroll: true });
};
if (timingStudy) {
  $("candidate").innerHTML = series.slice(4).map((m) => option(m, nameOf(m))).join("");
  $("candidate").value = local;
  $("candidate").onchange = () => {
    local = $("candidate").value;
    hidden.delete(local);
    changeDay(day?.d, true);
    results();
    stationBars();
  };
  $("example").onclick = () => {
    $("site").value = "TVL";
    $("filter").value = "all";
    $("candidate").value = "era_smooth";
    $("candidate").onchange();
    changeDay("2024-01-22");
    $("explore").scrollIntoView();
    $("hour").focus({preventScroll:true});
  };
}
for (const id of (timingStudy ? ["metrics"] : ["radius", "metrics"]))
  $(id).onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    for (const item of $(id).querySelectorAll("button")) item.setAttribute("aria-pressed", item === b);
    if (id === "radius") {
      local = "local" + b.dataset.r;
      hidden.delete(local);
      changeDay(day?.d, true);
    } else metric = b.dataset.m;
    results();
  };
changeDay("2024-01-22");
results();
stationBars();
new ResizeObserver(draw).observe($("chart"));
