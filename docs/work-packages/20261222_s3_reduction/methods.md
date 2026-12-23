# S3 manual replay

[Decision and results](package.md) · [S2 methods](../20261222_s2_wave1/methods.md) ·
[Requirements](../../requirements/distributed-hydrology-performance.md)

## Controls

[reduce.py](reduce.py) archives `6a5106bd58ff6ad56d5b61c5a3f70da2f83430e7`
and applies the S2 diagnostic in scratch. It repeats the one-minute
and five-minute controls and substitutes a shared interval for the
other fixed durations. Each alternative has a separate transfer
ledger keyed by rule and arrival minute. The full transient model
still drives production state, chemistry and reports. The model
has no runtime switch for the study.

The [clock](clock.rs) reads the accepted minute water history for
all OFEs after the hill's water calculation. Use positive direct
depth to identify flow, including subnormal depths. Check liquid
and local excess separately. An hour with runon and no direct
outflow still receives a sediment solve for each active interval.
Do not count the donor's clean return as direct water. All rules
retain the hourly soil and width update. Each interval uses S2's
mean rates, full physical length, precision handling and station
checks. No interpolation or change in accepted water steps is needed.

Within an hour the same duration applies on both sides of every
link. Each class follows direct water at one concentration over the
donor interval. An end packet enters at the exact beginning of the
next interval even if that interval has a different duration. Earlier
packets arrive in the current bin. At midnight carry endpoint mass and
clean return to the next day. A rule that changes duration at midnight
still owns the same pending transfer. These are the S2 assumptions on
a variable clock. The experiment uses the completed hour of water
as input and makes no claim about a streaming implementation.

## Readback

[report.py](report.py) verifies the S0 daily observations, ordered
wave and packet digest, consumer counters, direct depths and 92
product hashes. It checks agreement of the two fixed controls with
S2 period values, peak times, class exports, OFE totals, solve counts,
dry receivers, carry and the 1143 station retries. The eight histories
use the same [calendar and 12 windows](../20261221_hydrology_architecture/audit.py)
as S1 and S2. Tables give inclusive year/Julian dates, one-based
hours and zero-based start minutes. All sediment masses are kg.

- [Checks](checks.csv) count active solves at each duration.
  `absorbed` counts runon bins with zero direct discharge. Check every
  local station balance and every class link. For each receiver bin
  match class mass to donor export less end carry plus previous carry,
  keyed by start minute across both duration and day changes. Retain
  the S2 roundoff allowance. The carry columns sum link crossings and
  can include the same sediment on several links. `changes_with_mass`
  counts hour boundaries carrying sediment across a change in duration.
  `coarse_outlet_kg` is export calculated in 60-minute intervals.
- [Balances](budgets.csv) reconstruct scalar opening and closing
  transit, station increases and decreases and hill export for full
  histories, focal events and adjacent weeks. Use S2's absolute
  roundoff bound and the separate 10⁻⁷ target for positive scales.
  Count zero weeks in checks.csv and omit those with zero endpoint
  stocks and fluxes from the detailed table.
- [Periods](periods.csv) compare common hourly delivery with the
  transient series for context. [Changes](changes.csv) directly
  compare each rule with fixed five and one minute results. The
  signed difference is rule minus fixed. The absolute daily and
  hourly sums preserve offsetting differences. [Event data](events.csv)
  retain active outlet hours. The recession mask is unchanged from
  S1, including the previous hour across midnight.
- Bin peak rates are bin mass divided by duration in hours. For a
  common five-minute comparison, sum one-minute mass into aligned
  five-minute bins and retain existing five-minute bins. Hourly
  sediment has no resolved five-minute distribution. Placing its
  entire mass in five minutes gives an upper bound of 12 times that
  mass in kg/h. The peak is confirmed only if that bound cannot
  exceed the resolved peak. This tests magnitude without inventing
  subhourly arrival times for hourly export.
- [Class exports](classes.csv) and [OFE transfers](ofes.csv) are
  separate from source tracking. The [1641 pulse](pulse.csv) joins
  S2 shear and interrill fields after matching accepted and direct
  water, incoming and outgoing sediment, detachment and deposition
  for every traced bin. [Station trials](stations.csv) retain all
  spatial resolutions and the accepted result on 1143. Each retry
  integrates the same water interval and does not add a time bin.

## Reproduce

Use the local deck archive, [project environment](../../python.md)
and cached Cargo dependencies. Start at the repository root with a
fresh scratch directory. This manual diagnostic uses concurrent
histories and includes tracing. Its run times cannot qualify a
coupled model. The final executable on forest with rustc 1.92.0
had SHA-256 `dc3d6ee47eb981242b4c593661dd7b9ff2517a75af61ea78289fb70157cef110`.
Binaries contain scratch paths.

```bash
set -eo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s3_reduction
a=docs/work-packages/20261221_hydrology_architecture
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
rustc --edition 2024 --test "$s/test_clock.rs" -o "$w/test_clock"
"$w/test_clock"
cargo build --release --locked --offline
"$p" -B "$s/reduce.py" "$w/run"
"$p" -B "$s/report.py" "$w/run"
for f in "$s"/*.csv; do cmp "$f" "$w/run/${f##*/}"; done
"$p" -B "$s/view.py" "$w/run" | cmp "$s/compare.html" -
```
