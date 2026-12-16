# Winter precipitation on bare ground

Resolved in both models. Forest [a5f02931c](https://github.com/wepp-in-the-woods/wepp-forest/commit/a5f02931ca89433b8d3fd4cb1b79784edaabffb1)
and the Rust patch in this package preserve hourly liquid release when
snow falls. The prior [hourly investigation](../20261214_hourly_event/package.md)
found nine single-OFE decks with daily water residuals exceeding 1 mm.
All nine now stay below 0.00084 mm. No model parameters were changed.

## McCall P25

The following table records the original correction. [MR-02](../20261216_mr02_winter/package.md#mccall-and-frost-controls)
later placed the final ninth of this storm on day 144. The single-release
invariant still holds.

[ID 51](../../../diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs/p25.run)
uses V9002, KSFLAG 0, hourly balance and the original snow.txt values
32, 6243 and 15610. Their suitability for calibration is unverified.
On May 22 of synthetic year 4, Tmin −0.0 °C made both the original
storm and WINTER eligible. With a bare opening surface and Tmax 6.8 °C,
all 28.7 mm fell below the configured rain/snow threshold. The driver
restored the entire storm after WINTER had retained 21.63 mm. That
water reached the soil again on day 144.

| OFE 1, mm | Precipitation | Parent liquid | Fixed liquid | Closing SWE |
| --- | ---: | ---: | ---: | ---: |
| Forest 4/143 | 28.70 | 28.70 | 7.07 | 21.63 |
| Rust 4/143 | 28.7 | 28.7 | 7.069936 | 21.630064 |
| Forest 4/144 | 0 | 21.63 | 21.63 | 0 |
| Rust 4/144 | 0 | 21.630066 | 21.630066 | 0 |

The two-day release now matches precipitation within floating point
roundoff. Full Rust day 143 residual falls from −21.630073 to
−0.00000653 mm. Over 3,652 days Rust liquid input falls 31.02565 mm
and runoff falls from 747.38342 to 747.17978 mm. Forest ends at
747.17982 mm. The largest daily runoff change is on 9/130, from
14.456393 to 14.116096 mm in Rust. Both report zero sediment export.

## Implementation and checks

Forest WINTER totals new snowfall before SNOWD. Rust Snow::step
returns hourly water and whether the original bare-ground storm is
eligible. Any snowfall vetoes restoration even if it melts completely
that day. Closing SWE alone cannot distinguish a melted storm from
rain. Eligibility is local to the OFE or channel. Only final release
flags are combined for WSHIRS. The winter trigger, 0.1 mm trace rule,
frost, melt physics and storm timing on rain-only bare ground are
unchanged. The pinned openWEPP hourly forcing code partitions water
and snow separately. The override is specific to the Forest drivers.

The [native controls](https://github.com/wepp-in-the-woods/wepp-forest/blob/a5f02931ca89433b8d3fd4cb1b79784edaabffb1/docs/work-packages/20261215_winter_rain/package.md)
exercise daily and hourly balance, one and three OFEs and channels.
A three-channel rain control starts with 0, 2 and 0 mm SWE. The bare
upstream neighbor formerly overwrote the middle release. Both models
now report 12, 14 and 12 mm after 12 mm rain. Rust also tests the
representable values around the phase boundary, melt-out, rainstorm
shape and both plane orders. Workspace tests passed 436 with three
ignored. Both native watchlist runs passed 64/64.

## Archive results

The parent and patched Rust releases completed the same 1,672 of
1,674 [decks](../../../diagnostics/hillslopes/inventory.csv). Both rejected
1498 (slope point order) and 1501 (nonfinite dew point). The
[full water audit](balance.csv) covers 1,647 completed hourly decks,
12,483,379 OFE-days. The scratch observer matched every production
daily column. The [previous audit](../20261214_hourly_event/balance.csv)
is the baseline. Its production daily outputs matched the parent replay
byte for byte. The audit includes irrigation, runon, runoff, lateral,
tile and deep drainage, ET, storage change and omitted winter trace.

| Absolute daily error, mm | Before | After |
| --- | ---: | ---: |
| Maximum, single OFE | 21.630073 | 0.001551 |
| Mean, single OFE | 0.0000500 | 0.0000341 |
| Maximum, multiple OFEs | 0.000842 | 0.000842 |
| Mean, multiple OFEs | 0.0000290 | 0.0000290 |

The largest remaining absolute error is ID 421, OFE 1, 2019 day 100.
Three water quality ledgers changed (1639, 1667, 1668). The maximum
absolute scaled residual across all 162,875 hourly-mode ledger rows
was 7.78 × 10⁻¹⁶.

[Paired impact](impact.csv) covers every changed Rust daily CSV,
57 decks, 1,205,273 OFE-days on each of four builds. All completed.
Rows match by OFE, calendar year and Julian day. Forest and Rust rows
compare parent (left) with patch (right). The other rows compare
Forest (left) with Rust (right) on each revision. For each field we
record the largest absolute daily change and both values, plus outlet
totals for fluxes and last outlet stock for SWE. Forest WAT prints
liquid and snow to 0.01 mm and runoff to eight significant digits.
ELEMENT sediment uses 0.001 kg/m, with absent event rows counted as
zero. Rust uses the production CSV precision.

- Runoff changed on 29 Rust and 27 Forest decks at output precision.
  The largest daily shift was ID 1668, year 11 day 1, from 6.893951
  to 6.222433 mm in Rust and 6.868822 to 6.199078 mm in Forest.
- Four decks in each model changed sediment delivery. On ID 1639
  (Palouse buried residue), the same date, liquid remained 11.9 mm.
  The prior cold day affected hourly temperature smoothing. With new
  snow melting out, hourly timing replaces the original rain profile.
  Rust peak fell from 6.145 to 3.000 mm/h. Sediment fell from 1.13535
  kg/m in Rust and 1.081 kg/m in Forest to zero in both. This is a
  modeled timing effect, without an observed sediment target.
- Full model parity remains open on the three coupled water quality
  decks. The largest runoff gap (ID 1668, year 2 day 36, Forest
  9.50896 mm, Rust 0) and sediment gap (ID 1639, year 20 day 313,
  10.068 vs 10.40744 kg/m) occur on both parents and both fixes.
  On the other 54 decks, maximum patched differences are 0.005 mm
  liquid, 0.00505 mm SWE, 0.003102 mm runoff and 0.000565 kg/m
  sediment. Investigate the coupled histories separately.

## Reproduce

Use the Rust revision containing this file, Rust parent
`f6a347303e54194e79fba0af9a4a0467c17f294b`, openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` and Forest parent
`8f99e356329b104c838e76c791a0147870fce358`. Both native comparison
builds use the optional Forest WEPP-WQ host and the same pinned
chemistry (`f2a99bf7906db066763f27a8f0bbb65ce84750c3`). Set
FOREST_PARENT and FOREST_FIXED to the respective checkouts and WQ
to the WEPP-WQ checkout. Run from the Rust root with Python, NumPy,
pandas and PyArrow. Use a fresh scratch directory each time.

```bash
set -eu
pkg=docs/work-packages/20261215_winter_rain
old=docs/work-packages/20261214_hourly_event
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir "$work/base" "$work/observer"
git archive f6a3473 Cargo.lock Cargo.toml src third_party examples | tar -x -C "$work/base"
cp -r Cargo.lock Cargo.toml src third_party examples "$work/observer/"
sed -i 's/if tiles || furrows {/if true {/g' "$work/observer/src/continuous/mod.rs"
cargo test --workspace --locked
cargo build --release --locked
for d in base observer; do (cd "$work/$d" && cargo build --release --locked); done
bin=target/release/wepp-forest-rs
python3 "$old/archive.py" "$work/all/parent" "$work/base/$bin"
python3 "$old/archive.py" "$work/all/final" "$bin"
python3 "$old/archive.py" "$work/all/warchive" "$work/observer/$bin"
python3 "$pkg/audit.py" "$work"
python3 "$old/balance.py" "$work/all" final
"$FOREST_PARENT/tools/build_wepp_wq_pair.sh" "$WQ" "$work/parent"
"$FOREST_FIXED/tools/build_wepp_wq_pair.sh" "$WQ" "$work/final"
python3 "$pkg/compare.py" "$work" "$work/parent/wepp_hill" "$work/final/wepp_hill"
```

The last two reports are `$work/all/balance.csv` and `$work/impact.csv`.
