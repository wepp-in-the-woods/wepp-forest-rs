"use strict";
const el = (id) => document.getElementById(id);
const data = JSON.parse(el("data").textContent);
const clock = (t) =>
  t == null
    ? null
    : 7 +
      Math.floor(t / 24) +
      " Jan " +
      String(t % 24).padStart(2, "0") +
      ":00";
const label = (id) => el(id).selectedOptions[0].textContent;
const numeric = new Intl.NumberFormat("en-US", { maximumFractionDigits: 3 });
function fmt(v) {
  if (v == null) return "Unavailable";
  if (typeof v === "string") return v;
  if (v !== 0 && Math.abs(v) < 0.001) return v.toExponential(2);
  return numeric.format(v || 0);
}
async function decode(key) {
  const bytes = Uint8Array.from(atob(data.records[key]), (c) =>
    c.charCodeAt(0),
  );
  const stream = new Blob([bytes])
    .stream()
    .pipeThrough(new DecompressionStream("deflate"));
  return new Response(stream).json();
}
function intervals(layout, spatial, units) {
  return layout.flatMap(([start, end, width], i) => {
    const dx = (end - start) / 100,
      divisor = [1, dx, dx * width][units];
    return spatial[i].map(([up, down], j) => [
      i + 1,
      start + j * dx,
      start + (j + 1) * dx,
      up / divisor,
      down / divisor,
    ]);
  });
}
function profile({ name, rows, layout }, limit, unit, table) {
  const x = (m) => 54 + m * 1.28,
    y = (v) => 125 - (95 * v) / limit;
  const title = name + " · Seven days from divide to outlet (" + unit + ")";
  let svg = '<path d="M54 125H438" stroke="#34484a"/>';
  for (const [start] of layout) {
    svg +=
      '<path d="M' +
      x(start) +
      ' 25v200" stroke="#849298" stroke-dasharray="2 4"/>';
  }
  for (const m of [0, 100, 200, 300]) {
    svg +=
      '<text x="' + x(m) + '" y="245" text-anchor="middle">' + m + "</text>";
  }
  for (const sign of [-1, 0, 1]) {
    svg +=
      '<text x="49" y="' +
      (5 + y(sign * limit)) +
      '" text-anchor="end">' +
      Number((Math.abs(sign) * limit).toPrecision(3)) +
      "</text>";
  }
  svg +=
    '<text x="246" y="268" text-anchor="middle">Distance downhill (m)</text>';
  function line(column, sign, style) {
    const path = rows
      .map((r, i) => (i ? "V" : "M54 ") + y(sign * r[column]) + "H" + x(r[2]))
      .join("");
    if (rows.some((r) => r[column] > 0))
      svg +=
        '<path d="' + path + '" fill="none" stroke-width="2.5" ' + style + "/>";
  }
  line(3, 1, 'stroke="#ab4606"');
  line(4, -1, 'stroke="#006755" stroke-dasharray="6 3"');
  function peak(i, what) {
    const p = rows.reduce((a, b) => (a[i] >= b[i] ? a : b));
    return p[i] === 0
      ? "No " + what + "."
      : "Maximum " +
          what +
          " of " +
          fmt(p[i]) +
          " " +
          unit +
          " at " +
          fmt(p[1]) +
          "–" +
          fmt(p[2]) +
          " m.";
  }
  return (
    "<figure><figcaption>" +
    title +
    '</figcaption><div class="legend"><span class="a">Above · pickup</span><span class="b">Below · settling</span></div><svg aria-hidden="true" viewBox="0 0 465 280">' +
    svg +
    "</svg><p>" +
    peak(3, "pickup") +
    " " +
    peak(4, "settling") +
    "</p><details><summary>Read all " +
    rows.length +
    " intervals for " +
    name +
    "</summary>" +
    table(
      title,
      [
        "Section and interval",
        "Start (m)",
        "End (m)",
        "Pickup (" + unit + ")",
        "Settled (" + unit + ")",
      ],
      rows.map(([i, ...r], j) => [i + " · " + ((j % 100) + 1), ...r]),
    ) +
    "</details></figure>"
  );
}
let version = 0,
  download;
