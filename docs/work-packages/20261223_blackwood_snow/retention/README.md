# Spring snow retention at four Blackwood stations

25 December 2026 · Forest `1d406902` · cligen-rs `b63800b` · 1983–2025

[Interactive dry spells](retention.html) · [Work package](../package.md) · [Station histories](../air/stations.html) · [Original S12 ledger](../balance/README.md)

**Follow-up** · The [continuous station runs](../storage/storage.html)
now test both liquid capacities proposed below. See the
[results and remaining settling cutoff](../storage/README.md).

## Decision

**Test the representation of liquid storage before recalibrating phase.**
With the same daily temperature profile, both phase rules calculated
nearly the same dry-day melt. The H–P histories brought much more water
and a less dense pack into spring. These states delayed release.
The delay persists after matching starting SWE alone. It disappears
after matching bulk density as well. Matched wet days show a further
effect from current precipitation phase.

The results also argue against forcing immediate drainage throughout
spring. A pack initialized at the release threshold loses too much
water in March and too little in May. Keep existing defaults. The
operator decision is whether to design a bounded liquid-storage
experiment. No candidate physics or calibration entered these runs.

## R1 · What happens to applied melt?

At Ward Creek from the close of April 22 through May 2, 2022, the gauge
and all eight simulations received zero precipitation. The ten daily
temperature midpoints were positive. Observed SWE fell from 523.24 to
327.66 mm. The simulated daily-temperature packs each received 127.68 mm
of applied melt according to MELT. Their outcomes differed.

| Series | Start SWE (mm) | Depth (m) | Bulk density (kg/m³) | SWE loss (mm) |
|---|---:|---:|---:|---:|
| SNOTEL | 523.24 | 1.372 → 0.660 | 381 → 496¹ | 195.58 |
| RST daily | 484.64 | 1.436 → 1.071 | 337 → 350 | 109.94 |
| H–P daily | 1,506.69 | 6.014 → 5.525 | 251 → 273 | 0 |
| RST hourly | 449.43 | 1.284 → 0.933 | 350 → 350 | 122.78 |
| H–P hourly | 1,453.89 | 5.815 → 5.344 | 250 → 272 | 0 |

¹ SWE divided by depth from neighboring sensors. [Ward trials](ward.csv)
and [hourly terms](ward_hours.csv) include the original states and
continuous model calculations, respectively.

