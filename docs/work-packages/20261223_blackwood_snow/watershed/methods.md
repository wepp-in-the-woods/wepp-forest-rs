# Reproducing the fitted Blackwood watershed comparison

23 December 2026 · [Report](watershed.html) · [Findings](README.md) · [Work package](../package.md)

## Fixed design

The [station experiment](../calibration/design.md) chose settings from daily
snow water equivalent (SWE) at four SNOTEL sites. The new experiment uses
those two [selections](../calibration/optima.csv) unchanged, including the
full precision of the threshold. Distributed hydrology is primary. Standard
repeats each choice to test whether the hydrology mode changes the finding.
Neither the outlet nor the grids affected these choices. S12 already used
the discharge record for calibration, so this is not a temporal holdout.

| CSV keys | Phase | Revision |
|---|---|---|
| RD, RS | Fitted legacy RST, −1.90890634059906 °C air temperature | Rust 8111ebe3 |
| HD, HS | Fitted hourly Harder–Pomeroy, +3.25717 °C hydrometeor offset | Rust 8111ebe3 |
| D, S | Archived S12 RST, −1.5 °C | Rust fd748085 |
| ZD, ZS | Archived H–P, zero offset | Rust e4b37223 |
| F | Historical wepp_260430 | Fortran dac3c950 |

D and S suffixes mean distributed and standard. The [earlier trial](../basin/README.md)
used HD and HS for zero offset. Here those runs have Z prefixes. All four new
runs use the same release executable as the station verification at 42ed64a3.
Positive offsets shift water toward rain. The two temperatures refer to
different physical quantities. The scenario retains [S12](../../20261223_blackwood_diagnosis/calibrated/methods.md)
climates including precipitation ×1.20, snow densities 100 and 250 kg/m³,
Kcb 0.95, the selected soil horizons at anisotropy 25, hourly balance,
Forest surface resistance, 600 s MC4 and channel Manning’s n of 0.040.
Each history starts from January 1, 1980, regenerates all 601 hillslope
passes and routes them through 315 channels to outlet 916. Observations
begin after two years of initialization.

## Evidence and checks

- [Replay](replay.py) configures 601 hill decks and the watershed deck per
  case with the same writer as the station experiment. [Verification](verify_hills.py)
  compares all 3,015 files per case to the corresponding S12 inputs after
  applying only those snow fields. Each input digest hashes sorted file
  names, each followed by a zero byte and the raw SHA-256 of the content.
  The [hill checks](checks.csv) retain deck and pass hashes, OFE count,
  largest snow residual by magnitude with signed operands, OFE and day,
  and maximum depth × density discrepancy. Check all OFEs, areas and
  calendar slots on the full 16,802 days. Consecutive closes start on
  January 2, 1980. Match all 16 station passes to [the calibration hashes](../calibration/balances.csv)
  before reusing the [station statistics](../calibration/stations.csv)
  and observed and simulated series embedded in the station report.
