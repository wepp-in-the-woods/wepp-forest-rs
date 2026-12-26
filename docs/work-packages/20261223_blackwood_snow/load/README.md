# Blackwood snow compaction under its own weight

25 December 2026 · Forest `f0766a25` with experimental snow kernels · CLIGEN `b63800b` · Water years 1983–2025

[Interactive histories and one-hour calculator](load.html) · [Earlier temperature study](../compaction/README.md) · [Work package](../package.md)

**Keep the single-hour analytic calculation for further tests. Hold adoption.**
For Harder–Pomeroy (H–P) with immediate drainage and smoothed daily
temperatures, compression under load reduced depth mean absolute error
from 0.382 to 0.241 m. It removed the settling rate jump when the pack
starts at freezing. Viscosity evaluated at 0 °C did slightly better
(0.230 m). The earlier fixed 500 kg/m³ limit still gave the lowest
mean error (0.188 m). That limit overestimated January density. The
new law underestimated density in all five months from January to May.

Depth can look right for the wrong reason. At Palisades Tahoe, the
new law's near-zero average depth bias combines a large deficit of
water with snow that occupies too much space per unit of water.
Retain the SWE and density comparisons together.

## Station evidence

[Scores](metrics.csv) below average four station scores equally.
The two-regime control uses the earlier opening-temperature history
and time at the melting point to switch between two density limits.
Both viscous runs still track their own temperature. The 0 °C experiment
holds only the temperature argument of viscosity fixed. All columns
use the same S12 precipitation ×1.20, air, phase and drainage inputs
within each row.

| Smoothed daily air | Measure | Two regimes | Viscous at 0 °C | Viscous with ice temperature |
|---|---|---:|---:|---:|
| H–P immediate | Depth MAE (m) | 0.382 | 0.230 | 0.241 |
| H–P immediate | SWE MAE (mm) | 99.37 | 99.37 | 99.37 |
| H–P 1% pores | Depth MAE (m) | 0.399 | 0.222 | 0.233 |
| H–P 1% pores | SWE MAE (mm) | 101.66 | 100.74 | 100.81 |
| RST immediate | Depth MAE (m) | 0.272 | 0.281 | 0.275 |
| RST immediate | SWE MAE (mm) | 149.51 | 149.51 | 149.51 |
| RST 1% pores | Depth MAE (m) | 0.270 | 0.285 | 0.279 |
| RST 1% pores | SWE MAE (mm) | 147.65 | 148.07 | 148.00 |

With bounded ERA5-Land hourly air, immediate H–P depth MAE went from
0.397 to 0.250 m. RST started with too little water and too little
depth. Greater compaction increased its negative depth bias. These are
coupled comparisons of different constitutive laws. They isolate the
temperature factor within the viscous pair. They do not isolate stress
from the different density dependence of the older model.

### What the SWE error hides

[Monthly and shared-day diagnostics](seasonal.csv) for distributed H–P,
smoothed daily air, immediate drainage and temperature-dependent viscosity.
The first two error columns use all available dates for each measurement.
The last two use only dates with positive SWE and depth in the observations
and all six modeled histories, including the three archived controls.
Bias is simulation minus observation.

| Station | SWE bias (mm) | Depth bias (m) | Shared days | Depth MAE (m) | MAE using observed SWE (m) |
|---|---:|---:|---:|---:|---:|
| Ward Creek #3 | +74.3 | +0.238 | 3,972 | 0.526 | 0.371 |
| Tahoe City Cross | −18.4 | −0.013 | 2,747 | 0.183 | 0.206 |
| Rubicon #2 | +124.9 | +0.405 | 4,121 | 0.784 | 0.192 |
| Palisades Tahoe | −117.0 | +0.023 | 4,424 | 0.340 | 0.737 |

For the last column calculate depth as observed SWE in mm divided by
modeled bulk density in kg/m³. This keeps the density produced by the
original load history and changes only the water amount in the depth
comparison. It is an algebraic diagnostic. A coupled change in snowfall
would also change compaction. At Rubicon excess mass accounts for much
of the depth error. At Palisades a median simulated density of 299 kg/m³
compares with 425 inferred from the station. The water deficit conceals
much of this discrepancy.

| Mean of station median density errors (kg/m³) | Jan | Feb | Mar | Apr | May |
|---|---:|---:|---:|---:|---:|
| Previous two regimes | −65 | −99 | −135 | −157 | −159 |
| Fixed 500 | +52 | +24 | −9 | −27 | −36 |
| Viscous at 0 °C | −23 | −57 | −87 | −124 | −121 |
| Viscous with ice temperature | −31 | −63 | −94 | −129 | −125 |

SNOTEL SWE divided by depth is an apparent density. Pillow and snow
depth footprints, timing, shallow readings and forest exposure matter.
The full depth score includes snow-free days. March and April depth
MAE for the new treatment reached 0.559 and 0.550 m. Across the shared
snow days its mean absolute depth error using observed SWE was 0.377 m,
versus 0.209 m for fixed 500. No single best density follows from this
comparison.

