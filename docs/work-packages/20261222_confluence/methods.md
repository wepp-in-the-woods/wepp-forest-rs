# Reproduce the confluence checks

Model `a07022444f60f83fd30004c7d3a468e2e2357c20`. Use matching source
and examples, the [project Python](../../python.md) and the saved
[one-reach controls](../20261222_connected_routing/methods.md).
Run manually from the repository root. All probes stay in scratch.
The original run used `/home/workdir/confluence-hX1535nm`.

```sh
set -e
s=docs/work-packages/20261222_confluence
prior=/home/workdir/connect-gw-I8oy2B
w=$(mktemp -d)
echo "$w"
p=.venv/bin/python
cargo build --release --locked
"$p" -B "$s/replay.py" "$prior" "$w"
"$p" -B "$s/probe.py" "$w"
"$p" -B "$s/audit.py" "$w"
for name in totals events largest; do
    cmp "$w/$name.csv" "$s/$name.csv"
done
for id in 485 1143; do
    awk -F, '$3==2' "$prior/control/$id/output/bed_storage.csv" | cut -d, -f1,2,4- > "$w/before"
    awk -F, '$3==3' "$w/$id/1/bed_storage.csv" | cut -d, -f1,2,4- > "$w/after"
    cmp "$w/before" "$w/after"
done
cargo test --locked --bin wepp-forest-rs channel
cargo test --locked --test parquet confluence
```

The 89 channel tests and two Parquet confluence tests passed. Each
network produced 18 files. All paths and SHA-256 digests matched the
single-worker release run in both the eight-worker release run and the
eight-worker instrumented run. For the first headwater in each pair,
the weather stayed identical to the one-reach experiment. All 40,180
daily class records matched the earlier bed report after removing
the element number.

## Experiment

[Replay](replay.py) retains the H1 pass for 485 or 1143 and regenerates
459 or 925 as H2 with the release CLI. It checks the earlier HBP body
byte for byte after excluding the file header, hill ID and file CRC.
Each pair has matching groundwater coefficients and dates but different
weather files. Channel forcing uses 485 or 1143. The [example channel](../../../examples/run-files/pw0.chn)
and the three-profile setup in [parquet.rs](../../../tests/parquet.rs)
supply the receiving geometry, soil and management. Elements 3 and 4
feed element 5. All three have 0.7 m width, 894 m length and 3% slope.

[Instrumentation](probe.py) records the water amounts before channel
exchange and each R3 incoming and outgoing load before daily aggregation.
After workers join, the [interval check](check.rs) reconstructs the two
head inflows from decoded HBP shares plus slow rates. It applies the
1 ha groundwater rule to each contributing area. At the downstream
reach it adds the two endpoint rates in binary32 and integrates their
mean over 600 s, including both sides of the midnight cut. Eligible
baseflow enters as a uniform daily rate. It requires exact agreement
before and after signed channel exchange.

Check each receiving class against the corresponding two outgoing loads
in the same slot, retaining first passage and stored material by origin.
Check nonnegative discharge and storage. Require opening water plus supply
to equal closing water plus integrated outflow within four binary64
epsilons times available water. Compare the rounded sum of the two
hydrographs with separate binary64 integration within one binary32
epsilon of volume plus a subnormal rate integrated over the step.

## Reading the tables

[Audit](audit.py) uses the clean pass and daily reports. Water inputs
are surface, lateral and baseflow volumes. Add net local exchange and
subtract outlet volume and final storage. Internal transfers cancel.
The daily check allows four binary32 epsilons at the scale of the
contributing volumes including internal transfers. Sediment inputs are
hillslope supply and fresh channel detachment. Subtract outlet export
and the closing bed and suspended stocks. Check the bed, suspension
and source balances by reach and class and again for the network.
Use four binary64 epsilons per interval for accumulated terms.
Cumulative fresh erosion must increase monotonically, match the
independent sum and stay within the initial R3 reserve.

- [Totals](totals.csv) use m³ and kg. Head volumes and loads are the
  upstream outlets. Junction inlet water includes any newly eligible
  groundwater. Errors are signed inputs less outputs and final stocks.
  The count of simultaneous sediment deliveries includes all positive
  values, including tiny recession tails.
- [Events](events.csv) includes the first two days, the largest daily
  hillslope load, outlet volume, suspension and rounding differences and
  their following days, plus 1143 on 2024/358. The slot identifies the
  largest water rounding difference that day. Slot one ends at 600 s.
  Zero indicates no difference. Endpoint rates are m³/s.
- [Largest](largest.csv) records both values for the largest absolute
  daily difference in each comparison. The last-date cut compares total
  substrate depletion with fresh erosion over the whole history.