- [Daily histories](daily.csv) cover 1982–2025. Bare model keys give m³/s.
  Suffixed columns contain received precipitation, hourly snowfall and rain
  summed by receiving day, liquid passed to the surface and closing SWE,
  all in mm over the hillslopes. The [phase replay](../basin/partition.py)
  uses each history’s opening snow presence and both fitted temperatures.
  It checks received P on every OFE-day and SWE and release on fixed-cover
  OFEs. See the [probe assumptions](../basin/README.md#hourly-replay).
  Precipitation totals can move across midnight with winter activation
  even when the source files agree. The [phase means](phase.csv) average
  44 calendar totals. Storm splits precede retention and melt. The
  interactive wet-spell button groups consecutive days with positive
  received precipitation across the four fitted runs. Dry days open individually.
- [Scoring](compare.py) joins USGS 10336660 and [S12 daily records](../../20261223_blackwood_diagnosis/calibrated/daily.csv)
  with the [earlier hourly records](../basin/daily.csv) and new flows by
  date. Divide daily outlet volume by 86,400 seconds. [Scores](scores.csv)
  use the S12 NSE and original KGE definitions. Each of 528 monthly means
  receives equal weight. Clean scores drop gauge estimates and the eight
  historical Fortran warning dates across all models. The report’s monthly
  pattern groups daily means by calendar month.
- [Transfer scores](transfer.csv) recompute the four-site SWE objective
  from the original and fitted daily station histories. Take the mean
  of daily NSE and original KGE per pair. Average pairs within each
  station, then average the four stations. Apply the same weights to
  individual RMSE values. The distributed fitted scores must reproduce
  the selected objective values to within 10⁻¹⁰. CSS Lab remains separate.
- [Seasonal totals](years.csv) and [means](means.csv) use equivalent mm
  over 26,579,114.31 m² for both gauge and modeled volumes. This modeled
  area is 8.12% smaller than the gauge basin. No area adjustment enters
  flow efficiencies. Day zero is the first day of the period. Timing uses
  first cumulative half-volume crossing and the discharge-weighted centroid.
  [Events](events.csv) keep the original S12 observed peaks at least seven
  days apart within each pool. [Flood biases](floods.csv) use sums for
  the top 20 and 50. Peak means the largest daily mean within one day of
  the observed center. Volume uses three days either side plus the center.
- [Survey tables](grids.csv) use the [S13 clock and footprint checks](../spatial/README.md).
  Compare 29,393 shared 30 m hillslope cell centers from three 50 m ASO
  flights in 2022. Model closes default to the last flight day. Pixel
  reuse, timing within the flight and modeled density limit precision.
  The April documentation reports about ±0.08 m long-term depth uncertainty.
  No basin SWE confidence interval is available. SNODAS is a gridded
  analysis with 29,532 sampled centers and two possible close dates.
  No May 2023 ASO grids or historical Fortran snow depths were available.
- [Water](water.csv) uses WAT area-weighted stocks and terminal pass fluxes.
  The [detailed budgets](budgets.csv) and [daily residual extrema](audit.csv)
  follow the [S13 ledger](../outlet/README.md). Dated windows overlap.
  Snow residual equals P minus liquid minus change in SWE. Subtract soil
  change, ET, deep drainage and surface and lateral export from liquid for
  the unassigned term. The detailed hillslope remainder also subtracts
  interception change. Unpublished storage and transfer timing limit
  interpretation. Groundwater is evaluated after the daily baseflow debit.
  Surface, lateral and baseflow plus net routing and channel exchange
  recover the outlet. Depth terms are mm except routing volumes in m³.
- [Run checks](runs.csv) include startup, the outlet time series digest,
  the minimum daily volume minus 300 s times instantaneous peak, and the
  largest water, sediment and class errors. [Differences](differences.csv)
  show signed differences at the largest absolute daily gaps and full
  totals for fluxes, including startup. [Export](sediment.csv) and
  [36 event windows](loads.csv) compare all modeled sediment classes with
  suspended load over January 1982 through September 1992. Each model
  uses the same 282 event days. Daily modeled export must match the routing
  ledger exactly. [Fortran caveats](../forest/README.md) include daily snow
  discontinuities and unreliable instantaneous peaks.
- The script checks the five archived models against all published flow,
  timing, flood, water and sediment summaries. Tables use up to 12
  significant digits, except the phase probe and grid inputs at 10.
  Computation precedes display rounding. Broad differences include changes
  to antecedent snow, soil and channel conditions. They cannot isolate a
  single hourly process.

## Manual reproduction

Use the [project environment](../../../python.md), hydrated fixtures and
a fresh scratch directory. The archived S12 and earlier phase directories
are required. The [original basin instructions](../basin/README.md#reproduce)
describe preparation of the terrain and SNODAS cache. Paths on this host
were as follows.

```sh
study=docs/work-packages/20261223_blackwood_snow/watershed
archive=/home/workdir/blackwood-three-TOsLHmyQ
original_hp=/home/workdir/blackwood-hp-DGLoiItw
project=/wc1/runs/gr/graceful-ratification
grids=/tmp/blackwood-check-1vK10b
root=/home/workdir/blackwood-watershed-UYcWjoes
```

To regenerate simulations, use the evaluated Rust source and a new root.
Run from the repository root. Skip this block to analyze existing outputs.

```sh
root=$(mktemp -d /home/workdir/blackwood-watershed-XXXXXXXX)
cargo build --release --locked
.venv/bin/python -B "$study/replay.py" "$archive" "$root"
```

[Analysis](analyze.sh) verifies checksums, repeats the S13 baseline, reads
the four histories, runs the diagnostic probe, compares all tables and
rebuilds the report. Different build environments can change executable
hashes. In that case inspect pass and outlet hashes separately.

```sh
bash "$study/analyze.sh" "$archive" "$original_hp" "$root" "$project" "$grids"
```

To regenerate only the standalone file and test it with Chrome, use the
committed evidence and station report. The optional browser argument
is the [Pages build directory](../../20261223_pages_viewer/package.md#local-verification)
ending in `wepp-forest-rs`.

```sh
.venv/bin/python -B "$study/render.py" "$study" "$root/rebuilt.html"
cmp "$study/watershed.html" "$root/rebuilt.html"
uv run --no-project --with playwright python -B "$study/browser.py"
```
