# Hillslope support and parity

**[Palouse P77 sediment recovery](p77.md).** The Rust solver completed all 179 hillslopes. Review the native comparison before release.

**[Hillslope performance measured](performance.md).** Ten paired decks and a separate Tahoe stress case cover daily output and binary passes. Profile climate storage next if daily memory becomes a constraint.

**[RAP root stock corrected and V9005 replayed](rap_parity.md).** MIPA and six controls complete. Rust completes 1,672 archive runs. The [two malformed inputs](#expected-input-failures) must fail in both models.

**[Connected snowmelt corrected in both models](melt.md).**
P45 completes 100 years. The P45 revision completed 1,671 of 1,674 runs.

**[Eight sediment supply stops resolved in Rust](supply.md).**

**[P181 storage and routing divergence corrected in Rust](p181_storage.md).**
Mixed rotations keep inherited residue and developing perennial roots active.

**[Spring planting corrected in both models](#corrected-p181-planting).** Rust now completes all 17 years of P181.

**[Same-day harvest corrected in Forest and P181 initial canopy corrected in Rust](#corrected-p181-harvest).**
[P2 optimum yield](#p2-optimum-yield) now runs through harvest.

**[Active contour deposition corrected in both models](#corrected-active-contour-deposition).**

**[Forest now honors contour dates and Rust accepts unassigned rows](#corrected-contour-window).**

**[All three steady furrow schedules match the observed application traces](#furrow-root-zone-precision).**
Both models now preserve [warm-start surface melt](#frozen-redistribution-and-surface-thaw). The original replay of the [34 stops](../20261213_parity_hillslopes/stops.csv)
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

## Sprinkler water excess

The first irrigation in [stop 22](../../../diagnostics/hillslopes/management/release_audit/sprinkler-fixed/p2.run)
occurs on OFE 1, year 1, June 29 (Julian day 180). The archived P2
inputs at Rust `5b66b3b18a0772806885303291dd5aa6d53560bb` supply
0.30 mm rain over 26,172 s with relative peak time 0.01 and relative
peak intensity 11.01 (`p2.cli`, line 195). The fixed sprinkler applies
25 mm at 0.000005 m/s for the first 5,000 s (`sprinkler.fix`). Melt is
zero. Before interception, integrating the storm intensities must
recover rain plus irrigation. Forest returns **28.077778 mm** from
**25.300000 mm** of supply.

Run the [bounded probe](sprinkler.for) from the Rust root with Bash
and gfortran. It calls the unmodified production routines and exits
nonzero if the depth error reaches 0.0001 mm.

```bash
work=$(mktemp -d)
rev=f7eeff45a5b24b99838b3b7076cf3535b85d3224
git -C ../wepp-forest archive "$rev" src | tar -x -C "$work"
gfortran -I "$work/src" -fno-align-commons -fcheck=all -o "$work/probe" \
  docs/work-packages/20261213_hillslope_support/sprinkler.for \
  "$work"/src/{disag,const,dblex,eqroot}.for
"$work/probe"
```

| Case | Supplied mm | Integrated mm | Last interval mm |
| --- | ---: | ---: | ---: |
| 1 Rain alone | 0.300000 | 0.300000 | 0.033333 |
| 2 Sprinkler alone | 25.000000 | 25.000002 | 2.500000 |
| 3 Both | 25.300000 | 28.077778 | 2.811111 |

In [DISAG loop 40](https://github.com/wepp-in-the-woods/wepp-forest/blob/f7eeff45a5b24b99838b3b7076cf3535b85d3224/src/disag.for#L301-L352),
only intervals with sprinkler overlap are converted to the combined
mean intensity. Loop 60 then multiplies every relative intensity by
that mean. Interval 9 runs from 5,408.66357 to 26,172 s, entirely after
shutoff. Its rain-only rate of 1.60539382e-9 m/s becomes 1.35388206e-7
m/s. The last ninth of the rain receives an extra 25/9 mm.

Full 365-day Forest replays of `control`, `sprinkler-fixed`,
`sprinkler-both` and `sprinkler-depletion` used the staging command
above with the respective case names and this Forest revision.
In a scratch build, logging `timem(i)`, `timem(i+1)` and `intsty(i)`
after loop 60 for i from 1 through `ninten(iplane)-1` left all four
WAT files byte-identical to the clean build. On day 180 both fixed
and combined schedules reproduced the excess. Control and depletion
each delivered 0.300000 mm. The fixed deck's WAT row still reports
25.30 mm RM, 25.00 mm Irr and zero runoff. The excess is measured in
the storm passed to IDAT. Its effect on downstream fluxes remains
unmeasured. Rust rejects irrigation at input on this revision.

## Corrected sprinkler histories

Forest [863e7d9f1](https://github.com/wepp-in-the-woods/wepp-forest/tree/863e7d9f13fd58e10ae11da4283f36d5b74d2dfd)
normalizes the rain-only tail against the combined mean. When the
sprinkler runs past the storm, it fills the new interval directly.
The [native package](https://github.com/wepp-in-the-woods/wepp-forest/blob/wepp_260430_negmeltfix_comparator/docs/work-packages/20261213_sprinkler/package.md)
records all six production checks and the parent comparison. Day 180
now integrates to 25.300001 mm. WAT stays byte-identical. The first
change in SOIL is day 181 effective conductivity, 28.17 to 28.23 mm/h
in the fixed case. IDAT uses the interval rates to calculate kinetic
energy before subsequent soil sealing.

Rust `6f78fa0631c926b4942b7ad589220a3f1c9c2a4d` connects the vendored
fixed-date and depletion readers to continuous cropland runs. The
existing rain-only event builder had no sprinkler path. The new path
shares its normalized storm construction, reserves an interval for
a longer application, and accounts for the fraction of each interval
with active irrigation. A focused test compares all nine P2 endpoints
and rates to native DISAG. Six additional inputs cover zero supply,
one source, constant rain, coincident endpoints and the short-storm
fallback. Only compatibility mode accepts a zero nozzle on a terminated
depletion record.

Dates use simulation year and Julian day. A scheduled event on any
OFE preempts depletion for that day. Otherwise IRRIG uses the first
eligible OFE whose root-zone or profile depletion exceeds its trigger
and whose requested depth meets the minimum. DEPLET includes current
natural supply once in each of the two alternative deficits. The
application uses the larger deficit, the specified ratio and depth
limit, and at most 24 hours of flow. The sprinkler contributes to
interception and liquid input once. Reported precipitation remains
meteorological. When sprinkler depth exceeds rain, PARAM uses the
nozzle energy factor for interrill detachment. SOIL sees the previous
application in its cumulative rain update.

The Rust path rejects simultaneous melt and sprinkler supply and
combined depths over 500 mm. It handles positive rain and sprinkler
depths without discarding a source below 0.1 mm. This keeps the water
budget closed at trace depths where DISAG uses a threshold. The
multiple-OFE ordering and year rollover checks are bounded tests.
The paired full histories below are single-OFE runs without chemistry.

Use a fresh directory and the uninstrumented corrected Forest hillslope
binary built by the native package with the standard text pass writer.

```sh
cargo test --workspace --locked sprinkler
cargo test --workspace --locked
cargo build --release --locked
p=docs/work-packages/20261213_hillslope_support
python3 -B "$p/sprinkler.py" NEW_DIR "$NATIVE"
diff "$p/sprinkler.csv" NEW_DIR/sprinkler.csv
```

[Daily comparisons](sprinkler.csv) match 365 keys per case by OFE,
calendar year and Julian day. Depths are mm, sums of daily storage are
mm-days. Each row gives both values at the largest absolute difference
and full-period totals. Native WAT Q and Dp use seven decimals in
scientific notation. Other WAT depths print to 0.01 mm. Rust CSV uses
round-trip decimals. Summing printed daily depths introduces rounding
in the annual comparison.

| Archived P2 | Applications | Rust / Forest irrigation mm | Rust / Forest annual Q mm | Max daily Q gap mm |
| --- | ---: | ---: | ---: | ---: |
| Control | 0 | 0 / 0 | 6.9357136 / 6.9357134 | 0.0000005 |
| Fixed | 1 | 25 / 25 | 6.93823715 / 6.9382382 | 0.0000006 |
| Depletion | 11 | 302.548435 / 302.56 | 6.96800454 / 6.9680074 | 0.000002 |
| Combined | 11 | 297.548435 / 297.56 | 6.96123597 / 6.961237 | 0.000001 |

Day 152 accounts for the maximum applied-depth gap, 18.176447
versus 18.18 mm. The largest original-deck runoff gap is on day 349
under depletion, 6.017684 versus 6.017686 mm. On day 180 in the
fixed case both models credit 25.30 mm and produce zero runoff.

[The driver](sprinkler.py) also stages six independent variations of
the fixed case. The inventory and source files stay unchanged.

* At 0.00005 m/s and 50 mm, both models produce 0.07108039 mm of
  runoff on day 180. Changing nozzle energy from 1 to 0.5 reduces Rust
  sediment leaving the OFE from 0.07148405 to 0.03651356 kg/m. Native
  ELEMENT prints 0.071 and 0.037 kg/m. Native event peaks print to
  0.001 mm/h. The driver checks both quantities on that date.
* At the same rate with 100 mm, the event crosses the pass threshold.
  The Rust HBP reader recovers 2105.932373 m³ of runoff on day 180
  versus 2105.9 m³ in the native five-significant-digit pass. Each
  Rust export is decoded through a single receiving channel slot
  and compared with the direct boundary on all 365 physical dates.
* The long variant applies 25 mm over 31,250 s. The daily variant
  removes wepp_ui.txt. The tile variant adds a 0.9 m deep drain
  with 0.02 m/day capacity, 0.10 m diameter and 10 m spacing.
  Annual tile flux is 49.068844 versus 49.07 mm. The independent
  Rust tile balance includes irrigation, meteorological precipitation,
  runon, all outgoing fluxes, storage change and the winter trace.
  Its largest absolute daily residual is 0.000288 mm and its signed
  annual residual is −0.006299 mm.

The workspace passed 310 tests with three ignored. Manual release
replay of the 1,674 archived controls completed 1,655 with 11,865,378
OFE-days. Only the three sprinkler cases changed completion or row
count from the initial frost replay.

## Stale furrow runoff

**Historical hold, resolved below.** Native Forest
`4f74f9cfb14941148a8b1231c776dff74145b59a` and the P2 decks at Rust
`074b4283af7e69894bac1d98321c5185b465d28a` reproduce a daily source
accounting defect. The native executable was built at `863e7d9f1`
with the same src and fpm-src trees as the merge. This replay predates the Rust furrow
implementation.

The [fixed](../../../diagnostics/hillslopes/management/release_audit/furrow-fixed/p2.run),
[depletion](../../../diagnostics/hillslopes/management/release_audit/furrow-depletion/p2.run)
and [combined](../../../diagnostics/hillslopes/management/release_audit/furrow-both/p2.run)
controls select options 4, 5 and 6. Each uses one OFE, V7778 with
adjusted conductivity, hourly balance and no chemistry. The fixed
schedule supplies 0.001 m³/s for 3,600 s on day 180. Depletion uses
0.003 m³/s, a 0.3 trigger and 0.5 fill ratio on days 150–210.

On P2 depletion, OFE 1, year 1 day 150, FURROW assigns 1.50915398 mm
of irrigation runoff. On **day 151**, immediately after the IRS
decision in CONTIN, NOIRR, rain, melt and total runoff are zero but
IRRUND is still 1.50915398 mm. [CSUMIRR](https://github.com/wepp-in-the-woods/wepp-forest/blob/4f74f9cfb14941148a8b1231c776dff74145b59a/src/csumirr.inc#L26)
defines this as a daily quantity. On a single OFE without inflow
it must be zero on an unirrigated day and cannot exceed today's runoff.
The last furrow event on day 208 leaves 3.81942233 mm in this field.
Combined scheduling leaves 3.50170629 mm from day 203.

FURROW line 389 sets IRRUND. IRRIG lines 208–230 reset supply fields
but leave IRRUND intact. On days without irrigation, IRS lines 869–871
clear only IRFRAC, and dry days can skip IRS entirely. SEDOUT lines
465–480 subtract the stale value and clamp the remainder at zero.
SUMRUN line 52 counts the melt events under rain/irrigation.

* Day 347 has 4.8800013 mm melt, zero liquid rain and no irrigation.
  WAT Q is 0.9565762 mm. ELEMENT reports 0.957 mm runoff with QRain
  and QSnow both zero. Expected QSnow is 0.957 mm.
* Day 349 has 7 mm meteorological precipitation but zero liquid rain
  after WINTER and 9.50000156 mm melt. WAT Q is 6.023517 mm. ELEMENT
  reports 2.204 mm QRain and zero QSnow. Expected QSnow is 6.024 mm.
  The two daily Q values total 6.9800932 mm. The annual loss report
  assigns zero runoff to winter. This is a partition error. Total
  runoff is present in WAT and ELEMENT.

[Receipt](furrow.csv) covers both events and sums all 365 WAT rows
per schedule. The largest missing QSnow is on day 349 in both failing
cases. The two control histories pass. WAT Q has seven decimals in
scientific notation, Irr and RM have two decimals and ELEMENT depths
three. The daily Irr sum for depletion is 328.71 mm versus 328.70 mm
in the annual report due to rounding.

From the Rust root, use a fresh scratch directory. The [driver](furrow.py)
stages all four decks with sidecars. On this revision it writes the CSV
and exits 1 with four partition failures. A corrected version should
pass all eight checks. The optional trace prints year, Julian day,
NOIRR, rain, melt, runoff and IRRUND in metres. All four traced output
trees matched their clean counterparts byte for byte.

```bash
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
git -C ../wepp-forest archive 4f74f9cfb src fpm-src | tar -xC "$work"
make -C "$work/src" clean
make -C "$work/src" -j8 wepp_hill
python3 -B "$p/furrow.py" "$work/clean" "$work/src/wepp_hill"
diff "$p/furrow.csv" "$work/clean/furrow.csv"
patch -d "$work" -p1 < "$p/furrow-observe.diff"
make -C "$work/src" -j8 wepp_hill
python3 -B "$p/furrow.py" "$work/trace" "$work/src/wepp_hill"
awk '$1=="IR_DAY" && ($3==150 || $3==151 || $3==208 || $3==347 || $3==349)' "$work/trace/furrow-depletion/log"
```

## Corrected furrow histories

Forest [work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/15c1cba39bcee462cdfa983a8ab5143357ddf293/docs/work-packages/20261213_furrow_runoff/package.md)
records the parent failure and daily reset in `554772c1b`, merged at
`15c1cba39bcee462cdfa983a8ab5143357ddf293`. The clean comparator used the correction commit.
Rust `32bcb2ee3c16c8af7f44c3087a0b3cfc440d1fe4` replays all three
P2 schedules. The earlier [failure receipt](furrow.csv) remains tied
to the parent.

### Scope and invariants

The shared schedule reads options 4, 5 and 6 with the pinned openWEPP
parsers. The pinned erosion code accepts inlet discharge and a dry
irrigation event. No equivalent steady furrow advance and recession
solver was found there. [Furrow hydraulics](../../../src/continuous/furrow.rs)
translates Forest's 30 spatial steps and 50-point fits, using the
existing ponded Green–Ampt solver. Depletion estimates outlet arrival
before computing cutoff and recalculating infiltration. No water is
applied by the planning pass. Low supply can trigger a skip.

The supported case is one cropland OFE with a steady supply, positive
ridge height and valid infiltration parameters. Cutback, surges,
multiple OFEs and active contour irrigation are outside this scope.
The scheduling tests use simulation years. Simultaneous winter melt
and an applied dose are unsupported. These P2 histories establish
hourly balance on V7778, with the archived sidecars and no chemistry.

Water enters at the furrow head. Overhead rainfall alone supplies
canopy interception and rain energy. The dry furrow erosion calculation
uses pre-growth canopy height because CONTIN calls PARAM before
WATBAL when it skips IRS. XINFLO receives supply divided by row width.
The Rust event owns today's tailwater and expires at the end of the day.
The daily CSV reports applied, rain runoff, snow runoff and irrigation
runoff separately. The last three sum to total runoff. On days 347 and
349 all runoff belongs to snow in both models. No summer tailwater
survives the daily boundary.

### Full-year comparisons

[Daily maxima and totals](furrow_parity.csv) include six histories,
365 OFE/year/day keys each. WAT prints Q and deep percolation to seven
significant digits, other compared depths to 0.01 mm. ELEMENT prints
0.001 mm, 0.001 mm/h and 0.001 kg/m. Its irrigation component is the
reported runoff less QRain and QSnow. Missing dry dates have zero
runoff, peak and export. Sums of daily stocks and peak rates in the CSV
are diagnostics only. Summing rounded application depths differs from
LOSS totals, which use unrounded inputs.

| Schedule | Application days | Rust / Forest runoff mm | Largest daily difference mm (day) | Rust / Forest sediment kg/m |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 1 | 6.93804915 / 6.9380496 | 0.00000045 (349) | 0 / 0 |
| Depletion | 8 | 26.3299386 / 26.3330762 | 0.0027226 (199) | 44.754879 / 44.762 |
| Combined | 8 | 22.55214035 / 22.5546046 | 0.003488 (186) | 36.562387 / 36.567 |

* The day 180 fixed dose supplies 3.6 m³ per 135.9 m × 1.2 m strip,
  22.075055 mm, with zero tailwater. Rain adds 0.30 mm independently.
  In the overlap variant day 150 receives the fixed dose alone, despite
  a depletion trigger that produces 40.275 mm on the unmodified deck.
* The low-supply variant uses 0.001 m³/s and fill ratio 1. Both models
  skip irrigation. Annual runoff equals the non-irrigated control.
* Both models agree on every application and positive runoff date.
  With weather, application and runon as inputs, daily outgoing fluxes,
  storage change and winter trace close the Rust water balance within
  0.000263 mm/day. Absolute annual residuals stay below 0.00355 mm.
  All six Rust pass exports round-trip through the production reader.
* Combined day 186 has the largest runoff difference. Entering
  conductivity and friction agree at 8.229825e-6 m/s and 4.180923.
  Rust versus Forest suction is 0.11104744 versus 0.11104721 m and
  target depth is 0.027567483 versus 0.027566187 m. Refit on those
  histories gives 40.31226 versus 40.319525 mm applied, 2.794588
  versus 2.798076 mm runoff and 6.025145 versus 6.033 kg/m sediment.
  On day 150 the targets already differ by about 2e-9 m. This shifts
  cutoff from 2189.35376 to 2189.3535 s and changes the second fit.
  The remaining history differences exceed output rounding on some
  dates. They are not evidence of a new Forest defect.

### Reproduce

For the historical CSV use Rust `a69292f`. For current sources see the
[precision replay](#replay-the-precision-checks). From the Rust root,
point FOREST at a checkout containing the merge.
Keep both diagnostic builds and outputs in scratch directories.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 554772c1b src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j8 wepp && make -j8 wepp_hill && make prepare_watershed_includes)
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/furrow_parity.py" "$work/clean" "$work/src/wepp_hill"
diff "$p/furrow_parity.csv" "$work/clean/furrow_parity.csv"
target/release/wepp-forest-rs run "$work/clean/furrow-both/rust/runs/p2.run" --trace 1 186 > "$work/daily.csv"
```

[Matched observations](furrow_matched.csv) use the production Rust
solver with the same field and target as Forest. The two-pass trace
uses the original planning duration of 3,600 s. On all 17 applications
the single-precision supply depth, runoff and peak agree exactly.
All 15 positive runoff durations also match. The solver checks
infiltration against supply less tailwater on full advances. Partial
advances use whole-field depth in WAT and wetted length in INFVLM.

```bash
patch -d "$work" -p1 < "$p/furrow-hydraulics.diff"
(cd "$work/src" && make -j8 wepp_hill && make prepare_watershed_includes)
python3 -B "$p/furrow.py" "$work/observed" "$work/src/wepp_hill"
for c in furrow-fixed furrow-depletion furrow-both; do
    diff -qr "$work/clean/$c/forest/output" "$work/observed/$c/output"
done
rustc -O --edition 2024 "$p/furrow_matched.rs" -o "$work/matched"
"$work/matched" "$work/observed" > "$work/matched.csv"
diff "$p/furrow_matched.csv" "$work/matched.csv"
```

The workspace passed 314 tests with three ignored. The ten sprinkler
replays reproduce the previous CSV byte for byte. Manual replay of all
1,674 controls completed 1,658 and 11,866,473 OFE-days. Only the three
furrow controls changed completion or row count. Clippy still rejects
three legacy numerical constants in annual.rs and perennial.rs, also
reproduced at the Rust parent `5a52f58`.

## Furrow root-zone precision

Rust `7699d0890c7c747f6267566888a373bb16f84feb` follows Forest
`554772c1b8fd93204de23b7685a46e819b70e35c` (merged at
`15c1cba39bcee462cdfa983a8ab5143357ddf293`). The Rust parent
`a69292f3e639751b2a3f18e84536eee3c8a5c6aa` has the same executable
sources as the [original comparison](furrow_parity.csv). Keep that CSV
for the parent. The [new comparisons](furrow_precision.csv) use the
same decks, sidecars, units, date keys and output precision described
above. All traces start on day 1 of year 1, OFE 1.

### First application

Before day 150 irrigation on P2 depletion and combined, both models
had 0.309452534 m of roots and 0.0488935038 m of root-zone capacity.
Rust counted 0.0121341078 m of available water against Forest's
0.0121341068 m. DEPLET requests half the deficit. The resulting
0.0183796976 versus 0.0183796994 m changed the cutoff in the second
hydraulic fit and yielded 1.5094581 versus 1.509154 mm runoff.
The corrected histories agree at 0.0183796994 m and 1.509154 mm.

The following checks isolate arithmetic in production routines. The
intermediate traces successively matched soil, uptake and forcing.
Each comparison below uses the same inputs at the specified step.

* Day 1, hour 1, layer 5 has FC 0.0317999981 and UL 0.0765260980 m.
  The old HK was 6.96151543 against 6.96151495. The comparator's
  portable math evaluates log10 and powers in double precision and
  rounds each result to REAL. For winter redistribution, SAXPAR uses
  squared terms and differences of logarithms. For sand 0.142, clay
  0.14 and organic fraction 0.025, field capacity changed from
  0.28805447 to 0.28805444 and porosity from 0.39190543 to 0.39190537.
  SAXFUN uses the fitted A and B for unsaturated potential.
* Day 144, latitude 0.816814184 radians. SUNMAP returned 955.89563
  versus 955.89575 langleys. Reference evapotranspiration was
  3.14003325 versus 3.14003348 mm/day. The port now uses Forest's
  deterministic sine and cosine for horizontal radiation and passes
  langleys directly to EVAPPM. Vapor pressure, atmospheric pressure,
  the evaporating layer and stress calculations retain REAL operation
  order. GROW uses the same sine kernel for annual root depth.
* Day 147, [bounded SWU call](swu_matched.for). Starting with demand
  0.00261317287 m, roots 0.286784887 m and tolerance 0.25, layer 2
  closed at 0.00285539124 versus 0.00285539101 m. SWU multiplies
  unmet demand by available water before dividing by the threshold.
  Corrected uptake is 0.00261317333 m. The test checks each closing
  stock and that the water removed equals uptake within 2e-9 m.
* In the overlap variant the day 193 irrigation target and supply
  agreed. Hour 6 entered with 0.00912496261 m in layer 1 and
  0.00160247355 m of incoming water. Computing half the input gave
  0.00992619898 m. Forest multiplies by 0.1 m then divides by 0.2 m,
  giving 0.00992619991 m before PURK. This changed the day 203 target
  from 0.0363804847 to 0.0363804772 m and resolved a 0.001225 mm
  runoff difference in the intermediate replay. This check covers
  the two 0.1 m surface layers used here.

### Full histories after correction

| Schedule | Rust / Forest annual runoff mm | Largest daily gap mm (day) | Rust / Forest sediment kg/m |
| --- | ---: | ---: | ---: |
| Fixed | 6.93804855 / 6.9380496 | 0.0000010 (349) | 0 / 0 |
| Depletion | 26.3330747 / 26.3330762 | 0.0000013 (349) | 44.760878 / 44.762 |
| Combined | 22.5546044 / 22.5546046 | 0.0000016 (349) | 36.567021 / 36.567 |
| Overlap | 23.08895674 / 23.0889588 | 0.0000020 (349) | 36.766058 / 36.765 |

For all 17 archived applications the full-history Rust traces match
the [matched-input results](furrow_matched.csv) at REAL precision for
conductivity, suction, moisture deficit, friction, target, applied
depth, runoff and peak. The observed replay also agrees on all seven
depletion targets in the overlap variant. The remaining largest runoff
gaps are on snowmelt days. Daily sediment differences are at most
0.000426 kg/m across these six histories. The Rust water residuals
on the five furrow cases stay below 0.000273 mm/day and 0.00328 mm
in absolute annual total. All pass exports round-trip.

This agreement does not extend to every internal stock. For example,
the corrected day 144 layer 2 stock entering SWU is 0.0090139918 m
versus 0.00901399273 m. All [ten sprinkler comparisons](sprinkler_precision.csv)
have daily runoff gaps at most 0.000002 mm. In the [eight frost
comparisons](frost_precision.csv) the original P2 annual runoff is
9.6913483 versus 9.6913496 mm. The separate 1.80 m initial frost
variant still diverges on day 24 (664.8194 versus 664.70 mm storage)
and reaches a 3.2517 mm gap on day 94. No new Forest defect was
established.

### Replay the precision checks

Use Rust `4ff6a0b` for these historical tables. Start with a fresh
scratch directory and the same Forest checkout as above. The native
observation patch only adds writes to the scratch build.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 554772c1b src fpm-src | tar -xC "$work"
s="$work/src"
(cd "$s" && make clean && make -j8 wepp && make -j8 wepp_hill && make prepare_watershed_includes)
cargo test --workspace --locked
cargo build --release --locked
gfortran -O2 -fno-align-commons -mcmodel=medium -no-pie -I"$s" \
  "$p/swu_matched.for" "$s/swu.for" "$s/portable_math.o" \
  "$s/deterministic_trig_hill.o" -Wl,--wrap=expf -o "$work/swu"
"$work/swu"
python3 -B "$p/furrow_parity.py" "$work/clean" "$s/wepp_hill"
diff "$p/furrow_precision.csv" "$work/clean/furrow_parity.csv"
python3 -B "$p/furrow_stocks.py" "$work/clean"
for case in sprinkler frost; do
    python3 -B "$p/$case.py" "$work/$case" "$s/wepp_hill"
    diff "$p/${case}_precision.csv" "$work/$case/$case.csv"
done
patch -d "$work" -p1 < "$p/furrow-stocks.diff"
(cd "$s" && make -j8 wepp_hill && make prepare_watershed_includes)
python3 -B "$p/furrow_parity.py" "$work/observed" "$s/wepp_hill"
python3 -B "$p/furrow_stocks.py" "$work/observed" --observed
for c in control furrow-fixed furrow-depletion furrow-both low overlap; do
    diff -qr "$work/clean/$c/forest/output" "$work/observed/$c/forest/output"
done
```

In the Forest logs ROOT and ZONE precede DEPLET, DEF ends with the
target, PL brackets SWU and LY encodes hour × 100 + layer before PURK.
All six observed output directories matched their clean originals.
The locked workspace passed 319 tests with three ignored. Clippy
completed with warnings after giving GROW's literal 1.5708 a named
constant. The 1,674 manual diagnostic replays retained every prior
exit status and row count, with 1,658 completions and 11,866,473
completed OFE-days.

## Frozen redistribution and surface thaw

### Full-depth P2

The 1.80 m sensitivity case exposed an earlier difference than the day
24 evaporation change. At OFE 1, year 1, day 13, hour 1 both models
finished PURK with 0.02904388495 and 0.02214604057 m liquid in layers
1 and 2. Layer 2 had 0.0426841751 m capacity and 0.02124173194 m ice.
Daily FIN was zero. Forest WATBAL_HOURLY left the two stocks alone.
Rust `4ff6a0b` always subtracted ice from the subsurface limit and moved
0.0007035974 m up, leaving 0.0297474824 and 0.0214424431 m. By the
start of day 14, layer 1 liquid was 0.0285147056 versus 0.0177127682 m
despite matching ice of 0.0029495009 m. At day 24 hour 1 the surface
temperatures differed at -14.9981318 versus -15.0691652 °C and heat
fluxes at -129.633743 versus -125.087814 W/m².

Rust `d824459fafdfde25074082620625086f0fb8fbba` now uses daily FIN
in hourly redistribution, including the channel caller. Subsurface
return uses ice-adjusted capacity only above 1e-6 m daily input.
The surface always uses ice-adjusted capacity. Clamping the remaining
capacity at zero and moving only the excess protects both liquid
nonnegativity and the column inventory. At the lower boundary PERC
uses the current arithmetic mean conductivity from FRSOIL even with
an explicit bed thickness. PURK clears residuals below 1e-10 m hourly.
The paired layer test covers dry and wet FIN and overfilled ice.
The bottom test uses the P2 day 14 frozen conductivity and a trace stock.
See the [eight histories after redistribution](frost_redistribution.csv)
against Forest `15c1cba39bcee462cdfa983a8ab5143357ddf293`.

### Warm P2

With day 1 maximum and minimum of 10 and 4 °C in the V7778 hourly
frost-thaw deck, the parent Forest MLTTP skipped the first ice. At
OFE 1, year 1, day 1, hour 1 it melted 0.052388 mm from cell 2 and
increased the concentration of a fully frozen cell. Its zero liquid
volume meant that the column lost the melt. The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/7d912a70322d9b48a1f306ed76ef6a801c1440b9/docs/work-packages/20261213_frozen_receiver/package.md) contains the warm deck,
bounded production call, independent heat calculation, observer and
annual parent comparison.

Rust traced the active front from the fine cells on the daily path.
It already retained day 1 storage at 645.87787 mm. Its heat-path helper
still selected cell 2 when directly given the nominal 20 mm thaw.
The focused test failed at that lookup before the change.
Rust `91a3a564532679eb0c86a70073753970364dac86` looks for shallower ice
and uses the half-cell path at a completely frozen surface. It preserves
Forest's separate single-precision products for released and remaining
ice, including when a partial pulse cannot move the front. A partial
melt consumes the available energy. The five matched cases cover 0, 20
and 50 mm nominal thaw and two genuinely open cells. The first warm
pulse leaves 0.0038613428 m ice and 0.00005997059 m ponded. The test
requires closure within 1e-9 m.

### Exactly one millimetre

The [threshold probe](thaw_threshold.for) applies 33,801.5 J/m² to
a 10 mm frozen cell containing 1.009 mm ice. At both Forest revisions,
MLTTP and MLTBTM leave 10 mm frozen thickness, retain 0.9081 mm ice
and route 0.1009 mm to the corresponding boundary store. The partial
melt branch changes geometry only for a retreat **greater** than 1 mm.
At equality Rust `91a3a56` instead left 9 mm frozen thickness.
Rust `a17804ab76cd12f833aa5ef661ec93848a4b83f6` corrects the shared
geometry update and checks both directions at 33,800.5, 33,801.5 and
33,802.5 J/m². Complete melts still clear thin cells. This correction
left the tables for all 24 annual histories unchanged.

### Corrected comparisons

Forest `97d5300aae6cf0df443161acc129b079e3dfb8ff` and Rust `a17804a`
ran every preceding day. The source and regression are on Forest default
`wepp_260430_negmeltfix_comparator` at verified merge
`7d912a70322d9b48a1f306ed76ef6a801c1440b9`. The tables pair OFE, simulation year and
Julian day. Forest WAT reports stocks and lateral flow to 0.01 mm and
runoff and deep percolation to seven significant digits. Sums of daily
stocks are mm-days. Water flux totals are mm.

- In the [eight frost cases](frost_receiver.csv), the largest daily
  soil water gap is 0.00568 mm. Full-depth storage on days 24 and 94
  is now 664.7035 versus 664.70 and 590.3978 versus 590.40 mm.
  Warm day 1 storage is 645.87787 versus 645.88 mm. The largest runoff
  difference is on warm day 8 at 2.6860306 versus 2.686070 mm. The
  warm annual totals are 9.6219321 versus 9.6219725 mm.
- All 17 applications in the three [steady furrow schedules](furrow_receiver.csv)
  match the REAL traces. Across the six furrow histories and
  [ten sprinkler histories](sprinkler_receiver.csv), daily runoff
  differs by at most 0.000002 mm.
- The locked workspace passed 322 tests with three ignored. Formatting
  and release build passed. Clippy completed with warnings. All 1,674
  manual diagnostic replays retained their exit status and row count.
  The 1,658 completed histories cover 11,866,473 OFE-days.

### Reproduce the corrected comparisons

Use a Forest checkout containing the source revision below and run
from the Rust root. To regenerate the intermediate table, repeat the
frost comparison at Rust `d824459` with Forest `15c1cba39` and compare
to `frost_redistribution.csv`.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 97d5300aae6cf0df443161acc129b079e3dfb8ff src fpm-src | tar -xC "$work"
s="$work/src"
(cd "$s" && make clean && make -j8 wepp && make -j8 wepp_hill && make prepare_watershed_includes)
gfortran -O2 -std=legacy -fcheck=all -finit-local-zero \
    -ffpe-trap=invalid,zero,overflow -fno-align-commons -mcmodel=medium -no-pie \
    -I"$s" "$p/thaw_threshold.for" "$s/mlttp.for" "$s/mltbtm.for" \
    "$s/locate.for" "$s/wepp_observe.for" -o "$work/threshold"
"$work/threshold"
cargo test --locked --lib partial_thaw_moves_the_front_only_above_one_millimetre
cargo test --locked --lib warm_start_thaws_the_first_ice_and_keeps_the_melt
cargo test --workspace --locked
cargo build --release --locked
for case in frost sprinkler; do
    python3 -B "$p/$case.py" "$work/$case" "$s/wepp_hill"
    diff "$p/${case}_receiver.csv" "$work/$case/$case.csv"
done
python3 -B "$p/furrow_parity.py" "$work/furrow" "$s/wepp_hill"
python3 -B "$p/furrow_stocks.py" "$work/furrow"
diff "$p/furrow_receiver.csv" "$work/furrow/furrow_parity.csv"
```

## Ridge tillage

Rust `b5141fc` follows Forest INPUT and SOIL. Any implement with height
at least 0.10 m and spacing strictly between 0.6 and 1.4 m flags its
entire sequence. During consolidation the decayed ridge stays at least
0.10 m high. The initial height and random roughness keep their separate
histories. Tests cover the three thresholds, rainfall, later implements
and a change of sequence. The P2 day 91 Forest Ki adjustment is 0.25
versus 0.21 for the barley control. Both Rust decks complete, with
annual runoff of 6.9357136 versus 6.9357134 mm in Forest. The largest
gap is 0.0000005 mm on day 347. A matching runoff sum alone cannot
verify ridge geometry. Direct Rust tests check the height floor.

## Inactive contours in Forest

Stop 13 uses [tilled fallow P2](../../../diagnostics/hillslopes/management/release_audit/contour-dated/p2.run),
management 2016.3, measured V7778 with Ks adjustment, hourly balance
and the archived sidecars. The single 135.9 m OFE has 20 m rows
scheduled for Julian days 60 through 180 inclusive. Source revisions
are Forest `7d912a70322d9b48a1f306ed76ef6a801c1440b9` and Rust
`a4cd843749dda23afa138d3b7bdead39f5f788c6`. Rust accepts the six-field
record and checks activation before routing. Legacy rows stay active
throughout the year. The workspace passed 326 tests with three ignored.

**Invariant.** Changing a future contour's grade cannot change water
leaving the field before the first active day. The first unequal native
WAT row is OFE 1, year 1, day 8. Days 1–7 match. All three calls enter
RDAT with 0.00791123882 m runoff, 135.899994 m effective length,
0.0945750028 field grade, 10.4256134 friction and CONTRS zero.

| Change from archived input | CONSEQ | RDAT length (m) | RDAT alpha | Forest Q (mm) | Rust Q (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| None, grade 0.005 | 1 | 20 | 0.193975687 | 7.252671 | 7.6640673 |
| Grade alone to 0.020 | 1 | 20 | 0.387951374 | 7.496367 | 7.6640673 |
| Unassign the row | 0 | 135.899994 | 0.843626976 | 7.664068 | — |

CONTIN (lines 787–805) clears CONTRS before the start. IRS (319–334,
414) selects ordinary field routing, but RDAT (99–110) selects the
grade and length using CONSEQ, the configured scenario. The 0.243696 mm
native difference comes from changing an inactive row. The independent
field control agrees with Rust at WAT precision. At that revision Rust rejected
a zero reference with a nonempty contour registry, so this last control
ran only in Forest. The [correction](#corrected-contour-window) adds
the missing Rust control.

[Paired histories](management.csv) cover one full year from initialization.
The script matches OFE, year and Julian day. Q is daily runoff in mm,
Forest prints seven significant digits, and totals sum those daily rows.
The dated pair totals 36.0825463 versus 33.8665861 mm. Maximum daily
gap is 0.4113963 mm on day 8. The undated contour pair totals 36.42477089
versus 36.4246644 mm, with a maximum gap of 0.000067 mm on day 22.

### Reproduce the inactive-row failure

For this historical check use Rust `e067374` and set FOREST to the
native checkout. The script stages fresh copies,
writes the comparisons, then exits 1 on the affected revision with
`forest inactive row changes day 8 runoff from 7.252671 to 7.496367 mm`.
The second invocation adds diagnostic writes in scratch. The observed
and clean output directories matched on the three day 8 controls.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 7d912a70322d9b48a1f306ed76ef6a801c1440b9 src fpm-src | tar -xC "$work"
s="$work/src"
(cd "$s" && make clean && make -j8 wepp && make -j8 wepp_hill && make prepare_watershed_includes)
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/contour_dates.py" "$work/clean" "$s/wepp_hill"
diff "$p/management.csv" "$work/clean/management.csv"
patch -d "$work" -p1 < "$p/contour-observe.diff"
(cd "$s" && make -j8 wepp_hill && make prepare_watershed_includes)
python3 -B "$p/contour_dates.py" "$work/observed" "$s/wepp_hill"
for variant in dated grade unassigned; do
    grep -E 'IRS_CALL|RDATA' "$work/observed/$variant/forest/log" | head -2
    diff -qr "$work/clean/$variant/forest/output" "$work/observed/$variant/forest/output"
done
```

## Corrected contour window

Forest source `aa41d0a540dde7e2bd8b034ed51035826598adeb` selects both
water and sediment geometry using today's CONTRS flag. It restores
the field spacing before SOIL on inactive days. The [native package](https://github.com/wepp-in-the-woods/wepp-forest/blob/1a28abe565dc89e2d34312c1f5179f657da9010d/docs/work-packages/20261213_contour_window/package.md)
includes the day 8 RDAT probe, parent failure and corrected histories.
The bounded call now uses length 135.9 m and alpha 0.843626976 outside
the window even with a configured 20 m row.

Rust `4d99210d35ab004bdbff0d1a201c00be9081fe7e` retains the daily
inclusive date filter in `continuous/mod.rs`. The active row supplies
the event surface and the same option travels with that day's erosion
inputs. Each day starts with field spacing. No previous row mutates
that spacing. The missing case was an unassigned row with a nonempty
registry. Forest INFILE reads the yearly reference from 0 through
NCNT. Rust compatibility mode now accepts zero for this optional
reference, as it does for tillage and drains. Strict mode is unchanged.
The regression checks the sentinel, valid index and out-of-range index.

On [the six archived and modified controls](management_fixed.csv),
both inactive grades and the unassigned row give 7.6640673 versus
7.664068 mm on day 8. All three annual totals are 36.0825463 versus
36.0824351 mm. The largest daily gap is 0.000069 mm on day 22.
The all-year dated schedule matches legacy 98.4 within each model.
The first and last active days include the storm, and the field controls
immediately before and after exclude it.

[Fourteen annual comparisons](contour_window.csv) use OFE 1, year 1,
Julian days 1–365, starting from initialization for every case. WAT
reports Q in mm at seven significant digits and storage to 0.01 mm.
Storage sums are mm-days. Event delivery from EBE includes side export
at 0.1 kg/m resolution. No event record counts as zero reported export.
A held contour can export sediment to the side with zero ELEMENT toe load.

- For the two added 100 mm storms before activation, Rust and Forest
  both reproduce their respective unassigned field histories. Day 2
  delivery is 843.24491 versus 843.2 kg/m. With rows active only on
  day 1, day 2 gives 817.69814 versus 817.7 kg/m. These controls retain
  the different water histories of the preceding storm.
- **Active-row delivery differed at that revision.** On the same storms under
  legacy contours, day 1 delivery is 144.45054 versus 100.2 kg/m,
  day 2 is 188.09989 versus 126.8 kg/m and annual totals are 332.55268
  versus 227.0 kg/m. This difference also occurs with the pre-fix
  Forest geometry. With 0.75 m spacing Rust uses the row in its initial
  friction calculation. Forest sets RSPACE in XINFLO after routing.
  Day 1 runoff is 56.24777 versus 56.14246 mm in this variant.
  Keep the active-row investigation separate from the date switch.

The locked workspace passed 327 tests with three ignored. Formatting
passed and Clippy completed with warnings. All 25 agricultural rotations,
dated harvest checks and the field export checks passed. The manual
archive sweep completed 1,660 of 1,674 decks and 11,867,203 OFE-days.
Only ridge and dated contour changed exit or row count from the previous
sweep. Both now complete all 365 days.

### Reproduce the new results

For this historical check use Forest `1a28abe56` and Rust `8ad013c`.
Run the native work package through
`replay.py` and keep its scratch directory as `work`. From the Rust root
run the following commands. The second replay copies inputs from each
completed Forest case into a fresh directory and pairs the outputs.

```bash
p=docs/work-packages/20261213_hillslope_support
ag=docs/work-packages/20261211_agricultural_management
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/contour_dates.py" "$work/controls" "$work/fixed/src/wepp_hill"
diff "$p/management_fixed.csv" "$work/controls/management.csv"
python3 -B "$p/contour_window.py" "$work/results" "$work/rust"
diff "$p/contour_window.csv" "$work/rust/window.csv"
python3 -B "$ag/replay.py" "$work/ag" --check-harvest
python3 -B "$ag/check_contour.py" "$work/ag"
```

## Active contour deposition in Forest

**Historical failure, [resolved below](#corrected-active-contour-deposition).** First failure at OFE 1, year 1, Julian day 1 of
`storm-legacy` on Forest `1a28abe565dc89e2d34312c1f5179f657da9010d` and
Rust `8ad013cb0beb710079a04a03fd6e6d74718082cf`. The legacy P2 deck uses
the same V7778 hourly setup and four sidecars as the dated case. A 100 mm
storm falls on a 20 m row at grade 0.005 with 1 m spacing and a 0.30 m
ridge. Only field length changes between the three histories.

**Invariant.** Replicating independent held rows under identical forcing
and entering conditions preserves the sediment yield per unit area.
SLOSS scales the row export by contributing area once (lines 202–203).
The number of rows cannot also change deposition within a row.

All three native calls have 0.0561424568 m runoff, 1,354.95740 s duration,
zero inflow, shear 1.51929784 Pa, transport capacity 0.0647758991 kg/(m s),
interrill delivery ratio 0.787670791 and theta 3.15091443. Only the
discharge gradient and its downstream consequences differ in this check.

| Field m | PKRO m/s | Phi | Forest kg/m² | Forest EBE kg/m | Rust kg/m |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 0.0000414348506 | 2.49897671 | 1.06291711 | 21.3 | 21.25836 |
| 40 | 0.0000207174253 | 4.99795341 | 0.894323349 | 35.8 | 42.51672 |
| 135.9 | 0.00000609784411 | 16.9805470 | 0.737008929 | 100.2 | 144.45054 |

XINFLO (238–239) sets QOUT to QSHEAR, the discharge of one row
(0.000828696997 m³/s). With 1 m spacing this is numerically the
unit-width discharge. PARAM (603, 615) divides by SLPLEN, the field
length, then evaluates phi = 0.5 × 0.000207089455 m/s / PKRO.
The 20 m row gives the same gradient as peak excess, 0.0000414348506 m/s.
Dividing by 135.9 m inflates phi by 6.795. Rust supplies the row length
to the continuity calculation in `src/continuous/erosion.rs` and obtains
phi 2.49897035 for all three lengths. Keep that behavior.

[Full annual comparisons](active_contour.csv) use the units and precision
above. The largest delivery gap on the archived length is 61.29989 kg/m
on day 2. The day 1 invariant isolates the defect before lateral drainage
can change the next storm's entering stocks. Internal values come from
scratch writes at PARAM exit and after SLOSS computes AVSOLS.

To reproduce from the Rust root, keep `work` from the native replay above.
The following commands display the day 1 and 2 EBE rows used to compute
the paired annual sediment totals.

```bash
mkdir -p "$work/lengths/fixed"
for length in 20 40 135.9; do
    dir="$work/lengths/fixed/$length"
    mkdir -p "$dir/output"
    cp -r "$work/results/fixed/storm-legacy/runs" "$dir/"
    sed -i "4s/135.9/$length/" "$dir/runs/p2.slp"
    (cd "$dir/runs" && "$work/fixed/src/wepp_hill" <p2.run >../log)
    sed -n '4,5p' "$dir/output/H2.ebe.dat"
done
```

## Corrected active contour deposition

Forest [merge fc27eb682](https://github.com/wepp-in-the-woods/wepp-forest/blob/fc27eb68260d8eb05311de31518c0626b8a1a9f3/docs/work-packages/20261213_contour_deposition/package.md)
uses discharge per unit width for the gradient in PARAM and ENRICH.
QSHEAR retains whole-row discharge. Both the bulk and particle-specific
settling equations use the active row length. The seven native controls
include changes to field length, spacing, row length and activation.
The parent failed five of them.

Rust `85b6adc57231134acaacb84e96a009b94abab792` preserves the existing
strip area scaling. The openWEPP continuity kernel now uses CNTLEN
explicitly for the gradient supplied to both settling calculations.
The prior caller already supplied the row length as both lengths. The
focused regression keeps the actual field and row lengths separate,
matching the Forest probe's seven inputs. At the same 0.0000414348506 m/s
peak and 0.000207089455 m/s effective fall speed, both models give
phi 2.498977 to seven significant digits.

### Spacing before and after runoff

On the first storm the original Rust driver changed spacing too early.
Forest SOIL and CONRUN use the entering spacing for slope adjustment
and friction. XINFLO then installs the active spacing for shear and
sediment delivery. Rust now carries that spacing into subsequent
storms. A dry day does not install a new spacing. Leaving the active
window restores field spacing. The original 1 m field and row spacing
masked this difference.

[Before](deposition_before.csv) uses Rust `2046702` and [after](deposition_fixed.csv)
uses `85b6adc`, both against corrected Forest. All cases start from
initialization. The table uses the 135.9 m field, OFE 1, year 1.
Q is day 1 runoff in mm. Delivery is day 2 EBE side export in kg/m.

| Spacing m | Rust Q before | Rust Q after | Forest Q | Rust delivery before | Rust delivery after | Forest delivery |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.75 | 56.24777 | 56.142456 | 56.14246 | 192.19195 | 192.47694 | 192.5 |
| 1 | 56.142456 | 56.142456 | 56.14246 | 188.09989 | 188.09989 | 188.1 |
| 1.5 | 56.04077 | 56.142456 | 56.14246 | 181.93900 | 181.66522 | 181.7 |

Annual delivery at 1 m is 332.55268 versus 332.6 kg/m. Across the
12 active-row comparisons and [14 dated controls](contour_window_fixed.csv),
the largest daily delivery gap is 0.0494601 kg/m on day 1 of the original
storm case, within half a printed EBE increment. The largest daily
runoff gap is 0.000069 mm on day 22 of the dated case. The CSVs retain
the OFE, year, Julian day, both values and totals at the units and
resolution described [above](#corrected-contour-window). On the 0.75 m
one-day schedule both models restore field behavior for day 2.

The locked workspace passed 329 tests with three ignored. Formatting
passed and Clippy finished with warnings. All 25 agricultural rotations,
harvest checks and field export checks passed. The six management
comparisons reproduced `management_fixed.csv` exactly.

### Reproduce the corrected comparisons

Run the merged Forest work package through the paired annual replay.
Keep its absolute scratch path in `work` and set `FOREST` to that checkout.
Run from the Rust root. For the 14 dated cases call the previous native
generator directly. Its original two-build test assumes legacy storm
sediment stayed unchanged at the earlier date-only correction.

```bash
p=docs/work-packages/20261213_hillslope_support
ag=docs/work-packages/20261211_agricultural_management
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/contour_window.py" "$work/results" "$work/rust" --deposition
diff "$p/deposition_fixed.csv" "$work/rust/window.csv"
python3 -B - "$FOREST/docs/work-packages/20261213_contour_window" "$work" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import replay
w = Path(sys.argv[2])
for case in replay.CASES:
    replay.run(w/"fixed/src/wepp_hill", w/"windows/fixed", case)
PY
python3 -B "$p/contour_window.py" "$work/windows" "$work/rust-dates"
diff "$p/contour_window_fixed.csv" "$work/rust-dates/window.csv"
python3 -B "$p/contour_dates.py" "$work/six" "$work/fixed/src/wepp_hill"
diff "$p/management_fixed.csv" "$work/six/management.csv"
python3 -B "$ag/replay.py" "$work/ag" --check-harvest
python3 -B "$ag/check_contour.py" "$work/ag"
```

## P2 optimum yield

Rust `e65907616917ca21ee4e9e87ce87585e7b2ae960` rejected
[stop 23](../../../diagnostics/hillslopes/management/release_audit/yield/p2.run)
before day 1 with “unsupported crop growth or management schedule”.
The single OFE uses station 454338, soil 68497, V7778, KSFLAG 1,
hourly balance, four archived sidecars and no chemistry. All comparisons
below use Forest `fc27eb68260d8eb05311de31518c0626b8a1a9f3`.

Rust `333ef6301bb9312f4a9fb348c2eedfd13daf5bba` calibrates biomass
conversion from monthly weather and potential production, preserving the
input coefficient for subsequent years. It follows TILAGE phase order
within each year, sharing the first heat requirement and the last
calibration per plant type. The [seven native cases](yield_probe.for)
exercise YLDOPT, GROWOP, XMONTH and GDMAX. At the barley target of
0.300 kg/m² the coefficient falls from 35 to 8.631546. Doubling the
target doubles that coefficient at fixed potential. Daily growth still
depends on weather and stress. The zero-target control harvests
0.7687899 kg/m² in Rust and 0.769 in Forest.

### Dry profile initialization

Changing only initial saturation from 0.75 to 0.05 exposed a Rust error
before planting. Forest SCON lines 510–516 and openWEPP `ce22bcd`
`00_wb11_projection.rs` carry the raised saturation index down the
profile. Rust restricted the update to older soil formats. An upper
layer can raise the index to its wilting fraction. A deeper layer with
a smaller fraction then has positive available water even if the
original input was below both fractions.

In cell 3, SCON uses 0.183611959 and gives 0.000010760129 m against
zero in Rust. Cell 5 raises the index to 0.195529923. In a scratch
build print the layer index, SAT and ST immediately after the SCON
threshold to recover the ten stocks in
`dry_profile_carries_the_saturation_floor_downward`. The regression
failed at cell 3 before the fix and checks both balance modes.
Rust `a60efc77a46b8570b8f6d76ac00b2551b2fec079` carries the floor
for every version and zeros ST below 1e-10 m.

| Dry P2, OFE 1, year 1 | Rust 333ef63 | Rust a60efc7 | Forest |
| --- | ---: | ---: | ---: |
| Day 1 total soil water (mm) | 159.51001 | 165.96799 | 165.97 |
| Day 227 grain (kg/m²) | 0.044349845 | 0.046574406 | 0.047 |
| Annual runoff (mm) | 12.2922232 | 9.8421366 | 9.8420928 |

The largest daily runoff difference fell from 2.4195766 mm on day 359
(Forest zero) to 0.0000508 mm on day 356. The largest remaining storage
difference is 0.0106 mm on day 59.

### Nine complete seasons

[Daily maxima and sums](yield_daily.csv) and [harvest events](yield_harvest.csv)
use Rust `a60efc7`. The driver replays each history from day 1 through
365 and pairs by OFE, year and Julian day. Forest WAT reports Q in
scientific notation with seven decimals and total soil water to
0.01 mm. Summed stocks are mm-days. EBE delivery is kg/m to 0.1,
with zero assigned on days without events. Rust prints round-trip decimals.
All eleven harvests including three alfalfa cuts agree within half
of Forest's 0.001 kg/m² reporting increment.

* Unmodified barley, day 227, yields 0.063851394 versus 0.064 kg/m².
  Annual runoff is 9.5678809 versus 9.567882 mm. The largest daily
  difference is 0.0000006 mm on day 349.
* The 100 mm storm on day 150 delivers 477.897737 versus 477.9 kg/m.
  Other cases cover zero and doubled targets, calculated heat units,
  the dry profile, a fixed sprinkler, winter wheat and perennial alfalfa.
  The last two substitute management from the agricultural archive.

The locked workspace passed 332 tests with three ignored. Formatting
passed and Clippy completed with warnings. The 25 agricultural rotations,
harvest and contour checks passed. Manually staging all 1,674 inputs
with inventory chemistry completed 1,661 decks and 11,867,568 OFE-days.
Only stop 23 changed status or row count from `4d99210`. The daily
stdout digests matched across `333ef63` and `a60efc7` for every
unmodified input. The dry variant is a separate stress test.

### Reproduce P2

From the Rust root in Bash, set `FOREST` to a Forest checkout containing
the merge. Use a fresh absolute scratch directory. Keep it for P181.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
git -C "$FOREST" archive fc27eb68260d8eb05311de31518c0626b8a1a9f3 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
gfortran -O2 -std=legacy -fno-align-commons -fcheck=all -ffpe-trap=invalid,zero,overflow \
  -I "$work/src" "$p/yield_probe.for" "$work"/src/{yldopt,growop,gdmax,xmonth}.for -o "$work/probe"
"$work/probe" | grep CAL
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/optimum_yield.py" "$work/seasons" "$work/src/wepp_hill"
diff "$p/yield_daily.csv" "$work/seasons/daily.csv"
diff "$p/yield_harvest.csv" "$work/seasons/harvest.csv"
```

## P181 coincident planting and harvest

**Confirmed Forest defect at fc27eb682.** Stop 12,
[Hangman hybrid P181](../../../diagnostics/hillslopes/hangman/hybrid/p181.run),
uses 19 OFEs, V9002, KSFLAG 0, hourly balance and no chemistry.
Run the unmodified 2008–2024 history with its sidecars. In year 1,
OFE 2 selects yearly scenario 9, winter wheat type 2, residue option 6.
Both JDPLT and JDHARV are 288. This is the first affected call.

Within PTGRA, the entering shoot mass must equal outgoing shoot mass
plus harvested grain and the increase in standing and flat residue.
There is no other shoot removal in this call. TLIVE and VDMT describe
the same material here. The roots have a separate balance.

| 2008 day 288, OFE 2 | PTGRA entry | Before RESUP | PTGRA exit |
| --- | ---: | ---: | ---: |
| VDMT (kg/m²) | 3.52708340 | 0 | 0 |
| HIA | 0.392837763 | 0 | 0 |
| VDMX (kg/m²) | 3.99896002 | 3.99896002 | 3.99896002 |
| ISENES | 1 | 0 | 0 |
| Standing RMAGT (kg/m²) | 0.00000894665209 | 0.00000894665209 | 0.00000894665209 |
| Flat sum of RMOGT (kg/m²) | 0.285445541 | 0.285445541 | 0.285445541 |

`src/ptgra.for` lines 163–181 clear the old stand on planting before
the harvest call at line 257. `src/resup.for` line 180 then evaluates
HIA × VDMX as zero. Lines 268–271 have zero dry matter to distribute.
Forest prints 0.000 kg/m² grain. **3.52708340 kg/m² disappears.**
Applying the harvest formula to the entering state gives 1.5709425
kg/m² grain and leaves about 1.956141 kg/m² for residue.

Rust `a60efc7` in `continuous/annual.rs` computes grain from the
standing crop before reset and reports 1.5709425 kg/m². In the first
season 14 coincident harvests report zero grain in Forest and positive
grain in Rust. The three other grain harvests agree to output precision.
The largest gap is 1.5709425 kg/m², first on OFE 2. Its one harvest is
the entire OFE 2 total for that season. Rust stops separately after
6,954 OFE-days on OFE 1 at the start of 2009 because a perennial
stand is still alive. A 17-year paired total is unavailable.

### Reproduce the loss

Use the scratch build above. The Rust harvest command exits at the
known transition after writing year 1. The [observer](p181_observer.patch)
only writes to the console in the scratch copy. All seven output files
matched the uninstrumented run byte for byte. The three lines report
year, day, OFE, phase, VDMT, TLIVE, HIA, VDMX, RMAGT, total RMOGT,
ISENES and live root mass.

```bash
bin="$work/src/wepp_hill"
python3 -B "$p/replay.py" "$work/p181" "$bin" "$bin" --only 12
case12="$work/p181/12"
rust="$PWD/target/release/wepp-forest-rs"
(cd "$case12/rust/runs" && "$rust" run p181.run --output harvest) \
  > "$work/grain.csv" 2> "$work/stop" || grep -F 'perennial stand still alive at transition' "$work/stop"
head -2 "$work/grain.csv"
grep -m1 'ANNUAL CROP HARVEST DATE' "$case12/forest/log"
patch -d "$work" -p1 < "$p/p181_observer.patch"
make -C "$work/src" -j8 wepp_hill
python3 -B tools/stage_hillslope.py hangman/hybrid/p181.run "$work/trace"
(cd "$work/trace/runs" && "$bin" < p181.run > ../log)
diff -qr "$case12/forest/output" "$work/trace/output"
grep -m3 P181_ "$work/trace/log"
```

## Corrected P181 harvest

Forest [merge 1203c4075](https://github.com/wepp-in-the-woods/wepp-forest/blob/1203c4075f8abfe948b4e74dffa9f8c7d122973f/docs/work-packages/20261213_coincident_harvest/package.md)
includes the production probe and the original 17-year P181 rotation.
PTGRA harvests the outgoing stand before planting and passes the
original senescence flag to RESUP. Grain cannot exceed remaining
shoots. The old peak and senescence counter clear before the next
growth dispatch. All 144 paired operations now balance to within
0.000001 kg/m². The parent lost mass in 142 of them.

On OFE 2, 2008 day 288, the corrected probe gives 1.57094252 kg/m²
grain, 1.36929858 kg/m² flat residue and 0.58684230 kg/m² standing
residue. Rust already harvests before clearing shoots. The new
regression uses the same inputs for four cases, including depleted
and empty stands. It checks residue after senescence, shallow and
deep dead roots, reset and next-day growth. Forest RESUP records the
shallow band. Rust tracks the deeper balance separately. Pinned
openWEPP `ce22bcd` supplies daily growth and harvest-index arithmetic.
Forest PTGRA and RESUP define management ordering.

### Retaining initial cover

The original annual scenario starts bare. Change only the initial
canopy in OFE2_Default1 from zero to 0.20. This scenario is shared
by several OFEs. Rust `f68a2a1c8fd0cbd68e23a7fec9849a0f78192398`
discarded cover when planting equalled harvest. On OFE 2, day 1,
Rust transpiration was zero versus Forest 0.02 mm and total soil
water was 584.5299 versus 584.85 mm. Day 288 grain remained at
1.5709425 versus 1.689 kg/m². The largest daily soil water gap
was 128.95 mm on OFE 10 day 78 (651.21 versus 780.16).

Rust `3b3440e30a6c31094e2c6d43ce954aa670d21bf0` follows INIT1
and INITGR. Planting before harvest excludes initial annual cover.
Equality permits initial cover and retains the heat calculated from
leaf area. Only strictly later planting raises heat to the emergence
minimum. The low-cover regression returned 0.00 instead of 0.01
before the fix. The 20% control now gives 0.017088156 mm transpiration,
584.8545 mm soil water and 1.6887611 kg/m² grain on those dates.

### First-season checks

The [34 grain events](p181_grain.csv) all match Forest within
0.0005 kg/m². [Daily maxima and totals](p181_metrics.csv) cover
6,954 OFE-days per case. WAT Q is in mm with seven printed decimals
in scientific notation, storage in mm to 0.01 and ELEMENT sediment
in kg/m to 0.001. Absent sediment records count as zero. Rust
uses round-trip decimals. Sums across OFEs are diagnostics, with
summed storage in mm-days. The original case retains a maximum
daily runoff gap of 0.00315983 mm on OFE 8 day 105 and a maximum
storage gap of 0.6709 mm on OFE 5 day 93. Both precede harvest.

For the first-season comparison at Rust `fe008aa`, Forest completes
2008–2024. The original driver checks the separate Rust
stop on OFE 1 at the start of 2009 and compares only the complete
2008 history. The full archive retained all daily stdout digests,
1,661 completed runs and 11,867,568 completed OFE-days. The 20%
control is a manual variant. All 25 agricultural rotations, contour
checks and P2 optimum-yield results passed. Formatting passed,
Clippy completed with warnings, and 334 tests passed with three
ignored.

For this historical comparison use the Rust checkout and driver at
`fe008aa`. Set `FOREST` to the Forest checkout and run from the Rust root
in Bash. The [current replay](#corrected-p181-planting) covers 17 years.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 1203c4075f8abfe948b4e74dffa9f8c7d122973f src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/p181_harvest.py" "$work/cases" "$work/src/wepp_hill"
diff "$p/p181_metrics.csv" "$work/cases/metrics.csv"
diff "$p/p181_grain.csv" "$work/cases/grain.csv"
```

For the original Rust discrepancy use the same script with a fresh
directory and `--rust` pointing to the release executable from
`f68a2a1`. Keep the corrected Forest binary fixed.

## P181 planting without harvest

**Confirmed in Forest `1203c4075f8abfe948b4e74dffa9f8c7d122973f`.**
Use [the original P181 deck](../../../diagnostics/hillslopes/hangman/hybrid/p181.run)
with all seven sidecars, V9002, KSFLAG 0, hourly balance, no chemistry,
19 OFEs and the entire 2008–2024 climate history.

### Perennial transition and subsequent regrowth

Rust `fe008aa2846edcc7ce267566e20272d77c598cac` stops after 6,954
OFE-days. The first OFE changes from poor grass (scenario 1, no stop
date) to winter wheat (scenario 2) at the start of 2009. Both models
show 0.06544934 kg/m² live shoots, 0.60 canopy cover and 0.40 m
root depth on the last day of 2008. Forest carries 0.20 kg/m² roots,
3,467.08911 degree days, peak biomass 0.06544934 kg/m² and harvest
index 0.407675 into PTGRA. The first wheat day sheds 0.000551641 kg/m²
to flat residue. A calendar boundary alone does not terminate the stand.
The [corrected transition](#corrected-p181-planting) preserves this stand.

The **first planting-only loss** occurs on OFE 1 in 2010, day 115.
Winter wheat was harvested and replanted on 2009 day 288, then grew
through autumn. The shoots and roots entering 2010 survive until
spring planting. Year 3 selects scenario 3, spring wheat type 4.
The day 115 drill (operation 4, depth 0.038 m) disturbs residue before
PTGRA. The harvest is scheduled for day 227. There is no silage,
herbicide, burn or crop export on day 115.

| Stock in kg/m² inside PTGRA | Entry after tillage | Exit |
| --- | ---: | ---: |
| Live shoots (VDMT) | 0.00237705396 | 0 |
| Live roots (RTMASS, all in RTM15) | 0.000475410779 | 0 |
| Standing residue | 0.000353653508 | 0.000353653508 |
| Flat residue | 0.0104708700 | 0.0104708700 |
| Buried residue | 0.0357510783 | 0.0357510783 |
| Dead roots | 0.272372216 | 0.272372216 |

In `src/ptgra.for`, lines 177–194 clear VDMT and TLIVE. Lines
296–313 clear root depth, RTMASS and the three root bands. No
corresponding transfer or export occurs. TLIVE repeats VDMT and
RTM15 is part of RTMASS. Count each stock once. The resulting loss
is **0.002852464739 kg/m²**. Killing a stand without export must
return its shoots and roots to the appropriate dead pools. No grain
harvest should be invented. In Rust `3dee92c`, `continuous/annual.rs` also clears
plant and root stocks in its planting-only path. The Rust deck run
does not reach this event.

### Reproduction and scope

The [observer](p181_sowing_observer.patch) prints entry and exit
only on planting dates distinct from harvest. All seven output files
matched the corresponding uninstrumented build byte for byte. The
[balance check](p181_sowing.py) exits 1 on both revisions. The first
loss is identical on the parent of the simultaneous-harvest fix.
Across the 135 calls in each replay, 74 fail and 61 enter empty.
Totals below sum dry matter per unit area across OFE events
without area weighting. Use them only for diagnosis.

| Forest | Largest loss, year / day / OFE | Shoots / roots at maximum (kg/m²) | Summed gaps, shoots / roots |
| --- | --- | --- | --- |
| fc27eb682 | 2015 / 115 / 7 | 0.00410475722 / 0.000820951478 | 0.23890400028 / 0.047780798388 |
| 1203c4075 | 2022 / 115 / 2 | 0.00415058061 / 0.000830116158 | 0.24350168214 / 0.048700336184 |

From the Rust repository root in Bash, set `FOREST` to a checkout
containing both commits. Use a fresh scratch directory for each build.

```bash
p=docs/work-packages/20261213_hillslope_support
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
for rev in fc27eb682 1203c4075; do
    work=$(mktemp -d)
    git -C "$FOREST" archive "$rev" src fpm-src | tar -xC "$work"
    (cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
    python3 -B tools/stage_hillslope.py hangman/hybrid/p181.run "$work/base"
    (cd "$work/base/runs" && ../../src/wepp_hill < p181.run > ../log)
    patch -d "$work" -p1 < "$p/p181_sowing_observer.patch"
    make -C "$work/src" -j8 wepp_hill
    python3 -B tools/stage_hillslope.py hangman/hybrid/p181.run "$work/trace"
    (cd "$work/trace/runs" && ../../src/wepp_hill < p181.run > ../log)
    diff -qr "$work/base/output" "$work/trace/output"
    grep -m2 -E 'SOW_.*2010 +115 +1 ' "$work/trace/log"
    python3 -B "$p/p181_sowing.py" "$work/trace/log" || test $? = 1
done
```

## Corrected P181 planting

[Forest merge 81637c686](https://github.com/wepp-in-the-woods/wepp-forest/blob/81637c68638853aa1de213e8dcbb41cc07a29b1a/docs/work-packages/20261213_planting_residue/package.md)
includes the parent failure, five production probes, 44 watchlist
runs per build and the full P181 comparison. The production code is
identical to the research build at `e5c5790ce`. PTGRA returns shoots
to standing residue after the drill and transfers positive shallow
roots once. No grain leaves the stand. Coincident harvest still goes
through RESUP. No second tillage or change to treatment priority.

Rust `65b836277b8f72a7f1d5f6bde785a27ad05569c6` implements the same
planting rule. The five-case regression failed on the standing
increment before correction. The live, shoot-only, root-only,
deep-profile and empty controls now pass. Rust records deeper roots
separately, including 0.375 kg/m² in the deep control. Pinned openWEPP
`ce22bcd` has growth calculations but lacks this PTGRA schedule
transition. The Rust regression for the year boundary uses Forest
GROW and PTGRA values from 2008 day 366 and 2009 day 1.

A live perennial entering an annual schedule retains shoots, root
bands, peak stocks, heat and the stress-adjusted harvest index.
Perennial growth now uses the same harvest index calculation as
annual growth, with water stress before nutrient limitation. A later
return to perennial management reuses existing stocks. The startup
root estimate applies only at simulation start. A live transition
to fallow still stops. On the first wheat day the regression checks
0.0648977 kg/m² shoots, cover 0.59571433 and conservation through
senescence. OFE 1 then produces 0.02668206 kg/m² grain on day 288 of
2009 against Forest's 0.027, and 0.83534265 on day 227 of 2010
against 0.835.

On 2010 day 115 the Rust trace enters with 0.002377054 kg/m² shoots
and 0.00047541078 kg/m² roots. Standing residue rises from
0.0003536535 to 0.0027307074 and shallow dead roots from 0.27237222
to 0.27284765 kg/m². Forest prints 0.00273070741 and 0.272847652
on exit. Flat and buried residue stay unchanged. The [paired
check](p181_sowing.py) matches all 135 planting-only calls by OFE,
calendar year and Julian day. The same 74 enter with a live stand.
Both models close shoot and shallow root balances to 1e-7 kg/m²
at every call. Instrumented and ordinary daily output agree byte
for byte within each model.

### Full-period comparison

[Summaries](p181_full.csv) cover the original input and the earlier
20% initial cover control. Each pairs 279 harvests and 117,990 daily
keys over 19 OFEs for 2008–2024. Forest prints grain to 0.001 kg/m²,
WAT runoff in scientific notation with seven decimals, storage to
0.01 mm and ELEMENT sediment to 0.001 kg/m. Absent sediment events
count as zero. Rust uses round-trip decimals. For the original deck,
the table gives the largest absolute daily differences and sums.
Storage is summed in mm-days. Sums across OFEs are unweighted and
can include repeated downstream flow.

| Quantity | OFE / year / day | Rust | Forest | Absolute gap | Rust sum | Forest sum |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Grain, kg/m² | 6 / 2020 / 288 | 1.5781392 | 1.575 | 0.0031392 | 278.02938 | 277.997 |
| Runoff, mm | 19 / 2024 / 364 | 1.6459103 | 6.375523 | 4.7296127 | 6231.47944 | 6287.67434 |
| Soil water, mm | 11 / 2024 / 361 | 724.5331 | 779.86 | 55.3269 | 75039522.81636 | 75024342.8 |
| Sediment leaving, kg/m | 10 / 2022 / 164 | 0.13941346 | 0.118 | 0.02141346 | 1.648163 | 1.629 |

The later [storage investigation](p181_storage.md) explains the large
2021–2024 differences on this historical replay. The planting
decision rests on the within-call stock checks. The full archived
sweep against `3dee92c` changed only P181. Rust completed 1,662 of
1,674 runs and 11,985,558 OFE-days. The other 1,673 runs retained
their exit status, daily count and stdout digest. All 25 agricultural
rotations, the contour controls and P2 optimum-yield replay passed.
The locked workspace suite passed 336 tests with three ignored.
Formatting passed. Clippy completed with warnings.

### Repeat the paired checks

For these historical results, use Rust `522fbef` with the model code
at `65b8362`. For the [current replay](p181_storage.md), use `573699a`.
Use Bash from the Rust repository root with `FOREST` set to the
absolute Forest checkout at the merge. Keep both observers in scratch.
The [Rust observer](p181_rust_observer.patch) asserts the operation
balance and emits OFE, year, day, shoots, standing before and after,
live roots and dead shallow roots before and after.

```bash
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 81637c686 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/p181_harvest.py" "$work/cases" "$work/src/wepp_hill"
diff "$p/p181_full.csv" "$work/cases/metrics.csv"
(cd "$FOREST" && sh docs/work-packages/20261213_planting_residue/observe.sh "$work")
diff -qr "$work/cases/stock/forest/output" "$work/trace/output"
mkdir "$work/rust"
git archive 65b8362 Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/rust"
patch -d "$work/rust" -p1 < "$p/p181_rust_observer.patch"
(cd "$work/rust" && cargo build --release --locked)
(cd "$work/cases/stock/rust/runs" && "$work/rust/target/release/wepp-forest-rs" run p181.run > "$work/daily" 2> "$work/stocks")
cmp "$work/cases/stock/rust/daily.csv" "$work/daily"
python3 -B "$p/p181_sowing.py" "$work/trace/log" "$work/stocks"
```

## Expected input failures

The Rust archive sweep completed 1,672 runs and failed on the two
deliberately retained malformed decks. Replayed both from 2020 with
Rust `140c9f1` and the GNU Fortran builds of `wepp_hill` and `wepp`
from Forest `a6db5c9eb`. Each deck requests six years without chemistry.
Both models must fail on the original inputs. Discard partial files
and leave hydrology comparisons blank.

| Manual case | First malformed field | Rust exit 1 | Forest, both executables |
|---|---|---|---|
| 10 · [P26](../../../diagnostics/hillslopes/forest/srivas42_claustrophobic_shortcut_p26/p26.slp#L9), daily, V7778 | OFE 3 starts with two positions at 0.0000. Positions must increase strictly. | `erosion.wave1.slope_point_order` after 157 daily rows | `PROFIL` divides by a zero position difference at `src/profil.for:57`. |
| 11 · [P5](../../../diagnostics/hillslopes/forest/up_pedantry_h5/p5.cli#L2079), hourly, V9002 | Dew point is NaN on August 25, 2025 (day 237) and the following 128 days. | `CLIM-RUNTIME-E-005` for `tdpt=NaN` before any daily rows | `EVAPPM` compares the NaN on OFE 1 at `src/evappm.for:195`. The `EVP_U035_TDPT` observation confirms day 237. |

Both Forest runs per deck ended with SIGFPE (Python return code −8)
without a success marker. That crash is a limitation of the observed
build. A controlled input error would also meet the rejection requirement.

From the Rust repository root, set NATIVE to a rebuilt Forest executable.
The [replay](replay.py) reports each model's status in results.csv. Its
own exit code indicates whether the diagnostic ran.

```sh
cargo build --release --locked
work=$(mktemp -d)
python3 -B docs/work-packages/20261213_hillslope_support/replay.py \
    "$work/check" "$NATIVE" "$NATIVE" --only 10 11
cat "$work/check/results.csv"
```

## Remaining work

The [supply replay](supply.md)
also records independent sediment and runoff differences on roads.
Retain the dated and held-row controls. The small warm-start runoff
difference is accepted. Surge and cutback remain separate investigations.
