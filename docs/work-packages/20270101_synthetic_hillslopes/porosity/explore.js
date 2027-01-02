"use strict";
const el = (id) => document.getElementById(id);
const {
  totals,
  hours,
  sections,
  ground,
  names,
  history: archive,
} = JSON.parse(el("data").textContent);
const weather = {
  C1: "Dry · 60 mm in 12 hours",
  C2: "Dry · 60 mm in 1 hour",
  C3: "Wet · 60 mm in 12 hours",
  C4: "Wet · 60 mm in 1 hour",
  C5: "Wet · No new rain",
  C6: "Wet · 100 mm in 6 hours",
};
const examples = {
  I1: ["straight-inward-BBB", "C2"],
  I2: ["straight-equal-shallow", "C3"],
  I3: ["straight-equal-RBF", "C6"],
  I4: ["convex-map-map-F", "C4"],
};
const modes = { legacy: "Earlier storage", corrected: "Corrected" };
const format = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
function show(v) {
  if (v == null) return "Unavailable";
  if (typeof v === "string") return v;
  if (v !== 0 && Math.abs(v) < 0.005) return v.toExponential(2);
  return format.format(v || 0);
}
function selectStage(stage, storm) {
  el("hour").selectedIndex =
    storm === "C6" ? 8 : stage === "I3" ? 9 : stage === "I2" ? 10 : 6;
  el("stage").value = stage;
  const plans = Array.from(
    new Set(Object.keys(archive[stage]).map((k) => k.slice(0, -3))),
  );
  el("plan").replaceChildren(
    ...plans
      .sort((a, b) => names[a].localeCompare(names[b]))
      .map((k) => new Option(names[k], k)),
  );
  el("plan").value = examples[stage][0];
  el("storm").replaceChildren(
    ...Object.entries(weather)
      .filter(([k]) => stage !== "I2" || k !== "C6")
      .map(([k, s]) => new Option(s, k)),
  );
  el("storm").value = storm || examples[stage][1];
  update();
}
let download;
function update() {
  const stage = el("stage").value,
    plan = el("plan").value,
    storm = el("storm").value;
  const key = plan + "-" + storm;
  const runs = totals[key],
    records = sections[key];
  const version = stage === "I4" ? "5c75d64c" : "1872d074";
  const context = [
    el("stage").selectedOptions[0].textContent,
    names[plan],
    weather[storm],
  ];
  const csv = [
    ["Study", "Plan", "Storm", "Case", "Table", "Row", "Field", "Value"],
  ];
  function table(title, headers, rows) {
    const head = headers.map((h) => '<th scope="col">' + h + "</th>").join("");
    const body = rows
      .map(([name, ...values]) => {
        const cells = values
          .map((v, i) => {
            csv.push([
              ...context,
              key,
              title,
              name,
              headers[i + 1],
              v ?? "Unavailable",
            ]);
            return "<td>" + show(v) + "</td>";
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
  const entries = Object.entries(modes);
  const summary = [
    ["Original · " + version, archive[stage][key]],
    ...entries.map(([mode, label]) => [label, runs[mode]]),
  ];
  let html = table(
    "Seven days over the whole hillside",
    [
      "Calculation",
      "Surface outflow (m³)",
      "Pickup (kg)",
      "Settled (kg)",
      "Delivered (kg)",
    ],
    summary.map(([name, r]) => [
      name,
      r.outlet_m3,
      r.gain_kg,
      r.loss_kg,
      r.outlet_kg,
    ]),
  );
  html += table(
    "Soil at 06:00 on 7 January and water over the week",
    [
      "Storage",
      "Capacity (m³)",
      "Soil water (m³)",
      "Space left (m³)",
      "Infiltration (m³)",
      "Internal return (m³)",
      "Return at outlet (m³)",
      "Direct out (m³)",
      "Peak (L/s)",
    ],
    entries.map(([mode, label]) => {
      const r = runs[mode];
      return [
        label,
        r.capacity_m3,
        r.water_0600_m3,
        r.room_0600_m3,
        r.infiltration_m3,
        r.internal_return_m3,
        r.toe_return_m3,
        r.direct_m3,
        r.peak_l_s,
      ];
    }),
  );
  const distance = (r) => r.start_m + "–" + r.end_m + " m";
  html += table(
    "From the divide to the outlet",
    [
      "Distance",
      "Cover",
      "Width (m)",
      "Grade at top (%)",
      "Grade at base (%)",
      "Soil depth (mm)",
      "Exposed rock (%)",
    ],
    ground[plan].map(([c, d, r, a, b], i) => [
      distance(records.legacy[i]),
      { B: "Burn", R: "Rock", F: "Forest" }[c],
      records.legacy[i].width_m,
      a,
      b,
      d,
      r,
    ]),
  );
  html += table(
    "Seven days by section · Inputs cross the upper boundary",
    [
      "Distance and storage",
      "Surface in (m³)",
      "Infiltration (m³)",
      "Return (m³)",
      "Sediment in (kg)",
      "Pickup (kg)",
      "Settled (kg)",
      "Out (kg)",
    ],
    records.legacy.flatMap((_, i) =>
      entries.map(([mode, label]) => {
        const r = records[mode][i];
        return [
          distance(r) + " · " + label,
          i ? r.arrival_m3 : null,
          r.infiltration_m3,
          r.return_m3,
          i ? r.load_in_kg : null,
          r.gain_kg,
          r.loss_kg,
          r.load_out_kg,
        ];
      }),
    ),
  );
  const detail = hours[key],
    t = el("hour").selectedIndex;
  el("hours").hidden = !detail;
  el("prev").setAttribute("aria-disabled", t === 0);
  el("next").setAttribute("aria-disabled", t === 167);
  let instant = "";
  if (detail) {
    const time = el("hour").selectedOptions[0].textContent;
    instant =
      " " +
      time +
      ". " +
      entries
        .map(
          ([mode, label]) =>
            label +
            " delivered " +
            show(detail[mode][t].at(-1)[9]) +
            " kg this hour.",
        )
        .join(" ");
    html += table(
      time + " · Section transfers",
      [
        "Distance and storage",
        "Surface in (m³)",
        "Rain at ground (m³)",
        "Infiltration (m³)",
        "Direct out (m³)",
        "Return (m³)",
        "Out through soil (m³)",
        "Sediment in (kg)",
        "Pickup (kg)",
        "Settled (kg)",
        "Out (kg)",
      ],
      records.legacy.flatMap((r, i) =>
        entries.map(([mode, label]) => [
          distance(r) + " · " + label,
          ...detail[mode][t][i].map((v, j) =>
            !i && (j === 0 || j === 6) ? null : v,
          ),
        ]),
      ),
    );
  } else instant = " Weekly tables only for this selection.";
  el("results").innerHTML = html;
  if (download) URL.revokeObjectURL(download);
  const content = csv
    .map((row) =>
      row.map((v) => '"' + String(v).replaceAll('"', '""') + '"').join(","),
    )
    .join("\r\n");
  download = URL.createObjectURL(
    new Blob([content], { type: "text/csv;charset=utf-8" }),
  );
  el("export").href = download;
  el("answer").textContent =
    context.join(". ") +
    ". " +
    entries
      .map(
        ([mode, label]) =>
          label +
          " gave " +
          show(runs[mode].outlet_m3) +
          " m³ of surface outflow and " +
          show(runs[mode].outlet_kg) +
          " kg of sediment.",
      )
      .join(" ") +
    instant;
}
for (let j = 0; j < 168; j++)
  el("hour").add(
    new Option(
      7 +
        Math.floor(j / 24) +
        " Jan " +
        String(j % 24).padStart(2, "0") +
        ":00",
      j,
    ),
  );
el("hour").onchange = update;
for (const [id, step] of [
  ["prev", -1],
  ["next", 1],
]) {
  el(id).onclick = () => {
    if (el(id).getAttribute("aria-disabled") === "true") return;
    el("hour").selectedIndex += step;
    update();
  };
}
el("stage").onchange = () => selectStage(el("stage").value);
el("plan").onchange = el("storm").onchange = update;
el("longer").onclick = () => selectStage("I4", "C6");
el("reset").onclick = () => selectStage("I3");
selectStage("I3");
el("explore").hidden = false;
el("jump").hidden = false;