[Paired uncertainty](contrasts.csv) uses [annual SWE](annual.csv) and
[depth](depth.csv) error sums. Draw whole water years with replacement
10,000 times, keeping stations and treatments together. Use seed 20261225,
pool by available day count and take the 2.5 and 97.5 percentiles. In
the primary H–P comparison the viscous law improved over the two-regime
control in 23 of 24 years with depth readings. The pooled MAE reduction
was 0.141 m (0.083–0.208). Its error exceeded fixed 500 by 0.052 m
(0.023–0.085) and the 0 °C variant by 0.011 m (0.007–0.017).
These are in-sample contrasts conditional on the sites, sensors and
weather. A smaller error at 0 °C does not establish that the pack was
isothermal.

### Release, storms and spring loss

[Full-history pairs](pairs.csv) show identical distributed snowfall,
precipitation and melt across these laws. With immediate drainage the
full SWE and release histories were identical as well. With 1% storage,
different pore volumes moved daily SWE by up to 28.32 mm and liquid
release by 10.04 mm against the two-regime control. At Ward, January
8–9, 2017 liquid delivery rose from 188.12 to 195.82 mm. April 6–8,
2018 changed from 146.47 to 145.98 mm. These [events](events.csv) are
station plots. No outlet response can be inferred directly.

On the original [5,591 dry dates](windows.csv), March, April and May H–P
losses remained 9.30, 14.43 and 21.98 mm/day under immediate drainage.
The viscous 1% history gave 9.52, 14.76 and 22.40. Observed losses were
4.30, 13.70 and 28.81. Compaction alone leaves the early and late melt
errors unresolved.

## Continuous hourly update

