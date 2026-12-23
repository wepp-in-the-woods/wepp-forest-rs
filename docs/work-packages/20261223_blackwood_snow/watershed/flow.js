const allModels = () => [
  [state.mode, "S12 RST · −1.5 °C"],
  [code("S"), marker("S") + " · −1.909 °C"],
  ["Z" + state.mode, "H–P · zero offset"],
  [code("D"), marker("D") + " · +3.257 °C"],
  ["F", marker("F")],
];
const seasons = [
  "Nov-Dec",
  "Jan-Mar",
  "Apr-May",
  "Jun-Jul",
  "Apr-Jul",
  "annual",
];
function flow() {
  const pattern = state.period === "all";
  const season = {
    half_day: [
      "April–July half-volume date",
      "days",
      "First day with half of the period’s discharge, counting from April 1 as day zero.",
    ],
    centroid_day: [
      "April–July flow centroid",
      "days",
      "Discharge-weighted day of the season, counting from April 1 as day zero.",
    ],
    mm: [
      "April–July discharge",
      "mm",
      "Observed and simulated volumes over the modeled hillslope area.",
    ],
  }[state.period];
  const rows = season
    ? range(1982, 2025).map((y) => ({
        label: String(y),
        tick: y % 4 === 0 ? String(y) : null,
        ...values(
          (m) =>
            data.years.find(
              (r) => r.model === m && r.year === y && r.period === "Apr-Jul",
            )[state.period],
        ),
      }))
    : pattern
      ? [9, 10, 11, 0, 1, 2, 3, 4, 5, 6, 7, 8].map((m) => {
          const ii = data.date.flatMap((d, i) =>
            +d.slice(5, 7) === m + 1 ? [i] : [],
          );
          return {
            label: months[m],
            tick: months[m],
            ...values((k) => mean(ii.map((i) => data.flow[k][i]))),
            estimated: ii.filter((i) => data.flow.estimated[i]).length,
            warning: ii.filter((i) => data.flow.F_flag[i]).length,
          };
        })
      : data.date.flatMap((d, i) =>
          d.startsWith(state.period) ? [hydro(i)] : [],
        );
  const score = (m, p = "daily") => rowOf("scores", m, p);
  const spring = (m) => rowOf("means", m, "Apr-Jul");
  const timing = (m) => spring(m).half_day - spring("obs").half_day;
  const flood = (m) =>
    data.floods.find((r) => r.model === m && r.pool === "all" && r.n === 20);
  const wins = (m, p) =>
    data.years.filter(
      (r) =>
        r.model === m &&
        r.period === p &&
        r.sse <
          data.years.find(
            (v) =>
              v.model === state.mode && v.year === r.year && v.period === p,
          ).sse,
    ).length;
  const summary = allModels().map(([model]) => ({
    model,
    station_swe_score: rowOf("transfer", model).joint,
    daily_nse: score(model).nse,
    daily_kge: score(model).kge,
    rmse_m3_s: score(model).rmse_m3_s,
    volume_bias_pct: score(model).bias_pct,
    monthly_nse: score(model, "monthly").nse,
    spring_timing_error_days: timing(model),
    top20_volume_bias_pct: flood(model).volume_bias,
    clean_nse: score(model, "no estimates or F flags").nse,
  }));
  const largest = rows.reduce((a, r) => (r.obs > a.obs ? r : a));
  $("content").innerHTML =
    controls(
      select("period", "Hydrograph", [
        ["all", "1982–2025 · monthly pattern"],
        ["half_day", "April–July · half-volume date"],
        ["centroid_day", "April–July · flow centroid"],
        ["mm", "April–July · total discharge"],
        ...range(1982, 2025)
          .reverse()
          .map((y) => [y, y + " · daily mean"]),
      ]),
    ) +
    `<div class="callout decision"><strong>Both station fits leave too little spring snow.</strong> Daily discharge NSE falls from ${num(score(state.mode).nse, 3)} for S12 RST to ${num(score(code("S")).nse, 3)} for fitted RST and ${num(score(code("D")).nse, 3)} for fitted H–P. Smaller flood volume bias hides larger errors across individual events.</div>
    <div class="grid"><section><div class="row"><h2>${season ? season[0] + " · " + season[1] : "Blackwood Creek · m³/s"}</h2>${legend()}</div>
 <p>${season ? season[2] : pattern ? "Daily means grouped by month, October first." : "Daily means in " + state.period + "."} Toggle a line to rescale the chart.</p>
 ${chart("q", season ? season[0] : "USGS daily mean streamflow versus simulated discharge")}
 <p id="quality" class="note"></p>
 <div class="row"><button data-view="linked">Compare snow &amp; flow →</button><button id="values">Hydrograph CSV</button></div></section>
 <section class="seasonal"><h2>Seasonal discharge · mm</h2><p>1982–2025 mean over the modeled area</p>
 ${table(
   ["Period", "USGS", "RST", "H–P", "260430"],
   seasons.map((p) => [
     p,
     ...modes.map((k) => num(rowOf("means", code(k), p).mm, 1)),
   ]),
   "Seasonal discharge",
 )}
 <p>Days from April 1 to half the April–July flow</p>
 <div class="scores">${modes
   .slice(0, 3)
   .map(
     (k) =>
       `<div class="${k}"><small>${labels[k]}</small><span class="big">${num(spring(code(k)).half_day, 1)}</span></div>`,
   )
   .join("")}</div></section></div>
 <section><div class="row"><h2>How well do the snow settings transfer to the outlet?</h2><button id="scores">All scores CSV</button></div>
 <p>Daily flow over 16,071 days · 528 monthly means · ${labelMode()} hydrology. Spring timing is the half-volume error in days. Negative means early.</p>
 ${table(
   [
     "Run",
     "Station SWE",
     "Flow NSE",
     "Flow KGE",
     "RMSE (m³/s)",
     "Volume bias",
     "Monthly NSE",
     "Spring timing",
     "Top 20 volume",
     "Clean NSE",
   ],
   summary.map((r, i) => [
     allModels()[i][1],
     num(r.station_swe_score, 3),
     num(r.daily_nse, 3),
     num(r.daily_kge, 3),
     num(r.rmse_m3_s, 3),
     sign(r.volume_bias_pct) + "%",
     num(r.monthly_nse, 3),
     sign(r.spring_timing_error_days, 1) + " d",
     sign(r.top20_volume_bias_pct, 1) + "%",
     num(r.clean_nse, 3),
   ]),
   "Full-record outlet fit",
 )}
 <div class="callout"><strong>Compared with S12 RST</strong> · Fitted RST reduces daily squared error in ${wins(code("S"), "annual")} of 44 calendar years. Fitted H–P does so in ${wins(code("D"), "annual")}. In April–July the counts are ${wins(code("S"), "Apr-Jul")} and ${wins(code("D"), "Apr-Jul")}, respectively.</div>
 <p>Station SWE averages daily NSE and KGE with equal weight for each of four SNOTEL sites. Higher scores indicate closer agreement. Clean NSE excludes gauge estimates and historical Fortran warning dates from every run. Top 20 compares seven-day volumes centered on the largest observed events. The table always covers 1982–2025.</p></section>`;
  overlay("q", rows, season ? season[1] : "m³/s", rows.indexOf(largest), {
    digits: season ? (state.period === "half_day" ? 0 : 1) : 3,
    detail: (r) =>
      ($("quality").textContent = season
        ? "Water year " + r.label + " · April through July"
        : pattern
          ? `${r.label} · ${r.estimated} estimated gauge days · ${r.warning} Fortran warning days`
          : `${r.estimated ? "Estimated" : "Unflagged"} USGS daily flow${r.warning ? " · Fortran warning" : ""}`),
  });
  $("scores").onclick = () => download(data.scores, "blackwood-all-scores.csv");
  $("values").onclick = () =>
    download(
      season
        ? rows.map((r) => ({
            year: r.label,
            mode: labelMode(),
            measure: state.period,
            unit: season[1],
            usgs: r.obs,
            rst: r.S,
            hp: r.D,
            wepp_260430: r.F,
          }))
        : flowRows(rows),
      "blackwood-discharge-" + state.period + ".csv",
    );
  save(summary, "outlet-" + labelMode(), "comparison");
}
function balance() {
  const entries = allModels();
  const terms = [
    "precip",
    "liquid",
    "d_swe",
    "d_soil",
    "et",
    "deep",
    "surface",
    "lateral",
    "base",
    "net_route",
    "outlet",
  ];
  const water = (m) => rowOf("water", m, state.season);
  const audit = [
    "snow_rem",
    "hill_rem",
    "gw_rem",
    "c_snow_rem",
    "c_rem",
    "reported_routing_m3",
  ];
  const auditLabels = [
    "Snow (mm)",
    "Hillslope (mm)",
    "Groundwater (mm)",
    "Channel snow (mm)",
    "Channel soil (mm)",
    "Routing (m³)",
  ];
  const sed = (m) => rowOf("sediment", m);
  const events = data.loads.filter((r) => r.model === "F");
  $("content").innerHTML =
    controls(
      select(
        "season",
        "Water budget",
        seasons.map((s) => [s, s]),
      ),
    ) +
    `
 <section><h2>Water balance · ${state.season} · mm</h2>
 <p>Mean of 44 calendar totals. USGS discharge was ${num(water("F").gauge)} mm for the selected period.</p>
 ${table(
   [
     "Run",
     "P",
     "Liquid",
     "Δ SWE",
     "Δ soil",
     "ET",
     "Deep",
     "Surface",
     "Lateral",
     "Base",
     "Routing",
     "Outlet",
   ],
   entries.map(([m, title]) => [title, ...terms.map((t) => num(water(m)[t]))]),
   "Basin water budget",
 )}
 <p>Liquid includes direct rain and snowpack release. Surface, lateral and baseflow plus net routing give outlet flow. Deep drainage feeds groundwater. The budget CSV includes all event windows and seasonal means.</p>
 </section><div class="equal block"><section><div class="row"><h2>Largest daily residuals</h2><button id="audit">Audit CSV</button></div>
 <p>Signed at the largest absolute difference, 1982–2025.</p>
 ${table(
   ["Quantity", "RST", "H–P"],
   audit.map((key, i) => [
     auditLabels[i],
     ...["S", "D"].map((k) =>
       data.audit
         .find((r) => r.model === code(k) && r.quantity === key)
         .signed_at_date.toPrecision(4),
     ),
   ]),
   "Daily balance checks",
 )}
 <p>The hillslope remainder includes unpublished storage and transfer timing. It accounts for interception carryover. Routing uses the solver ledger.</p>
 </section><section><h2>Channel checks · 1980–2025</h2>
 <p>Maximum absolute residual over 16,802 days including startup.</p>
 ${table(
   ["Model", "Water (m³)", "Sediment (kg)", "Class (kg)"],
   ["S", "D"].map((k) => {
     const r = rowOf("runs", code(k));
     return [
       marker(k),
       num(r.max_water_residual_m3, 4),
       r.max_sediment_residual_kg.toExponential(2),
       r.max_class_error_kg.toExponential(2),
     ];
   }),
   "Route balance",
 )}
 <p>The outlet export matches the sediment ledger on every day. Changes in seasonal storage can shift flow even when mass is conserved.</p></section></div>
 <section class="block"><div class="row"><h2>Sediment export · tonnes</h2><button id="loads">36 events CSV</button></div>
 <p>January 1982 – September 1992 · The gauge measured suspended load. Model totals include all exported sediment classes.</p>
 ${table(
   [
     "Run",
     "Total",
     "Inside events",
     "Outside events",
     "Total bias",
     "Event bias",
     "Within ±50%",
   ],
   [
     [
       "USGS",
       num(sed("F").obs_t, 1),
       num(sed("F").obs_events_t, 1),
       num(sed("F").obs_outside_t, 1),
       "—",
       "—",
       "—",
     ],
     ...entries.map(([m, title]) => {
       const r = sed(m);
       return [
         title,
         num(r.sim_t, 1),
         num(r.sim_events_t, 1),
         num(r.sim_outside_t, 1),
         sign(r.load_bias_pct, 1) + "%",
         sign(r.event_bias_pct, 1) + "%",
         r.hit + " / 36",
       ];
     }),
   ],
   "Suspended load and model export",
 )}
 <details><summary>Compare all 36 event windows</summary>
 ${table(
   ["Start", "End", "USGS (t)", ...models.map(marker)],
   events.map((e) => [
     e.start,
     e.end,
     num(e.observed_kg / 1000),
     ...models.map((k) =>
       num(
         data.loads.find((r) => r.model === code(k) && r.event === e.event)
           .modeled_kg / 1000,
       ),
     ),
   ]),
   "Individual sediment events",
 )}</details></section>`;
  $("audit").onclick = () => download(data.audit, "blackwood-audit.csv");
  $("loads").onclick = () =>
    download(data.loads, "blackwood-sediment-events.csv");
  save(data.water, "water", "budgets");
}
