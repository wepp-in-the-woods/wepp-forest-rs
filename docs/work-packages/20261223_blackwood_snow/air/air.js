"use strict";
const $ = (id) => document.getElementById(id);
const read = (id) => JSON.parse($(id).textContent);
const data = read("series"),
  scores = read("scores"),
  geo = read("geo");
const sites = ["848", "809", "724", "784"],
  years = Object.keys(data[848].years);
const air = ["obs", "daily", "embedded"],
  names = ["SNOTEL", "Daily smoothed", "ERA5-Land hourly"];
const colors = ["#26343c", "#ab4606", "#00745d"];
let metric = "s",
  year,
  station,
  phase,
  rec,
  traces,
  xScale,
  yScale,
  values;
const num = (x, n = 1) => (x == null ? "—" : Number(x).toFixed(n));
const date = (i) => new Date(Date.UTC(year - 1, 9, 1 + i));
const dayName = (i) =>
  date(i).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
const iso = (i) => date(i).toISOString().slice(0, 10);
const start = (m) =>
  Math.round((Date.UTC(year - 1, 9 + m, 1) - date(0)) / 86400000);
const label = () => (phase === "hp" ? "Harder–Pomeroy" : "RST");
const legend = (i) => '<b class="key ' + air[i] + '">' + names[i] + "</b>";
const row = (arr, tag = "td", cl = "") =>
  '<tr class="' +
  cl +
  '">' +
  arr.map((x) => "<" + tag + ">" + x + "</" + tag + ">").join("") +
  "</tr>";
const line = (x1, y1, x2, y2, stroke = "#dbe3e5", extra = "") =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" ${extra}/>`;
const txt = (x, y, s, a = "middle") =>
  `<text x="${x}" y="${y}" text-anchor="${a}">${s}</text>`;
