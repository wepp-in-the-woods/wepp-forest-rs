# Independent Blackwood phase calibration

23 December 2026 · [Work package](../package.md) · [Fixed phase trial](../basin/README.md)

## Selection using local snow observations

The initial plan to optimize outlet discharge was superseded by a
station-only comparison. We stopped the sweep before a connected trial
completed. No partial histories enter the fit. The operator initially deferred
watershed evaluation and subsequently authorized a [separate full replay](../watershed/methods.md)
at the two frozen settings.

Fit daily snow water equivalent (SWE in mm) on all 15,706 days of
water years 1983–2025. Follow the [S8 efficiency definitions](../../20261222_s8_blackwood/calibration/design.md)
on snow. Compute NSE and original KGE for each SNOTEL–hill pair,
then average the two metrics. KGE uses the Euclidean distance of
correlation, standard deviation ratio and mean ratio from (1,1,1),
with simulated over observed ratios. Use daily WAT closes and the
same-day station value, including edited observations and zero SWE.
Area-weight OFEs within a hill. Give each of four local stations
one quarter of the score. Average H149 and H195 scores within each of
Ward Creek and Tahoe City Cross. Pair Palisades Tahoe with H210 and
Rubicon with H417. Keep the more distant CSS Lab for a separate check.
A tie favors higher mean NSE, then the lower sampled temperature.
Report the individual metric and station maxima and the leave-one-station-out
fits on the evaluated set. Sites share hills and storms.
These are in-sample scores with no temporal holdout.

SNOTEL depth, ASO, sediment and discharge do not enter selection.
Start every snow history on January 1, 1980. Follow the same continuous
weather through December 31, 2025 including warm-up. Rank on **distributed
hydrology** and repeat the control, winning value and its sampled
neighbors in standard precision. Replay each frozen setting in both
hydrology modes on the four hills with their own passes.
Use production Rust `42ed64a3` and the
[S12 files](../../20261223_blackwood_diagnosis/calibrated/methods.md).
Preserve positive precipitation ×1.20, Kcb 0.95, anisotropy 25 on
the selected horizons, hourly balance, snow density settings 100 and
250 kg/m³ and all other hillslope parameters. Change only the phase settings.

Reuse the two controls at their archived revisions, Rust `fd748085`
for legacy −1.5 °C and `e4b37223` for hourly zero. Keep Fortran
`wepp_260430` (`dac3c950`) as the fixed historical reference.
The [zero check](check-zero.sh) compared omitted and explicit 0.0
against archived 46-year H195 and H417 passes and all interchange
files for both rules and both modes. All matched byte for byte.
The workspace tests and Python run-file suite passed. The executable
SHA-256 for new runs is
`4c2421ea1dc42c8d2cb5893f9ac447b122954ab3ebbe43e6200ca00f4c12d7ed`.

## Physical interpretation and search bounds

