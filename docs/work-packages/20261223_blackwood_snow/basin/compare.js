// The two Rust display slots always compare phases within the selected hydrology.
const hydrology = () => (state.trialMode === "D" ? "distributed" : "standard");
const dates = () => data.flow.date;
const indexOfDate = (date) => dates().indexOf(date);
const basinSeries = () => data.phase.partition;
const modelSeries = (k, field) => basinSeries()[trialKey(k) + "_" + field];
const dateRange = (a, b) => range(indexOfDate(a), indexOfDate(b));
const sampleDate = (r) =>
  r.source === "ASO" ? r.end : new Date(Date.parse(r.start) - 86400000).toISOString().slice(0, 10);
function linked() {
  const y = Number(state.year);
  const bounds = {
    full: [y - 1 + "-10-01", y + "-09-30"],
    winter: [y - 1 + "-11-01", y + "-03-31"],
    spring: [y + "-03-01", y + "-07-31"],
  }[state.span];
  const ii = dateRange(...bounds);
  $("trialOptions").innerHTML =
    select(
      "year",
      "Water year",
      range(1983, 2025)
        .reverse()
        .map((n) => [n, n]),
    ) +
    select("span", "Window", [
      ["full", "October – September"],
      ["winter", "November – March"],
      ["spring", "March – July"],
    ]) +
    choosePair();
  const pair = active(),
    site = data["site" + pair.site],
    hill = data["hill" + pair.hill];
  const grids = data.phase.grids.filter(
    (r) =>
      r.group === "all" &&
      r.close === sampleDate(r) &&
      r.close >= bounds[0] &&
      r.close <= bounds[1],
  );
  const surveys = new Map(grids.map((r) => [r.close, r]));
  const daily = ii.map((i) => {
    const d = dates()[i],
      grid = surveys.get(d);
    const time = { label: d, tick: d.endsWith("-01") ? months[+d.slice(5, 7) - 1] : null };
    const basin = {
      ...time,
      ...trialValues((k) => (k === "obs" ? (grid?.grid_mm ?? null) : basinSeries()[k + "_swe"][i])),
    };
    const station = {
      ...time,
      ...trialValues((k) =>
        k === "obs"
          ? site.obs_swe[i]
          : k.startsWith("H")
            ? data.phase[state.trialMode + pair.hill].swe[i]
            : hill[k + "_swe"][i],
      ),
    };
    return { basin, station, q: trialFlow(i), grid, i };
  });
  const point = daily.findIndex((r) => r.grid?.end === "2022-04-09");
  const start =
    point >= 0
      ? point
      : grids.length
        ? daily.findIndex((r) => r.grid)
        : daily.findIndex((r) => r.basin.D === Math.max(...daily.map((v) => v.basin.D)));
  const row = (label, id) => `<div class="ribbon"><h3>${label}</h3>${chart(id, label, true)}</div>`;
  $("comparison").innerHTML = `<div class="tandem">
 <section class="timeline"><div class="row"><h2>Water year ${y}</h2>${phaseLegend()}</div>
 <p class="note">Move across any chart or use ← → to compare the same day. Toggle lines in the legend.</p>
 ${row("Basin SWE · mm", "basinSWE")}
 ${row(pair.name + " / H" + pair.hill + " · SWE (mm)", "siteSWE")}
 ${row("USGS 10336660 · daily mean flow (m³/s)", "outletQ")}</section>
 <div class="aside">
 <section><div class="row"><h2 id="focusDate"></h2><button id="toEvent">Storm split →</button></div>
 <div id="onDate"></div>
 <h3>Observed snow on the ground</h3>
 <p>${pairNote()}</p><p id="pointScore"></p>
 </section>
 <section><h2>Snow surveys &amp; grids</h2><p>Select a date to compare the same mapped cells. Chart lines use the full hillslope area.</p>
 ${grids.length ? `<div class="jumps">${grids.map((r) => `<button data-day="${r.close}">${r.source} · ${when(r.start)}${r.start === r.end ? "" : "–" + Number(r.end.slice(-2))}</button>`).join("")}</div>` : "<p>No grid in this window. Daily station readings appear where available.</p>"}
 <div id="matched"></div>
 <p class="note">ASO points use flight-end closes. SNODAS is a gridded analysis paired to the prior close. Station measurements represent one location.</p>
 <div class="jumps">${[2017, 2018, 2022].map((n) => `<button data-year="${n}">${n} · ${n === 2022 ? "ASO" : "SNODAS"}</button>`).join("")}</div>
 </section></div></div>
 <section><h2>What the full record shows</h2><p>Across 1982–2025 the hourly rule stores more snow through May and shifts runoff into June and July. Daily SWE error increases on all seven station–hill pairs. The smaller April 2022 deficit coexists with large missed floods. Keep the legacy default pending a test of rain retention and release.</p></section>`;
  const available = daily.filter((r) => Number.isFinite(r.station.obs));
  const err = (k) => Math.sqrt(mean(available.map((r) => (r.station[k] - r.station.obs) ** 2)));
  $("pointScore").textContent = available.length
    ? `SWE RMSE on ${available.length} paired days · H–P ${num(err("D"), 1)} mm · legacy ${num(err("S"), 1)} mm.`
    : "No station SWE readings in this window.";
  let current = start;
  function detail(r, j) {
    current = j;
    const { basin, station, q, grid, i } = daily[j];
    $("focusDate").textContent = labelDay(r.label);
    $("onDate").innerHTML =
      table(
        ["Source", "Basin mm", "Hill mm", "m³/s"],
        [
          ...modes.map((k) => [
            ...trialLabels([k]),
            num(basin[k], 1),
            num(station[k], 1),
            num(q[k]),
          ]),
          [
            "H–P − legacy",
            sign(basin.D - basin.S, 1),
            sign(station.D - station.S, 1),
            sign(q.D - q.S),
          ],
        ],
        "Daily snow and flow",
      ) +
      `<p class="note">${grid ? grid.source + " grid" : "No basin observation"} · SNOTEL QC/QA ${site.WTEQ[i]} · ${q.estimated ? "USGS estimate" : "USGS daily mean"}</p>`;
    $("matched").innerHTML = grid
      ? table(
          ["Matched SWE", "mm", "Error (mm)"],
          [
            [grid.source, num(grid.grid_mm), "—"],
            ...models.map((k) => [
              ...trialLabels([k]),
              num(grid[trialKey(k)]),
              sign(grid[trialKey(k)] - grid.grid_mm),
            ]),
          ],
          "SWE on shared cells",
        )
      : "";
    document
      .querySelectorAll("[data-day]")
      .forEach((el) => el.setAttribute("aria-pressed", el.dataset.day === r.label));
  }
  for (const [id, field] of [
    ["basinSWE", "basin"],
    ["siteSWE", "station"],
    ["outletQ", "q"],
  ]) {
    plot(
      id,
      daily.map((r) => r[field]),
      field === "q" ? "m³/s" : "mm",
      start,
      {
        link: true,
        fill: true,
        digits: field === "q" ? 3 : 1,
        detail: field === "basin" ? detail : null,
      },
    );
  }
  document
    .querySelectorAll("[data-day]")
    .forEach(
      (el) =>
        (el.onclick = () =>
          panels.forEach((p) =>
            p.inspect(daily.findIndex((r) => r.basin.label === el.dataset.day)),
          )),
    );
  document.querySelectorAll("[data-year]").forEach(
    (el) =>
      (el.onclick = () => {
        state.year = el.dataset.year;
        state.span = "full";
        render();
        $("basinSWE").focus();
      }),
  );
  $("toEvent").onclick = () => {
    const i = daily[current].i;
    const range = wetSpells().find(([a, b]) => a <= i && i <= b) ?? [i, i];
    openEvent(dates()[range[0]], dates()[range[1]]);
  };
  save(
    daily.map(({ i, basin, station, q, grid }) => ({
      date: basin.label,
      hydrology: hydrology(),
      site: pair.site,
      hill: pair.hill,
      grid: grid?.source,
      grid_date: grid?.start,
      grid_end: grid?.end,
      grid_swe_mm: basin.obs,
      matched_hp_mm: grid?.[trialKey("D")],
      matched_legacy_mm: grid?.[trialKey("S")],
      matched_fortran_mm: grid?.F,
      basin_hp_mm: basin.D,
      basin_legacy_mm: basin.S,
      basin_fortran_mm: basin.F,
      station_swe_mm: station.obs,
      WTEQ: site.WTEQ[i],
      hill_hp_mm: station.D,
      hill_legacy_mm: station.S,
      hill_fortran_mm: station.F,
      usgs_m3_s: q.obs,
      estimated: q.estimated,
      hp_m3_s: q.D,
      legacy_m3_s: q.S,
      fortran_m3_s: q.F,
      hp_rain_mm: modelSeries("D", "rain")[i],
      hp_snow_mm: modelSeries("D", "snow")[i],
      legacy_rain_mm: modelSeries("S", "rain")[i],
      legacy_snow_mm: modelSeries("S", "snow")[i],
    })),
    "snow-flow-" + hydrology() + "-" + state.pair + "-" + y,
    "snow & flow",
  );
}

