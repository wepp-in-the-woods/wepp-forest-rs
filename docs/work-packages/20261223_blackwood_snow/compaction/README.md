# Hourly compaction and ice temperature at four Blackwood stations

25 December 2026 · Forest `f0766a25` with scratch variants · CLIGEN `b63800b` · Water years 1983–2025

[Interactive histories and daily CSV](compaction.html) · [Previous drainage experiment](../storage/README.md) · [Work package](../package.md)

The [subsequent load study](../load/load.html) tests continuous
viscosity with the same temperature diagnostic. See the
[results at matched SWE](../load/README.md).

**Continue with analytic settling. Hold adoption.** Estimating bulk ice
temperature and integrating compaction hourly removed the Palisades
density cutoff artifact. Harder–Pomeroy depth error fell from 49 to
38 cm. Almost the same improvement came from relaxing toward 300 kg/m³
all the time. The stronger 500 kg/m³ treatment gave 19 cm, but it made
the pack too dense early in winter and too light in late spring.
None of the settling treatments corrected the timing of spring SWE loss.

## What changed

All four treatments use the [explicit ice and liquid balance](../storage/store.rs).
The control retains settling below a daily midpoint of 0 °C at opening
bulk densities up to 250 kg/m³. Any fractional snowfall still resets
age. In the three experiments age is recorded but no longer controls
compaction. Both the 250 cutoff and the restriction of settling to
cold days are removed. The total response therefore includes changing
the age dependence and hours eligible for settling. The daily **melt**
gate, meteorology, accumulation, rain heat and melt potential stay fixed.

For each limit R we use the [exact solution](settling.rs) for opening
bulk density ρ and duration h in hours.

~~~
ρ' = ρ + max(0, R − ρ) (1 − exp(−h/200))
D' = D ρ/ρ'
~~~

