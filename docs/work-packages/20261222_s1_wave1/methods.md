# S1 manual replay

Run from the repository root on forest with the local deck archive,
the [project environment](../../python.md) and cached Cargo dependencies.
This run used rustc 1.92.0 and NumPy 2.5.5. Use a fresh scratch directory.
The release model is archived from
`8d642d0a67fd63667f921659beccc3078d9c6b1b`, with identical production
sources to the [S0 model](../20261222_s0_water/package.md) at `3cce5d26`.
The observed build had SHA-256
`6d20907d519e2308f28abed2ac611b92a53db8f8e264ab6fd598edaaba921572`.
A second archive and build in a fresh directory reproduced all seven
CSV files byte for byte. The binaries embed their scratch paths.
The second binary had identical source and SHA-256
`9369772b2c5a86d083ba4110a27e03040209924a87d0a7f5c705c0a7605c6c05`.

```bash
set -eo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s1_wave1
a=docs/work-packages/20261221_hydrology_architecture
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --locked --offline --release
w=$(mktemp -d)
"$p" -B "$s/replay.py" "$w"
"$p" -B "$s/compare.py" "$w"
for f in "$s"/*.csv; do cmp "$f" "$w/${f##*/}"; done
```

[Replay](replay.py) stages the [eight histories](../20261221_hydrology_architecture/cases.csv)
as in the [integrated comparison](../20261222_profile/timing.py).
It uses the S0 observations alongside all production consumers,
including both P11 chemistry runs. The S0 projection and its frozen
reporting bits are absent. Histories can run concurrently. Timing
includes instrumentation and has no role in S1.

## Hourly calculation

[hour.rs](hour.rs) runs in a scratch copy of the
[transient chain](../../../src/continuous/erosion/timed.rs).
The chain supplies accepted water, the initial rill width for the
hour, a copy of the upper width after packet acceptance, and current
weather, soil and management. The diagnostic calls the existing
[erosion solve](../../../src/continuous/erosion.rs) for positive
direct discharge or accepted runon, including complete absorption.
These histories have no routed furrows or active contours.

- Apply the hourly rain and excess convention of HourlyChain,
  including zero rain intensity on melt. Use routed direct depth
  over the physical OFE and 3,600 s for runoff rate. Keep the existing
  f32 quantum and the small-flow exemption of that solver. The dry
  flow-end comparison below retains the source length.
- Divide accepted volume by receiving width and 3,600 s. Divide
  incoming sediment mass by receiving width. Keep returning water
  clean at the donor toe and admit it at the next receiving hour.
- Split each of the five exported masses across direct packets by
  water volume, using one concentration per class for the hour.
  Packets before hour close enter in that hour. Packets exactly at
  close enter the next hour, including midnight. At the hill outlet
  charge the complete export to the generating hour.
- When two donor hours contribute, use their summed class masses
  for inflow fractions and the latest direct donor for the single
  set of upstream hydraulic coefficients. A return alone supplies
  no donor coefficients. This is an aggregation choice for S1.
  The steady calculation carries only inter-OFE packets between
  hours. Transient suspended storage stays with the reference.

## Dry outlet

The first mixed-length attempt stopped on deck 1143, OFE 4,
2020/026 hour 4 (03:00–04:00). It accepted 0.904813382956992 m³
and 0.004168302428982523 kg. Strip 4 of 29 was the first without
transmission. Zero direct water crossed the outlet, yet the solver
returned 3.123563482554645 × 10⁻⁷ kg there.

In [Wave-1 continuity](../../../third_party/openwepp/erosion/erosion_continuity.rs),
`wave1_xinflo` gives the dry flow end at `-qostar = efflen / slplen`.
The adapter used a single full OFE length. Passing it through the
f32 quantum for the numerator and retaining the input for the
denominator gave 56.36000061035156 / 56.36, greater than 1.
The last grid point missed the flow-end condition.

[length.rs](length.rs) reruns the same continuity inputs with only
the effective length changed. For a dry, full-length receiver it uses
the original input in both positions. The original mixed calculation
runs as a control. For every discrepancy it also evaluates the two
adjacent f64 lengths. The first case gave 0, 0 and 2.19337 × 10⁻¹⁴ kg
just below, at and just above the physical length. All 373
[discrepancies](dry.csv) had this sign pattern, on OFEs 2–5 of 1143.
The mixed exports summed to 0.558 g across OFE-hours, including
internal faces. This quantity cannot explain the hill load change.

An exploratory shorter reach also stopped export but required an
assumed stopping position in the first blocked strip. The final replay
kept the full length with no truncation, clipping or fitted tolerance.
This reproduces a fault in the S1 adapter. Standard HourlyChain has
its own effective length selection and dry-export error check. No
production failure or native Forest defect has been established.

## Readback

[compare.py](compare.py) checks the S0 daily SHA-256, ordered wave
and packet digest, counters, hourly direct depths, all production
file hashes, and full-history surface water, return and transient
sediment totals. Float fields retain round-trip precision. Dates
use year/Julian day and one-based hours. The [frozen focal dates](../20261221_hydrology_architecture/audit.py)
use the interval from midnight one day before through midnight seven
days after, excluding the latter instant. Tables list inclusive dates.

- [Periods](periods.csv) report the first maximum, sum of absolute
  daily and hourly changes, and total variation of successive hourly
  loads within the window. Dry-direct hours have direct outflow and
  zero local rain. Recession also requires zero local excess and a
  decline from the preceding hour, including across a window boundary.
  The recession balance uses only the last OFE. Other detachment and
  deposition columns sum all OFEs. The interrill diagnostic is already
  represented in the station loads.
- [Events](events.csv) retain active outlet rows in the focal windows.
  Omitted hours have no recorded sediment activity, direct discharge,
  runon, return or local excess. Rain alone need not appear.
  [OFE](ofes.csv) and [class](classes.csv) tables use complete daily
  sums, including zero hours.
- [Checks](checks.csv) test every OFE-hour and class link. Current
  export plus previous carry equals current acceptance plus new
  carry. The carry columns sum crossings and can include the same
  sediment on multiple links. For one class allow 12 binary64
  operations for normalization, proportional splits and merging.
- [Budgets](budgets.csv) cover adjacent seven-day blocks from the
  start of each history, their union and the focal windows. The
  scalar residual is opening transit + positive station changes −
  negative change magnitudes − outlet export − closing transit.
  Scale by the maximum of generation, sinks plus export, and absolute
  transit change. Use the [campaign](../../requirements/distributed-hydrology-performance.md#conservation)
  relative target for positive scale and the absolute bound throughout.
  The bound uses the sum of absolute terms times `nu/(1−nu)`, where
  `u = 2⁻⁵³`. Allow 4 operations per station difference, scale and
  accumulation across 100 intervals, plus 8 per class for conversion
  and transfer, per OFE-hour. This checks arithmetic consistency of
  station accounting. It cannot independently verify a physical bed
  or recover origins from exit fractions.
