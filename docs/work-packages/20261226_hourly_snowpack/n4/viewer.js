"use strict";
const $ = (id) => document.getElementById(id);
const data = JSON.parse($("data").textContent);
const cases = ["legacy", "phase", "pack", "both"];
const lines = ["obs", ...cases];
const labels = ["Observed", "Legacy", "Phase only", "Pack only", "Both"];
const colors = ["#172f39", "#ab4606", "#85519c", "#276794", "#00745d"];
const patterns = [[], [7, 3], [2, 3], [9, 3, 2, 3], []];
const fmt = (n, d = 1) => (n == null ? "—" : n.toFixed(d));
const selected = (x) =>
  x.weather === $("weather").value && x.mode === $("mode").value;
let current,
  station,
  series,
  request = 0;
const options = (id, values, retain) => {
  const el = $(id);
  el.replaceChildren(...values.map(([v, t]) => new Option(t, v)));
  if (values.some(([v]) => v == retain)) el.value = retain;
};
function scores() {
  const metric = $("metric").value;
  const weather = $("weather").value;
  const available = data.stations.filter((x) => x.weather === weather);
  const digits = metric === "depth" ? 3 : 1;
  const row = (t, values, style = "") => {
    const v = cases.map((c) => values.find((x) => x.case === c)?.[metric]);
    const delta = v[3] != null && v[0] != null ? v[3] - v[0] : null;
    return (
      '<tr class="' +
      style +
      '"><td>' +
      t +
      "</td>" +
      [...v, delta].map((n) => "<td>" + fmt(n, digits) + "</td>").join("") +
      "</tr>"
    );
  };
  let body = "",
    ci = [];
  for (const group of ["Tahoe", "expansion"]) {
    const list = available.filter((x) => x.group === group);
    if (!list.length) continue;
    const summary = data.summary.filter(
      (x) => selected(x) && x.group === group,
    );
    const name = group === "Tahoe" ? "Tahoe" : "Expansion";
    body += row(
      "<b>" + name + " · " + (summary[0]?.n || 0) + " paired</b>",
      summary,
      "selected",
    );
    for (const s of list) {
      body += row(
        '<button data-site="' + s.id + '">' + s.name + "</button>",
        data.sites.filter((x) => selected(x) && x.id === s.id),
      );
    }
    const interval = data.intervals.find(
      (x) =>
        selected(x) &&
        x.group === group &&
        x.field === metric &&
        x.change === "both-legacy",
    );
    if (interval)
      ci.push(
        name +
          " " +
          fmt(interval.lower, digits) +
          " to " +
          fmt(interval.upper, digits),
      );
  }
  $("scores").innerHTML =
    "<thead><tr><th>Station</th>" +
    labels
      .slice(1)
      .map((t) => "<th>" + t + "</th>")
      .join("") +
    "<th>Both − legacy</th></tr></thead><tbody>" +
    body +
    "</tbody>";
  $("ci").textContent = ci.length
    ? "95% paired winter intervals for the change in MAE · " + ci.join(" · ")
    : "";
  const failed = data.failures.filter((x) =>
    x.key.startsWith(weather + "-" + $("mode").value + "-"),
  );
  $("note").textContent = failed.length
    ? failed.length +
      " distributed histories stopped on water balance. Select standard for all four treatments at each site. Dashes mean unavailable."
    : "";
  $("scores")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          $("site").value = b.dataset.site;
          load();
          $("site").focus();
        }),
    );
}
function update() {
  scores();
  const list = data.stations.filter((x) => x.weather === $("weather").value);
  options(
    "site",
    list.map((x) => [x.id, x.name]),
    $("site").value || 679,
  );
  load();
}
async function load() {
  const version = ++request;
  station = data.stations.find(
    (x) => x.id == $("site").value && x.weather === $("weather").value,
  );
  const years = Array.from(
    { length: station.end - station.start - 2 },
    (_, i) => station.end - i,
  );
  options(
    "year",
    years.map((y) => [y, y]),
    $("year").value || 2011,
  );
  series = null;
  current = null;
  $("read").textContent = "Loading daily values…";
  const raw = atob(data.blocks[station.id + station.weather]);
  const bytes = Uint8Array.from(raw, (c) => c.charCodeAt(0));
  const stream = new Blob([bytes])
    .stream()
    .pipeThrough(new DecompressionStream("gzip"));
  const source = await new Response(stream).json();
  if (version !== request) return;
  current = source;
  winter();
}
function winter() {
  if (!current) return;
  const yr = +$("year").value,
    start = Date.UTC(yr - 1, 9, 1);
  const offset = (start - Date.UTC(station.start + 2, 9, 1)) / 86400000;
  const n = (Date.UTC(yr, 9, 1) - start) / 86400000;
  const field = $("field").selectedIndex;
  const mode = $("mode").value;
  series = lines.map((id, i) => {
    const rows = current[i ? mode + id : id];
    return rows && (i || field < 2)
      ? rows.slice(offset, offset + n).map((x) => x[field])
      : null;
  });
  $("day").max = n - 1;
  const obs = series[0]?.filter((y) => y != null).length;
  $("sample").textContent =
    (field < 2
      ? obs + " of " + n + " observed days. "
      : "Modeled arrivals and release only. ") +
    (series.slice(1).some((v) => !v)
      ? "Incomplete distributed comparison. Select standard to see all four."
      : "");
  $("legend").innerHTML = labels
    .map((label, i) =>
      series[i]
        ? '<label><input type="checkbox" id="line' +
          i +
          '" checked><i style="border-color:' +
          colors[i] +
          ";border-top-style:" +
          (i === 2 ? "dotted" : i === 1 || i === 3 ? "dashed" : "solid") +
          '"></i>' +
          label +
          "</label>"
        : "",
    )
    .join("");
  $("legend").onchange = draw;
  draw();
}
function draw() {
  if (!series) return;
  const el = $("plot"),
    ctx = el.getContext("2d"),
    w = el.clientWidth,
    h = el.clientHeight,
    scale = window.devicePixelRatio || 1;
  el.width = w * scale;
  el.height = h * scale;
  ctx.scale(scale, scale);
  ctx.font = "12px system-ui";
  const n = +$("day").max + 1,
    day = +$("day").value;
  const year = +$("year").value,
    start = Date.UTC(year - 1, 9, 1);
  const x = (i) => 46 + (i * (w - 56)) / (n - 1);
  const peak = Math.max(0, ...series.flat().filter((v) => v != null));
  const step = Math.pow(10, Math.floor(Math.log10((peak || 1) / 4)));
  const top = 4 * step * Math.ceil((peak || 1) / (4 * step));
  const y = (v) => h - 28 - ((h - 44) * v) / top;
  ctx.fillStyle = "#49636b";
  ctx.textAlign = "right";
  for (let j = 0; j <= 4; j++) {
    const value = (top * j) / 4;
    ctx.fillText(+value.toPrecision(4), 40, y(value) + 4);
    ctx.strokeStyle = "#d3dfe1";
    ctx.beginPath();
    ctx.moveTo(46, y(value));
    ctx.lineTo(w - 10, y(value));
    ctx.stroke();
  }
  ctx.textAlign = "left";
  for (let i = 0; i < 12; i += w < 570 ? 2 : 1) {
    const d = new Date(Date.UTC(year - 1, 9 + i, 1));
    ctx.fillText(
      d.toISOString().slice(5, 7) === "10"
        ? "Oct"
        : [
            "Nov",
            "Dec",
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
          ][i - 1],
      x((d - start) / 86400000) - 6,
      h - 6,
    );
  }
  ctx.strokeStyle = "#647980";
  ctx.beginPath();
  ctx.moveTo(x(day), 10);
  ctx.lineTo(x(day), h - 26);
  ctx.stroke();
  const digits = $("field").selectedIndex === 1 ? 3 : 1;
  let read = new Date(start + day * 86400000).toISOString().slice(0, 10);
  for (const i of [1, 2, 3, 4, 0]) {
    const a = series[i];
    if (!a || !$("line" + i).checked) continue;
    ctx.strokeStyle = ctx.fillStyle = colors[i];
    ctx.setLineDash(patterns[i]);
    ctx.lineWidth = i === 0 || i === 4 ? 2.4 : 1.8;
    ctx.beginPath();
    a.forEach((v, k) => {
      if (v == null) return;
      if (a[k - 1] == null) {
        ctx.moveTo(x(k), y(v));
        if (a[k + 1] == null) ctx.fillRect(x(k) - 1, y(v) - 1, 3, 3);
      } else ctx.lineTo(x(k), y(v));
    });
    ctx.stroke();
    ctx.setLineDash([]);
    if (a[day] != null) {
      ctx.beginPath();
      ctx.arc(x(day), y(a[day]), 3, 0, Math.PI * 2);
      ctx.fill();
    }
    read += " · " + labels[i] + " " + fmt(a[day], digits);
  }
  $("read").textContent = read + " " + (digits === 3 ? "m" : "mm");
}
$("plot").onpointermove = (e) => {
  if (!series) return;
  $("day").value = Math.round(
    ((e.offsetX - 46) / ($("plot").clientWidth - 56)) * $("day").max,
  );
  draw();
};
$("day").oninput = draw;
$("field").onchange = $("year").onchange = winter;
$("site").onchange = load;
$("mode").onchange = () => {
  scores();
  winter();
};
$("weather").onchange = update;
$("metric").onchange = scores;
window.addEventListener("resize", draw);
update();