This step conserves mass, cannot expand the pack and precedes mixing,
melt and drainage. Zero opening ice means no settling. The limiting
density is approached continuously. An already denser pack retains
its density. The relation and the 200-hour, 300 and 500 kg/m³ choices
come from [Essery (2015), Eq. 19 and Table 2](https://gmd.copernicus.org/articles/8/3867/2015/gmd-8-3867-2015.pdf#page=5).
The two fixed treatments use the cold or melting limit throughout.
They are end members for this calculation. Neither is an estimate of
the true density of every pack. The third treatment tracks temperature.
We did not fit any constants to station observations. The earlier
[openWEPP review](../retention/architecture.md) and its
[compaction implementation](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-hillslope-orchestrator/src/hydrology/09_snow_density.rs#L1464-L1514)
informed the comparison. We did not import its multipliers, substeps or
additional guards.

### How snow temperature is tracked

Forest's [frost boundary](../../../../src/continuous/frost.rs#L1849)
computes a surface temperature on active hours and can skip warm hours.
The experiment adds one persistent bulk ice temperature in °C to the
scratch winter state. The same state travels through midnight, mixed
snowfall, partial melt and exhaustion. It affects compaction only.
The [temperature calculation](thermal.rs) is a one-node diagnostic we
designed for this experiment. It does not implement the full energy
model in Essery.

- Hold hourly air A, opening depth D (m) and ice I (m water equivalent)
  fixed for this heat step. Prescribe the upper boundary at the same
  air temperature used for partitioning. Insulate the base. Conductance
  to the centre is 2k/D. Use k = 0.24 W/(m K) and ice specific heat
  2,100 J/(kg K) from [Essery, Tables 1–2](https://gmd.copernicus.org/articles/8/3867/2015/gmd-8-3867-2015.pdf#page=4).
- With τ = 2,100 × 1,000 I D / (2k × 3,600) hours, solve
  T(h) = A + (T₀ − A) exp(−h/τ). Cap ice temperature at 0 °C.
  For positive A the time to zero is τ log(1 − T₀/A).
  Integrate cold compaction until that time and the 500 limit during
  the remaining fraction. Nonpositive air uses the cold limit for
  the full hour. No iteration or numerical time subdivision is needed.
- Remove melted mass at the temperature after exchange. Mix remaining
  ice with fresh snow at min(A, 0) by ice mass. Reset temperature on
  exhaustion. No heat is credited to Forest melt, frost or soil.
  The diagnostic omits solar, longwave, turbulent and rain heat,
  liquid heat capacity, refreezing and the underlying soil. An air
  boundary and a half-depth path can give a deep pack a long thermal
  memory. No station snow-temperature observations validate this state.
- **A temperature switch remains.** For ice starting at 0 °C the
  tracked law gives an entire warm hour for arbitrarily small positive
  air, and none for air at or below zero. The [boundary tests](checks.rs)
  bracket that jump. The fixed-limit laws have no such change in rate.
  Retain the tracked temperature as a diagnostic until a continuous
  rate can represent the wetting and loading processes independently.

## Station results

[Daily and seasonal scores](metrics.csv) use equal station weights.
Four sites, two phase rules, two temperature forcings, two drainage
choices, four settling laws and two hydrology modes give 256 histories.
The following are distributed results with smoothed daily air.

| Phase and drainage | Measure | 250 cutoff | Fixed 300 | Fixed 500 | Tracked |
|---|---|---:|---:|---:|---:|
| H–P immediate | Depth MAE (m) | 0.491 | 0.387 | 0.188 | 0.382 |
| H–P immediate | SWE MAE (mm) | 99.37 | 99.37 | 99.37 | 99.37 |
| H–P 1% pores | Depth MAE (m) | 0.512 | 0.404 | 0.190 | 0.399 |
| H–P 1% pores | SWE MAE (mm) | 102.12 | 101.65 | 100.46 | 101.66 |
| RST immediate | Depth MAE (m) | 0.256 | 0.265 | 0.334 | 0.272 |
| RST immediate | SWE MAE (mm) | 149.51 | 149.51 | 149.51 | 149.51 |
| RST 1% pores | Depth MAE (m) | 0.256 | 0.263 | 0.332 | 0.270 |
| RST 1% pores | SWE MAE (mm) | 147.20 | 147.57 | 148.55 | 147.65 |

With bounded ERA5-Land hourly air, H–P immediate depth MAE was 0.512,
0.403, 0.188 and 0.397 m. Standard reproduced the primary H–P daily
depth scores to 0.001 m. The [full-history pairs](pairs.csv) confirm
that distributed immediate-drainage SWE and release were identical
for all laws, dates and forcings. Both storage choices had identical
precipitation, snow and melt across laws. With 1% retention, changing
pore volume alone moved daily SWE by up to 52.76 mm and release by
12.19 mm. RST already lacks SWE and depth. Making that pack denser
generally worsened depth.

| H–P immediate, daily air | 250 MAE (m) | 300 MAE | 500 MAE | Tracked MAE | 500 bias (m) |
|---|---:|---:|---:|---:|---:|
| Ward Creek #3 | 0.638 | 0.487 | 0.194 | 0.475 | +0.074 |
| Tahoe City Cross | 0.102 | 0.084 | 0.087 | 0.085 | −0.067 |
| Rubicon #2 | 0.796 | 0.654 | 0.254 | 0.641 | +0.228 |
| Palisades Tahoe | 0.431 | 0.322 | 0.216 | 0.327 | −0.140 |

The fixed 500 mean depth bias of +0.024 m hides opposing site errors.
[Monthly comparisons](seasonal.csv) on common positive SWE and depth
pairs give mean site median apparent density errors of +52 kg/m³ in
January, −9 in March and −36 in May for fixed 500. Tracked values were
−65, −135 and −159. These ratios combine snow pillow and depth sensor
footprints and are sensitive to shallow readings and measurement dates.
Grid elevation, exposure, canopy and precipitation errors also affect
the comparison. A low depth error can compensate for a low SWE.

The [paired resampling](paired_mae.csv) uses [SWE](annual.csv) and
[depth error sums](depth.csv) from all sites together, 10,000 draws with
replacement of whole water years, seed 20261225. Twenty-four years have
at least one reported depth. Tracked H–P improved pooled depth error
in 22, with a day-weighted mean reduction of 0.109 m (95% percentile
interval 0.077–0.144). Fixed 500 improved 21 and reduced error by
0.303 m (0.186–0.433). These pooled contrasts weight available readings,
while the score tables average station means. Intervals are conditional
on sites, forcing and sensors. This was an in-sample experiment.

### Spring and storms

On the original [5,591 dry dates](windows.csv), March, April and May
SNOTEL losses were 4.30, 13.70 and 28.81 mm/day. Immediate H–P gave
9.30, 14.43 and 21.98 with every law. Tracked 1% gave 9.52, 14.86
and 22.57. The seasonal mismatch persists. At Ward on January 8–9,
2017 the cutoff released 195.06 mm under H–P 1% and tracked released
188.12 mm. On April 6–8, 2018 these were 146.26 and 146.47 mm.
[Event records](events.csv) include observed and modeled entering and
closing stocks. These station plots supply no measurement of liquid
outflow or watershed discharge.

### Thermal conflicts

Across 790,026 opening ice hours in the primary H–P immediate evaluation,
the average opening temperature was −1.77 °C. Time at the melting point
under positive air accounted for 19.2%, with 5,970 within-hour transitions.
Forest assigned 54.4% of melt water to hours when estimated bulk ice
remained cold after exchange. Monthly fractions were 78.7% in March,
62.7% in April and 51.9% in May. In H–P 1%, 80.7% of hours ending with
liquid also ended with subzero bulk ice. [Temperature ledger](temperature.csv)
reports these diagnostics. Surface melting can coexist with a colder
interior. A veto on melt whenever bulk ice is cold would suppress
substantial May melt where the current model already falls short.

## Verification

- The [Palisades trace](settling.csv) covers the original February 26,
  2019 hour 20 case. The cutoff produced 0 versus 30.64 mm shortening
  in distributed and standard runs. Tracked produced 7.465 and 7.466 mm
  from its own histories. The March 2 hour 16 release gap fell from
  0.284 mm to zero. The largest paired daily SWE gap with pore storage
  fell from 0.285 to 0.0058 mm. The [unit tests](checks.rs) also feed
  the original near-250 states to the continuous update and verify
  splitting invariance under fixed limits, no expansion, exhaustion,
  mixing and heat crossing in both precisions.
- [Hourly checks](audit.csv) cover 44,405,856 new winter hours and reuse
  the previous 64 control ledgers. The 192 new runs restored full snow
  state at 1,850,244 winter midnights including 176,172 pending tails.
  WAT and HBP matched continuous runs byte for byte. The largest hourly
  water residuals were 7.22 × 10⁻¹³ mm distributed and 0.000235 mm
  standard. No 522 kg/m³ cap correction was needed. Independently
  recomputed geometry agreed to 3.56 × 10⁻¹⁵ m and 1.84 × 10⁻⁶ m.
  [Daily ledgers](balance.csv) include 46-year residuals, all five
  distributed balance checks and HBP/WAT consistency.
- [Independent checks](evaluate.py) compute cold content as −2,100,000 I T
  J/m². Closing content equals opening less conductive warming, plus
  incoming snow cold content, less content carried by melting ice.
  The latter is the implied extra heat needed to warm the removed ice
  to zero. Maximum hourly residuals in the evaluation were 1.12 × 10⁻⁸
  J/m² distributed and 1.53 J/m² standard. This closes the ice sensible
  heat bookkeeping only. The imposed melt still lacks a coupled latent
  heat and refreezing balance.
- [Three rotated timings](timing.csv) and a [separate tracked batch](tracked_timing.csv)
  use 12 workers per batch and one thread per run. Sum median child CPU
  seconds over 32 histories per mode. Cutoff, 300, 500 and tracked took
  273.9, 271.5, 279.0 and 302.0 seconds distributed and 48.4, 48.3,
  49.6 and 53.0 standard. The batches overlapped each other and some
  compilation. The roughly 10% tracked difference is indicative only.
  Audit binaries are excluded. No production performance claim follows.

## Recommended next test

Keep the 300 and 500 limits as controls. Test a continuous compaction
rate driven by overburden and temperature. Compare seasonal density and
depth with the same SWE trajectories before changing melt. A single
well-mixed layer cannot distinguish a warm surface from a cold core.
Check cold content against independent snow profiles or other thermal
observations before using it to limit melt. Any coupled heat experiment
must account for incident energy, refreezing, rain, soil exchange and
exported water exactly once. Hold basin runs, adoption and calibration.

## Offline reproduction

Start with the [station and storage replay](../storage/README.md#reproduction).
Set `stations` to the original air study directory and `controls` to the
previous storage scratch directory containing zero, pore, and their
per-site runs and audit files. The control executables and site folders
must share the root. The 64 cutoff replays were byte-checked against
those archives. [Compilation](compile_study.py) uses the same pinned
Forest source and the prior [scratch builder](../storage/build.py).
Only the experimental settling calculation and tracked state change.

Use 1980–2025 continuously. Both temperature sources, RST −1.5 °C,
H–P offset 0 °C, H4, new snow 100 kg/m³, S12 management and precipitation
×1.20 remain fixed. The original 250 setting stays in all files and is
only consumed by the cutoff control. Score October 1982 through September
2025 on 15,706 dates per station with zero and edited SWE and available
depth including zeros. See [station preparation](../air/README.md).
No PRISM input is used.

```sh
b=docs/work-packages/20261223_blackwood_snow
c="$b/compaction"
controls="$scratch"
job=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
rustc --edition=2024 --test "$c/checks.rs" -o "$job/checks"
"$job/checks"
for law in cold melt tracked; do
  for arm in zero pore; do
    .venv/bin/python -B "$c/compile_study.py" "$job" "$law" "$arm"
  done
done
for batch in fixed tracked; do
  .venv/bin/python -B "$c/replay_compaction.py" "$job" "$stations" "$controls" "$batch"
  .venv/bin/python -B "$c/replay_compaction.py" "$job" "$stations" "$controls" "$batch" audit
done
.venv/bin/python -B "$c/evaluate.py" "$job" "$stations" "$controls"
.venv/bin/python -B "$c/seasonal.py" "$job"
.venv/bin/python -B "$c/render_compaction.py" "$job"
uv run --no-project --with playwright python -B "$c/browser.py"
```

The [manual runner](replay_compaction.py) verifies climate hashes and
repeats each run three times. Timing values vary. [Monthly scores](seasonal.py)
use month 0 for all dates. In [pairs.csv](pairs.csv) d is depth in m,
s is SWE, p precipitation, r liquid release, snow snowfall and melt_mm
phase transfer in mm. Sums of stocks are stock-days. The [hourly log](heatlog.rs)
aligns with the [water audit](../storage/audit.rs) and records air,
opening ice temperature, ice after exchange, warm duration and closing
ice temperature. [Renderer](render_compaction.py) embeds distributed
daily values to three decimals with gzip and a browser DecompressionStream.
The [browser test](browser.py) accepts a hosted report URL in addition
to the offline file. Summary tables use unrounded simulation outputs.
