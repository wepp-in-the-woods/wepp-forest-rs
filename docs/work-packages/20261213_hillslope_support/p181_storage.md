# P181 soil water after the wheat to grass transition

**Resolved in Rust** at `573699a4e285de5a94889200c3906d76b3dcc4b8`.
Parent `522fbef8e426fdd853727442541cf161a0e3663c` includes the
[planting correction](package.md#corrected-p181-planting).
Forest `81637c68638853aa1de213e8dcbb41cc07a29b1a` has the same
production source as the `e5c5790ce` research build. No Forest
change was needed.

## First cause

Run [Hangman hybrid P181](../../../diagnostics/hillslopes/hangman/hybrid/p181.run)
from 2008 through 2024. Keep all seven sidecars, V9002, KSFLAG 0,
hourly balance and no chemistry. The first storage gap exceeding
1 mm is on OFE 15, 2021 day 79. The cause is visible on day 1.
The rotation has switched from wheat to grass type 7 with zero
shoot growth, zero decomposition parameters and no scheduled
operations. Rust classified the grass as static because it examined
only perennial phases. This skipped both DECOMP and PTGRP despite
the annual stocks carried across the year boundary.

Forest CONTIN calls DECOMP before the water balance. A cohort
keeps the decay rate of its source crop. The incoming grass rate
cannot be applied to the wheat and weed cohorts. Likewise, a
zero shoot increment still permits heat accumulation and an
increase in the minimum root depth in GROW. Pinned openWEPP
`ce22bcd` provides growth calculations but lacks the corresponding
mixed rotation dispatch. Rust now keeps daily updates active on
an OFE with any annual or fallow phase. The shortcut for entirely
static perennial rotations remains in place.

## Isolating the mechanism

- **2021 day 1, OFE 15.** The December 31 surface stocks total
  2.21214223 kg/m² in Forest and 2.212142 in Rust. At 1.95 °C,
  1.8 mm rain, water fraction 0.33814162 and porosity 0.5225659,
  both DECOMP indices are 0.08297838. The three rates are 0.0085,
  0.03 and 0.03 per day. The matched-input test checks standing
  wheat, the first flat cohort and dead root mass. Flattening
  conserves the remainder. Forest ends at 2.21050072 kg/m²,
  corrected Rust at 2.2105005 and the parent at 2.212142.
- **Day 79.** Both models enter evaporation with LAI 0.033313632
  and root depth 0.029074654 m. Parent Rust still has 2.2121427
  kg/m² surface residue. Corrected Rust and Forest have 2.0871892.
  More residue suppresses evaporation through the exponential
  cover term in EVAPPM. Parent evaporation is 0.7785613 mm versus
  0.8287549 mm corrected and 0.828754914 mm native before rounding.
- **Day 150.** The matched GROW call on OFE 15 raises heat units from
  691.80011 to 705.10010 of 2634.85010. The minimum depth changes
  actual rooting from 0.112659596 to 0.116265111 m. Root and shoot
  dry matter stay at 0.000301504508 and 0.00150752277 kg/m².
  The decay-only experiment retains 0.029074654 m on day 151.
  Corrected Rust gives 0.11626511 m, matching Forest.
- **Separate control.** Enabling only decomposition on the Rust
  parent lowers the full-history maximum storage gap to 11.0714 mm
  on OFE 16, 2022 day 38 (771.8914 versus 760.82). Maximum daily
  runoff gap is 0.1876662 mm on OFE 19, 2022 day 62 (0.3176203
  versus 0.1299541). This experiment still skips the other daily
  perennial updates. It cannot isolate the individual contribution
  of root depth from conductivity and the other downstream effects.

## Matched histories

[Parent](p181_storage_parent.csv) and [corrected](p181_storage_fixed.csv)
results include the original input and the prior 20% initial
cover control. Each matches 117,990 OFE-days, 6,210 outlet days
and 279 harvests. Keys are OFE, calendar year and Julian day.
The following original-deck values are in mm.

| Quantity | OFE / year / day | Rust parent | Rust corrected | Forest |
| --- | --- | ---: | ---: | ---: |
| Soil water | 15 / 2021 / 79 | 762.05835 | 761.0188 | 761.04 |
| Soil water | 7 / 2021 / 151 | 633.28937 | 622.8909 | 622.79 |
| Subsurface runon | 11 / 2024 / 360 | 8.7659235 | 16.166872 | 16.17 |
| Soil water | 11 / 2024 / 361 | 724.5331 | 779.8633 | 779.86 |
| Lateral flow | 11 / 2024 / 362 | 8.363008 | 17.304256 | 17.30 |
| Outlet runoff | 19 / 2024 / 364 | 1.6459103 | 6.3754687 | 6.375523 |
| Outlet runoff, 17 years | 19 / all | 482.662995 | 486.209172 | 486.201639 |

Maximum daily runoff gap across OFEs is now 0.0066284 mm on OFE 17,
2020 day 141. At the outlet the maximum is 0.0059473 mm on the same
day. Maximum storage gap is 0.6709 mm on OFE 5, 2008 day 93, before
this transition. Over 2021–2024 it is 0.29774 mm on OFE 7, 2021 day 53
(654.19226 versus 654.49). These smaller differences remain open.

Rust prints round-trip values. Forest WAT prints Q, upstream Q,
QOFE and deep percolation in scientific notation with seven decimals.
Other reported water quantities use 0.01 mm. Precipitation matches
exactly. Snow water and liquid input agree within 0.005 mm. EVAPPM
reports intercepted residue evaporation in Es and the separate Er
column is zero. Grain and sediment use 0.001 kg/m² and 0.001 kg/m.
Sums over OFEs are unweighted diagnostics that can count routed water
repeatedly. Soil and snow storage sums are mm-days. Use OFE 19 Q for
outlet runoff.

## Reproduce

Use Bash from the Rust repository root. Set `FOREST` to a Forest
checkout containing the merge. Use the current reporting script
for both Rust revisions. The stock replay and the cover control
run separately. The optional diagnostic builds below operate only
on scratch copies.

```bash
set -e
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 81637c686 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
cargo fmt --all --check
cargo test --workspace --locked
for arm in parent fixed; do
    rev=522fbef
    if [ "$arm" = fixed ]; then rev=573699a; fi
    mkdir "$work/$arm"
    git archive "$rev" Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/$arm"
    (cd "$work/$arm" && cargo build --release --locked)
    python3 -B "$p/p181_harvest.py" "$work/$arm/cases" "$work/src/wepp_hill" \
        --rust "$work/$arm/target/release/wepp-forest-rs" --hydrology
    diff "$p/p181_storage_$arm.csv" "$work/$arm/cases/metrics.csv"
done
```

[Forest markers](p181_storage_observer.patch) report the day 1
DECOMP stocks and indices, day 150 GROW inputs and outputs, and
EVAPPM intermediates. EVTRACE starts with year, day, OFE, crop type,
residue, LAI, height and root depth in both models. Rust then prints
Es, Ep, intercepted residue water and top-layer water in metres
followed by Kcb. Forest inserts reference ET, Ke, Kr and adjusted
Kcb before Es. Compare the [Rust observer](p181_probe.patch) on both
arms. The [decay-only patch](p181_decay.patch) is an experiment for
the parent.

```bash
patch -d "$work" -p1 < "$p/p181_storage_observer.patch"
make -C "$work/src" -j8 wepp_hill
python3 -B tools/stage_hillslope.py hangman/hybrid/p181.run "$work/native"
(cd "$work/native/runs" && ../../src/wepp_hill < p181.run > ../log)
diff -qr "$work/native/output" "$work/fixed/cases/stock/forest/output"
grep -E 'DEC_(IN|OUT)|ROOT_(IN|OUT)|EVTRACE +2021 +(1|79|151) +15 ' "$work/native/log"
for arm in parent fixed; do
    patch -d "$work/$arm" -p1 < "$p/p181_probe.patch"
    (cd "$work/$arm" && cargo build --release --locked)
    (cd "$work/$arm/cases/stock/rust/runs" && "$work/$arm/target/release/wepp-forest-rs" run p181.run > "$work/$arm/daily")
    cmp "$work/$arm/daily" "$work/$arm/cases/stock/rust/daily.csv"
done
patch -d "$work/parent" -p1 < "$p/p181_decay.patch"
(cd "$work/parent" && cargo build --release --locked)
python3 -B "$p/p181_harvest.py" "$work/decay" "$work/src/wepp_hill" \
    --rust "$work/parent/target/release/wepp-forest-rs" --hydrology
```

The focused mixed-rotation selection failed before correction.
Both matched-input tests now pass. The workspace suite passed 338
tests with three ignored. Formatting passed and Clippy completed
with warnings. The agricultural rotations, contour controls and
P2 optimum-yield comparisons passed. Across 1,674 archived runs,
only P181 changed daily stdout. Exit statuses were unchanged,
with 1,662 completions and 11,985,558 completed OFE-days. See
[remaining work](package.md#remaining-work).