* **Legacy RST** varies `rain_snow_threshold_c` from −3 to +3 °C.
  Warm the threshold to classify more arrivals as snow. Equality gives
  snow. [Jennings et al. (2018)](https://www.nature.com/articles/s41467-018-03629-7)
  report 50% rain–snow air temperatures of −0.4 to +2.4 °C for
  95% of stations and roughly +0.6 to +1.5 °C in the Pacific coast,
  Cascades and Sierra Nevada region. The envelope includes these
  transitions, freezing and the existing −1.5 °C Blackwood fit. It
  extends as far below that fit as the fit is below freezing to test
  whether discharge rewards an even colder effective threshold.
* **Hourly Harder–Pomeroy** varies `hp_phase_temperature_offset_c`
  from −2 to +4 °C. The [hourly curve](../phase.md) sees the solved
  hydrometeor temperature **plus** this offset. A positive shift
  gives more rain. The 50% point is
  `−ln(2.50286)/ln(0.125006) − offset`, about +0.44 °C at zero,
  ranging from +2.44 to −3.56 °C over this search. This brackets
  nearly the same transition range at saturation, with extra room
  on the cold side because evaporative cooling can put the particle
  below air temperature. The legacy threshold stays −1.5 and is
  inactive. Air, humidity and all energy inputs stay unchanged.

These are broad sensitivity bounds around the phase transition,
including deliberately cold stress tests. Neither the literature's
air thresholds nor the search limits measure local particle-temperature
bias. A fit near an extreme could compensate for the climate-file
dew point, arrival timing, pack retention, fixed precipitation scaling
or melt errors. It requires independent evidence before interpretation
as a physical correction. These limits apply only to this experiment.

## Numerical design

[Station search](station.py) compiles a scratch copy of the production
winter routine with the [probe](../basin/probe.rs). The station search
uses its own evolving snow depth and pending arrivals for dispatch.
These four hills have no frost or external rain clock and all six OFEs
have constant canopy. Soil and routing do not feed back to the snow
calculation on these decks. The probe checks **every** daily SWE value
on every OFE against the archived production controls in both modes.
The scope of this shortcut ends at the selected hills.

**Legacy threshold.** The production comparison casts the threshold to
f32 and classifies wet hours at or below that value as snow. Partition
the domain into 0.125 °C tiles to distribute work. Start at the lower
edge of each tile. During a complete history record the smallest wet
hourly temperature strictly above the current f32 threshold. Until that
next value, no decision can change. By chronological induction the
pack, activation, arrivals and later temperatures stay the same, even
where smoothing depends on previous hours. Jump to that value, start
again from 1980, and repeat to the tile edge. Include the upper domain
endpoint. Merge the four sorted sets of transitions and carry each
hill's score forward only up to its next transition. This enumerates
all distinct comparison outcomes within bounds for these histories,
including ties and plateaus. The reported coordinate is a representative
f32 input, with rounding at the f64 run-file boundary.

**Hourly offset.** Test all 6,001 points at 0.001 °C spacing across the
entire domain. [Refine](refine.py) the ten highest sampled local maxima
including eligible endpoints and both component leaders. Subdivide
the adjacent intervals tenfold twice, to 0.0001 and 0.00001 °C.
Keep earlier samples. The nested coarser grids and final neighbors
show numerical convergence. Spacing describes the search, not physical
temperature precision. The smooth fraction can still trigger discrete
changes in snowpack activation and release. An unsampled narrow maximum
or a better fit outside the bounds cannot be excluded. There is no
claim of a continuous global optimum for H–P or a discharge optimum for
either rule.

## Manual reproduction

Use the [project environment](../../../python.md) and the complete
[S12 and fixed phase histories](../basin/README.md#reproduce).
Use a fresh directory on a volume with space for the 16 production hill runs. The
first two paths below are the original archives on this machine.
The original calibration directory was `/home/workdir/blackwood-fit-GaUq20Qq`.

```sh
s=docs/work-packages/20261223_blackwood_snow
study=$s/calibration
archive=/home/workdir/blackwood-three-TOsLHmyQ
hp=/home/workdir/blackwood-hp-DGLoiItw
work=$(mktemp -d /home/workdir/blackwood-fit-XXXXXXXX)
sha256sum --quiet -c tests/fixtures/snow.sha256
cargo build --locked --release
cp target/release/wepp-forest-rs "$work/model"
bash "$study/check-zero.sh" "$archive" "$hp" "$work"
.venv/bin/python -B "$study/station.py" "$archive" "$work" "$hp"
.venv/bin/python -B "$study/refine.py" "$archive" "$work" "$hp"
.venv/bin/python -B "$study/run.py" "$archive" "$work"
.venv/bin/python -B "$study/check.py" "$archive" "$work" "$hp" --production
.venv/bin/python -B "$study/render.py" "$work" "$work/fit.html"
for f in optima convergence sensitivity response stations balances; do
    cmp "$work/$f.csv" "$study/$f.csv"
done
cmp "$work/fit.html" "$study/fit.html"
uv run --offline --no-project --with playwright python -B "$study/browser.py"
```

The fixed phase directory supplies its archived HP passes and the S13
`recheck/snow/daily.csv` extract. Its SHA-256 is
`f0bad6d5fd0f965b7c41df8a3994569247cb8e9e1531cd0235cb6593f7ad2e66`.
The [production verification](run.py) checks parsed TOML, copies
just the four hills and their inputs, and executes the release binary.
[Independent checks](check.py) compare every selected daily OFE SWE
exactly with WAT and recompute scores with the S8 implementation.
They sample the representable threshold below 17 interval edges and
check either side of the winning interval. For absolute agreement the
score tolerance is 2 × 10⁻¹², below the precision reported in the tables.

[Extraction](evidence.py) uses observations and historical Fortran from
the original S13 report. Check the pass depth (m) times density (kg/m³)
against WAT SWE (mm) within the S13 publication precision bound.
Calculate daily P − liquid − change in SWE separately on each OFE.
Obtain phase totals from the [instrumented hourly solver](../basin/partition.py)
and verify P, SWE and release against WAT. The daily SWE fields are
published as f32. The seven-day change correlation uses paired endpoints
in the same continuous season. Mean annual peaks use the first date of
each maximum. Near-tied plateaus can shift that date between precisions.

The [standalone page](fit.html) embeds summaries and selected station
series. [Browser tests](browser.py) optionally accept the root of a
[Pages build](../../20261223_pages_viewer/package.md#local-verification)
to verify both variants at desktop and phone widths.

## Station map

The [map](fit.html#locations) uses the [four SNOTEL coordinates](../../20261222_s8_blackwood/calibration/storm/sites.csv)
and the [CSS Lab station record](../snow/methods.md) from the same NRCS
metadata as S13. The seven great-circle distances to [hill centroids](../../../../tests/fixtures/blackwood_snow/hills.csv)
match the [station inventory](../snow/inventory.csv). The basin outline,
hillslope polygons and modeled outlet come from the S12 project. The
basin detail shows all parts of each selected hillslope. Both panels
use WGS 84 / UTM zone 10N with grid north up.

[USGS 3DEP](https://www.usgs.gov/3d-elevation-program/about-3dep-products-services)
one-arc-second elevations provide the shaded background. The generator
reprojects the two tiles onto a 30 m grid, colors the flat Tahoe surface
from a lake sample and illuminates the terrain from the northwest.
The background is for orientation only. It does not enter the model.
The committed [geometry](locations.json) and relief are embedded by
the renderer, so viewing the map or rebuilding the report needs no map
service. To regenerate the layers with the original S12 project and
[CSS Lab donor cache](../snow/css.py), run from the repository root.

```sh
study=docs/work-packages/20261223_blackwood_snow/calibration
project=/wc1/runs/gr/graceful-ratification
tiles=$(mktemp -d)
base=https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current
for tile in n39w121 n40w121; do
    curl -fsSL "$base/$tile/USGS_1_$tile.tif" -o "$tiles/$tile.tif"
done
uv run --locked --isolated --group analysis --group geo python -B \
    "$study/locations.py" "$project" "$tiles" "$tiles/output"
cmp "$study/locations.json" "$tiles/output/locations.json"
cmp "$study/relief.jpg" "$tiles/output/relief.jpg"
```

[locations.py](locations.py) checks the archived source hashes.
USGS can replace current tiles. JPEG encoding may differ across GDAL builds.
