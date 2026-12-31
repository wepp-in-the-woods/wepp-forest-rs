const el = (id) => document.getElementById(id),
  value = (id) => el(id).value;
const num = (x, p = 1) =>
    x.toLocaleString("en-US", {
      minimumFractionDigits: p,
      maximumFractionDigits: p,
    }),
  signed = (x, p = 1) => (x > 0 ? "+" : "") + num(x, p),
  metres = (x) => num(x / 1000, 3) + " m";
const keys = ["depth", "wp", "fc", "upper", "plant", "drain", "active"],
  labels = [
    "Soil depth",
    "Wilting point",
    "Field capacity",
    "Upper water limit",
    "Plant-available",
    "Drainable",
    "Above wilting",
  ];
const names = {
  limit: "Mean → 1.8 m limit",
  survey: "Keep mapped restrictions",
  full: "Full mean",
  cut: "Shorten only",
  pixel: "1.8 m limit → mean",
};
const choices = {
  limit:
    "Average all terrain cells in an OFE, then apply D6’s 1.8 m limit. Extend the deepest layer if needed.",
  full: "Use the full terrain mean. Continuing the last layer beyond 1.8 m is hypothetical and exceeds D6’s limit.",
  survey:
    "Apply the 1.8 m limit and allow no extension below profiles with a mapped restriction. Cedar has no such flags in these soils. Its separate conductivity map gives no contact depth.",
  cut: "Retain the shallower of the terrain mean and the existing D6 profile. This assumes no storage below the profile.",
  pixel:
    "Limit each cell to 1.8 m before taking the OFE mean. This tests how much deep cells offset shallow ones.",
};
let data,
  b,
  m,
  policy,
  scenario,
  index = 0,
  grid,
  locations;
const text = (id, t) => (el(id).textContent = t);
const table = (heads, rows, win = -1) =>
  "<table><thead><tr>" +
  heads.map((h) => "<th>" + h + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r, i) =>
        '<tr class="' +
        (i === win ? "win" : "") +
        '">' +
        r.map((x) => "<td>" + x + "</td>").join("") +
        "</tr>",
    )
    .join("") +
  "</tbody></table>";