async function update() {
  const current = ++version;
  const shape = el("shape").value,
    weather = el("weather").value,
    schedule = el("schedule").value;
  const hour = Number(el("hour").value),
    units = Number(el("units").value);
  const context = [
    label("shape"),
    label("weather"),
    label("schedule"),
    clock(hour),
  ];
  el("prev").setAttribute("aria-disabled", hour === 0);
  el("next").setAttribute("aria-disabled", hour === 167);
  el("export").removeAttribute("href");
  if (download) URL.revokeObjectURL(download);
  const pair = await Promise.all(
    ["left", "right"].map(async (id, i) => {
      const plan = shape + "-" + el(id).value,
        key = schedule + "/" + plan + "-" + weather;
      const [hours, spatial] = await decode(key),
        layout = data.layouts[plan];
      return {
        name: i + 1 + " · " + label(id),
        v: data.totals[key],
        layout,
        h: hours[hour],
        rows: intervals(layout, spatial, units),
      };
    }),
  );
  if (current !== version) return;
  const csv = [
    [
      "Hillside",
      "Weather",
      "Schedule",
      "Selected hour",
      "Table",
      "Row",
      "Column",
      "Value",
    ],
  ];
  function table(title, headers, records) {
    const head = headers.map((h) => '<th scope="col">' + h + "</th>").join("");
    const body = records
      .map(([name, ...values]) => {
        const cells = values
          .map((v, i) => {
            csv.push([
              ...context,
              title,
              name,
              headers[i + 1],
              v ?? "Unavailable",
            ]);
            return "<td>" + fmt(v) + "</td>";
          })
          .join("");
        return '<tr><th scope="row">' + name + "</th>" + cells + "</tr>";
      })
      .join("");
    return (
      '<div class="scroller" tabindex="0" role="region" aria-label="' +
      title +
      '"><table><caption>' +
      title +
      "</caption><thead><tr>" +
      head +
      "</tr></thead><tbody>" +
      body +
      "</tbody></table></div>"
    );
  }
  el("week").innerHTML = table(
    "Seven days at the outlet and on the hillside",
    [
      "Plan",
      "Outflow (m³)",
      "Peak (m³/s)",
      "Peak hour",
      "Pickup (kg)",
      "Settled (kg)",
      "Delivered (kg)",
      "Internal return (m³)",
      "Soil water at 06:00 on 7 January (m³)",
    ],
    pair.map(({ name, v }) => [
      name,
      v.outlet_m3,
      v.peak_l_s / 1000,
      clock(v.peak_hour),
      v.gain_kg,
      v.loss_kg,
      v.outlet_kg,
      v.internal_return_m3,
      v.opening_0600_m3,
    ]),
  );
  const max = Math.max(
    ...pair.flatMap((p) => p.rows.map((r) => Math.max(r[3], r[4]))),
  );
  const limit = max
    ? Number(max.toPrecision(3)) + 10 ** (Math.floor(Math.log10(max)) - 2)
    : 1;
  el("profiles").innerHTML = pair
    .map((p) => profile(p, limit, ["kg", "kg/m", "kg/m²"][units], table))
    .join("");
  el("local").innerHTML = pair
    .map(({ name, h, layout }) => {
      const title = name + " · " + clock(hour);
      const section = (i) =>
        i + 1 + " · " + layout[i][0] + "–" + layout[i][1] + " m";
      return (
        table(
          title + " · Surface and soil water",
          [
            "Section",
            "Surface in (m³)",
            "Rain at ground (m³)",
            "Infiltration (m³)",
            "Direct out (m³)",
            "Return (m³)",
            "In through soil (m³)",
            "Out through soil (m³)",
            "Exchanges",
          ],
          h.map((r, i) => [
            section(i),
            i ? r[4] : null,
            r[0],
            r[1],
            r[2],
            r[3],
            i ? r[5] : null,
            r[6],
            r[17],
          ]),
        ) +
        table(
          title + " · Flow and sediment",
          [
            "Section",
            "Flow (L/s)",
            "Flow per metre (L/s/m)",
            "In (kg)",
            "Pickup (kg)",
            "Settled (kg)",
            "Out (kg)",
            "Rill depth (mm)",
            "Shear (Pa)",
            "Critical (Pa)",
            "Capacity (kg)",
          ],
          h.map((r, i) => [
            section(i),
            r[11],
            r[12],
            i ? r[7] : null,
            r[8],
            r[9],
            r[10],
            ...r.slice(13, 17),
          ]),
        ) +
        table(
          name + " · Ground from divide to outlet",
          [
            "Section",
            "Cover",
            "Rock (%)",
            "Width (m)",
            "Upper grade (%)",
            "Lower grade (%)",
            "Soil (mm)",
          ],
          layout.map(([, , w, a, b, rock, d, c], i) => [
            section(i),
            { F: "Forest", R: "Rock", B: "Burn" }[c],
            rock * 100,
            w,
            a * 100,
            b * 100,
            d,
          ]),
        )
      );
    })
    .join("");
  const content = csv
    .map((row) =>
      row.map((v) => '"' + String(v).replaceAll('"', '""') + '"').join(","),
    )
    .join("\r\n");
  download = URL.createObjectURL(
    new Blob([content], { type: "text/csv;charset=utf-8" }),
  );
  el("export").href = download;
  el("results").hidden = false;
  el("answer").textContent =
    context.join(". ") +
    ". " +
    pair
      .map(
        ({ name, v, h }) =>
          name +
          " delivered " +
          fmt(v.outlet_kg) +
          " kg over seven days and " +
          fmt(h.at(-1)[10]) +
          " kg this hour.",
      )
      .join(" ") +
    " Profiles in " +
    label("units") +
    ".";
}
function refresh() {
  update().catch((error) => {
    el("answer").textContent =
      "Could not open these results. The worked example and its download remain available.";
    console.error(error);
  });
}
function defaults() {
  for (const id of ["weather", "shape", "schedule", "left", "units"])
    el(id).selectedIndex = 0;
  el("right").selectedIndex = 2;
  el("hour").value = 6;
}
if ("DecompressionStream" in window) {
  for (const id of ["left", "right"]) {
    for (const [key, name] of Object.entries(data.labels))
      el(id).add(new Option(name, key));
  }
  for (let t = 0; t < 168; t++) el("hour").add(new Option(clock(t), t));
  for (const select of document.querySelectorAll("select"))
    select.onchange = refresh;
  for (const [id, step] of [
    ["prev", -1],
    ["next", 1],
  ]) {
    el(id).onclick = () => {
      if (el(id).getAttribute("aria-disabled") === "true") return;
      el("hour").selectedIndex += step;
      refresh();
    };
  }
  el("longer").onclick = () => {
    defaults();
    el("weather").value = "C6";
    el("hour").value = 8;
    refresh();
  };
  el("controls").onreset = (e) => {
    e.preventDefault();
    defaults();
    refresh();
  };
  defaults();
  el("explore").hidden = false;
  el("jump").hidden = false;
  refresh();
}
