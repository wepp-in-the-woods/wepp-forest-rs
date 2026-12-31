// Projected UTM zone 10N. Keep both frames at equal horizontal and vertical scale.
const geography = JSON.parse($("geography").textContent);
function locatorMap(pair, detail) {
  const { extent, stations, hills, boundary, outlet, relief } = geography;
  const [west, south, east, north] = detail
    ? [736500, 4326500, 746900, 4335340]
    : extent;
  const width = detail ? 520 : 504,
    scale = width / (east - west),
    height = (north - south) * scale;
  const left = (x) => (x - west) * scale,
    top = (y) => (north - y) * scale;
  const dot = (p) => [left(p.x), top(p.y)];
  const outline = `<g transform="scale(${scale} -${scale}) translate(${-west} ${-north})" fill-rule="evenodd" stroke-linejoin="round">
 <path d="${boundary}" stroke="white" stroke-width="${5 / scale}" fill="#00856c" fill-opacity=".17"/>
 <path d="${boundary}" stroke="#00665c" stroke-width="${2.4 / scale}" fill="none"/>
 ${
   detail
     ? Object.entries(hills)
         .map(
           ([id, p]) =>
             `<path d="${p.path}" fill="${+id === pair.hill ? "#8f430b" : "#155d58"}" stroke="#fff" stroke-width="${0.8 / scale}"/>`,
         )
         .join("")
     : ""
 }
 </g>`;
  const [sx, sy] = dot(stations[pair.site]),
    [hx, hy] = dot(hills[pair.hill]);
  const distance = detail ? 2 : 5,
    bar = distance * 1000 * scale;
  const ruler = `<g transform="translate(20 ${height - 21})">
 <path d="M0 -7V0H${bar}V-7" fill="none" stroke="white" stroke-width="5"/>
 <path d="M0 -7V0H${bar}V-7" fill="none" stroke="#233d43" stroke-width="2"/>
 <text x="${bar / 2}" y="-12" text-anchor="middle">${distance} km</text></g>
 <g transform="translate(${width - 25} 28)"><text text-anchor="middle">N</text><path d="M0 5L-7 29L0 24L7 29Z" fill="#1e373a" stroke="#fff" stroke-width="1.6"/></g>`;
  const line = `<path d="M${sx} ${sy}L${hx} ${hy}" stroke="white" stroke-width="4"/><path d="M${sx} ${sy}L${hx} ${hy}" stroke="#583623" stroke-width="2" stroke-dasharray="6 4"/>`;
  const labels = [];
  if (detail) {
    const offsets = {
      149: [38, -35],
      195: [14, 44],
      210: [-50, -29],
      417: [-25, 41],
    };
    for (const [id, place] of Object.entries(hills)) {
      const [x, y] = dot(place),
        [dx, dy] = offsets[id],
        active = +id === pair.hill;
      labels.push(`<g><path d="M${x} ${y}l${dx} ${dy}" class="leader"/>
 <circle cx="${x}" cy="${y}" r="${active ? 7 : 4}" fill="${active ? "#a94709" : "#194a4c"}" stroke="white" stroke-width="2"/>
 <rect x="${x + dx - 26}" y="${y + dy - 12}" width="52" height="24" rx="4" fill="${active ? "#944005" : "#fff"}"/>
 <text text-anchor="middle" x="${x + dx}" y="${y + dy + 5}" style="stroke:none;fill:${active ? "white" : "#20383a"}">H${id}</text></g>`);
    }
    const x = left(outlet[0]),
      y = top(outlet[1]);
    labels.push(
      `<path d="M${x} ${y}l0 23" class="leader"/><path d="M${x} ${y - 7}l7 13h-14Z" fill="#173944" stroke="#fff" stroke-width="1.6"/><text x="${x}" y="${y + 37}" text-anchor="middle">Model outlet</text>`,
    );
  } else {
    labels.push(`<circle cx="${hx}" cy="${hy}" r="5.5" fill="#a94709" stroke="white" stroke-width="2"/>
 <text x="434" y="413" text-anchor="middle" class="lake">LAKE</text><text x="434" y="431" text-anchor="middle" class="lake">TAHOE</text>
 <path d="M197 414L242 407" class="leader"/><text x="191" y="411" text-anchor="end" class="basinName">Blackwood</text><text x="191" y="428" text-anchor="end" class="basinName">Creek basin</text>`);
  }
  const pins = detail
    ? ""
    : [428, 784, 809, 848, 724]
        .map((id) => {
          const [x, y] = dot(stations[id]);
          return `<button class="pin ${[784, 848, 724].includes(id) ? "west" : ""} ${id === 428 ? "regional" : ""}" data-station="${id}" aria-pressed="${pair.site === id}" style="left:${(100 * x) / width}%;top:${(100 * y) / height}%"><i></i><span>${data.pairs.find((r) => r.site === id).name}</span></button>`;
        })
        .join("");
  return `<div class="mapFrame"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${detail ? "Blackwood Creek boundary and four modeled hills. H" + pair.hill + " selected." : "Western Lake Tahoe. " + pair.name + " is " + num(pair.km, 2) + " km from H" + pair.hill + "."}">
 <image href="${relief}" x="${left(extent[0])}" y="${top(extent[3])}" width="${(extent[2] - extent[0]) * scale}" height="${(extent[3] - extent[1]) * scale}"/>
 ${outline}${detail ? "" : line}${labels.join("")}${ruler}</svg>${pins}</div>`;
}
function pairingReason(p) {
  const exposure =
    p.hill === 195
      ? "H195 faces east-southeast (111°)"
      : "H149 faces south (188°)";
  switch (p.site) {
    case 848:
      return `${exposure}. S13 started with H195 and added H149 to compare two forested slopes at nearly the same elevation with different sun exposure.`;
    case 809:
      return `${exposure}. Tahoe City Cross is just 3 m higher than Ward Creek. Using the same two hills for both stations shows how much their snow records differ against identical simulations.`;
    case 724:
      return "H417 represents higher terrain about 30 m above Rubicon. Half its area is forest and half is shrub. The station records do not establish a matching canopy.";
    case 784:
      return "H210 extends the comparison to high-elevation forest. Its elevation is within 1 m of Palisades Tahoe, though the station is nearly 10 km away.";
    case 428:
      return "CSS Lab checks the original Ward Creek hill, H195, against another regional snow record at a similar elevation. At nearly 28 km away, CSS Lab carries no calibration weight.";
  }
}
function locations() {
  const p = active(),
    station = geography.stations[p.site];
  const rows = data.pairs.map((r) => {
    const s = geography.stations[r.site],
      hill = geography.hills[r.hill];
    return {
      site: r.site,
      station: r.name,
      role: r.site === 428 ? "Regional check" : "Calibration",
      latitude: s.lat,
      longitude: s.lon,
      station_m: r.station_m,
      hill: r.hill,
      centroid_lat: hill.lat,
      centroid_lon: hill.lon,
      hill_m: r.hill_m,
      separation_km: r.km,
    };
  });
  $("content").innerHTML = `<div class="locator">
 <section><h2>Western Lake Tahoe</h2>
 <p>Select a station to see its paired hillslope and snow observations.</p>
 ${locatorMap(p, false)}
 <div class="mapLegend"><span>Calibration station</span><span>Regional check</span><span>Modeled basin</span></div>
 </section>
 <section><div class="row"><h2>${p.name} · ${p.site}</h2><small>${p.site === 428 ? "Regional check" : "Calibration station"}</small></div>
 <p>${num(station.lat, 5)}° N &nbsp; ${num(-station.lon, 5)}° W · NRCS SNOTEL</p>
 <div class="scores">${[
   ["Station elevation", num(p.station_m, 0) + " m"],
   ["H" + p.hill + " elevation", num(p.hill_m, 0) + " m"],
   ["Separation", num(p.km, 2) + " km"],
 ]
   .map(
     ([key, value]) =>
       `<div><small>${key}</small><span class="big">${value}</span></div>`,
   )
   .join("")}</div>
 <div class="tools">${choosePair()}<button class="mapLink" data-view="site">Compare snow →</button></div>
 <p id="pairReason"><strong>Why this pair?</strong> ${pairingReason(p)}</p>
 ${locatorMap(p, true)}
 <p class="note">Blackwood Creek · The orange dot marks the selected hill centroid. The dashed line on the regional map shows station-to-centroid separation.</p>
 </section></div>
 <section><h2>How we chose the hillslopes</h2>
 <p>All five stations lie outside Blackwood Creek basin. S13 chose hills at similar elevations to compare exposure and weather across the region. We kept those pairs fixed for both phase rules. We did not search the 601 hills for the nearest centroid or the best snow fit.</p>
 <p><strong>Why the shared hills matter.</strong> Ward Creek and Tahoe City Cross averaged 947 and 385 mm of annual peak SWE, respectively, over water years 1983–2025. The same modeled snowpack can fall short at Ward and exceed observations at Tahoe City Cross. Elevation alone cannot explain that difference.</p>
 <p><strong>Calibration weight.</strong> Each local station contributes 25%. We average the H195 and H149 scores within each of the two shared stations, so each of those pairs contributes 12.5%. Rubicon and Palisades Tahoe each use one hill. CSS Lab is a separate regional check.</p></section>
 <section class="locationTable"><h2>Station and hillslope coordinates</h2>
 <p>Select a pair to see why it was chosen and locate it on both maps.</p>
 ${table(
   [
     "Station / hill",
     "Latitude",
     "Longitude",
     "Station (m)",
     "Hill (m)",
     "Separation (km)",
   ],
   rows.map((r) => [
     `<button data-pair="${r.site}-${r.hill}" aria-pressed="${r.site === p.site && r.hill === p.hill}">${r.station} / H${r.hill}</button>`,
     num(r.latitude, 5) + "° N",
     num(-r.longitude, 5) + "° W",
     num(r.station_m, 0),
     num(r.hill_m, 0),
     num(r.separation_km, 2),
   ]),
   "Station locations and paired hills",
 )}
 <p class="note">NRCS station metadata · S12 project geometry · USGS 3DEP shaded relief · UTM zone 10N, grid north. Distances use the S13 great-circle calculation.</p></section>`;
  document.querySelectorAll("[data-station],[data-pair]").forEach(
    (button) =>
      (button.onclick = () => {
        const { station, pair } = button.dataset;
        const target = pair
          ? data.pairs.find((r) => pairID(r) === pair)
          : (data.pairs.find((r) => r.site === +station && r.hill === p.hill) ??
            data.pairs.find((r) => r.site === +station));
        state.pair = pairID(target);
        render();
        const focus = document.querySelector(`[data-station="${target.site}"]`);
        focus.focus({ preventScroll: true });
        if (pair) $("content").scrollIntoView({ block: "start" });
      }),
  );
  save(rows, "station-locations", "locations");
}
