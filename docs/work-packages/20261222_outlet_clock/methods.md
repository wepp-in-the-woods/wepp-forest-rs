# Reproduce the outlet time refinement

Manual development check on model `674b0e54b7708434e53f53895a8143543916c332`.
Use the [project Python](../../python.md) with NumPy and PyArrow, a populated
offline Cargo cache and the [side inflow replay](../20261222_side_inflows/package.md#reproduce-manually)
including its channel probe. That probe uses `3d9ab36b`, which has identical
channel sources and dependencies. Run from the repository root. The corrected
scratch directory was `/home/workdir/outlet-clock-I1mMi7tg/fixed`.
Its parent contains the first, failed refinement.

```sh
set -e
p=.venv/bin/python
s=docs/work-packages/20261222_outlet_clock
t=docs/work-packages/20261222_time_refinement
prior=/home/workdir/sides-xGNmornA
w=$(mktemp -d)
cargo build --release --locked
bin=target/release/wepp-forest-rs
mkdir "$w/control"
"$bin" hillslopes "$w/control/1143" "$prior/control/1143/runs/hill.toml" --threads 1
"$bin" hillslopes "$w/control/925" "$prior/side/1143/runs/hill.toml" --threads 1
"$p" -B "$s/hills.py" "$prior" "$w" > "$w/build.log" 2>&1
cp "$t/intervals.rs" "$w/1/examples/"
(cd "$w/1" && cargo build --release --locked --offline --example intervals)
"$p" -B "$s/network.py" "$prior" "$w"
"$p" -B "$s/samples.py" "$w"
"$p" -B "$t/delivery.py" "$w" 1143 925 > "$w/delivery.csv"
"$p" -B "$t/reduce.py" "$w" "$w/reference" "$w/hills" 1143 925
test "$(wc -l < "$w/hills/misses.csv")" -eq 1
"$p" -B "$s/compare.py" "$w"
"$p" -B "$s/impact.py" "$prior" "$w" > "$w/impact.csv"
cmp "$s/impact.csv" "$w/impact.csv"
cmp "$s/delivery.csv" "$w/delivery.csv"
for name in budgets changes events source steps totals; do
    cmp "$s/hill_$name.csv" "$w/hills/$name.csv"
done
for name in changes events hills peaks pulse timing totals windows years; do
    cmp "$s/$name.csv" "$w/analysis/$name.csv"
done
cargo fmt --all -- --check
cargo test --locked --lib departure_
cargo test --workspace --locked
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```

## What changes

[Hills](hills.py) repeats the [three hydraulic clocks](../20261222_time_refinement/methods.md)
in separate scratch archives. The case number divides both the 60 s ceiling
and the Courant limit. The original minute forcing boundaries, arrival times
as calculated by each run, hourly soil updates and WEPP equations remain in
use. Each of the five OFEs on 1143 has 29 cells. Each of the two on 925
has 27 cells. Both hills start on 2020/001 with the original management,
hourly controls, snow settings, groundwater and climate through 2025/365.

[Network](network.py) uses each pair of passes at the original side positions,
one per tributary. The three reaches retain their geometry, 1143 weather,
600 s MC4 water grid, two R3 updates per interval and full source tracing.
The 60 s control must first match all corrected release hillslope products.
The earlier side probe reads the regenerated passes and verifies the
channel calculations, which did not change. The prior daily hillslope
reports and pass boundary must match. The [impact check](impact.py)
measures the changed interval bytes and daily outlet loads against the
earlier side configuration.
One-worker, eight-worker and observed runs must agree for each pair.

[Samples](samples.py) requests all discharge endpoints in an additional
release run. All other watershed files must match the peak-only run.
[Comparison](compare.py) checks each outlet step volume against the mean
of its two endpoint rates times 600 s, using yesterday's closing discharge
at time zero. Reconstruct the peak from the endpoints with the
[WSHCHR tie order](../../../src/channel.rs#L706-L716). The daily report
and the full series must agree on peak magnitude and time. Sum the five
exported masses in each slot and reconcile their daily total with both
the event report and the independently observed downstream output.

## Reading the files

- In the hill tables `divisor` is 1, 2 or 4. The channel tables inherited
  from the side check use `case` for the same divisor. Other tables give
  the ceiling in seconds. Time is in seconds after midnight. Slot 1 ends
  at 600 s. The dates use calendar year and Julian day.
- Use the [hill audit](../20261221_conservative_water_state/balances.py)
  and the [side audit](../20261222_side_inflows/verify.py) for budgets.
  Seven-day windows begin on day one and include a final partial window.
  Check full histories too. The hill audit retains the four original
  eight-day focus windows. Channel window indices count from one.
  Water units are m³, loads and stocks are kg. The relative target is
  10⁻⁷. Report measured closure separately from the rounding bound.
- In changes.csv each row gives the sum of absolute changes and the
  largest individual change, signed finer minus coarser. Stock differences
  reflect persistence. Total variation sums absolute changes between
  successive ten-minute values, including across midnight.
- In timing.csv the last two columns evaluate each hydrograph at the
  other run's winning time. Include switches between zero and positive
  discharge without a flow threshold. In events.csv retain the hill
  focus days, 2021/003, 2023/344, 2024/358, maximum slot deliveries and
  largest differences, each with the next day where available.
