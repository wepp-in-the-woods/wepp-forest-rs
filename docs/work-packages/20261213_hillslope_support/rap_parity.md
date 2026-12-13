# RAP cover and V9005 conductivity

**Implemented and replayed.** [Forest parent failure](rap.md) on
079bda22545a6744689a073a6e24c19907361153 is resolved in
[default merge a6db5c9ebe281fb085a58c83e64923de2bd8f5c2](https://github.com/wepp-in-the-woods/wepp-forest/commit/a6db5c9ebe281fb085a58c83e64923de2bd8f5c2).
The [native work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/a6db5c9ebe281fb085a58c83e64923de2bd8f5c2/docs/work-packages/20261213_rap_roots/package.md)
includes a bounded GROW_RAP probe, both histories and the deck. Rust
7bfac16f6ad8703d4f144438226af4077c147442 rejected V9005 before day one.
Rust c381a2853a23f6c0e0bc80dab4c438cfad26ae1c runs the full record.

## Scope and checks

The [archived MIPA P1](../../../diagnostics/hillslopes/cloud/mi/mipa-rap-20261103/wepp/runs)
uses Saint Maries climate for 1986–2020, two OFEs, 98.4 perennial
management, V9005, KSFLAG 0, Ksat adjustment 1, hourly balance and no
chemistry. Both soils use burn code 300 and limits 50 and 0.5 mm/h.
The June 1, 2005 fire has no direct residue effect under code 300.

The pinned openWEPP ce22bcd parser supplies the V9005 fields.
Its generic conductivity helper does not implement the Forest cover
curve. The Rust [reader and growth](../../../src/continuous/rap.rs),
[management](../../../src/continuous/perennial.rs) and
[hydraulics](../../../src/continuous/soil.rs) follow rap_state, DECOMP,
PTGRP, GROW_RAP and INFPAR. Continuous perennial runs with cancov.txt
consume the soil basename's .cov in the run directory. Preserve all
six bands in the input, the consecutive calendar and the numeric OFE
order. Only the first four bands affect canopy. Missing firedate.txt
gives year and day zero. A matching date removes flat residue once.
Later years retain the separate Julian-day comparison for canopy
transformation. Soil adjustment runs independently of the cover flag.
Restore measured surface conductivity before recomputing effective K
and feeding both surface layers. The archive does not exercise RAP
with dynamic frost, irrigated management, or water chemistry.
RAP annual and mixed schedules are unsupported.

On January 31, 1986 OFE 1, canopy falls from 0.9 to 0.334000021.
The old Forest root mass was −0.0351132676 kg/m². The corrected stock
is 0.0290332567 × 0.33 = 0.00958097540 kg/m². Both models use the
entering 0.5 kg/m² for the signed depth change. The heat floor sets
depth to 0.00671768188 m. The surviving mass lies entirely above
15 cm. The matched-input Rust regression uses the same controlled
0.02 heat fraction as Forest mode 11, independently testing the
0.015543878 m depth and the bands. It also exercises shared maximum
depth and the tree cap.

A scratch Rust build recorded post-step canopy, height, shoots, roots,
depth and LAI beside each OFE, calendar year and Julian day. Compare
these as f32 with GROW columns 5–10 in runs/wepp_rap_dynamic.csv.
Before using Forest's portable math equivalents, OFE 1 depth on
1986/112 was 0.293608070 m versus Forest 0.293608010 m. Shoot mass
on 1992/025 was 0.0292911250 versus 0.0292911269 kg/m². All six
fields now match exactly on all 153,408 RAP OFE-days. The release
daily CSV was byte-identical to the scratch build for each case.
On the original deck, effective conductivity also matches every day.
The fire variants retain small hydraulic differences. The largest
is on grass OFE 1, 2019/034, at 7.09287860e−6 m/s in Forest and
7.09518054e−6 in Rust. Compare HYDRAULIC column 9 to ks, using
the 0.3 lower bound on cover for column 6.

## Reproduction

Set FOREST to a clone containing the merge. Use the Rust project root.
The manual [replay](rap_replay.py) stages independent copies including
all adjacent sidecars. Forest requires a rebuild from source.

```bash
set -eu
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
work=$(mktemp -d)
pkg=docs/work-packages/20261213_hillslope_support
git -C "$FOREST" archive a6db5c9ebe281fb085a58c83e64923de2bd8f5c2 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$pkg/rap_replay.py" "$work/src/wepp_hill" target/release/wepp-forest-rs "$work/pairs" > "$work/results.csv"
diff "$pkg/rap_parity.csv" "$work/results.csv"
target/release/wepp-forest-rs run "$work/pairs/mipa/rust/runs/p1.run" --trace 1 32 >/dev/null
```

The day 32 before_growth trace contains the previous day's corrected
stocks. For invalid-input checks, independently delete p1.cov, drop
its final record, duplicate 1987 in place of 1986, replace the first
TREE value with NaN, or change firedate.txt to 2 29 1900. Both models
reject all five. Without cancov.txt both finish with missing cover
and that invalid date. With simfire.txt, code 303, first TREE value
110.1 and fire date 1 1 1986, both reject the log domain on first
active growth.

## Results

[Daily extrema and full-period sums](rap_parity.csv) cover 25,568
matched OFE-days per case. WAT Q, QOFE and deep percolation are printed
with eight significant digits, other WAT fields to 0.01 mm. ELEMENT
peak and sediment have 0.001 mm/h and 0.001 kg/m resolution. Count
absent event rows as zero. State and peak sums are sample sums.
Compare Es to soil evaporation. Rust uses the decimal daily CSV.

| Case | Change to P1 | Forest OFE 2 Q sum (mm) | Rust (mm) |
|---|---|---:|---:|
| mipa | Original | 39.7717462 | 39.77346086 |
| daily | Remove wepp_ui.txt | 27.0556893 | 27.05568378 |
| ordinary | Remove cancov.txt | 18.742658559 | 18.742656366 |
| observed | Both codes 302, remove simfire.txt | 40.6384239 | 40.6401382 |
| transformed | Both codes 303 | 74.962948506 | 74.964674177 |
| grass | Both codes 403 | 40.649296 | 40.6510107 |
| shrub | Both codes 201 | 40.6277413 | 40.62945596 |

The largest Q difference is 0.003107 mm on OFE 1, 1989/338, from
2.139572 to 2.142679 mm. On that date OFE 2 QOFE differs by 0.003408
mm. On the original deck the largest profile water difference is
0.011 mm on OFE 1, 1989/335. Sediment leaving is zero throughout
that deck. The transformed case exports 7.608 versus 7.6076076224 kg/m
on OFE 2. Its largest daily deviation is 0.00049625 kg/m on 2018/160.

All 346 workspace tests passed. The release inventory sweep using
tools/stage_hillslope.py completed 1,672 of 1,674 decks and 12,576,520
OFE-days. Compared with Rust 30016a2, only MIPA changed status or
daily output hash. Its new SHA-256 is
`396395051877b80bc5b63b14a8ffd3c5571c7bc74f34aa3f04ecbd6888d8619e`.
Keep the P26 slope and P5 dew-point failures as input diagnostics.
A future RAP investigation can test a real post-fire deck with
measured cover and dynamic frost. The controlled fire cases here
reuse MIPA climate, management and soils.