function choose(id, y) {
  $("site").value = id;
  $("year").value = y;
  refresh(true);
}
function actions(node, handler) {
  node.addEventListener("click", handler);
  node.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      handler(e);
    }
  });
}
function axis(lo, hi) {
  const raw = (hi - lo) / 4,
    mag = 10 ** Math.floor(Math.log10(raw || 1));
  const step = ([1, 2, 2.5, 5, 10].find((v) => v * mag >= raw) || 10) * mag;
  return [Math.floor(lo / step) * step, Math.ceil(hi / step) * step, step];
}
function draw() {
  const depth = metric === "d",
    error = metric === "e",
    n = rec.obs.s.length;
  values = traces.map((t) =>
    (depth ? t.d : t.s).map((v, k) =>
      v === null ? null : (error ? v - rec.obs.s[k] : v) / (depth ? 1000 : 100),
    ),
  );
  const all = values.flat().filter((v) => v != null);
  const [lo, hi, step] = axis(Math.min(0, ...all), Math.max(0.01, ...all));
  const W = $("plot").clientWidth,
    H = W < 580 ? 250 : 303,
    L = 43,
    R = W - 10,
    T = 24,
    B = H - 27;
  const X = (xScale = (k) => L + ((R - L) * k) / (n - 1)),
    Y = (yScale = (v) => B - ((v - lo) * (B - T)) / (hi - lo));
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Daily ${depth ? "snow depth" : error ? "SWE error" : "SWE"} for ${station.name}, water year ${year}">`;
  svg +=
    '<rect fill="#f0f6f6" x="' +
    X(rec.obs.when) +
    '" y="' +
    T +
    '" width="' +
    (R - X(rec.obs.when)) +
    '" height="' +
    (B - T) +
    '"/>';
  svg += txt(L - 6, 13, depth ? "m" : "mm", "end");
  for (let v = lo; v <= hi + step * 0.01; v += step) {
    svg +=
      line(L, Y(v), R, Y(v), v === 0 ? "#90a6aa" : "#dbe3e5") +
      txt(
        L - 6,
        Y(v) + 4,
        num(v, Number.isInteger(step) ? 0 : step < 0.1 ? 2 : 1),
        "end",
      );
  }
  for (let i = 0; i < 12; i += W < 480 ? 2 : 1) {
    const x = X(start(i));
    svg +=
      line(x, B, x, B + 5, "#82989e") +
      txt(x, B + 17, dayName(start(i)).split(" ")[0]);
  }
  const peakX = X(rec.obs.when);
  svg +=
    line(peakX, T, peakX, B, "#72858c", 'stroke-dasharray="4 3"') +
    txt(Math.max(L + 44, Math.min(R - 45, peakX)), 14, "SWE peak");
  values.forEach((v, i) => {
    let d = "",
      go = false;
    v.forEach((a, k) => {
      if (a === null) {
        go = false;
        return;
      }
      d += (go ? "L" : "M") + num(X(k)) + "," + num(Y(a));
      go = true;
    });
    svg += `<path d="${d}" fill="none" stroke="${colors[i]}" stroke-width="${i === 0 ? 2.1 : 2.5}" stroke-dasharray="${["none", "7 3", "2 3"][i]}" stroke-linecap="round" stroke-linejoin="round"/>`;
  });
  svg += '<g id="marker"></g></svg>';
  $("plot").innerHTML = svg;
  const move = (e) => {
    const p = $("plot").getBoundingClientRect();
    inspect(
      Math.max(
        0,
        Math.min(
          n - 1,
          Math.round(((e.clientX - p.left - L) / (R - L)) * (n - 1)),
        ),
      ),
    );
  };
  $("plot").onpointermove = (e) => {
    if (e.pointerType === "mouse" || e.buttons) move(e);
  };
  $("plot").onpointerdown = move;
  inspect(+$("day").value);
}
function inspect(i) {
  $("day").value = i;
  const x = xScale(i),
    depth = metric === "d";
  $("marker").innerHTML =
    line(
      x,
      23,
      x,
      $("plot").querySelector("svg").viewBox.baseVal.height - 27,
      "#506870",
    ) +
    values
      .map((v, k) =>
        v[i] == null
          ? ""
          : `<circle cx="${x}" cy="${yScale(v[i])}" r="4.3" fill="${colors[k]}" stroke="white" stroke-width="1.5"/>`,
      )
      .join("");
  $("readout").innerHTML =
    "<div><span>Local date</span><strong>" +
    iso(i) +
    "</strong></div>" +
    values
      .map(
        (v, k) =>
          '<div class="' +
          air[k] +
          '"><span>' +
          names[k] +
          "</span><strong>" +
          (v[i] == null
            ? "No reading"
            : num(v[i], depth ? 3 : 2) + (depth ? " m" : " mm")) +
          "</strong></div>",
      )
      .join("");
  $("day").setAttribute("aria-valuetext", iso(i));
  const flag = rec.flags[i];
  $("notice").textContent =
    (metric === "e" ? "Error = simulation minus observation. " : "") +
    "SWE quality " +
    flag +
    " · " +
    (flag[0] === "E"
      ? "edited"
      : flag[0] === "V"
        ? "QC V"
        : "see station flags") +
    ". " +
    (depth && !rec.obs.d.some((v) => v != null)
      ? "No observed depth for this winter. "
      : "") +
    (rec.fix.includes(i)
      ? "Reversed gridMET bounds repaired to their midpoint. "
      : "") +
    "Shading follows the observed SWE peak.";
}
function details() {
  const at = (i) =>
    i == null ? "—" : `<button data-at="${i}">${dayName(i)}</button>`;
  $("detail").innerHTML =
    row(
      [
        "Series",
        "Peak SWE (mm)",
        "Peak date",
        "Half peak",
        "First zero",
        "Accum. MAE",
        "Depl. MAE",
      ],
      "th",
    ) +
    traces
      .map((t, i) =>
        row([
          legend(i),
          num(t.peak),
          at(t.when),
          at(t.half),
          at(t.out),
          num(t.rise),
          num(t.fall),
        ]),
      )
      .join("");
  $("detail")
    .querySelectorAll("button")
    .forEach((el) => (el.onclick = () => inspect(+el.dataset.at)));
}
function historyBars() {
  const kind = $("score").value;
  const pairs = years.map((y) =>
    air.slice(1).map((a) => station.years[y][phase + "-" + a][kind]),
  );
  const count = pairs.filter(([d, e]) => e < d).length;
  $("historyTitle").textContent =
    station.name + " · " + label() + " · 43 winters";
  const i = year - 1983,
    [d, e] = pairs[i];
  $("wins").innerHTML =
    `Hourly air reduced this error in <b>${count} of 43</b> winters. In ${year}, daily air gave <b class="daily">${num(d)} mm</b> and hourly air gave <b class="embedded">${num(e)} mm</b>.`;
  const W = $("history").clientWidth,
    H = 195,
    L = 41,
    T = 20,
    B = 166,
    dx = (W - L - 3) / 43;
  const [_, hi, step] = axis(0, Math.max(...pairs.flat()));
  const X = (k) => L + k * dx,
    Y = (v) => B - ((B - T) * v) / hi;
  let svg = `<svg viewBox="0 0 ${W} ${H}" aria-label="Annual SWE mean absolute errors, in millimetres"><rect x="${X(i)}" y="4" width="${dx}" height="${B - 4}" fill="#dceaea"/>`;
  svg += txt(L - 5, 12, "mm", "end");
  for (let n = 0; n <= hi; n += step)
    svg += line(L, Y(n), W, Y(n)) + txt(L - 5, Y(n) + 4, n, "end");
  pairs.forEach((pair, k) => {
    pair.forEach(
      (v, a) =>
        (svg += `<rect x="${X(k) + dx * (0.09 + 0.43 * a)}" y="${Y(v)}" height="${B - Y(v)}" width="${dx * 0.37}" fill="${colors[a + 1]}"/>`),
    );
    if (k % (W < 540 ? 10 : 5) === 0)
      svg += txt(Math.min(X(k) + dx / 2, W - 16), B + 17, years[k]);
    const title =
      years[k] +
      " · Daily " +
      num(pair[0]) +
      " mm, hourly " +
      num(pair[1]) +
      " mm";
    svg += `<rect class="pick" role="button" tabindex="0" data-year="${years[k]}" x="${X(k)}" y="2" width="${dx}" height="${B - 2}" aria-label="${title}"><title>${title}</title></rect>`;
  });
  $("history").innerHTML = svg + "</svg>";
  $("history")
    .querySelectorAll(".pick")
    .forEach((el) =>
      actions(el, () => {
        choose($("site").value, el.dataset.year);
        $("jump").click();
      }),
    );
}
function overall() {
  const rows = scores.filter((r) => r.mode === "D" && r.case.startsWith(phase));
  const avg = (k) =>
    rows
      .filter((r) => r.case.endsWith(k))
      .reduce((s, r) => s + Number(r.mae), 0) / 4;
  $("overall").innerHTML =
    label() +
    " mean absolute daily SWE error across four sites changed from <b class='daily'>" +
    num(avg("daily")) +
    " mm</b> with daily air to <b class='embedded'>" +
    num(avg("embedded")) +
    " mm</b> with hourly air.";
  $("changeTitle").textContent = label() + " · How often did hourly air help?";
  const period = {
    mae_mm: "Full year",
    rise_mae_mm: "Accumulation",
    fall_mae_mm: "Depletion",
  };
  $("changes").innerHTML =
    row(
      [
        "Period",
        "Station winters improved",
        "Change (mm)",
        "95% interval (mm)",
      ],
      "th",
    ) +
    read("intervals")
      .filter((r) => r.phase === phase)
      .map((r) =>
        row([
          period[r.metric],
          r.hourly_lower_site_years + " / 172",
          num(r.change, 2),
          num(r.low, 2) + " to " + num(r.high, 2),
        ]),
      )
      .join("");
  $("all").innerHTML =
    row(
      [
        "Station",
        "Air",
        "SWE MAE<br>mm",
        "Peak bias<br>mm",
        "First zero<br>days",
        "Depth MAE<br>m",
        "NSE",
      ],
      "th",
    ) +
    rows
      .map((r) =>
        row(
          [
            `<button data-site="${r.site}">${data[r.site].name}</button>`,
            r.case.endsWith("daily")
              ? '<b class="daily">Daily</b>'
              : '<b class="embedded">Hourly</b>',
            num(r.mae),
            num(r.peak_bias_mm),
            num(r.out_lag_d),
            num(r.depth_mae_m, 2),
            num(r.nse, 2),
          ],
          "td",
          r.site === $("site").value ? "on" : "",
        ),
      )
      .join("");
  $("all")
    .querySelectorAll("button")
    .forEach((el) => (el.onclick = () => selectStation(el.dataset.site)));
}
function selectStation(id) {
  choose(id, year);
  $("jump").click();
}
function drawMap() {
  const [west, south, east, north] = geo.extent;
  const f = 360 / (east - west),
    offset = (north - south) * f;
  let svg = `<svg viewBox="0 0 360 ${offset}" aria-label="Station locations around Blackwood Creek"><image href="${geo.relief}" width="360" height="${offset}"/><path d="${geo.boundary}" transform="scale(${f} -${f}) translate(${-west} ${-north})" fill="#0d615552" stroke="#004f44" stroke-width="200"/>`;
  sites.forEach((id) => {
    const s = geo.stations[id],
      x = (s.x - west) * f,
      y = (north - s.y) * f,
      active = id === $("site").value;
    const name = data[id].name;
    svg += `<g role="button" tabindex="0" data-site="${id}" aria-label="Select ${name}"><circle cx="${x}" cy="${y}" r="${active ? 8 : 5}" fill="${active ? "#ab4606" : "#123743"}" stroke="#fff" stroke-width="2"/><text text-anchor="end" x="${x - 11}" y="${y + 4}">${name}</text></g>`;
  });
  $("map").innerHTML = svg + "</svg>";
  $("map")
    .querySelectorAll("g")
    .forEach((el) => actions(el, () => selectStation(el.dataset.site)));
}
function refresh(reset) {
  year = +$("year").value;
  station = data[$("site").value];
  phase = $("phase").value;
  rec = station.years[year];
  traces = [rec.obs, rec[phase + "-daily"], rec[phase + "-embedded"]];
  $("day").max = rec.obs.s.length - 1;
  if (reset) $("day").value = rec.obs.when;
  $("title").textContent = station.name + " · WY " + year;
  $("tag").textContent =
    station.metres.toLocaleString("en-US") + " m · " + label();
  $("back").disabled = year === 1983;
  $("next").disabled = year === 2025;
  $("metrics")
    .querySelectorAll("button")
    .forEach((el) => el.setAttribute("aria-pressed", el.dataset.k === metric));
  draw();
  details();
  historyBars();
  overall();
  drawMap();
}
function save(rows, file) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([rows.map((r) => r.join(",")).join("\n") + "\n"], {
      type: "text/csv",
    }),
  );
  a.download = file + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$("export").onclick = () => {
  const ks = ["rst-daily", "rst-embedded", "hp-daily", "hp-embedded"];
  const rows = [
    [
      "date",
      "site",
      "qc_qa",
      "gridmet_repaired",
      "obs_swe_mm",
      "obs_depth_m",
      ...ks.flatMap((k) =>
        ["swe_mm", "depth_m", "received_mm", "liquid_mm"].map(
          (c) => k + "_" + c,
        ),
      ),
    ],
  ];
  rec.obs.s.forEach((s, i) =>
    rows.push([
      iso(i),
      $("site").value,
      rec.flags[i],
      +rec.fix.includes(i),
      s / 100,
      rec.obs.d[i] == null ? "" : rec.obs.d[i] / 1000,
      ...ks.flatMap((k) => [
        rec[k].s[i] / 100,
        rec[k].d[i] / 1000,
        rec[k].p[i] / 100,
        rec[k].r[i] / 100,
      ]),
    ]),
  );
  save(rows, "blackwood-" + $("site").value + "-" + year);
};
$("exportScores").onclick = () =>
  save(
    [Object.keys(scores[0]), ...scores.map((r) => Object.values(r))],
    "blackwood-station-scores",
  );
