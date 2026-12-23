# Reproduce the one-reach check

Run manually from the repository root with the [project Python](../../python.md),
local Stage 2A decks and a populated Cargo cache. The model revision is
`2ce77b2a67d0bf8756894b8697d23cadee357512`. Use a checkout with matching
sources and examples. The probes run in a separate copy. Each command
completes before the next reads its products.

```sh
set -e
s=docs/work-packages/20261222_connected_routing
p=.venv/bin/python
w=$(mktemp -d)
echo "$w"
cargo build --release --locked
"$p" -B "$s/replay.py" "$w"
"$p" -B "$s/clean.py" "$w" target/release/wepp-forest-rs
"$p" -B "$s/audit.py" "$w"
for table in totals slots events largest; do
    cmp "$w/$table.csv" "$s/$table.csv"
done
cargo test --locked --bin wepp-forest-rs channel
```

[Replay](replay.py) stages the original controls and sidecars, selects
distributed hydrology in the run file and maps the one hill to H1. Each
watershed uses the example channel inputs and the hill's calendar, weather
and groundwater file. The original example omits watershed groundwater.
A preliminary run confirmed that omission disables admission even on
large catchments. The reported histories use each deck's own file.
The [midnight control](../20261216_mr10_mr12_channel/grand_lake.py)
keeps its dry channel weather, timed hillslope rains and no groundwater.

[Clean replay](clean.py) compares every product by relative path and SHA-256
including HBP, Parquet, CSV and chemistry outputs. All 256 matched. The
[audit](audit.py) reads the clean reports and `pass-boundary` output
alongside the observation logs. The 89 channel tests passed. Scratch
evidence is in `/home/workdir/connect-gw-I8oy2B`.

The earlier [time study](../20261222_time_refinement/methods.md) also
gave identical dates, slots, water and total sediment across 48,154
nonempty intervals and one dry series. Repeat with its saved reader.

```sh
ref=/home/workdir/clock-hyLJCyk6
reader="$ref/1/target/release/examples/intervals"
for id in 1 925 1641 1617 1660 459 485 1143; do
    "$reader" "$w/control/$id/output/H1.hbp" > "$w/$id/current.txt"
    "$reader" "$ref/runs/$id/1/reports/"*.hbp > "$w/$id/earlier.txt"
    cmp "$w/$id/current.txt" "$w/$id/earlier.txt"
done
```

## Checks and units

- Stream consecutive calendar days and all 144 intervals including zeros.
  Slot 1 ends at 600 s. Slot 0 in [largest.csv](largest.csv) denotes a daily
  comparison. Values use m³ and kg. The two share fields are dimensionless.
- Compare timed departures before normalization with the decoded HBP rows
  and the masses R3 actually receives. Require identical class values and
  support. Water is rescaled by hour to the single-precision daily outlet.
  Check volume shares on the daily scale and independently within each hour.
  On 1143, 2025/076, slot 121, a share of 4.381768948375153 × 10⁻⁶
  became 4.381768948375733 × 10⁻⁶. The initial check scaled its tolerance
  by that small share. The hourly factor applies to the whole block. The
  final check uses the unit daily partition and verifies the six-slot split.
- Reconstruct daily pass rounding at 10⁻⁹ m³ per component. Apply the
  drainage-area test and add lateral, tile and eligible baseflow as uniform
  slow rates. Reconstruct the single-precision head rate using each decoded
  surface share. Require exact agreement with MC4 inlet volume and exact
  addition of signed channel exchange. Positive exchange adds water.
  Unmet potential withdrawal never leaves storage.
- Follow the [channel checks](../20261216_mr10_mr12_channel/audit.py).
  Compare opening water plus supply with closing water plus integrated
  discharge. Check each class separately for hill and channel origin,
  including fresh erosion, mobile mass, bed deposition and release.
  Reconstruct remaining substrate from initial footprint and depth less
  cumulative fresh erosion. Loose deposits replenish only the loose bed.
- Use four machine epsilons for a single balance and scale by the number
  of intervals for sums. Use binary32 precision for daily outlet, head
  and concentration conversions, binary64 for accepted interval balances
  and stocks. The head-rate and class comparisons themselves are exact.
  Report full-history signed errors as inputs less outputs and final stocks.
  These checks address arithmetic and timing. They set no calibration target.
