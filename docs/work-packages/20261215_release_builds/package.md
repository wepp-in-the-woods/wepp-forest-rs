# WEPP-Forest 1.0.0 candidate builds

**Verified on December 15, 2026.** [Native builds and package checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49728527931)
passed for [122577e229dd88acdc4f02e86d008949a79e5936](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936).
The source repository and its history are public. The [candidate notes](../../../release/wepp_forest_rs_261215_release_notes.md)
were authored after the run and identify the executable hashes.
The owner approved [scientific report revision 1.0](../../release-notes/wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf)
on December 17, 2026 under the [release checklist](../../release-checklist.md).
The December 17 retrospective separates the development comparisons for
port parity from the tests of revised hourly water and sediment calculations
and the comparison of the beta with this exact release source.
The [additional replays](../../release-notes/wepp_forest_rs_261215/planning/calibration/README.md) cover the original peak investigation, the watershed benchmark and two local 1.0.0 refits.
The [review record](../../release-notes/wepp_forest_rs_261215/publication-review.md)
records the review of draft 0.4, the issued PDF checksum and the source inventory. No tag, GitHub Release, registry upload or DOI was created by this build exercise.

## Reproduce the checks

Follow the [release guide](../../../release/README.md#native-build-and-comparison)
at the tested source revision, or download run `49728527931` and execute
`tools/compare_candidates.py` from that revision. CI used Rust 1.92.0.
Each native target passed 456 tests. Three ignored tests require external
agricultural, DRAIN inlet and tile pass histories. Linux passed 13 additional
Python tests. All four locked 1.0.0 packages built from their Cargo archives
and passed the workspace publication dry run. The main crate has 101 files
and compressed to 417 KiB locally.

The downloaded archives passed SHA-256 verification. Both executables in
each archive matched their role sidecars and the recorded binary digest.
The Linux ELF requests `/lib64/ld-linux-x86-64.so.2` and `libc.so.6`, with
glibc symbols through 2.35. The MSVC executable imports `VCRUNTIME140.dll`.
The arm64 Mach-O links to `libSystem.B.dylib`. The matrix has one dynamic
build per platform.

| Target | Candidate archive SHA-256 |
| --- | --- |
| x86_64-unknown-linux-gnu | `4934299fb610e6085c0d63a02d74a2695f8371592ea525d193c508ec6e2ff31f` |
| x86_64-pc-windows-msvc | `cbeae384e299aba5e619425eebd57de93fecf704d21c28bf8ffc6b2d2c162c19` |
| aarch64-apple-darwin | `47fd7dbfcc5c5083071a7e216bcca977ab72a394ff57433da392ff856bd4e0af` |

## Cross-platform results

The extracted roles replayed both examples from day one. Every compared
field had zero maximum absolute daily difference and zero difference
in sums against Linux. The comparison includes dry days, date keys,
unrounded water residuals, outlet volumes, peaks and sediment terms.
It also checks the channel water report at its printed 0.01 m³ precision.

- **Delicate Game P1** produced 1,095 daily rows. Totals were 957.2 mm
  precipitation, 20.434877708 mm lateral flow and zero surface runoff.
  CSV SHA-256 was `41919efb98fdf22216324ed843c6a0c2fbc83f92214dd52c389f2d3789e115be`.
- **Grand Lake** produced a one-year hourly pass, 19 Parquet tables,
  365 budgets, 3,650 bed storage records and 52,560 routing intervals.
  Text and Parquet runs on each host emitted identical budget CSVs.
  Annual outlet volume was 9,328.806304 m³. The maximum discharge was
  0.93346936 m³/s on day 1.
- **Sediment** came from hillslopes (16,324.685988 kg), fresh channel
  detachment (2.869078 kg) and remobilization (18.391479 kg). Deposition
  was 9,903.052353 kg and export was 6,442.894192 kg. All activity was on
  day 1. The largest reported daily ledger residual was 0 kg. The check
  independently sums sources minus sinks using a floating-point rounding
  bound derived from the five terms.
- **Water** retained the [known MC4 residual](../20261215_toml_run_files/package.md#acceptance-evidence)
  of −279.3505859375 m³ on day 1 and −280.040218 m³ over the year.
  Platform agreement leaves this issue unresolved.

## Resolving native differences

[Initial Windows tests](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49726169545)
at `d2e079c` exposed differences in EVAP, FURGPS and DRAIN. Hoytville
2014/032 gave 6.288221e−6 m against 6.2882036e−6 m. The day 150 furrow
front missed 2,051.2065 s by more than 0.01 s. The old assertion did
not print the actual arrival. Tile drainage in the first connected
B2 step differed by one REAL increment (0.00045486641 and 0.00045486644 m).
Commits `50b90f4` and `18f4de6` used Forest's math helpers and explicit
REAL products for small integer powers. The original tolerances remain.

[The comparison at 18f4de6](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49727299714)
then found two Apple Silicon differences in Grand Lake water residuals.

| Year/day | Linux and Windows (m³) | Apple Silicon (m³) |
| --- | ---: | ---: |
| 1/251 | 0.0009598731994628906 | 0.0009596347808837891 |
| 1/252 | −0.0009616613388061523 | −0.000961650162935257 |

In a scratch replay the day 251 channel had no upstream runon. With
0.0030864845 m excess, 1,896.6934 s duration, terminal infiltration
3.0247875e−7 m/s, 894 m length, coefficient 0.4751413 and exponent 1.5,
Forest `src/qinf.for` linked with `src/portable_math.c` returned
0.00044111357 m (0.276048869 m³ on 625.8 m²). The [regression](../../../src/event.rs)
checks depth and volume. Applying the same double-precision powers
rounded to REAL in `122577e` eliminated both differences. The comparison
still requires exact equality. No parameter or process was tuned.

## Separate Fortran check

The GNU builds before and after the portability changes produced
byte-identical daily CSVs for the three P2 decks below, Blackwood outcrop
reference P1 (4,749 days) and burned Topanga P1 (16,437 days). The latter
two used local research decks. The table compares the hosted GNU binary
against Fortran `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a` for OFE 1.
It shows pre-existing model differences. Tile and irrigation use the WAT
report's 0.01 mm precision. Runoff uses its scientific notation.

| Series (mm) | Rust total | Forest total | Largest gap, year/day | Rust daily | Forest daily |
| --- | ---: | ---: | --- | ---: | ---: |
| Daily tile | 393.940477 | 394.73 | 2016/074 | 1.5805019 | 0.83 |
| Daily runoff | 329.398429 | 329.132876 | 2015/193 | 5.4974627 | 6.208618 |
| Hourly tile | 257.187698 | 295.73 | 2015/195 | 0.15746446 | 1.10 |
| Hourly runoff | 464.597091 | 405.399103 | 2017/181 | 7.6420712 | 1.356735 |
| Furrow irrigation | 329.7514 | 328.70 | 1/170 | 0 | 40.80 |
| Furrow runoff | 25.858632 | 26.329890 | 1/170 | 0 | 1.722204 |

Use the pinned Fortran `src` and `fpm-src` in a scratch checkout. Build
with `make -C src FC=/usr/bin/gfortran LINKER=/usr/bin/gfortran wepp_hill`.
Set `FOREST` and `RUST` to absolute executable paths. The reference
`wepp_hill` SHA-256 was `1b3baa75362c873939acf3a2607f12e59b50fd3679e9856b4b458e8bba97098f`.

```sh
scratch=$(mktemp -d)
for deck in tile/daily tile/hourly management/release_audit/furrow-depletion
do
    work="$scratch/${deck##*/}"
    python3 tools/stage_hillslope.py "$deck/p2.run" "$work"
    (cd "$work/runs" && "$FOREST" < p2.run)
    python3 tools/convert_run.py "$work/runs/p2.run"
    "$RUST" run "$work/runs/p2.run.toml" > "$work/daily.csv"
done
```

Compare each CSV to `output/H2.wat.dat` by OFE, year and Julian day.
The tile histories span 2014–2018. Furrow uses simulation year 1.
