"use strict";
const $ = (id) => document.getElementById(id),
  db = JSON.parse($("data").textContent);
const trials = {
  continuous: [
    "Full history",
    "Each run enters with its own snowpack after the complete preceding weather history.",
  ],
  swe: [
    "Match SWE",
    "Start with observed SWE. Each run keeps its own density and snow age.",
  ],
  age: [
    "Match SWE + age",
    "Start with observed SWE and the age from daily RST. Keep each run’s density.",
  ],
  density: [
    "Match SWE + age + density",
    "Start with observed SWE and the age and density from daily RST. With no incoming precipitation, the two phase rules now give identical losses.",
  ],
  limit: [
    "Start at 350 kg/m³",
    "Use observed SWE, the age from daily RST and a starting density of 350 kg/m³. This tests immediate drainage. It is not a fitted parameter.",
  ],
};
const labels = ["SNOTEL", "RST", "Harder–Pomeroy"],
  classes = ["obs", "rst", "hp"],
  colors = ["#26343c", "#ab4606", "#00745d"];
const opts = (v, t) => new Option(t, v),
  fmt = (v, n = 2) => (v == null ? "—" : Number(v).toFixed(n));
const row = (values, tag = "td") =>
  "<tr>" +
  values.map((x) => "<" + tag + ">" + x + "</" + tag + ">").join("") +
  "</tr>";
const name = (i) => '<b class="' + classes[i] + '">' + labels[i] + "</b>";
const date = (i) =>
  new Date(Date.parse($("spell").value) + (i - 1) * 86400000)
    .toISOString()
    .slice(0, 10);