The [scratch kernel](creep.rs) uses the viscosity relation in
[Vionnet et al. (2012), section 3.4, equations 5–8](https://gmd.copernicus.org/articles/5/773/2012/gmd-5-773-2012.pdf#page=7).
The [openWEPP compaction routine](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-hillslope-orchestrator/src/hydrology/09_snow_density.rs#L1469-L1515)
also uses load and temperature but includes additional multipliers and
cutoffs. This experiment uses one horizontal layer with the Crocus
top-layer stress convention. It does not implement the full Crocus
model. No parameter was fitted.

Let M be opening ice plus liquid in kg/m² (numerically equal to SWE in
mm), D depth in m, ρ = M/D bulk density, T opening ice temperature in °C,
and φ the volume of liquid per unit pack volume. Use g = 9.80665 m/s²,
mean stress σ = gM/2, η₀ = 7.62237 × 10⁶ Pa s, a = 0.1 K⁻¹,
b = 0.023 m³/kg and c = 250 kg/m³. Set the grain shape multiplier to
one because the single layer has no grain state. Retain liquid softening.

~~~
η = η₀ (ρ/c) exp(−aT + bρ) / (1 + 60φ)
dD/dt = −D σ/η
dρ/dt = A exp(−bρ)         A = c σ (1 + 60φ) exp(aT) / η₀
ρ₁ = ρ₀ + log1p(b A Δt exp(−bρ₀)) / b
D₁ = M / ρ₁
~~~

The exponential of bρ advances linearly for fixed stress, T and φ.
The update is exact for those frozen inputs over Δt = 3,600 s. It has
no density switch or temperature regime selector. Here 250 is a
scale factor, not a decision point. Skip an empty pack. Opening state
sets the rate, so this hour's air affects subsequent rates through
the [existing ice diagnostic](../compaction/thermal.rs). No heat is
credited to melt. The prior [geometry and liquid step](../storage/store.rs)
then mixes new snow, removes melted ice and drains the excess liquid.
The S12 cold settling parameter stays in the deck but does not enter
either viscous rate. The daily melt gate, RST threshold, physical
exhaustion and storage bounds remain in place.

### Checks and numerical limits

- [Eight kernel tests](checks.rs) cover fixed-input splitting, a separate
  Runge–Kutta integration of depth, monotone responses, freezing and
  density brackets, capacity contraction and exhaustion. A second
  [reconstruction](measure_load.py) checks hourly geometry in transformed
  density coordinates, ice sensible heat, total water and individual
  ice and liquid stocks.
- [Local step sensitivity](audit.csv) advances two half-hours with the same
  mass, refreshing liquid fraction and diagnostic temperature halfway.
  The largest within-history 99th percentile of the absolute shortening
  difference was 0.0188 mm. The largest single difference was 0.334 mm
  at Ward on October 25, 2021 hour 11 in the 0 °C, 1% case. For the
  temperature-dependent law maxima were 0.0633 mm with immediate drainage
  and 0.3231 mm at 1%. No half-hour feedback was propagated into later
  snow or soil states.
- At [Palisades](trace.csv) on February 26, 2019 hour 20, the two
  temperature-dependent modes shortened the pack by 10.74389 and
  10.74392 mm. On March 2 hour 16 they released 1.069595 and 1.069592 mm.
  This compares the two resulting histories. The earlier [threshold
  case](../compaction/README.md) had produced a 30.64 mm depth divergence
  with the original cutoff. Across all dates the maximum distributed
  versus standard SWE difference for the viscous candidate was 0.00562 mm.
- The 128 new audit histories cover 29,603,904 winter hours. Across
  1,233,496 restored winter midnights, 117,448 with pending tails,
  HBP and WAT matched uninterrupted runs byte for byte. Peak bulk
  density was 477.32 kg/m³ or less across both new laws. The inherited
  522 kg/m³ bound never affected release. This is evidence for these
  decks only. The viscous equation itself has no upper density bound.
  Extreme extrapolation would need a defensible pore closure constraint.
- Largest hourly water residuals were below 6.39 × 10⁻¹³ mm distributed
  and 0.000235 mm standard. Maximum sensible heat residuals were below
  2.80 × 10⁻⁹ and 1.54 J/m². The [daily ledgers](balance.csv) include
  five distributed balance checks per history and depth × density
  consistency. [Temperature diagnostics](temperature.csv) describe bulk
  ice only. The experiment has no coupled latent heat, radiation,
  refreezing or soil heat budget.
- [CPU timings](timing.csv) sum the median of three rotating passes for
  32 histories per mode and treatment with 22 concurrent, single-thread
  workers. Two regimes, 0 °C and full viscosity took 274.6, 275.5 and
  274.0 CPU seconds distributed and 49.7, 49.3 and 49.2 standard.
  Differences are small at this resolution. The timings include all
  hillslope work and exclude instrumentation.

## Decision and next evidence

The [subsequent matched-load study](../mixing/README.md) separates
accumulation from dry intervals. [Explore the 673 linked sequences](../mixing/mixing.html)
at measured SWE. The earlier full-history results below remain unchanged.

Keep the continuous law as a research candidate. Retain fixed 500 as
an empirical reference. The 0 °C comparison suggests that changing
temperature sensitivity alone has little leverage over the spring
density deficit. Before adding complexity, separate periods of new
snow from uninterrupted settlement and compare observed and modeled
changes in depth at matched mass and load. Check whether repeated
mixing of fresh snow or missing wet-snow evolution accounts for the
late bias. Validate against independent profiles where possible. Keep
the daily melt gate, basin tests, precipitation adjustment and fitting
on hold for operator review.

## Offline reproduction

Start from the [previous compaction replay](../compaction/README.md#offline-reproduction).
Use its `stations` and `job` directories, including input decks, tracked
executables, WAT/HBP, hourly logs and daily Parquet. Plain logs and
losslessly compressed `.bin.zst` copies are supported. The latter need
`zstd`. The [builder](build_load.py) starts from the same pinned Git
archive of Forest and substitutes only the scratch compaction operator.
Use the repository analysis environment and a fresh output path.

```sh
b=docs/work-packages/20261223_blackwood_snow
l="$b/load"
previous="$job"
dir=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
sha256sum --quiet -c "$b/air/snapshot.sha256"
.venv/bin/python -B "$b/baseline.py"
rustc --edition=2024 --test "$l/checks.rs" -o "$dir/checks"
"$dir/checks"
for law in creep isothermal; do
  for arm in zero pore; do
    .venv/bin/python -B "$l/build_load.py" "$dir" "$law" "$arm"
  done
done
.venv/bin/python -B "$l/run_load.py" "$dir" "$stations" "$previous"
.venv/bin/python -B "$l/run_load.py" "$dir" "$stations" "$previous" audit
.venv/bin/python -B "$l/measure_load.py" "$dir" "$stations" "$previous"
.venv/bin/python -B "$l/render_load.py" "$dir"
uv run --no-project --with playwright python -B "$l/browser.py"
```

The [runner](run_load.py) verifies climate and deck identities. Each of
the 192 histories runs continuously from 1980 through 2025 with three
timed repeats. All 64 two-regime controls match the archived outputs.
The earlier cutoff, fixed 300 and fixed 500 records are reused directly.
Inputs stay at the level one-OFE plot, gridMET precipitation ×1.20,
100 kg/m³ fresh snow, RST −1.5 °C or H–P offset 0 °C, H4 humidity and
smoothed daily or embedded hourly air. Score all 15,706 days per station
in water years 1983–2025 including edited and zero SWE. Depth has 8,080
available readings per site, 8,444 at Palisades. See [station preparation](../air/README.md).

The [renderer](render_load.py) embeds daily distributed series rounded
to three decimals using gzip. The calculator uses the same analytic
equation on an independent example. [Browser checks](browser.py)
exercise the offline report and optionally a hosted report URL. For CSV
fields, `tracked` is the two-regime control, `melt` the archived 500
limit, `isothermal` the 0 °C viscosity experiment and `creep` the
temperature-dependent law. In pairs, d is depth (m), s SWE, p received
precipitation, r release, liq held water, snow snowfall and melt_mm
melt (all water quantities in mm). Sums of stocks represent stock-days.
Month zero denotes the full selected sample.
