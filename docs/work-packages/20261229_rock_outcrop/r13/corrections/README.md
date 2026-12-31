# R13 corrections · Frozen water and observed solar radiation

31 December 2026 · [Original comparison](../README.md) · [Interactive report](../blackwood.html) · [Campaign](../../package.md)

Both software failures are resolved in local builds. Forest-RS `39382397` corrects a reported stock. CLIGEN-RS `98ef98d6` publishes all three previously blocked Daymet pairs. The original 601-hill basin comparison used archived Daymet text weather at ×1.20. The climate Parquet experiment used four hills. The corrections leave the evidence for reviewing annual discharge, flood peaks and sediment unchanged. The [private WEPPpy installation](../../r13_refresh/README.md) uses these revisions. Public adoption remains pending.

## Zero ice on Blackwood 333

At the close of 10 April 1997 (day 100), revised OFE 3, layer 1 had 0.6098852847460684 mm of frozen thickness. FRWATC expresses ice relative to residual water in that thickness. The signed adjustment in metres was −9.114839433819613 × 10⁻⁵. The wilting-point fraction was 0.14945170283317566 and the mineral area fraction was 1. Adding the residual water back in the distributed solver's f64 precision gives exactly zero.

The daily report converted the signed adjustment and thickness separately to f32. The residual then fell one rounding step short. The fix represents zero with the same scaled wilting point and thickness used to read the report. It also protects a positive stock that would cross below zero solely in that conversion. Existing negative solver values take the original conversion path. This changes no soil, frost, snow or routing state. The [regression](../../../../../src/continuous/water_tests.rs) tests full and partial mineral footprints and both signs around zero.

A [focused native comparison](native.sh) extracts the REAL expressions from Forest `b03b7b644`, `src/frwatc.for` lines 127–129 and `src/watbal_hourly.for` lines 1214–1215. Using the same zero ice and depth throughout in REAL gives −9.11483876 × 10⁻⁵ m for the adjustment and zero physical ice. This checks the native arithmetic only. Native Forest lacks the distributed f64 to f32 reporting boundary.

The installed Forest control reproduced all ten files from the historical revised run. The corrected 46-year replay changed three fields on exactly that OFE-day.

| Output | Original | Corrected |
|---|---:|---:|
| H.wat frozen water (mm) | −7.275957614 × 10⁻⁹ | 0 |
| H.wat total water (mm) | 859.0328898208099 | 859.0328898280859 |
| H.soil TSMF (fraction) | 0.8501303692335481 | 0.8501303692407487 |

The other eight files match byte for byte. The HBP SHA-256 remains `b95d73e36c1f730769c44ccfea52de1712e00555be01e5442070feed724482a6`. Its 1 nm resolution already encoded zero. The strict hill checks pass with the corrected output. Cases C and F share the same hill 333 run directory. Replacing that single history in a read-only scan of the archive gives **zero negative or nonfinite frozen stocks across 39,232,670 OFE-days per case** in A, C and F. We did not reroute the watershed. The original signed evidence remains available in [the R13 ledger](../assessment/ice.csv).

## Observed climate profiles

CLIGEN reads its rendered text before publishing observed Parquet. Legacy F4.0 uses a character for the decimal point. On 7 June 1980 hill 549 supplied 1,066.729 langleys/day. The original writer emitted `****` at line 174. Observed profiles now print `1067` in the same four positions and preserve the original f64 value in Parquet. Overflow beyond four digits still fails. Faithful and stochastic formatting remain unchanged.

Daily v2 uses `observed_parquet_v1`. Hourly v3 uses `observed_hourly_parquet_v1`. Both carry daily humidity extrema. The [24 regenerated files](climate.csv) reproduce every original Parquet byte and all 400,320 daily records across Daymet, gridMET and PRISM. Daymet shortwave times daylight seconds divided by 41,840 reproduced every observed daily input exactly. This checks units and data transfer. It does not establish measurement accuracy.

| Daymet hill | Four-digit days per profile | Typed file comparison |
|---|---:|---|
| 381 | 0 | Installed control |
| 549 | 66 | Widened-field diagnostic |
| 581 | 69 | Widened-field diagnostic |
| 591 | 17 | Widened-field diagnostic |

All six affected files ran on the archived soils through Forest from 1980 through 2025. Each reproduced all ten output files, including HBP, recharge and sediment. The revised-soil climate comparisons retain their historical runs with identical typed climate hashes. A separate hill 591 text run completed 16,802 days with the corrected daily text. This checks parsing and water balance only. The legacy text cannot convey the full typed humidity and temperature histories.

## Cost and checks

Matched one-worker release runs on the same host, identical 46-year inputs and reports, with other jobs running concurrently. CPU includes user and system time. These single pairs screen for regressions and give no precise speed estimate.

| Revised soils | Wall (s) | CPU (s) | Peak RSS (KiB) |
|---|---:|---:|---:|
| 333 installed | 33.16 | 33.14 | 63,364 |
| 333 corrected | 33.18 | 33.18 | 63,540 |
| Wet 581 installed | 133.58 | 133.54 | 74,236 |
| Wet 581 corrected | 132.13 | 132.10 | 74,420 |

Wet 581 and archive-soil 333 reproduced all ten outputs. Forest tests passed with 763 tests and six ignored. CLIGEN passed 267 tests with 11 ignored, formatting, Clippy, coverage, the complexity gate and independent review. The CLIGEN package `docs/work-packages/20261231-observed-solar` records the failure, boundary tests and producer evidence.

## Reproduction

Use the [R13 private archives](../methods.md) and project Python with NumPy, pandas and PyArrow. Start in the Forest repository with a fresh scratch directory. Keep the archived runs read-only. The producer replay needs CLIGEN-RS at `98ef98d6` and its generated files in the same scratch root.

```sh
set -eu
export J="$PWD/docs/work-packages/20261229_rock_outcrop/r13"
export X=/workdir/scratch/r13.QzeE0dVK G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export L=/workdir/scratch/r12-refresh.yNrAriwe
export PY="$PWD/.venv/bin/python" PYTHONPATH="$J"
export Z=$(mktemp -d /workdir/scratch/r13check.XXXXXXXX)
C=/workdir/cligen-rs-observed-hourly
(cd "$C" && cargo build --locked --release --bin cligen)
cp "$C/target/release/cligen" "$Z/cligen"
"$PY" -B "$C/docs/work-packages/20261231-observed-solar/artifacts/replay.py"
cmp "$J/corrections/climate.csv" "$Z/climate.csv"
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
bash "$J/corrections/native.sh" /workdir/wepp-forest
"$PY" -B "$J/corrections/recheck.py"
"$PY" -B "$J/corrections/verify.py"
"$PY" -B "$J/corrections/scan.py"
bash "$J/corrections/text.sh"
```

[Release runs](recheck.py) use the R13 launcher, one thread each. [Verification](verify.py) compares file hashes and every changed cell, then the [stock scan](scan.py) checks all three cases. The [text smoke test](text.sh) uses the original hill inputs with only the climate path changed.
