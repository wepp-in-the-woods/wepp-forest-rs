# Reproducing the N5 watershed panel

26 December 2026 · [Design at 777062bb](plan.md) · [Hourly snowpack](../package.md)

The operator deferred sediment evaluation after freezing the study. Keep the original load windows for provenance only. The solver still runs its required checks.

## Conditions and lineage

Use a new scratch location with the two offline calibrated archives.
Keep their controls read-only. The script verifies the [Cedar Creek
snapshot](../../20261214_cedar_calibration/frost/README.md), reconstructs
the frost-enabled calibration, compares all 4,337 files, converts the
controls and checks the [Blackwood S12
lineage](../../20261223_blackwood_diagnosis/calibrated/methods.md).
Blackwood keeps its 1.20 precipitation multiplier. It uses the local
−1.5 °C RST in the base and pack-only cells. The old fitted RST string
appears only in the in-memory digest check. Cedar keeps its −2 °C RST,
local weather, bedrock factor 0.25, basal coefficient 1.1 and 0.12/day
recession. Changing a snow setting changes it on both hillslopes and
channel planes. These runs use the archived daily climates, smoothed
air reconstruction and unchanged dew points. No weather was regenerated.

Use the [project Python environment](../../../python.md) and Rust
`69ba651b` in a separate checkout for the uninstrumented release build.
At the repository root with the N5 scripts available, run

```sh
K=docs/work-packages/20261226_hourly_snowpack/n5
B=/workdir/blackwood-three-TOsLHmyQ/P25/base
C=/workdir/cedar-frost-buah7wjg
O=/workdir/warming-rrinit-20261006/snapshot
G=/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/continuous/observations.csv
W=$(mktemp -d /workdir/n5.XXXXXXXX)
P=$PWD/.venv/bin/python
cp /path/to/69ba651b/target/release/wepp-forest-rs "$W/model"
"$P" -B "$K/stage.py" "$W" "$B" "$O" "$C"
cmp "$K/inputs.csv" "$W/inputs.csv"
cmp "$K/inversions.csv" "$W/inversions.csv"
"$P" -B "$K/freeze.py" "$C" "$G"
git diff --exit-code -- "$K"
"$P" -B "$K/instrument.py" "$W/trace"
"$P" -B "$K/replay.py" "$W" 44 "$B/status" > "$W/replay.log" 2>&1
```

The timing file supplies scheduling order only. Each hill runs with
one worker. Routes use ten workers and 4 GiB of pass memory. The
[observer](instrument.py) prints sparse daily snowfall, closed depth,
midnight carry and omitted traces. It makes no changes to reported
values. Both combined distributed H1 pilots matched the release on
all published files. An interrupted first batch retained 41 complete
Blackwood passes. Move interrupted work and its logs outside the case
before resuming. Only already published passes are reused. A rejected
hill makes the batch exit nonzero after the remaining cases finish.
Never substitute a pass from another treatment.

## Accounting

[Hillslope extraction](hills.py) checks date, OFE, area and pass identity.
Use precipitation received in the day, including earlier storm tails
and excluding arrivals due tomorrow. Subtract the omitted trace, liquid
release and change in SWE. Report pending precipitation separately.
Snow cover is positive SWE area divided by hillslope area. Its annual
sum is equivalent full-cover days, independent of the number of days
with snow on a single OFE. Depth is a ground-area mean including zeros.
Report ice separately from full-profile water, which already includes ice.

The [receiving ledger](account.py) uses hillslope area for every equivalent
depth. Interception, soil and channel storage differences use successive
closes from day two. SWE and groundwater start at zero. Reconstruct the
groundwater close as baseflow times (1/r − 1) for daily recession r.
Verify zero tile and seepage. Compare WAT terminal delivery with PASS.
The liquid remainder includes changes in mobile, retained, transit and
thaw stores missing from WAT. Its daily magnitude cannot diagnose a water
loss. Report all five distributed solver audits separately. See the
[S13 storage check](../../20261223_blackwood_snow/outlet/README.md).
Channel exchange equals plane outflow minus upstream inflow. Subtract the
change in reach storage and outlet volume from PASS delivery plus exchange.
Retain the solver's signed routing residual and unmet withdrawal separately.

## Observation support

