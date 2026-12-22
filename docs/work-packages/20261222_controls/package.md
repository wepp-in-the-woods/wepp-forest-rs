# Eight corrected hillslope controls

**Passed · 22 December 2026.** Use the [92 output hashes](products.csv)
as the reference for optimization at 2 m with the existing adaptive
60 s ceiling. All eight corrected passes read back strictly. Every
daily and hourly field decoded identically before and after the
[interval writer correction](../20261222_outlet_clock/defect.md).
All 66 Parquet reports, 16 metadata files and two P11 ledgers matched
the previous release build byte for byte.

## What changed in the passes

Only the ten-minute arrays changed on decks 1, 459, 485, 925 and 1143.
Both P11 passes and the dry outlet on 1641 stayed byte identical.
The writer now assigns the remainder of a step to its actual opening
interval. The previous calculation could assign it to an earlier slot
when the absolute end time rounded down.

| Largest absolute change from summing the intervals | Water, m³ | Sediment, kg |
|---|---:|---:|
| One ten-minute slot | 4.12 × 10⁻¹³ | 2.48 × 10⁻¹¹ |
| One day | 2.27 × 10⁻¹³ | 2.91 × 10⁻¹¹ |

Both slot maxima were on 1143 at 2023/344 in slot 140, ending at 23:20.
The largest daily differences were on 1143 at 2021/353 for water and
2025/352 for sediment. The [paired values](delivery.csv) also include
each of the five classes. Full-period sums of ten-minute water and total
sediment matched exactly on every deck. Class 1 on 925 differed by one
binary64 rounding unit. Summing daily subtotals instead changed the
last digit of the sediment total on 485.

The correction removed traces of water from nine slots on 485 and 1143
and traces of sediment from nine slots on 1143. The largest such values
were 3.67 × 10⁻¹⁶ m³ and 1.74 × 10⁻¹⁷ kg. No day changed between zero
and positive delivery. [Each switch](switches.csv) is recorded without
a small-value cutoff. The previous [15 s failure](../20261222_outlet_clock/defect.md)
shows why correct interval assignment matters even at these magnitudes.

## Conservation

The [independent checks](budgets.csv) covered 25,934 hill days, 3,708
consecutive weekly windows including short final weeks, 12 eight-day
windows and eight full histories. Every positive-scale window met the
10⁻⁷ target. The largest relative residuals were 2.04 × 10⁻¹³ for water,
8.67 × 10⁻¹⁶ for total sediment and 1.37 × 10⁻¹⁵ for an individual class.
The conservative rounding bounds alone exceed the target on 91 weekly
sediment totals and 455 weekly class checks. These results measure the
observed residuals. Zero-scale checks use absolute bounds.

All 77,795 [source records](source.csv) reconciled across generation,
deposition, export, storage and transfer. Each P11 [chemistry ledger](chemistry.csv)
contained 9,864 rows covering three species on three OFEs. The largest
absolute species residual over a full history was 1.04 × 10⁻¹⁴ kg.
Every OFE ended with zero dissolved and attached mass pending transfer.

## Reproduce manually

Use the [project Python](../../python.md), an offline Cargo cache and the
eight H1 histories from the [interrill replay](../20261222_interrill/package.md#reproduction)
at `6b06e3eb40a24f53d5d01b1cf9305bb147184809`. This preserves the corrected
runoff and snowmelt operands on both sides. The only model source change
through `674b0e54b7708434e53f53895a8143543916c332` was the interval fix.
Use a checkout containing these scripts with production sources matching
that revision. The native Forest writer at `b96bfced` lacks this interval
array. This comparison uses the Rust consumer.

```sh
set -e
p=.venv/bin/python
s=docs/work-packages/20261222_controls
prior=/home/workdir/interrill-61SoAsfN/new
w=$(mktemp -d)
cargo build --release --offline --locked
"$p" -B "$s/controls.py" "$prior" "$w" target/release/wepp-forest-rs
cp "$s/readback.rs" "$w/1/examples/"
(cd "$w/1" && cargo build --release --locked --offline --example readback)
"$p" -B "$s/verify.py" "$prior" "$w" "$w/results"
for file in "$s"/*.csv
do
    cmp "$file" "$w/results/$(basename "$file")"
done
```

[Replay](controls.py) copies the original inputs, redirects each chemistry
ledger to a fresh destination and runs each history from day one with one
worker. The scratch build uses the [clock probes](../20261222_time_refinement/methods.md)
at divisor one. All its consumer bytes matched the clean executable.
[Verification](verify.py) uses those observations for geometry, accepted
[steps](steps.csv), [unrounded totals](totals.csv), sources and budgets.
The [strict reader](readback.rs) compares the complete day records after
separating their interval arrays, including empty day 366 placeholders.
Slot 1 ends at 600 s. Active counts include a positive value on either
side. Daily rows sum the decoded intervals. Compare the products by
deck and relative path because each isolated hill uses ID 1.

Scratch directory `/home/workdir/controls-0lrvhKVr`. The SHA-256 of the
clean release binary was `3f0e52380dcb42e1e66364299b737324850da26f1630667c5c9a238ded5f659d`.
Concurrent replays provide correctness evidence only.

## Next action

Use the [Stage 2A.4 profile](../20261222_profile/package.md) for the
first optimization. Decks 485 and 1143 accounted for 10,965,077 of
14,878,620 hydraulic steps. Keep the [original workload groups](../20261221_hydrology_architecture/cases.csv)
separate for [serial timing](../../requirements/distributed-hydrology-performance.md#runtime).
Preserve these consumer bytes, budgets, WEPP equations and clock. Keep A06,
the archive, H2637 and P181 on hold.
