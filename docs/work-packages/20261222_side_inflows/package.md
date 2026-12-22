# Head and side inflows through a confluence

**Passed · 22 December 2026.** The corrected 2 m hillslopes supplied the
same 3,205.99 tonnes in all three runs. Moving the passes from the heads
to the sides increased six-year outlet sediment by 13.315 tonnes (0.99%).
The network retained less material on the bed. Swapping the two bank
positions produced byte-identical results. We found no double counting
or loss of the side load. Keep the existing routing and erosion equations.

[Totals](totals.csv) · [Hillslope classes](hills.csv) · [Annual sources](years.csv) ·
[Daily differences](differences.csv) · [Balances](windows.csv) · [Largest errors](errors.csv)

## Where the sediment went

The [earlier network](../20261222_confluence/package.md) has two upstream
reaches feeding one downstream reach. Each tributary receives one hill.
These runs regenerated both passes after the [interrill correction](../20261222_interrill/package.md).
Only the inflow positions changed between configurations.

| 2020–2025 | Heads | Sides |
|---|---:|---:|
| Water supplied by hillslopes, m³ | 431,586.28 | 431,586.28 |
| Water at outlet, m³ | 444,770.30 | 444,774.70 |
| Sediment from hillslopes, kg | 3,205,986.63 | 3,205,986.63 |
| Fresh channel erosion, kg | 98.72 | 98.32 |
| Sediment entering junction, kg | 1,365,342.09 | 1,454,952.57 |
| Sediment at outlet, kg | 1,346,213.14 | 1,359,528.31 |
| Final loose bed, kg | 1,859,872.21 | 1,846,556.64 |

MC4 distributes side inflow along the reach. [R3](../../../src/channel_r3.rs#L273-L279)
applies separate passage fractions to head and side sediment. Changing
the position changes both the water routing and the sediment calculation.
The tributaries sent 89.61 tonnes more to the junction. The downstream
reach retained most of that increase. Across all reaches the bed held
13,315.56 kg less, fresh channel erosion fell 0.40 kg and final suspension
was below 10⁻¹³⁵ kg in both runs. The resulting outlet increase was
13,315.16 kg. Daily absolute outlet differences summed to 15,530.37 kg.
The largest was on 2020/318, from 11,128.95 to 11,786.38 kg.

On 2023/344 the side run closed with 4,315.12 kg in suspension, including
2,609.81 kg of first-pass side sediment. All five classes carried into
2023/345 exactly. The side label stays with suspended hillslope material
until exchange. It is part of hillslope mass. It contributes no additional
mass and does not follow the exported load into the downstream head.

## Verification

- All 946,944 ten-minute reach intervals per configuration received the
  expected water and class loads. Every junction input matched its two
  upstream outputs in the same interval, including previously deposited
  material. Bed, suspension, water storage and discharge endpoints carried
  across all 2,191 midnight boundaries. Both hills supplied all five classes.
- Annual delivery attributed to each hill stayed within its cumulative
  supply from the tributary. The two remaining amounts summed to the
  independently reported hillslope material on the downstream bed and
  in suspension at every year end. Hill 925 first supplied sediment in
  2022. Its six-year outlet share changed from 287.73 to 289.07 kg.
- Each run met the 10⁻⁷ relative target in 313 consecutive seven-day
  windows, the final day and their union. Maximum relative errors were
  3.76 × 10⁻⁸ for water, 2.37 × 10⁻¹⁵ for any class and 9.66 × 10⁻¹⁶
  for total sediment. The conservative binary32 water bound exceeded
  the target in every window. The observed precision is specific to
  these histories. Full-period water drift was +0.017 L at the heads
  and −0.163 L at the sides.
- MC4 had a negative raw discharge estimate on 907 head days and 851
  side days. The existing water acceptance step kept all discharges,
  supplies and stocks nonnegative. The maximum cumulative channel cut
  was 54.73 kg or less per reach. The example's 900 m erodible depth
  leaves ample substrate. These runs do not test exhaustion.
- All 19 watershed products per configuration matched byte for byte
  between one and eight workers and the instrumented build. The two
  side configurations matched each other. The 89 channel and two Parquet
  confluence tests passed. A second run from fresh scratch matched all
  57 watershed products and six verification tables byte for byte.
  No production code or defaults changed.

## Reproduce manually

Use Rust model `3d9ab36bca3ca2392067d493521cb63f76a01a16`, matching
examples, the [project Python with PyArrow](../../python.md) and the
[one-reach controls](../20261222_connected_routing/methods.md) for 1143
and 925. Only the original runs and watershed TOML files are reused.
The scratch directory was `/home/workdir/sides-xGNmornA`.

```sh
set -e
s=docs/work-packages/20261222_side_inflows
p=.venv/bin/python
prior=/home/workdir/connect-gw-I8oy2B
w=$(mktemp -d)
cargo build --release --locked
"$p" -B "$s/run.py" "$prior" "$w"
"$p" -B "$s/observe.py" "$w"
"$p" -B "$s/verify.py" "$w"
for name in totals hills years windows errors differences; do
    cmp "$s/$name.csv" "$w/$name.csv"
done
cargo test --locked --bin wepp-forest-rs channel
cargo test --locked --test parquet confluence
```

[Replay](run.py) checks the regenerated hill 925 pass body after assigning
ID 2. Both ID 1 passes matched the earlier corrected histories byte for
byte. Each run uses the same HBP files, groundwater settings, weather,
channel geometry and full attribution. The side run uses the first side
slot for 1143 and the second for 925. The mirror run reverses those slots.
In totals.csv, head1 and head2 name the two tributaries in all layouts.

[Observation](observe.py) extends the [confluence check](../20261222_confluence/check.rs)
in a scratch build. [Verification](verify.py) reuses the [daily balances](../20261222_confluence/methods.md)
and [Kamloops window calculations](../20261222_kamloops/audit.py).
The window table gives the worst relative residual and full span for
each quantity, with one-based days from 2020/001. For the water balance,
separate positive and negative channel exchange. For sediment, count
release and deposition on opposite sides of the suspended balance and
check bed changes independently. The differences table gives side minus
head on the largest absolute day and the sum of absolute changes. Sums
of daily stock differences describe persistence and are not fluxes.

## Next action

Repeat the [time refinement](../20261222_time_refinement/package.md)
on the corrected 1143 and 925 passes and route them through the same
side configuration. Hold the 2 m mesh, forcing, MC4 grid and R3 update
fixed. Compare outlet peaks, timing, daily and cumulative load changes,
and storage across midnight. The original eight-hill refinement preceded
the interrill correction and ended at the hillslope boundary.
