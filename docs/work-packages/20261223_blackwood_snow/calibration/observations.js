function site() {
  const p = active(),
    obs = data["site" + p.site],
    hill = data["hill" + p.hill],
    regional = p.site === 428;
  const years = range(regional ? 1984 : 1983, regional ? 2024 : 2025).reverse();
  if (!years.includes(+state.year)) state.year = "2022";
  const y = Number(state.year),
    field = state.field,
    depth = field === "depth",
    unit = depth ? "m" : "mm",
    digits = depth ? 3 : 1;
  const rows = [];
  data.date.forEach((d, i) => {
    if (d < y - 1 + "-10-01" || d > y + "-09-30") return;
    rows.push({
      label: d,
      tick: d.endsWith("-01") ? months[+d.slice(5, 7) - 1] : null,
      obs: obs["obs_" + field][i],
      ...Object.fromEntries(
        models.map((k) => [k, hill[code(k) + "_" + field]?.[i] ?? null]),
      ),
      i,
    });
  });
  const stats = data.stations.filter(paired);
  const values = models.map((k) => stats.find((r) => r.model === code(k)));
  const start = rows.findIndex((r) => r.label === y + "-04-09");
  const available = depth ? modes.slice(0, 3) : modes;
  $("content").innerHTML = `<div class="tools control">${choosePair()}${select(
    "year",
    "Water year",
    years.map((v) => [v, v]),
  )}${select("field", "Measure", [
    ["swe", "SWE · mm"],
    ["depth", "Depth · m"],
  ])}${select("mode", "Hydrology", [
    ["D", "Distributed"],
    ["S", "Standard"],
  ])}<button data-view="locations">Station map</button></div>
 <section class="siteplot"><div class="row"><h2>${p.name} / H${p.hill} · ${depth ? "Depth" : "SWE"} (${unit})</h2>
 <div class="legend">${available.map((k) => `<button class="${k}" data-line="${k}" aria-pressed="true"><i></i>${labels[k]}</button>`).join("")}</div></div>
 <p>${pairNote()} · ${regional ? "Regional check only" : "Local fitting station"}</p>
 ${chart("snow", "Station and simulated snow")}
 <p id="phase"></p><p class="note">${help} Station quality flags include edited values. Gaps represent missing data. Rain and snow are modeled hill means, in mm of water.</p>
 </section>
 <section><div class="row"><h2>${stats[0].years} water years · station comparison</h2><button id="stationCsv">All pairs CSV</button></div>
 <p>Observed mean annual peak SWE ${num(stats[0].obs_peak_mm, 1)} mm. Timing uses the first maximum. Negative values indicate earlier simulated peaks.</p>
 ${table(
   [
     "Model",
     "NSE",
     "KGE",
     "Mean",
     "SWE RMSE (mm)",
     "Depth RMSE (m)",
     "Peak (mm)",
     "Timing bias (days)",
   ],
   values.map((v, i) => [
     labels[models[i]],
     num(v.nse, 3),
     num(v.kge, 3),
     num(v.joint, 3),
     num(v.rmse_mm, 1),
     num(v.depth_rmse_m, 3),
     num(v.peak_mm, 1),
     sign(v.timing_days, 1),
   ]),
   "Station metrics",
 )}
 <p>Efficiencies use daily SWE. Depth uses ${num(values[0].depth_n, 0)} available observations. Fortran depth is unavailable.</p>
 ${table(
   [
     "Model",
     "Nov–Mar bias",
     "Nov–Mar MAE",
     "7-day change r",
     "Apr–Jun bias",
     "Apr–Jun MAE",
     "7-day change r",
   ],
   values.map((v, i) => [
     labels[models[i]],
     ...["winter", "spring"].flatMap((m) => [
       sign(v[m + "_bias_mm"], 1),
       num(v[m + "_mae_mm"], 1),
       num(v[m + "_weekly_r"], 3),
     ]),
   ]),
   "Seasonal SWE",
 )}
 <p>SWE errors in mm. Each correlation measures changes in SWE over seven days within that season.</p>
 </section>`;
  plot("snow", rows, unit, start, {
    digits,
    detail: (r) => {
      const phase = (k) =>
        `${labels[k]} · ${num(hill[code(k) + "_rain"][r.i])} rain / ${num(hill[code(k) + "_snow"][r.i])} snow`;
      $("phase").textContent =
        phase("S") +
        "     ·     " +
        phase("D") +
        "     ·     SNOTEL QC/QA " +
        obs[depth ? "SNWD" : "WTEQ"][r.i];
    },
  });
  $("stationCsv").onclick = () =>
    download(data.stations, "blackwood-station-summary.csv");
  save(
    rows.map(({ i, label, obs: v, S, D, F }) => ({
      date: label,
      station: p.site,
      hill: p.hill,
      mode: state.mode,
      measure: field,
      unit,
      observed: v,
      rst: S,
      hp: D,
      wepp_260430: F,
      rst_snow_mm: hill[code("S") + "_snow"][i],
      rst_rain_mm: hill[code("S") + "_rain"][i],
      hp_snow_mm: hill[code("D") + "_snow"][i],
      hp_rain_mm: hill[code("D") + "_rain"][i],
    })),
    "snow-" + state.pair + "-" + y,
    "year",
  );
}