$("site").innerHTML = sites
  .map((id) => `<option value="${id}">${data[id].name}</option>`)
  .join("");
$("year").innerHTML = years.map((y) => `<option>${y}</option>`).join("");
$("year").value = "2022";
$("site").onchange = $("year").onchange = () => refresh(true);
$("phase").onchange = () => refresh(false);
$("back").onclick = () => choose($("site").value, year - 1);
$("next").onclick = () => choose($("site").value, year + 1);
$("day").oninput = (e) => inspect(+e.target.value);
$("april").onclick = () => inspect(start(6));
$("peak").onclick = () => inspect(rec.obs.when);
$("jump").onclick = () =>
  document.querySelector(".controls").scrollIntoView({ block: "start" });
$("score").onchange = historyBars;
$("metrics")
  .querySelectorAll("button")
  .forEach(
    (el) =>
      (el.onclick = () => {
        metric = el.dataset.k;
        refresh(false);
      }),
  );
document.querySelectorAll("[data-fix]").forEach(
  (el) =>
    (el.onclick = () => {
      const d = new Date(el.dataset.fix + "T00:00:00Z");
      metric = "s";
      choose("724", d.getUTCFullYear() + Number(d.getUTCMonth() >= 9));
      inspect(Math.round((d - date(0)) / 86400000));
      $("jump").click();
    }),
);
new ResizeObserver(() => {
  draw();
  historyBars();
}).observe($("plot"));
refresh(true);