const total = (a) => a.reduce((x, y) => x + y, 0);
let series, n, plot, unit, metric, X, Y, bottom;
function populate(prefer) {
  const list = db.sites[$("site").value].spells;
  $("spell").replaceChildren(
    ...Object.entries(list).map(([date, r]) =>
      opts(date, date + " · " + (r.obs[0].length - 1) + " d"),
    ),
  );
  if (list[prefer]) $("spell").value = prefer;
  else
    $("spell").value = Object.keys(list).reduce((a, b) =>
      list[a].obs[0].length >= list[b].obs[0].length ? a : b,
    );
  refresh(true);
}
function ward() {
  $("site").value = "848";
  $("air").value = "daily";
  $("trial").value = "continuous";
  $("metric").value = "loss";
  $("period").value = "all";
  populate("2022-04-23");
}
function unpack(r) {
  const s = r[0].map((x) => x / 10000),
    depth = r[1].map((x) => (x == null ? null : x / 10000));
  return {
    s,
    depth,
    loss: s.map((x) => s[0] - x),
    rho: r[2]
      ? r[2].map((v, i) => (depth[i] > 0 ? v / 10 : null))
      : s.map((x, i) => (depth[i] > 0 && x > 0 ? x / depth[i] : null)),
    melt: r[3]?.map((x) => x / 10000),
  };
}
function refresh(reset) {
  const raw = db.sites[$("site").value].spells[$("spell").value],
    trial = $("trial").value,
    air = $("air").value;
  const get = (k) => {
    const phase = ["density", "limit"].includes(trial) ? "rst" : k;
    return unpack(raw[phase + "-" + air + "-" + trial]);
  };
  series = [unpack(raw.obs), get("rst"), get("hp")];
  n = series[0].s.length - 1;
  $("day").max = n;
  if (reset) $("day").value = n;
  $("start").textContent = date(0);
  $("end").textContent = date(n);
  $("explain").textContent = trials[trial][1];
  $("caption").textContent =
    "Whole spell · " + n + (n === 1 ? " day" : " days");
  $("table").innerHTML =
    row(
      [
        "Series",
        "Start SWE (mm)",
        "Start density (kg/m³)",
        "Applied melt (mm)",
        "SWE loss (mm)",
        "End SWE (mm)",
      ],
      "th",
    ) +
    series
      .map((s, i) =>
        row([
          name(i),
          fmt(s.s[0]),
          fmt(s.rho[0], 1),
          i ? fmt(total(s.melt)) : "—",
          fmt(s.loss[n]),
          fmt(s.s[n]),
        ]),
      )
      .join("");
  draw();
  record();
}
function draw() {
  metric = $("metric").value;
  unit = metric === "rho" ? "kg/m³" : metric === "depth" ? "m" : "mm";
  plot = series.map((a) => a[metric]);
  const vals = plot.flat().filter((v) => v != null),
    density = metric === "rho";
  const lo = Math.min(0, ...vals),
    hi = Math.max(0.01, ...vals, density ? 350 : 0);
  const raw = (hi - lo) / 4,
    mag = 10 ** Math.floor(Math.log10(raw)),
    step = mag * [1, 2, 2.5, 5, 10].find((x) => x * mag >= raw);
  const low = Math.floor(lo / step) * step,
    high = Math.ceil(hi / step) * step;
  const W = $("plot").clientWidth,
    H = W < 600 ? 246 : 288,
    L = 48,
    R = W - 26,
    T = 23,
    B = (bottom = H - 25);
  X = (i) => L + ((R - L) * i) / n;
  Y = (v) => B - ((B - T) * (v - low)) / (high - low);
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${$("metric").selectedOptions[0].text} from ${date(0)} to ${date(n)}">`;
  const line = (x, y, u, v, c, extra = "") =>
    `<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${c}" ${extra}/>`;
  const text = (x, y, s, a = "middle") =>
    `<text x="${x}" y="${y}" text-anchor="${a}">${s}</text>`;
  svg += text(L - 6, 14, unit, "end");
  for (let y = low; y <= high + step / 10; y += step)
    svg +=
      line(L, Y(y), R, Y(y), y === 0 ? "#95a7ac" : "#dae3e5") +
      text(L - 6, Y(y) + 4, Number(y.toPrecision(6)), "end");
  if (density)
    svg +=
      line(L, Y(350), R, Y(350), "#72848a", 'stroke-dasharray="5 5"') +
      text(R, 14, "Release threshold · 350 kg/m³", "end");
  const ticks = Math.min(n, Math.max(1, Math.floor((R - L) / 62)));
  for (let j = 0; j <= ticks; j++) {
    const i = Math.round((j * n) / ticks);
    svg +=
      line(X(i), B, X(i), B + 5, "#91a2a8") +
      text(X(i), B + 18, date(i).slice(5));
  }
  plot.forEach((v, k) => {
    let d = "",
      start = true;
    v.forEach((z, i) => {
      if (z == null) {
        start = true;
        return;
      }
      d += (start ? "M" : "L") + X(i) + "," + Y(z);
      start = false;
      if (n < 12 || v[i - 1] == null || v[i + 1] == null)
        svg += `<circle cx="${X(i)}" cy="${Y(z)}" r="${3.2 - k * 0.5}" fill="${colors[k]}"/>`;
    });
    svg += `<path d="${d}" stroke="${colors[k]}" stroke-width="${[2.5, 3.2, 2.4][k]}" fill="none" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="${["none", "8 4", "2 4"][k]}"/>`;
  });
  $("plot").innerHTML = svg + '<g id="marker"></g></svg>';
  const move = (e) =>
    inspect(
      Math.min(
        n,
        Math.max(
          0,
          Math.round(
            (n * (e.clientX - $("plot").getBoundingClientRect().left - L)) /
              (R - L),
          ),
        ),
      ),
    );
  $("plot").onpointerdown = move;
  $("plot").onpointermove = (e) => {
    if (e.pointerType === "mouse" || e.buttons) move(e);
  };
  $("note").textContent = density
    ? "SNOTEL density is an estimate from SWE divided by depth. The instruments sample different footprints."
    : "Move across the chart or use the arrow keys on the slider to inspect a date.";
  inspect(+$("day").value);
}
function inspect(i) {
  $("day").value = i;
  $("day").setAttribute("aria-valuetext", date(i));
  $("marker").innerHTML =
    `<line x1="${X(i)}" y1="20" x2="${X(i)}" y2="${bottom}" stroke="#556e78"/>`;
  $("numbers").innerHTML =
    "<div>Local date<strong>" +
    date(i) +
    "</strong></div>" +
    plot
      .map(
        (a, k) =>
          "<div>" +
          name(k) +
          "<strong>" +
          (a[i] == null
            ? "—"
            : fmt(a[i], metric === "depth" ? 3 : 2) + " " + unit) +
          "</strong></div>",
      )
      .join("");
}
function record() {
  const air = $("air").value,
    m = $("period").value;
  const group = m === "all" ? db.dry : db.months.filter((r) => r.month == m);
  const get = (t, k) =>
    group.find((r) => r.case === k + "-" + air && r.trial === t);
  const ref = get("continuous", "rst"),
    peak = Math.max(...group.map((r) => Math.max(r.rm, r.loss)));
  $("summary").innerHTML =
    "Across <b>" +
    ref.days.toLocaleString("en-US") +
    " station-days</b>, mean SNOTEL loss was <b>" +
    fmt(ref.loss) +
    " mm/day</b>. In the full histories, " +
    name(1) +
    " released " +
    fmt(ref.rm) +
    " and " +
    name(2) +
    " released " +
    fmt(get("continuous", "hp").rm) +
    " mm/day.";
  $("bars").innerHTML = Object.entries(trials)
    .map(([t, desc]) => {
      const pair = [get(t, "rst"), get(t, "hp")];
      return (
        `<button data-trial="${t}" aria-pressed="${t === $("trial").value}" aria-label="${desc[0]}, RST ${fmt(pair[0].rm)}, Harder–Pomeroy ${fmt(pair[1].rm)} mm per day"><span>${desc[0]}</span><span class="scale">` +
        pair
          .map(
            (r, i) =>
              `<span class="track"><span class="fill" style="background:${colors[i + 1]};width:${(r.rm / peak) * 100}%"><b style="color:${colors[i + 1]}">${fmt(r.rm)}</b></span></span>`,
          )
          .join("") +
        `<i style="left:${(ref.loss / peak) * 100}%"></i></span></button>`
      );
    })
    .join("");
  $("bars")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          $("trial").value = b.dataset.trial;
          refresh(false);
          $("trial").focus();
        }),
    );
  const pick = (r, t) => r.case === "rst-" + air && r.trial === t;
  $("months").innerHTML =
    row(
      [
        "Month",
        "Station-days",
        "SNOTEL",
        "Release at 350",
        "Bias",
        "95% interval",
      ],
      "th",
    ) +
    db.months
      .filter((r) => pick(r, "limit"))
      .map((r) => {
        const ci = db.intervals.find(
          (q) => pick(q, "limit") && q.month == r.month,
        );
        return row([
          ["March", "April", "May"][r.month - 3],
          r.days,
          fmt(r.loss),
          fmt(r.rm),
          fmt(ci.bias),
          fmt(ci.low) + " to " + fmt(ci.high),
        ]);
      })
      .join("");
  const wet = db.wet.filter((r) => r.case.endsWith(air)).reverse();
  $("wet").innerHTML =
    row(
      [
        "Phase",
        "Opening pack",
        "Precip.",
        "Snow",
        "Rain",
        "Rain held",
        "Release",
        "SWE gain",
      ],
      "th",
    ) +
    wet
      .sort(
        (a, b) =>
          a.case.localeCompare(b.case) * -1 || a.trial.localeCompare(b.trial),
      )
      .map((r) =>
        row([
          name(r.case.startsWith("hp") ? 2 : 1),
          r.trial === "history" ? "Full history" : "RST daily",
          ...[r.p, r.snow, r.rain, r.held, r.rm, r.gain].map((x) => fmt(x)),
        ]),
      )
      .join("");
  $("wetnote").textContent =
    "Mean observed SWE gain was " +
    fmt(wet[0].obs_gain) +
    " mm/day. Gauge precipitation averaged " +
    fmt(wet[0].obs_p) +
    " mm/day, compared with " +
    fmt(wet[0].p) +
    " in the runs. This difference limits attribution to snow physics.";
}
$("save").onclick = () => {
  const rows = [
    [
      "site",
      "date",
      "temperature",
      "trial",
      "series",
      "swe_mm",
      "depth_m",
      "bulk_density_kg_m3",
      "applied_melt_mm",
      "cumulative_loss_mm",
    ],
  ];
  for (let i = 0; i <= n; i++)
    series.forEach((a, k) =>
      rows.push([
        $("site").value,
        date(i),
        $("air").value,
        $("trial").value,
        labels[k],
        a.s[i],
        a.depth[i],
        a.rho[i],
        a.melt?.[i - 1],
        fmt(a.loss[i]),
      ]),
    );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([rows.map((r) => r.join(",")).join("\n") + "\n"], {
      type: "text/csv",
    }),
  );
  a.download = "retention-" + $("site").value + "-" + date(1) + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("site").replaceChildren(
  ...Object.entries(db.sites).map(([k, v]) => opts(k, v.name)),
);
$("trial").replaceChildren(
  ...Object.entries(trials).map(([k, v]) => opts(k, v[0])),
);
$("site").onchange = () => populate($("spell").value);
$("spell").onchange = () => refresh(true);
$("trial").onchange = $("air").onchange = () => refresh(false);
$("period").onchange = record;
$("ward").onclick = ward;
$("day").oninput = () => inspect(+$("day").value);
$("metric").onchange = draw;
ward();
new ResizeObserver(draw).observe($("plot"));
