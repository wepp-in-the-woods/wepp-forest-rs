# Dry channel runon

**Branch corrected. Watershed parity remains open.** Forest
`539d14997f85374c8a4cc8c0d6de8f56741ecbfa`, Rust parent
`01cc89eeb40dd7eeee30197adfba7943b5bbf721`, Rust correction
`f37b562396298c3507675ebd538386816c6093c8`.
Both models already include the [channel sediment correction](../20261212_channel_sediment_units/package.md).

## First difference

On Grand Lake 2020 day 1 the first 55 channel outflows match at
0.01 m³. Element 357 (channel 56) receives 3850.26416 m³ through
347 and 356, duration 86400 s, area 36 m². The 4.3 mm precipitation
falls as snow. In scratch Forest WSHDRV, print the following after
WSHCQI, after WSHIRS and after WATBAL for this element.

* NORFLG, NOIRR, NOMELT and QBASE are zero. WSHIRS is skipped.
* RUNOFF and CHNRUN start at zero. WATBAL_HOURLY includes incoming
  depth in FIN. Surface return raises RUNOFF to 106.909767 m.
  Local storm runoff stays zero. Net loss is 1.51 m³.
* Rust previously called TRNLOS with conductivity 5.9604584e-8 m/s,
  matric term 0.008536109 m, depression storage 0.0010799998 m
  and zero liquid input. It routed all but 0.55566406 m³ before
  hourly infiltration. Its outflow was 3849.71 against 3848.75 m³.

The invariant is that dry upstream flow alone cannot generate pre-balance
runoff. All of that flow enters the hourly water balance, which may
produce surface return. Forest already covers this in
tests/test_channel_plane_initialization.py. Rust now prepares all
planes before routing. Rain on any plane or more than
0.0001 m of melt on any plane enables WSHIRS across channels.
Admitted baseflow also enables it locally. The supported channel
controls have no irrigation. Duration still advances in routing order.

The [bounded fixture](../../../tests/fixtures/channel-runon) reduces
the deck to its first climate record, one channel soil and fallow
management, a single PMET row and its snow settings. V7778, ksflag 1,
0.75 initial saturation and the original lower boundary are retained.
Using the same inlet and no upstream subsurface contribution in both
Rust revisions reproduces the parent 0.55566406 m³ and corrected
1.51 m³ at report precision. The full history also matches Forest
at that element on day one. The first remaining printed outflow
difference is element 399, 707.91 versus 707.92 m³.

## Validation and remaining differences

[Input hashes](networks.csv) match [the original sample](../20261212_watershed_validation/package.md).
All 57,711 daily pairs use the same Forest-generated hillslope passes,
hourly mode and 600 s MC4 settings with no ponds. The four controlled
channel decks retain their original staging adjustments. Soil properties
are uncalibrated. This comparison tests routing on common inputs.
[Daily maxima and totals](comparison.csv) show period outflows within
0.000313% on each network. Daily differences remain.

* Grand Lake outflow totals are 13056817.02 m³ in Forest and
  13056826.09 m³ in Rust. On 2022 day 91 the gap is still 64.65 m³
  (8783.77 versus 8848.42). Summed channel losses are 114.87 and
  46.54 m³. At element 444 they are 16.63 and 3.46 m³.
* The largest daily sediment gap is 226.02 kg on Grand Lake 2021
  day 176 (5476.65 versus 5250.63). Totals are 194612.40 and
  194356.70 kg. On 2020 day 160 the outlet volumes now both print
  33992.66 m³, while export is 51646.71 versus 51698.57 kg.
* The Alta maximum daily outflow gap rose from 22.00 to 22.01 m³.
  [Balance checks](balances.csv) still show a shared McCall residual
  on year 5 day 85, 124.02 and 124.01 m³.

## Reproduction

Use the [paired staging commands](../20261212_watershed_validation/package.md)
with the corrected sources listed above. For reuse of the preceding
sediment comparison, verify each inputs.sha256 and retain the unchanged
Forest output and side.csv. Run the rebuilt Rust watershed executable
in each runs directory with a fresh release output directory.

```sh
cargo test --locked --lib dry_upstream_flow
cargo test --workspace --locked
cargo build --release --locked
p=docs/work-packages/20261212_watershed_validation
g=docs/work-packages/20261212_dry_channel_runon
python3 -B "$p/compare.py" "$work/pairs" "$work/reports" --head-lb-per-kg 2.2046
for f in networks.csv balances.csv comparison.csv; do
  diff "$g/$f" "$work/reports/$f"
done
```

298 workspace tests passed and both ignored fixture tests passed
separately in release. For [internal channel rows](grand_lake.csv)
request elements 302 through 460 in chan.inp as in the original
investigation. All 174264 keys matched. Rerunning both
corrected builds on this expanded output request reproduced the Forest
water and peak files byte for byte against the native parent. The Rust
release reproduced the corrected development run. For this check use
the complete native and Rust chanwb.out paths as the first two arguments.

```sh
python3 -B "$g/grand_lake.py" "$forest_water" "$rust_water" "$work/grand_lake.csv"
diff "$g/grand_lake.csv" "$work/grand_lake.csv"
```

**Next action.** Compare entering frost, water, liquid input and
WSHIRS activation at the earliest divergent upstream contributor to
element 444 before 2022 day 91. Preserve the whole history. Check
the 2021 day 176 sediment delivery separately before attributing it
to the same cause. No further parameter changes are supported by this check.
