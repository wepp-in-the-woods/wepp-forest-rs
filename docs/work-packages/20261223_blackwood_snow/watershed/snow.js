function linked() {
  const y = +state.year;
  const ends = {
    full: [y - 1 + "-10-01", y + "-09-30"],
    winter: [y - 1 + "-11-01", y + "-03-31"],
    spring: [y + "-03-01", y + "-07-31"],
  }[state.span];
  const grids = data.grids.filter(
    (r) =>
      r.group === "all" &&
      r.close >= ends[0] &&
      r.close <= ends[1] &&
      (r.source === "ASO"
        ? r.close === r.end
        : Date.parse(r.start) - Date.parse(r.close) === 86400000),
  );
  const p = active(),
    site = data["site" + p.site],
    hill = data["hill" + p.hill];
  const rows = dates(...ends).map((i) => {
    const grid = grids.find((g) => g.close === data.date[i]);
    return {
      i,
      grid,
      q: hydro(i),
      basin: {
        ...timeline(i),
        ...values((m) =>
          m === "obs" ? (grid?.grid_mm ?? null) : data.flow[m + "_swe"][i],
        ),
      },
      point: {
        ...timeline(i),
        ...values((m) => (m === "obs" ? site.obs_swe[i] : hill[m + "_swe"][i])),
      },
    };
  });
  const ribbon = (title, id) =>
    `<div class="ribbon"><h3>${title}</h3>${chart(id, title, true)}</div>`;
  $("content").innerHTML =
    controls(
      select(
        "year",
        "Water year",
        range(1983, 2025)
          .reverse()
          .map((y) => [y, y]),
      ) +
        select("span", "Window", [
          ["full", "October – September"],
          ["winter", "November – March"],
          ["spring", "March – July"],
        ]) +
        choosePair(),
    ) +
    `
 <div class="tandem">
 <section class="timeline"><div class="row"><h2>Water year ${y}</h2>${legend()}</div>
 <p class="note">Hover, tap or use ← →. The scale follows visible lines. The historical line starts hidden to keep flood outliers from compressing the other series.</p>
 ${ribbon("Basin snow water equivalent · mm", "basinSWE")}
 ${ribbon(p.name + " / H" + p.hill + " · SWE (mm)", "hillSWE")}
 ${ribbon("USGS daily mean discharge · m³/s", "outletQ")}</section>
 <div class="aside"><section><div class="row"><h2 id="focused"></h2><button id="toEvent">Storm split →</button></div>
 <div id="daily"></div><p class="note">Basin inputs and release in mm of water. Liquid includes rain and released melt. Fortran has no archived hourly split.</p>
 <p>${pairNote()}</p><button class="jump" data-view="locations">Locate this pair →</button></section>
 <section><h2>Snow surveys and grids</h2>
 <div class="jumps">${[2017, 2018, 2022].map((n) => `<button data-year="${n}">${n} · ${n === 2022 ? "ASO" : "SNODAS"}</button>`).join("")}</div>
 <div class="jumps">${grids.map((g) => `<button data-day="${g.close}">${when(g.close)}</button>`).join("")}</div><div id="matched"></div>
 <p class="note">Points show estimates on shared cells. Lines average the whole modeled hillslope area. ASO uses flight-end dates. SNODAS is a gridded analysis paired to the prior close.</p></section>
 </div></div>`;
  let current = rows.findIndex((r) => r.q.label === "2022-04-09");
  if (current < 0) current = rows.findIndex((r) => r.grid);
  if (current < 0)
    current = rows.findIndex(
      (r) => r.q.obs === Math.max(...rows.map((t) => t.q.obs)),
    );
  function inspect(_, j) {
    current = j;
    const { q, i, grid } = rows[j];
    $("focused").textContent = labelDay(q.label);
    $("daily").innerHTML =
      table(
        ["Basin", "RST", "H–P"],
        [
          ["rain", "Rain"],
          ["snow", "Snowfall"],
          ["liquid", "Liquid"],
          ["swe", "SWE"],
          ["", "Flow (m³/s)"],
        ].map(([field, label]) => [
          label,
          ...["S", "D"].map((k) =>
            num(field ? data.flow[code(k) + "_" + field][i] : q[k]),
          ),
        ]),
        "Selected daily quantities",
      ) +
      `<p>USGS ${num(q.obs)} m³/s${q.estimated ? " (estimate)" : ""} · 260430 ${num(q.F)} m³/s</p>`;
    document
      .querySelectorAll("[data-day]")
      .forEach((b) =>
        b.setAttribute("aria-pressed", b.dataset.day === q.label),
      );
    $("matched").innerHTML = grid
      ? `<p>${grid.source} · ${grid.start} · ${num(grid.grid_mm, 1)} mm SWE</p>` +
        table(
          ["Shared cells", "SWE (mm)", "Error (mm)"],
          models.map((k) => [
            marker(k),
            num(grid[code(k)]),
            sign(grid[code(k)] - grid.grid_mm),
          ]),
          "Matched SWE",
        )
      : `<p>${grids.length ? "Select a date above to compare the same cells." : "No survey or grid available in this window."}</p>`;
  }
  for (const [id, field] of [
    ["basinSWE", "basin"],
    ["hillSWE", "point"],
    ["outletQ", "q"],
  ]) {
    overlay(
      id,
      rows.map((row) => row[field]),
      field === "q" ? "m³/s" : "mm",
      current,
      {
        link: true,
        digits: field === "q" ? 2 : 1,
        detail: field === "q" ? inspect : null,
      },
    );
  }
  document
    .querySelectorAll("[data-day]")
    .forEach(
      (b) =>
        (b.onclick = () =>
          panels.forEach((panel) =>
            panel.inspect(rows.findIndex((r) => r.q.label === b.dataset.day)),
          )),
    );
  document.querySelectorAll("[data-year]").forEach(
    (b) =>
      (b.onclick = () => {
        state.year = b.dataset.year;
        state.span = "full";
        render();
      }),
  );
  $("toEvent").onclick = () => {
    let a = rows[current].i,
      b = a;
    const wet = (i) =>
      ["RD", "HD", "RS", "HS"].some((m) => data.flow[m + "_p"][i] > 0);
    if (wet(a)) {
      while (wet(a - 1)) a--;
      while (wet(b + 1)) b++;
    }
    openInterval(data.date[a], data.date[b]);
  };
  save(
    rows.map(({ i, grid, basin, point, q }) => ({
      ...flowRows([q])[0],
      station: p.site,
      hill: p.hill,
      station_swe_mm: point.obs,
      rst_hill_mm: point.S,
      hp_hill_mm: point.D,
      fortran_hill_mm: point.F,
      rst_basin_mm: basin.S,
      hp_basin_mm: basin.D,
      fortran_basin_mm: basin.F,
      source: grid?.source,
      grid_mm: grid?.grid_mm,
      rst_shared_mm: grid?.[code("S")],
      hp_shared_mm: grid?.[code("D")],
      fortran_shared_mm: grid?.F,
    })),
    "linked-" + y,
    "daily",
  );
}
function survey() {
  const options =
    select("area", "Area", [
      ["all", "All shared hillslopes"],
      ["below_2100", "Below 2,100 m"],
      ["2100_to_2300", "2,100 to below 2,300 m"],
      ["above_or_at_2300", "2,300 m and above"],
      ...["H195", "H149", "H210", "H417"].map((h) => [h, h]),
    ]) +
    select("measure", "Measure", [
      ["swe", "SWE · mm"],
      ["depth", "Depth · m"],
      ["positive", "Snow-covered area · %"],
    ]) +
    select("close", "Model close", [
      ["end", "Last flight day"],
      ["start", "First flight day"],
      ["prior", "Day before flight"],
    ]);
  const [suffix, units, digits] = {
    swe: ["", "mm", 1],
    depth: ["_depth_m", "m", 3],
    positive: ["_positive_pct", "%", 1],
  }[state.measure];
  const selected = data.grids.filter(
    (r) =>
      r.source === "ASO" &&
      r.group === state.area &&
      (state.close === "prior"
        ? r.close < r.start
        : r.close === r[state.close]),
  );
  const obs = "grid" + (suffix || "_mm");
  const columns = [
    ["obs", "ASO", obs],
    ["S", "S12 RST", state.mode + suffix],
    ["S", "Fitted RST", code("S") + suffix],
    ["D", "H–P zero", "Z" + state.mode + suffix],
    ["D", "Fitted H–P", code("D") + suffix],
  ];
  if (state.measure !== "depth") columns.push(["F", "260430", "F" + suffix]);
  const max =
    units === "%"
      ? 100
      : Math.max(0, ...selected.flatMap((r) => columns.map((c) => r[c[2]]))) ||
        1;
  $("content").innerHTML =
    controls(options) +
    `<section><h2>2022 airborne surveys · ${units}</h2>
 <p>${num(selected[0].cells, 0)} common 30 m cell centers · ASO lidar depth and SWE derived with modeled density · same scale across surveys</p>
 <div id="flights">${selected
   .map(
     (
       r,
     ) => `<div class="band"><strong>${when(r.start)}${r.end === r.start ? "" : "–" + Number(r.end.slice(-2))}</strong><p class="note">Model close · ${when(r.close)}</p>
 ${columns.map(([k, label, col]) => `<div class="bar ${k}"><span>${label}</span><div class="rail"><i style="width:${(100 * r[col]) / max}%"></i></div><span>${num(r[col], digits)}</span></div>`).join("")}
 <p class="note">Error · RST ${sign(r[code("S") + suffix] - r[obs], digits)} / H–P ${sign(r[code("D") + suffix] - r[obs], digits)} ${units === "%" ? "pp" : units}</p></div>`,
   )
   .join("")}</div>
 <p>Depth uncertainty is about ±0.08 m in the April survey documentation. SWE uncertainty also depends on density. Some 50 m pixels repeat. Positive SWE defines snow cover. Fortran depth and the May 2023 grids are unavailable.</p></section>
 <section><h2>Water delivered between surveys · mm</h2><p>Fixed flight-end intervals over all 601 hills. April–July overlaps the survey intervals. USGS and model volumes share the modeled area.</p>
 ${table(
   [
     "Through",
     "Rule",
     "Start SWE",
     "P",
     "Liquid",
     "End SWE",
     "Δ soil",
     "ET",
     "Outlet",
     "USGS",
   ],
   ["2022-03-11", "2022-04-09", "2022-05-14", "2022-07-31"].flatMap((end, j) =>
     models.map((k) => {
       const r = data.water.find(
         (v) =>
           v.end === end &&
           v.model === code(k) &&
           v.start ===
             ["2021-10-01", "2022-03-12", "2022-04-10", "2022-04-01"][j],
       );
       return [
         when(r.start) + " – " + when(end),
         marker(k),
         ...[
           "open_swe",
           "precip",
           "liquid",
           "closing_swe",
           "d_soil",
           "et",
           "outlet",
           "gauge",
         ].map((key) => num(r[key], 1)),
       ];
     }),
   ),
   "2022 survey water budgets",
 )}</section>`;
  save(data.grids, "survey", "all grids");
}
