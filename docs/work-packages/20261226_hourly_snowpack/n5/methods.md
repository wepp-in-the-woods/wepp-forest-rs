# Reproducing the N5 watershed panel

26 December 2026 · [Design at 777062bb](plan.md) · [Hourly snowpack](../package.md)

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
Channel sediment closes opening suspension plus hillslope supply,
detachment and released deposits against total deposition, outlet export
and closing suspension. Dry deposition is a subset of total deposition.
Retain the largest class residual as well as the independent sum.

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
