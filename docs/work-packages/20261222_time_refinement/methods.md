# Reproduce the three hydraulic clocks

Run manually from the repository root on Linux with the [project Python](../../python.md)
and dependencies cached for locked Cargo builds. The comparison needs the
[Stage 2A.3 reference](../20261221_spatial_convergence/methods.md) under
`ref/hist/<id>/mesh-2`. Use a fresh destination. The three scratch builds
can run concurrently, with five single-worker histories apiece.

```sh
set -e
s=docs/work-packages/20261222_time_refinement
p=.venv/bin/python
ref=/home/workdir/spatial-F5TUXgFZ
w=$(mktemp -d)
echo "$w"
"$p" -B "$s/replay.py" "$w" > "$w/replay.log" 2>&1
cp "$s/intervals.rs" "$w/1/examples/"
(cd "$w/1" && cargo build --offline --locked --release --example intervals)
"$p" -B "$s/reduce.py" "$w" "$ref" "$w/results"
"$p" -B "$s/delivery.py" "$w" 1 925 1641 1617 1660 459 485 1143 > "$w/results/delivery.csv"
```

## What changes

[Replay](replay.py) archives the functional revision in three isolated trees.
It seeds Cargo targets from the local release cache if available. It uses
the same [input manifest](../20261221_hydrology_architecture/cases.csv)
and original sidecars, stages chemistry ledgers in separate directories,
and enables the distributed path in the hillslope file. Every OFE keeps
`ceil(length_m / 2)` equal strips.

The original step remains intact for divisor 1. Divisors 2 and 4 change
only the step inside `Wave::advance_observed`. With positive characteristic
speed, use the minimum of remaining seconds to the next boundary,
`60 / divisor` seconds and `dx / (speed × divisor)` seconds. Omit the
last limit at zero speed. Speed is recomputed after every advance. Keeping
the outer minute intact preserves rain allocation. Hourly soil exchange,
arrival ordering and all sediment operations use the existing code.
Downstream arrivals respond to the upstream solution. The runs therefore
need not take exactly twice as many steps or share intermediate timestamps.

## What the tables measure

- [Steps](steps.csv) counts all hydraulic advances and the subset kept
  for transport. Mean seconds use the elapsed active calculation time,
  excluding skipped dry intervals. Check cell counts, center slopes,
  accepted duration maxima and the complete daily calendar.
- [Reduction](reduce.py) uses [W06](../20261221_conservative_water_state/methods.md)
  for independent water endpoints, transfers, pending stock, bed change
  and class balances. [Budgets](budgets.csv) retain the worst relative
  week for each quantity, signed drift summed over adjacent weeks, each
  eight-day focus window and their full-history control. The full history
  includes all other days too. At zero scale use the absolute roundoff bound.
  [Misses](misses.csv) lists every positive-scale miss above 10⁻⁷.
  [Sources](source.csv) checks each generating OFE and day by class.
  [Chemistry](chemistry.csv) checks P11 operations, stocks and transfers.
- [Totals](totals.csv) and [changes](changes.csv) cover whole histories
  and fixed eight-day windows labeled by their focus date. Outlet flow
  includes return. Entry, closing mobile and retained water and water
  in transit sum all OFEs. Sediment export counts the last OFE once.
  TV sums absolute changes between consecutive hours for water and
  consecutive days for sediment within a run. L1 sums absolute differences
  at matching times between runs. Use hourly outlet bins and daily values
  for the other columns. Stock differences summed over days indicate
  persistence and cannot be interpreted as additional export.
- [Daily events](events.csv) retain all OFEs on A05 focus dates and
  the [previous diagnostic dates](../20261221_spatial_convergence/study.py).
  Hourly L1 compares to the preceding divisor, zero on the baseline.
  [Largest changes](largest.csv) keep the matched values on each maximum
  absolute difference, with signed change. [Peak changes](peak_changes.csv)
  include daily dry switches. Hours are one-based, zero for dry. The gap
  is the winning hourly amount minus the runner-up.
- [Delivery](delivery.csv) uses the [watershed reader](intervals.rs) on
  each binary pass. [Compare](delivery.py) 144 ten-minute slots per day,
  numbered from one, treating absent slots as zero. Each row gives
  the total, maximum amount, its time and the absolute differences from
  the preceding divisor, summed and at the largest change. These are
  pass values after output conversion. Conservation uses unrounded
  internal records.

## Recorded run

Scratch location `/home/workdir/clock-hyLJCyk6`. The
[run log](runs.csv) records exit codes and elapsed seconds for the observed
histories. These concurrent, instrumented runs measure experiment cost only.
Keep the [serial benchmark](../20261221_spatial_convergence/scores.csv)
for performance comparisons.

| Divisor | SHA-256 of observed release executable |
| --- | --- |
| 1 | `e5cac70749843be06271bdca34128ee96a3b5a2eded176ed4ec99432e1ee2745` |
| 2 | `05e6ac4ec8aab19a444e2dc1bc94cc25b5c215f1f74f6d0c8e1b067274e9dcff` |
| 4 | `63c0762e196a9d9eb1a3584fefb06055b947a1e0bf8f8b66c85067ee6f273b20` |

To inspect the 1143 pulse discussed in the [decision](decision.md), run
the following after the builds above. The reader prints nonzero interval
amounts in m³ and kg after the date and slot number.

```sh
for d in 1 2 4
do
    "$w/1/target/release/examples/intervals" "$w/runs/1143/$d/reports/"*.hbp |
        awk '$1=="2024/358" && $2>=19 && $2<=26'
done
```
