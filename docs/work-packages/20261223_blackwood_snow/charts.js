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
const key = (available = modes) =>
  `<div class="legend">${available.map((k) => `<button class="${k}" data-line="${k}" title="Toggle ${labels[k]} line" aria-pressed="${!hiddenLines.has(k)}"><i></i>${labels[k]}${k === "obs" ? "" : " (" + k + ")"}</button>`).join("")}</div>`;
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
function bars(title, values, max, units = "mm", ref = "Observed", digits = 2) {
  return `<div class="band"><div class="row"><strong>${title}</strong><b class="D">${sign(values.D - values.obs, digits)} ${units}</b></div>${modes.map((k) => `<div class="bar ${k}"><span>${k === "obs" ? ref : labels[k]}</span><div class="rail ${k}"><i style="width:${(100 * (values[k] ?? 0)) / max}%"></i></div><span>${num(values[k], digits)}</span></div>`).join("")}</div>`;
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
        .map((k) => `<b class="${k}"><span>${labels[k]}</span> ${num(r[k], digits)}</b>`)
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
