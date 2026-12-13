# Tile drainage and watershed inputs

First step. Translate Forest DRAIN with layer withdrawals and verify both water table branches against the native routine. Keep the schedule guard until the physical water budget and chemistry both carry tile export. Extract separate surface, sediment and lateral loads at the watershed inlet from real ledgers. Preserve species mass and avoid internal transfers.

## Verified in isolation

The pinned openWEPP tree ce22bcd has tile output fields. The water calculations
in [tile.rs](../../../src/continuous/tile.rs) follow Forest 86924d1f
`src/drain.for` and the initial saturated depth scan from `src/watbal.for`.
For a selected pipe, the routine returns withdrawn depth, remaining saturated
thickness and donor order. The connected branch preserves the native first-layer
COCA rule. The perched branch limits withdrawal to overlapping excess above the
pipe. Each step is capped by the daily capacity scaled by hours.

[Inputs](input.txt) give hours, pipe depth, daily capacity, saturated thickness
and four entering liquid stocks, in metres except hours. [Native outputs](expected.txt)
give drainage, saturated thickness and four closing stocks. All seven single-step
cases agree exactly at single precision, including the hourly step, supply limit,
perched overlap, pipe at a boundary and disconnected profile. Donors sum to the
outlet within 1e-8 m. Run from the repository root with Forest at 86924d1f.

```sh
p=docs/work-packages/20261212_tile_inlet
gfortran -mcmodel=medium -std=legacy -ffixed-line-length-none -I"$FOREST/src" "$FOREST/src/drain.for" "$p/reference.for" -o "$TMP/drain"
"$TMP/drain" < "$p/input.txt" > "$TMP/result"
diff "$p/expected.txt" "$TMP/result"
cargo test --locked --lib tile::
```

## Daily inlet accounting

Run after the [six baseline histories](../20261212_wq_baseline/package.md).
The integer identifies the hillslope in the receiving watershed. Each output row
is a calendar day and species. Use the same pesticide ID mapping across hillslopes.
The tool checks adjacent transfers in kg, including unequal local areas, then
exports only terminal runoff, sediment-associated and lateral mass. It excludes
bottom leaching. It assumes the ledger covers the desired period.

```sh
python3 -m unittest discover -s tools -p test_wq_inlet.py
python3 tools/wq_inlet.py 2 "$TMP/ag/indian_spray/ledger.csv" "$TMP/p2.csv"
python3 tools/wq_inlet.py 11 "$TMP/ag/multi/ledger.csv" "$TMP/p11.csv"
```

All six profile ledgers matched the baseline and passed extraction. Indian Head
2017 delivered 1.069182e-6 kg of pesticide in runoff. Across 2000–02 the third
OFE in multi delivered 4.148841e-6 kg N in runoff and 0.665830 kg N in lateral
flow. Both cases had zero sediment-associated N export. The synthetic regression
includes nonzero sediment, bottom loss and unequal areas.

## Next integration

The executable still rejects active drain schedules and watershed chemistry.
Connect pipe selection before lateral flow in both balance modes, record each
withdrawal once for solute transport, and balance tile export separately.
Verify daily and hourly deck histories before enabling schedules. Bind inlet
species and dates to the physical passes before channel routing. The diagnostic
CSV has no tile loads, channel transformations or automatic pass reader.