// Union of wet receiving days keeps storms paired across both winter clocks.
function wetSpells() {
  const t = basinSeries(),
    result = [];
  for (let i = 0; i < dates().length; i++) {
    if (!["D", "HD", "S", "HS"].some((k) => t[k + "_p"][i] > 0)) continue;
    const last = result.at(-1);
    if (last && last[1] === i - 1) last[1] = i;
    else result.push([i, i]);
  }
  return result;
}
function openEvent(start, end) {
  state.eventStart = start;
  state.eventEnd = end;
  state.scope = "basin";
  state.trialPage = "partition";
  hiddenLines.clear();
  render();
  $("stormChoice").focus();
}
function partition() {
  const t = basinSeries(),
    start = state.eventStart,
    end = state.eventEnd;
  const events = data.phase.water
    .filter((r) => r.model === "HD" && r.start && r.start !== "1982-01-01")
    .map((r) => [r.start + "/" + r.end, r.start + " – " + r.end]);
  const selected = start + "/" + end;
  state.stormChoice = events.some(([id]) => id === selected) ? selected : "custom";
  const dateInput = (id, title) =>
    `<label>${title}<input type="date" id="${id}" min="${dates()[0]}" max="${dates().at(-1)}" value="${state[id]}"></label>`;
  $("trialOptions").innerHTML =
    select("stormChoice", "Study interval", [...events, ["custom", "Custom dates"]]) +
    dateInput("eventStart", "From") +
    dateInput("eventEnd", "Through") +
    select("scope", "Area", [
      ["basin", "601 hillslopes"],
      ...["H195", "H149", "H417", "H210"].map((h) => [h, h]),
    ]);
  const a = indexOfDate(start),
    b = indexOfDate(end);
  if (a < 0 || b < a) {
    $("comparison").innerHTML =
      '<section role="alert">Select an interval within 1982–2025 with the end on or after the start date.</section>';
    save([], "invalid", "storm");
    return;
  }
  const prefix = state.scope === "basin" ? "" : state.scope + "_";
  function totals(k, i, j) {
    const amount = (v) => sum(t[prefix + trialKey(k) + "_" + v].slice(i, j + 1));
    const snow = amount("snow"),
      rain = amount("rain"),
      p = snow + rain;
    return { rain, snow, p, fraction: p ? (100 * snow) / p : null };
  }
  const ks = ["S", "D"];
  function exportRow(i, j) {
    const legacy = totals("S", i, j),
      hp = totals("D", i, j);
    return {
      start: dates()[i],
      end: dates()[j],
      area: state.scope,
      hydrology: hydrology(),
      legacy_rain_mm: legacy.rain,
      legacy_snow_mm: legacy.snow,
      legacy_snow_pct: legacy.fraction,
      hp_rain_mm: hp.rain,
      hp_snow_mm: hp.snow,
      hp_snow_pct: hp.fraction,
      snow_delta_mm: hp.snow - legacy.snow,
      basin_legacy_liquid_mm: sum(modelSeries("S", "liquid").slice(i, j + 1)),
      basin_hp_liquid_mm: sum(modelSeries("D", "liquid").slice(i, j + 1)),
    };
  }
  const rows = range(a, b).map((i) => exportRow(i, i)),
    interval = exportRow(a, b);
  const spells = wetSpells();
  const related = spells.filter(
    ([i, j]) => dates()[i].slice(0, 4) === start.slice(0, 4) || (i <= a && j >= a),
  );
  const largest = Math.max(...ks.map((k) => totals(k, a, b).p)) || 1;
  function split(k) {
    const { rain, snow, p, fraction } = totals(k, a, b);
    return `<div class="split ${k}"><div class="row"><b>${k === "S" ? "Legacy −1.5 °C" : "Hourly Harder–Pomeroy"}</b><strong>${p ? num(fraction, 1) + "% snow" : "Dry"}</strong></div>
   <div class="stack" aria-hidden="true"><i style="width:${(100 * snow) / largest}%"></i><i class="rain" style="width:${(100 * rain) / largest}%"></i></div>
   <div class="row"><span>Snow ${num(snow)} mm</span><span>Rain ${num(rain)} mm</span><span>Total ${num(p)} mm</span></div></div>`;
  }
  const subset = rows.filter(
    (r) => r.legacy_rain_mm + r.legacy_snow_mm + r.hp_rain_mm + r.hp_snow_mm > 0,
  );
  $("comparison").innerHTML = `<div class="equal">
 <section><h2>Precipitation phase · ${state.scope === "basin" ? "basin mean" : state.scope}</h2>
 <p>${start} – ${end} inclusive · Solid shows snowfall SWE. Stripes show rain.</p>
 ${ks.map(split).join("")}
 <div class="callout">Harder–Pomeroy minus legacy · <b>${sign(interval.snow_delta_mm)} mm snowfall SWE</b></div>
 </section>
 <section><h2>Basin water · liquid before interception</h2><p>All hillslopes, mm. Liquid is rain plus released melt before interception.</p>
 ${table(
   ["Model", "Received", "Liquid", "Δ SWE", "Outlet", "USGS"],
   ks.map((k) => {
     const total = (v) => sum(modelSeries(k, v).slice(a, b + 1));
     const change = a ? modelSeries(k, "swe")[b] - modelSeries(k, "swe")[a - 1] : null;
     const flow = (v) => (sum(v.slice(a, b + 1)) * 86400) / data.areaPerMm;
     return [
       ...trialLabels([k]),
       num(total("p")),
       num(total("liquid")),
       sign(change),
       num(flow(k === "D" ? data.phase.daily[trialKey(k)] : data.flow[trialKey(k)])),
       num(flow(data.flow.obs)),
     ];
   }),
   "Basin storm ledger",
 )}
 <p>Rain can stay in the snowpack. Melting can release older water. The split comes from the hourly winter routine, before retention or melt. The legacy and candidate runs use their own snow histories. No direct basin-wide phase observations are available.</p>
 <div class="jumps"><button id="eventCSV">Interval totals CSV</button><button id="allSpells">All wet spells CSV</button></div>
 </section></div>
 <section><h2>Daily partition · ${state.scope === "basin" ? "basin mean" : state.scope} · mm</h2>
 <p>${subset.length} wet days in this interval. Snow amounts are water equivalent. Daily totals can shift across midnight when the snowpack activates winter timing.</p>
 <div class="dayList">${table(
   ["Date", "Legacy rain", "Legacy snow", "H–P rain", "H–P snow", "Δ snow"],
   subset.map((r) => [
     r.start,
     num(r.legacy_rain_mm),
     num(r.legacy_snow_mm),
     num(r.hp_rain_mm),
     num(r.hp_snow_mm),
     sign(r.snow_delta_mm),
   ]),
   "Daily partition",
 )}</div>
 </section>
 <section><div class="row"><h2>Wet spells starting in ${start.slice(0, 4)}</h2><button id="spellYear">Year CSV</button></div><p>Choose a date range to inspect it above. A spell groups consecutive days with positive basin precipitation in any Rust run. A spell already in progress on the selected start date is included.</p>
 ${table(
   ["Dates", "Legacy rain", "Legacy snow", "H–P rain", "H–P snow", "Δ snow"],
   related.map(([i, j]) => {
     const r = exportRow(i, j);
     return [
       `<button data-spell="${r.start}/${r.end}">${r.start} – ${r.end}</button>`,
       num(r.legacy_rain_mm),
       num(r.legacy_snow_mm),
       num(r.hp_rain_mm),
       num(r.hp_snow_mm),
       sign(r.snow_delta_mm),
     ];
   }),
   "Wet spells in mm",
 )}</section>`;
  $("eventCSV").onclick = () => download([interval], "phase-" + start + "-" + end + ".csv");
  $("allSpells").onclick = () =>
    download(
      spells.map(([i, j]) => exportRow(i, j)),
      "all-wet-spells.csv",
    );
  $("spellYear").onclick = () =>
    download(
      related.map(([i, j]) => exportRow(i, j)),
      "wet-spells-" + start.slice(0, 4) + ".csv",
    );
  document.querySelectorAll("[data-spell]").forEach(
    (el) =>
      (el.onclick = () => {
        [state.eventStart, state.eventEnd] = el.dataset.spell.split("/");
        render();
        $("stormChoice").focus();
      }),
  );
  save(rows, "phase-daily-" + state.scope + "-" + start + "-" + end, "daily split");
}