The [inherited snow routine](../../../../src/continuous/winter.rs#L255-L332)
follows Forest `b96bfced`, `src/snowd.for` lines 251–295. The source
explicitly uses melt to increase density and retains rain in the remaining
capacity. The physical justification for the particular 350 kg/m³
threshold is unresolved. The distinct absolute density cap is **522**
kg/m³. The 250 kg/m³ setting governs cold-day settling.

During partial melt of a dry pack initially below 350, let S be opening
SWE in mm and D′ be depth after shortening in metres. Outflow in mm is
`max(0, S − 350 × D′)`. At or above the threshold applied melt drains.
Full melt releases the pack. The routine has no separate liquid state.
An applied melt term can raise density without changing SWE. Repeated
terms cannot be interpreted as the volume of distinct ice converted to
liquid. The observed net SWE loss can include other processes.

For the Ward H–P daily pack, the same SWE would reach the threshold at
4.305 m. After losing 0.489 m it was still 5.525 m deep. Giving it just
523.24 mm at its own density still produced zero release. With the
same SWE and the RST opening density, release rose to 108.53 mm.
Even the 350-start test released only 127.68 mm, 67.90 mm short
of observed loss.

## R2 · Which entering states matter?

[Dry days](dry.csv) · [By station](stations.csv) · [By month](months.csv) ·
[Spell totals and errors](spells.csv) · [Uncertainty](intervals.csv)

Use complete 1980–2025 histories with [the station inputs and controls](../air/README.md#controlled-experiment).
One level 1 × 1 m plot per site has the S12 hillslope 195 soil, cover
and management. The simulated canopy fraction was 0.90. Keep gridMET
precipitation ×1.20, generated CLIGEN storms, MELODIST H4 humidity,
RST −1.5 °C, H–P zero offset and the original density settings.
Compare daily smoothed and embedded bounded ERA5-Land temperature.
Distributed is primary. Standard repeats every control. These plot
results cannot establish catchment discharge or a local canopy effect.

Select March through May in 1983–2025 with zero gauge precipitation,
zero received P and snow present at opening in the observation and
all eight histories. Consecutive selected days form 1,565 spells
covering 5,591 station-days. The sample includes unchanged readings and
SWE gains. It excludes days after any history runs out of snow, so it
cannot measure the entire late-season persistence error.

At each start only, change the following states in an isolated call to
the same routine and carry that copy through the spell. Recalculate
depth as SWE / density. Neither the soil nor the continuous pack sees
these changes. RST daily is the common model anchor within each mode.

| Opening condition | RST daily | H–P daily | RST hourly | H–P hourly |
|---|---:|---:|---:|---:|
| Continuous | 9.13 | 3.36 | 8.49 | 2.86 |
| Observed SWE, own density and age | 9.10 | 5.64 | 8.38 | 5.13 |
| Also match age to RST daily | 9.10 | 5.64 | 8.38 | 5.13 |
| Also match density to RST daily | 9.10 | 9.10 | 8.65 | 8.65 |
| Observed SWE, RST daily age, density 350 | 15.42 | 15.42 | 14.72 | 14.72 |

All entries are mean release in mm per selected day. SNOTEL lost
**14.83 mm/day**. Each station-day has equal weight. Preceding stock and
density both contribute. Their effects depend on the order of substitution.
Matching age changed some densities but no dry-day release in this sample.
It leaves open the effect of earlier snowfall resets. At equal starting
state and equal weather the complete dry trajectories agree exactly
across phase rules, as required with no precipitation.

On the [4,167 days with observed loss](loss_days.csv), a shallower pack
with zero release occurred on 40.2% of daily RST days and 76.4% of
daily H–P days. This uses unrounded hourly states. The earlier walkthrough
used serialized depth and therefore counted a few very small reductions
differently. Compaction can shorten a pack without melt.

### Wet days

[Spring means](wet.csv) · [Monthly results](wet_months.csv) · [Storm days](storms.csv)

For each day with positive modeled arrivals and opening snow in all
eight histories, restart from that day's RST daily depth, density and age.
Keep the original receiving-hour arrivals, including overnight tails.
Check all 24 amounts across cases and hourly forcing within temperature
source. Return to the continuous run for the next day's anchor. This
test isolates a one-day response. It does not measure subsequent drainage
from those independent restarts.

Across 6,029 March–May station-days, RST daily assigned 5.55 mm/day
to snow and H–P daily assigned 10.12. Starting from identical packs,
release was 8.13 versus 4.41 mm/day. The continuous H–P release was
only 1.90. Part of that wet-day gap therefore reflects inherited storage
and part remains with the phase split alone. Gauge precipitation averaged
8.62 mm/day against 12.77 modeled. Observed gain averaged 2.04 mm/day.
These days were selected on modeled arrivals. The discrepancy includes
spatial support, the precipitation multiplier and storm clocks.

At Ward on December 30–31, 1996 both daily rules held all incoming rain
on each matched day. On January 8, 2017 their common opening pack held
526.51 mm at 245.33 kg/m³. Of 212.25 mm received, RST called all of it
rain and held 208.22 mm. H–P called 185.36 mm rain and held all of it.
These are station plots with new forcing. Keep the earlier [basin storm
ledgers](../basin/README.md) separate.

## R3 · Density, timing and melt supply

| Month | Days | SNOTEL loss | H–P daily history | Daily at 350 | Bias at 350 with 95% interval |
|---|---:|---:|---:|---:|---:|
| March | 1,894 | 4.30 | 0.61 | 9.59 | +5.28 [4.44, 6.14] |
| April | 2,100 | 13.70 | 2.06 | 14.78 | +1.07 [0.25, 1.95] |
| May | 1,597 | 28.81 | 8.32 | 23.18 | −5.63 [−7.22, −4.15] |

All rates are mm/day. The daily 350-start test has a pooled bias of
+0.58 [−0.12, 1.28]. The hourly counterpart has −0.12 [−0.82, 0.58]
with the same March and May bias directions. Spatial cancellation
also matters. Daily release at 350 exceeded Rubicon loss by 3.14 mm/day
and fell short at Palisades by 1.45. These sensitivity tests cannot
identify the correct starting density.

- **Densification.** Of 3,259 eligible days with a positive observed
  opening depth, 2,823 had an inferred SWE/depth ratio above 350 kg/m³.
  [Sensor ratios](ratios.csv) vary by station. A snow pillow, depth sensor
  and grid cell represent different footprints. Shallow readings are
  particularly sensitive to rounding. Do not use the ratios as direct
  measurements of liquid capacity.
- **Timing.** The daily midpoint gate suppressed melt on 11.6% of
  selected days. Re-evaluating the positive hourly terms for a present
  pack on those days yielded only 0.235 mm/day averaged over all dry
  days for H–P daily. This is an exposure calculation with fixed states.
- **Melt supply.** Daily H–P applied 15.78 mm/day and released 3.36.
  Replacing the scalar dew point in the isolated potential calculation
  with hourly H4 reduced positive potential from 15.78 to 15.68 mm/day.
  This small net effect cannot establish performance on individual
  storms. WEPP sums signed solar, air/cloud, wind/dew and rain-heat terms
  and clips negative hours. These empirical melt equivalents do not
  constitute a closed thermal energy balance.
- **Observation sensitivity.** On 1,576 [QC V days](quality.csv)
  requiring V on both precipitation and SWE endpoints, mean observed
  loss was 16.06 mm/day, compared with 10.14 for continuous daily RST
  and 3.15 for H–P. Retain the full sample as primary. Intervals resample
  43 springs with replacement across stations together in 10,000 draws
  and recompute day-weighted bias. May contributes in 42 springs.
  These conditional intervals omit systematic errors in weather, canopy,
  measurement timing and site selection.

[Branch checks](brackets.csv) use one-metre synthetic packs and April 23,
2022 Ward radiation and wind. Tags 6–8 start at 349, 350 and 351 kg/m³
with the original weather. Daily drainage was 8.09, 9.09 and 9.09 mm.
Tags 9–11 hold hourly air at 3 °C and bracket the daily midpoint at
−0.05, 0 and +0.05 °C by changing Tmax one tenth of a degree either way.
Release jumped from 0 to 6.07 mm at zero. Tags 12–14 start at 249, 250
and 251 kg/m³ in cold air. Closing densities were 250.40, 251.41 and
251.00. The settling comparison includes equality and permits overshoot.
These deliberately isolated operands exercise branch order only.

## Checks and reproduction

[Hourly audit](audit.csv) · [Distributed and standard comparison](paired.csv) ·
[Source archive instrumentation](build.py) · [State copies](probe.rs)

The scratch build logs the exact winter routine on all dispatched days.
All 32 continuous WAT Parquet and HBP files matched the previous station
runs byte for byte. Across 15,544,752 hourly records including diagnostic
copies, the largest absolute residual of opening SWE + P − RM − closing
SWE was 1.37 × 10⁻¹² mm or less in distributed and 0.000627 mm or less in
standard. RM = rain − held + pack drainage. Held rain is counted on
entry and may subsequently leave. The independent dry release calculation
uses depth and the 350 rule. The signed potential recomputed in double
precision agreed within 0.00000043 mm/hour.

The [checker](analyze.py) uses a forward rounding allowance for the
mixing, settling, shortening, capacity and reporting operations scaled
to stock plus inflow. The 48-operation budget allows up to eight
roundings in each of those five steps and the final balance. The energy
check uses float32 precision, a 64-operation allowance across the four
terms, and the sum of absolute contributions with a 1 mm reference
for cancellation. No matching tolerances enter the model comparisons.

The largest dry release difference between modes was 1.445 mm at
Tahoe City Cross on March 24, 2008 with hourly RST and observed SWE.
The opening densities were 345.61 and 344.07 kg/m³. The largest wet
history gap was 3.915 mm at Palisades on May 28, 1985 with hourly RST.
Opening SWE differed by the same amount. Both modes give the same
overall interpretation.

From the repository root use the [project Python environment](../../../python.md)
and the completed [station replay directory](../air/README.md#offline-reproduction)
as `stations`. To create that directory from scratch, follow the linked
reproduction through `run.py` and its climate hash comparison before
proceeding. Keep the two work directories separate. The diagnostic build
uses the pinned Forest revision and the checked-in Cargo lockfile.

```sh
r=docs/work-packages/20261223_blackwood_snow/retention
stations="$work"
scratch=$(mktemp -d)
.venv/bin/python -B "$r/build.py" "$scratch"
.venv/bin/python -B "$r/replay.py" "$scratch" "$stations"
.venv/bin/python -B "$r/analyze.py" "$scratch"
.venv/bin/python -B "$r/results.py" "$scratch"
.venv/bin/python -B "$r/render.py" "$scratch"
git diff --exit-code -- "$r"
uv run --no-project --with playwright python -B "$r/browser.py"
```

[Replay](replay.py) stores raw little-endian float64 rows in scratch
`hours.bin` with the listed field order. Tag 0 is the coupled history,
1 observed SWE, 5 matched age, 2 matched density, 3 the 350 start and
4 the wet restart. The Ward hourly CSV uses YYYYJJJ, one-based hours,
metres for depth, kg/m³ for density, °C for air and dew point, MJ/m²
for incident radiation, m/s for wind and mm for water amounts. The
four raw terms a–d are inches of melt equivalent. [Results](results.py)
convert them to mm before summing. The [viewer](render.py) stores daily
water and depth to four decimals and modeled density to one decimal.
The summaries use original precision. Pass a local Pages report URL to
[browser.py](browser.py) to verify hosted and offline controls.

## Next experiment for review

The [openWEPP architecture review](architecture.md) proposes testing
a single retained-liquid store first. Use identical geometry with zero
storage to isolate the effect of capacity. Evaluate refreezing separately.

Compare a physically bounded liquid store with the inherited density
rule on these same storms and dry spells. Separate ice, liquid, drainage
and refreezing with mass and signed heat accounting. Check March retention,
May release and winter rain-on-snow floods jointly. Evaluate the precipitation
and canopy mismatch separately. Hold calibration and basin runs until
the operator reviews the design.
