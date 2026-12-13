# Hillslope support and parity

**Initial frost repaired in both models.** The original replay of the [34 stops](../20261213_parity_hillslopes/stops.csv)
used Forest `bebedaa5f1479f811887cfea12086733a0fdda50` with the archived
inputs. Follow the [release audit](../20261212_release_audit/package.md)
controls for irrigation supply, storage, energy, tillage, crop response
and activation dates. Check finite forcing, available soil water and
particle supply independently of agreement. See the [initial frost finding](#initial-frost-water-loss).

## Adjusted conductivity, rock and forcing

[Eleven paired runs](soil.csv) use the soil and forcing change at
Rust `0964d5f1effb0cf2538b56e4f5b35680a9f04213`. The workspace suite passed.
Forest was built with gfortran from the revision above, including a second
build with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
Use absolute executable paths from the repository root.

```sh
cargo build --release --locked
python3 -B docs/work-packages/20261213_hillslope_support/replay.py \
  NEW_DIR "$NATIVE" "$NATIVE_WQ" --only 4 5 6 7 8 9 14 26 28 29 30
```

The driver matches every OFE, calendar year and Julian day. Each complete
pair reports Forest WAT Q (mm, seven decimals in scientific notation)
against Rust daily runoff (mm, round-trip decimals), both values at the
largest absolute difference and sums over all keys. Summed OFE depths
are diagnostic, not catchment yield. Native Forest only accepts stock
and soiln here. The three `-water` comparisons disable chemistry on both
sides after recording each original coupled result.

* INFPAR applies cropland adjustment independently of daily or hourly
  balance. All eight previously excluded cases use no simultaneous
  saturation adjustment. Barley daily maximum error was 0.0000053 mm,
  P1319 0.000011 mm. Check the Cook stock runs separately from the
  coupled hydrology controls. Their histories differ.
* SCON floors both rock-scaled limits at 0.01 in P1408 cell 6 and P258
  cell 4. WATBAL and WATBAL_HOURLY set HK to zero there. Retain the
  ordering check on raw limits. Both century runs completed with maximum
  Q differences under 0.0001 mm.
* The single-input 2025 NaN is outside 2020–21. The V7777 daily footer
  supplies anisotropy 10 and bed conductivity 0.46 mm/h. Day one total
  soil water is 297.73633 versus 297.74 mm. Trace the subsequent OFE 2
  divergence through 2020 day 23. P5's 2025-08-25 NaN is inside its
  requested period and remains an error.

## Initial frost water loss

Stop 15, [P2](../../../diagnostics/hillslopes/management/release_audit/frost-thaw/p2.run),
is a single-OFE barley deck with measured V7778 soil, Ks adjustment on,
hourly balance and no chemistry. Initial frost is 0.15 m and thaw is
0.02 m. [Control](../../../diagnostics/hillslopes/management/release_audit/control/p2.run)
differs only in those two management depths. To replay the unmodified
production executable from a scratch archive of Forest `bebedaa5`, use

```sh
work=$(mktemp -d)
git -C ../wepp-forest archive bebedaa5 src fpm-src | tar -x -C "$work"
make -C "$work/src" FC=/usr/bin/gfortran wepp_hill
for case in control frost-thaw
do
  python3 tools/stage_hillslope.py "management/release_audit/$case/p2.run" "$work/$case"
  (cd "$work/$case/runs" && "$work/src/wepp_hill" < p2.run > ../log)
  sed -n '29p' "$work/$case/output/H2.wat.dat"
done
```

On year 1, Julian day 1, hour 1, OFE 1, the incoming profile contains
646.407671 mm of water. Immediately after `src/frostn.for` loop 12,
the fine cells contain 303.597272 mm liquid and 58.819698 mm ice, with
zero reserve. Initialization alone loses **283.990701 mm**. Mapping
coarse stocks to fine cells must conserve liquid plus ice before fluxes.
The trace in a scratch build gave byte-identical WAT output to the
uninstrumented run. WAT prints day-end total soil water to 0.01 mm,
362.27 mm for frost-thaw and 645.77 mm for control.

The frost front ends in layer 2, cell 5. Lines 340–360 reuse the
layer 2 starting cell (`jstart=6`) on every deeper layer. Cells 1–5 in
layers 3–10 are left empty. Layer 3 alone enters with 78.470215 mm
and leaves with 39.235107 mm of liquid and no ice. Its cells 1–5 have
zero volumetric water, while cells 6–10 have 0.392351061.
For an independent check, sum half the entering water in layers 3–10.

| Layer | Entering mm | Fine liquid mm | Fine ice mm |
| --- | ---: | ---: | ---: |
| 1 | 39.213132 | 0 | 39.213132 |
| 2 | 39.213132 | 19.606567 | 19.606566 |
| 3 | 78.470215 | 39.235107 | 0 |
| 4 | 71.695715 | 35.847858 | 0 |
| 5 | 71.344577 | 35.672287 | 0 |
| 6 | 71.344577 | 35.672287 | 0 |
| 7 | 69.186285 | 34.593143 | 0 |
| 8 | 68.646677 | 34.323340 | 0 |
| 9 | 68.646677 | 34.323340 | 0 |
| 10 | 68.646684 | 34.323343 | 0 |

To repeat the measurement in scratch, capture `soilw`, `nwfrzz`, `dg`,
`nfine` and each cell's `slsw`, `slfsd` and `slsic` immediately after
the labeled `12 continue`, before the next branch. Use the FRWATC stock
definition. Sum `slsw * (dg / nfine - slfsd)` and `slsic` separately
over cells in metres, then convert each total to mm. The printed trace
used nine significant digits. Table entries are rounded separately.

## Corrected initial frost

Forest [d89190bc4](https://github.com/wepp-in-the-woods/wepp-forest/tree/d89190bc45d8c565d4d49ac8350be75ac26db3c5)
corrects the starting cell of each unfrozen layer and removes a read of
NFINE beyond the bottom of the profile. The
[Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/wepp_260430_negmeltfix_comparator/docs/work-packages/20261213_initial_frost/package.md)
reproduces the defect on its default branch parent f5b368350.
The bounded transfer retains 646.407672 of 646.407671 mm. The corrected
day-one WAT total is 645.95 mm including 51.82 mm of ice.

Rust `fec46c0807b593e0cb6551e7355d4eb80c357736` replaces the rejection
of initial depths when the frost column is active. SOIL sees the supplied
front before the first thermal update. FROSTN initializes ice through
the final frozen cell once, then assigns each subsequent cell its own
layer's liquid concentration. Initial thaw depth enters the first heat
calculation, as in Forest. The direct test uses the same ten entering
water stocks as the native probe, overwrites prior concentrations with
NaN and checks cell ownership and each layer's stock. It includes a full
profile, layer face, unequal cell counts and two partial layers.

Run from the Rust root with `NATIVE` pointing to corrected wepp_hill.

```sh
cargo test --locked initial_frost
cargo test --workspace --locked
cargo build --release --locked
p=docs/work-packages/20261213_hillslope_support
python3 -B "$p/frost.py" NEW_DIR "$NATIVE"
diff "$p/frost.csv" NEW_DIR/frost.csv
```

The workspace passed 305 tests with three ignored. A separate manual
release replay of the 1,674 verified decks completed 1,652 controls
with 11,864,283 OFE-days. All 1,640 previous completions retained their
row counts. Compare full histories for numerical agreement.

The [daily comparisons](frost.csv)
match 365 keys per case by OFE, year and Julian day. Each row records
both depths at the largest absolute difference. Flux sums are mm.
Sums of daily soil storage are mm-days. WAT Q and Dp have seven
decimal places in scientific notation, storage and lateral flow 0.01 mm.
Rust daily CSV uses round-trip decimals.

* With original P2 inputs, Rust day-one soil water is 645.9495 mm.
  The largest daily storage difference occurs on day 58, 618.3445
  versus 618.35 mm. Day 8 Q is 2.755651 versus 2.755652 mm, the
  largest daily Q difference. Annual runoff is 9.69134805 versus
  9.6913496 mm. The unmodified zero-depth control yields 6.9357136
  versus 6.9357134 mm.
* Scratch variations set frost depth to 0.20 m (face), 0.26 m (deep)
  and 1.80 m (limit), use four lower cells (mixed), omit initial thaw
  (surface) or change day-one maximum/minimum to 10/4 °C (warm).
  The full-depth case first differs by more than 0.006 mm in storage on
  day 24. By day 94 it reaches 593.6517 versus 590.40 mm. The warm
  case reaches 644.4639 versus 644.41 mm on day 3. Initialization
  conservation alone does not explain those later differences.

## Remaining work

The original 34 controls produced 29 native completions. Three coupled
configurations failed manifest validation, P26 stopped in PROFIL line 57
on coincident slope points and P5 in EVAPPM line 195. Twelve previously
rejected Rust decks now complete. The remaining 22 include six irrigation
cases, four other management cases, eight sediment supply checks,
V9005 RAP, P45's nonfinite peak and the two malformed inputs.

Trace the full-depth day 24 entering ice, liquid, thermal path and fluxes
from initialization before attributing the later difference. Keep the
original P2 and control histories alongside those sensitivity cases.