function selectBasin() {
  b = data[value("basin")];
  index = 0;
  const [h, w] = b.shape;
  grid = new Uint16Array(h * w);
  locations = b.ofes.map(() => []);
  let pos = 0;
  for (const [id, len] of b.cells) {
    grid.fill(id, pos, pos + len);
    pos += len;
  }
  grid.forEach((id, i) => {
    if (id) locations[id - 1].push(i);
  });
  el("hill").replaceChildren(
    ...Array.from(new Set(b.ofes.map((f) => f.hill)), (x) => new Option(x, x)),
  );
  const dx = value("basin") === "cedar" ? 10 : 30;
  text(
    "extent",
    num(b.ofes.length, 0) +
      " OFEs across " +
      el("hill").length +
      " hillslopes. North is up. Each terrain cell spans " +
      dx +
      " m. Map width is " +
      num((w * dx) / 1000, 2) +
      " km. Blank space within the terrain includes channels and excluded cells.",
  );
  render();
}
function render() {
  m = value("model");
  policy = value("policy");
  scenario = b.models[m][policy];
  const s = scenario.summary;
  text(
    "choice",
    choices[policy] +
      (m === "NASD"
        ? " Warning: " +
          num(s.at100_pixel_pct) +
          "% of terrain cells return exactly 0.1 m."
        : ""),
  );
  el("stats").innerHTML = [
    ["SSURGO mean", metres(s.ssurgo_mm)],
    ["Raw " + m + " mean", metres(s.raw_mm)],
    ["Assigned mean", metres(s.depth_new_mm)],
    ["Δ drainable", signed(s.drain_delta_mm) + " mm"],
  ]
    .map(([label, v]) => '<div class="box">' + label + "<b>" + v + "</b></div>")
    .join("");
  text(
    "lead",
    num(s.shallower_pct) +
      "% of hillslope area has a shallower " +
      m +
      " estimate than the survey profile. With this assignment, " +
      num(s.extended_pct) +
      "% of the area requires an extension below the D6 profile. Drainable capacity changes by " +
      signed((100 * s.drain_delta_mm) / s.drain_base_mm) +
      "%.",
  );
  const bins = [0, 500, 1000, 1500, 1800, 2000, 2500, 3000, Infinity];
  el("bars").innerHTML = bins
    .slice(1)
    .map((hi, i) => {
      let vals = ["ssurgo_mm", m + "_mm"].map(
        (k) =>
          (100 *
            b.ofes.reduce(
              (a, f) => a + (f[k] >= bins[i] && f[k] < hi ? f.area_m2 : 0),
              0,
            )) /
          s.area_m2,
      );
      return (
        '<div class="bin"><span>' +
        (hi === Infinity ? "≥3 m" : bins[i] / 1000 + "–" + hi / 1000 + " m") +
        "</span><div>" +
        vals
          .map(
            (v, j) =>
              '<i style="background:' +
              (j ? "#007665" : "#43536c") +
              ";width:" +
              v +
              '%"></i>',
          )
          .join("") +
        "</div><span>" +
        vals.map((v) => num(v) + "%").join(" / ") +
        "</span></div>"
      );
    })
    .join("");
  text(
    "dist",
    "Bars span 0–100% of modeled hillslope area. Bins include the lower bound. The middle 80% of " +
      m +
      " OFE estimates by area spans " +
      metres(s.p10) +
      " to " +
      metres(s.p90) +
      " with a median of " +
      metres(s.median) +
      ".",
  );
  text(
    "budgetTitle",
    m +
      " · " +
      names[policy] +
      " · " +
      num(s.area_m2 / 1e6, 3) +
      " km² of soil",
  );
  el("budget").innerHTML = table(
    ["Storage", "D6 (mm)", "Assigned (mm)", "Δ mm", "Δ %", "Δ million m³"],
    keys.slice(1).map((k, i) => {
      const v = s[k + "_base_mm"],
        d = s[k + "_delta_mm"];
      return [
        labels[i + 1],
        num(v),
        num(v + d),
        signed(d),
        signed((100 * d) / v),
        signed((d * s.area_m2) / 1e9, 3),
      ];
    }),
    4,
  );
  text(
    "loss",
    "Shorter profiles contribute " +
      signed(s.drain_loss_mm) +
      " mm and extensions contribute " +
      signed(s.drain_gain_mm) +
      " mm to the basin change in drainable capacity. " +
      (s.restricted_pct
        ? num(s.restricted_gain_mm) +
          " mm of the gains come from extending profiles with a mapped restriction. "
        : "") +
      "Values use D6 hillslope areas. Channel area is excluded.",
  );
  function compare(id, mode, options) {
    const list = Object.keys(options);
    el(id).innerHTML = table(
      [
        mode === "model" ? "Model" : "Assignment",
        "Assigned m",
        "Δ plant mm",
        "Δ drain mm",
        "Δ upper mm",
      ],
      list.map((k) => {
        const row = (mode === "model" ? b.models[k][policy] : b.models[m][k])
          .summary;
        return [
          '<button data-key="' + k + '">' + options[k] + "</button>",
          num(row.depth_new_mm / 1000, 3),
          signed(row.plant_delta_mm),
          signed(row.drain_delta_mm),
          signed(row.upper_delta_mm),
        ];
      }),
      list.indexOf(value(mode)),
    );
    el(id)
      .querySelectorAll("button")
      .forEach(
        (btn) =>
          (btn.onclick = () => {
            el(mode).value = btn.dataset.key;
            render();
            el(id)
              .querySelector('[data-key="' + btn.dataset.key + '"]')
              .focus({ preventScroll: true });
          }),
      );
  }
  compare("compare", "model", { CESD: "CESD", ESD: "ESD", NASD: "NASD" });
  compare("limits", "policy", names);
  text("modelTitle", "Same assignment · " + names[policy]);
  text("depthTitle", "Same terrain estimate · " + m);
  text(
    "scaleNote",
    num(s.under500_pixel_pct, 2) +
      "% of mapped pixels are shallower than 0.5 m. After averaging by OFE, " +
      num(s.shallow_ofe_pct, 2) +
      "% of modeled hillslope area has a raw mean below 0.5 m. " +
      num(s.above1800_pct) +
      "% exceeds 1.8 m.",
  );
  inspect(index);
}
function inspect(i) {
  index = i;
  const f = b.ofes[i],
    v = scenario.values[i],
    a = b.base[i];
  el("hill").value = f.hill;
  el("ofe").replaceChildren(
    ...b.ofes
      .filter((x) => x.hill === f.hill)
      .map((x) => new Option(x.ofe, x.ofe)),
  );
  el("ofe").value = f.ofe;
  text(
    "info",
    "Map unit " +
      f.mukey +
      " · " +
      (f.restriction === "-" ? "No survey restriction" : f.restriction) +
      " · " +
      num(f.area_m2, 0) +
      " m² · " +
      f.pixels +
      " cells. Survey bottom " +
      metres(f.ssurgo_mm) +
      ". Raw " +
      m +
      " mean " +
      metres(f[m + "_mm"]) +
      ". " +
      num((100 * f[m + "_under500"]) / f.pixels) +
      "% of cells below 0.5 m.",
  );
  el("detail").innerHTML = table(
    ["mm", "D6", "Assigned", "Change"],
    labels.map((x, j) => [x, num(a[j]), num(v[j]), signed(v[j] - a[j])]),
    +value("metric"),
  );
  draw();
}
function draw() {
  const j = +value("metric"),
    raw = value("which") === "raw",
    lim = j === 4 ? 150 : 600;
  text("diff", "Δ " + labels[j].toLowerCase() + " · mm");
  text("prediction", m + (raw ? " mean" : " assigned") + " · m");
  for (const id of ["soil", "terrain", "change"]) {
    const c = el(id),
      [h, w] = b.shape,
      ctx = c.getContext("2d"),
      diff = id === "change";
    c.width = w;
    c.height = h;
    const stops = diff
      ? [
          [163, 62, 14],
          [255, 238, 196],
          [245, 247, 247],
          [135, 206, 194],
          [0, 85, 82],
        ]
      : [
          [255, 226, 163],
          [206, 178, 120],
          [107, 158, 143],
          [39, 107, 126],
          [32, 49, 89],
        ];
    if (!c.nextElementSibling)
      c.insertAdjacentHTML(
        "afterend",
        '<div class="ramp"></div><div class="scale"></div>',
      );
    c.nextElementSibling.style.background =
      "linear-gradient(to right," +
      stops.map((rgb) => "rgb(" + rgb + ")").join(",") +
      ")";
    c.nextElementSibling.nextElementSibling.innerHTML = (
      diff ? ["−" + lim, "0", "+" + lim] : ["0", "1.5", "3"]
    )
      .map((t) => "<span>" + t + "</span>")
      .join("");
    const colors = b.ofes.map((f, i) => {
      const x = diff
        ? 0.5 + (scenario.values[i][j] - b.base[i][j]) / (2 * lim)
        : (id === "soil"
            ? f.ssurgo_mm
            : raw
              ? f[m + "_mm"]
              : scenario.values[i][0]) / 3000;
      const z = Math.min(4, Math.max(0, 4 * x)),
        k = Math.min(3, Math.floor(z));
      return stops[k].map((a, q) => a + (stops[k + 1][q] - a) * (z - k));
    });
    const im = ctx.createImageData(w, h);
    grid.forEach((v, k) => {
      if (v) {
        im.data.set(colors[v - 1], 4 * k);
        im.data[4 * k + 3] = 255;
      }
    });
    ctx.putImageData(im, 0, 0);
    const point = locations[index][Math.floor(locations[index].length / 2)];
    ctx.beginPath();
    ctx.arc(
      (point % w) + 0.5,
      Math.floor(point / w) + 0.5,
      w * 0.021,
      0,
      Math.PI * 2,
    );
    for (const [color, width] of [
      ["white", 0.011],
      ["#172637", 0.005],
    ]) {
      ctx.lineWidth = width * w;
      ctx.strokeStyle = color;
      ctx.stroke();
    }
    c.onclick = (e) => {
      const r = c.getBoundingClientRect(),
        x = Math.floor(((e.clientX - r.left) * w) / r.width),
        y = Math.floor(((e.clientY - r.top) * h) / r.height);
      if (grid[y * w + x]) inspect(grid[y * w + x] - 1);
    };
  }
}
function download(rows, title) {
  const cols = Object.keys(rows[0]),
    url = URL.createObjectURL(
      new Blob(
        [
          [
            cols.join(","),
            ...rows.map((r) => cols.map((k) => r[k]).join(",")),
          ].join("\n") + "\n",
        ],
        { type: "text/csv" },
      ),
    );
  const a = document.createElement("a");
  a.href = url;
  a.download = title + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
el("download").onclick = () =>
  download(
    b.ofes.map((f, i) => {
      const r = { ...f, model: m, policy };
      keys.forEach((k, j) => {
        r[k + "_base_mm"] = b.base[i][j];
        r[k + "_new_mm"] = scenario.values[i][j];
        r[k + "_delta_mm"] = +(r[k + "_new_mm"] - r[k + "_base_mm"]).toFixed(6);
      });
      r.drain_delta_m3 = (r.drain_delta_mm * f.area_m2) / 1000;
      return r;
    }),
    [value("basin"), m, policy].join("-"),
  );
el("summaries").onclick = () =>
  download(
    Object.values(data).flatMap((x) =>
      Object.values(x.models).flatMap((y) =>
        Object.values(y).map((v) => v.summary),
      ),
    ),
    "regolith-summary",
  );
el("basin").onchange = selectBasin;
for (const id of ["model", "policy"]) el(id).onchange = render;
for (const id of ["metric", "which"]) el(id).onchange = () => inspect(index);
for (const id of ["hill", "ofe"])
  el(id).onchange = () =>
    inspect(
      b.ofes.findIndex(
        (f) =>
          f.hill === +value("hill") &&
          (id === "hill" || f.ofe === +value("ofe")),
      ),
    );
(async () => {
  try {
    const bytes = Uint8Array.from(atob(el("payload").textContent), (x) =>
      x.charCodeAt(0),
    );
    data = await new Response(
      new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).json();
    selectBasin();
    el("loading").hidden = true;
    el("content").hidden = false;
  } catch (e) {
    text("loading", "Unable to open results. " + e);
    throw e;
  }
})();