[Scoring](score.py) reuses the [S8 definitions](../../20261222_s8_blackwood/calibration/score.py).
Monthly means have equal weight in fit statistics. Volume errors always
integrate the eligible daily means. Annual resampling uses calendar years
with replacement, including the short final Cedar year. Report the 2.5th
and 97.5th percentiles of each paired difference from the same mode's
legacy run. These intervals describe year sensitivity conditional on the
selected gauge, forcing and parameters. They exclude systematic gauge,
area, weather and model errors. April–July centroid and first half-volume
date are zero-based days from 1 April. Positive lags are late. Flood
windows retain the observed center. The best of three days gives the
nearest maximum, preferring the earlier tied neighbor. Seven-day volumes
include three days on either side. Recession volume uses days +1 through
+3. A miss means even the best daily mean falls below half the observation.

For the [five storms](../../20261223_blackwood_diagnosis/storm/methods.md),
average three trapezoidal 10-minute model intervals or two 15-minute
gauge intervals per half hour. Compare 96 blocks per event. The
[spatial comparison](grids.py) reuses the S13 cell sampler and checks
its coverage against the archived table. Use the last survey day as
primary and retain adjacent closes for timing sensitivity. The same
OFE can supply many cells. Cell counts are support, not independent
replicates. SNODAS is a separate gridded analysis.

## Finish the paired comparison

Read the [rejection and numerical check](precision.md) before completing
the Blackwood distributed legacy diagnostic. Leave the original rejection
in place. Use the centered diagnostic build for the full 46-year retry of
hill 180 only. Use the release executable for watershed routing. The
separate copy with outlet sampling reads the same passes and checks the
daily outlet file and budget byte for byte. The five half-hour comparisons
also check their means against the binary32 daily report.

```sh
for case in "$W"/{blackwood,cedar}/{D,S}-{legacy,phase,pack,both}; do
    "$P" -B "$K/hills.py" 4 "$case"
    "$P" -B "$K/finish.py" "$W" "$case"
    "$P" -B "$K/account.py" "$case"
done
B13=docs/work-packages/20261223_blackwood_snow
T=/wc1/runs/gr/graceful-ratification
A=/tmp/blackwood-check-1vK10b
sha256sum --quiet -c "$B13/spatial/aso.sha256"
(cd "$T" && sha256sum --quiet -c -) < "$B13/spatial/terrain.sha256"
(cd "$A" && sha256sum --quiet -c -) < "$B13/spatial/snodas.sha256"
uv run --offline --locked --isolated --group analysis --group geo python -B "$K/grids.py" "$W" "$T" "$A"
"$P" -B "$K/score.py" "$W"
"$P" -B "$K/effects.py" "$W"
"$P" -B "$K/check.py" "$W"
"$P" -B "$K/report.py" "$W" /home/workdir/blackwood.snowpack.1000/n4/repair/series
```

The [station replay](../frost/repair.md#reproduce) supplies the last
argument. Keep the original station exclusions and daily weather. The
[report generator](report.py) embeds both panels and the daily data.
Its window CSV uses m³/s for discharge, metres for depth and mm for
the other stocks and fluxes. The receiving tables use mm throughout,
including the depth field in the [daily difference table](differences.csv).
Differences there are treatment minus the same mode's legacy value.
For stocks the mean difference is usually more useful than the sum.
The [seasonal water table](seasonal_water.csv) divides observed and
modeled volumes by modeled hillslope area to express both in equivalent
depth. It does not rescale either series for fit. The August–October
row for Cedar validation includes only the available 2003 days.
The [pathway table](pathways.csv) includes warmup and reports monthly
flux totals per year, mean stocks, mean cover fraction and mean discharge.

The sequence above runs the same jobs serially by case. During the
study some independent routes ran concurrently in scratch with the
same executable, worker count, memory limit and pass set. Each
published result came from a complete route. CPU seconds include the
accepted hillslope histories and selected complete route, excluding
rejected or interrupted attempts, pilot runs, repeated routes for
sampling, analysis and compilation. Concurrent duplicate routes for the Cedar standard phase-only and pack-only runs reproduced their selected daily outlet files byte for byte. Elapsed times depend on host load.


[Manual verification](check.py) checks the complete panel, reference
scores, observation counts, matching daily water volumes, diagnostic
identity and full-history precipitation. The original [area inventory](../../20261222_s8_blackwood/calibration/areas.csv)
has rounded areas. Use the [S13 extraction tolerance](../../20261223_blackwood_snow/basin/hills.py)
of 0.1 m² only for verifying the identity of each OFE. Use the actual
WAT area for all N5 calculations. The model balance thresholds never
change. To test a locally served Pages preview alongside the standalone
file, run the [browser checks](browser.py) with the scratch folder
and report URL.

```sh
uv run --offline --no-project --with playwright python -B "$K/browser.py" "$W" \
  http://127.0.0.1:18659/wepp-forest-rs/work-packages/20261226_hourly_snowpack/n5/transfer.html
```
