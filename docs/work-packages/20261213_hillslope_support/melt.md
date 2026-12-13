# Tahoe P45 connected melt and runon

**Fixed in Forest and Rust.** Forest parent
`81637c68638853aa1de213e8dcbb41cc07a29b1a` and
[verified default merge](https://github.com/wepp-in-the-woods/wepp-forest/commit/079bda22545a6744689a073a6e24c19907361153)
bracket the native correction. See the
[Forest probe, traces and watchlist](https://github.com/wepp-in-the-woods/wepp-forest/blob/079bda22545a6744689a073a6e24c19907361153/docs/work-packages/20261213_melt_runon/package.md).
Rust parent `e8fe97a10d9b239337d1a858a5c7fab561c2747f` stopped
after 435,058 rows. Rust `30016a222d5b3906e8fbf98d86426523cedf0ca1`
completes all 438,288 rows.

## First failure

The [vendored Tahoe deck](../../../diagnostics/hillslopes/watchlist/p45)
has twelve OFEs, V9002 soil, KSFLAG 0, 98.4 management, hourly
water balance and no chemistry. Include wepp_ui.txt, snow.txt,
pmetpara.txt and gwcoeff.txt and run the full 100 years.

On April 6 of year 100, OFE 12 intercepts its full 0.77718124 mm
melt. The connected hourly profile contains 0.46182988 mm. The
parent subtracted local interception from that profile. The resulting
−0.31535135 mm debit consumed the 0.011104858 m² entering per unit
width and left −0.008604603 m². The minimum positive f32 length
substitution caused the equivalent depth and peak to overflow. Dividing
them produced NaN duration, which propagated upstream to OFE 11.
The erosion operand check stopped there. Forest instead routed through
a negative effective length, hiding the sign in the reported depth.

Pinned openWEPP ce22bcd has no direct ROCHEK port. Rust now returns
the local remainder from [interception allocation](../../../src/continuous/interception.rs).
The receiver gets that remainder plus upstream volume. The connected
profile still drives storm timing. Carry is counted before the daily
water balance reallocates it. Full interception leaves incoming water
intact. The matched Forest operand test uses 0.17749146 mm upstream
over 62.5 m and 10.129912 m² potential infiltration. It preserves the
0.011093216 m² supply and gives a 0.06844343 m advance. Additional
tests exercise carry, partial interception and dry runon.

| Day 96 | Rust Q (mm) | Forest Q (mm) | Rust peak (mm/h) | Forest peak (mm/h) |
| --- | ---: | ---: | ---: | ---: |
| OFE 11 | 0.01615252 | 0.01613559 | 0.008076261 | 0.008 |
| OFE 12 | 6.2654986 | 6.265482 | 3.1327496 | 3.133 |

## Full histories

The release sweep completed 1,671 of 1,674 runs and 12,550,952
OFE-days with no new stops. The [138 changed histories](melt_runs.txt)
come from comparing daily CSV hashes and exit status across the
[archive](../../../diagnostics/hillslopes/inventory.csv).
The three remaining rejections are V9005 RAP, P26 slope order
and P5 climate dewpoint. All 342 ordinary tests passed, three were
ignored, formatting passed and Clippy completed with warnings.

The [paired results](melt_metrics.csv) match 3,724,919 OFE-days
to corrected Forest. The 137 completed parent histories supply
3,286,631 comparisons. P45 has no parent total. Compare WAT Q
in mm with seven decimals in scientific notation, ELEMENT PeakRO
in mm/h and SedLeave in kg/m at 0.001, and round-trip Rust decimals.
Absent ELEMENT events count as zero reported values. Rows give the
largest absolute daily gap, both values and full sums. Sums over
OFEs can count routed water or sediment repeatedly. Peak sums are
diagnostic checksums.

- P45 all-OFE runoff totals 65,963.252410 mm in Rust and
  65,963.383015 mm in Forest. The largest daily gap is 0.086266 mm
  at OFE 10 in year 69 day 348. Sediment leaving is zero throughout.
- The largest change to a completed Rust runoff history is Broad site
  OFE 2 on 2009 day 2, from 14.200466 to 16.144522 mm. Forest changes
  from 14.20046 to 16.14452 mm. Rust sediment leaving OFE 3 changes
  from 0.610474 to 2.129664 kg/m, consistent with Forest's 0.610
  and 2.130 kg/m.
- Independent peak differences remain. On P45 OFE 12 in year 22 day 76,
  Rust gives 0.29860398 versus 3.583 mm/h. Charleston deposition
  OFE 1 in year 4 day 136 gives 551.5531 versus 35.859 mm/h. Both
  peaks are unchanged from the respective parents. Trace duration
  separately on those dates before attributing the differences.

## Reproduce

From this report's revision in the Rust root, set FOREST to a
checkout containing the merge. The [manual replay](melt.py) creates
independent directories for the three runs of each deck. Two complete
comparisons reproduced identical CSVs.

```bash
set -eu
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 079bda225 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
mkdir "$work/parent"
git archive e8fe97a Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/parent"
(cd "$work/parent" && cargo build --release --locked)
cargo fmt --all --check
cargo test --locked --lib continuous::interception
cargo test --workspace --locked
cargo build --release --locked
cargo clippy --workspace --all-targets --locked
python3 -B "$p/melt.py" "$work/replay" "$work/src/wepp_hill" "$work/parent/target/release/wepp-forest-rs"
diff "$p/melt_metrics.csv" "$work/replay/metrics.csv"
```
