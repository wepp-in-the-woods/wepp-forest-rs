# Equal melt hours produce an artificial peak on Barred Pro P22

**Corrected in both models.** See the [corrected replay](#corrected-replay).
Both parent implementations can convert a constant
hourly input into a sharply varying intensity. On P22 the first
confirmed case is 1986/118. A rounding difference in 1993 exposes
the effect on runoff. The two models agree on the erroneous shape
when given the same data and scale.

## First failure

[Archive 413](../../../diagnostics/hillslopes/cloud/ba/barred-pro/wepp/runs/p22.run)
is a 72.5 m single OFE with Alta UT weather, 1986–2024, soil 9002,
KSFLAG 0, initial saturation 0.75, restrictive footer `1 10000.0 3e-05`
and management 98.4. Keep hourly wepp_ui.txt, pmetpara.txt,
gwcoeff.txt, chan.inp, chntyp.txt, tc.txt and snow.txt (0, 100, 250).
Chemistry is off. Forest is `0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1`
and Rust is `c22c6ee3212e6ba760c3ebd9c1e950985c616cde`.

On OFE 1, 1986/118, the 24 HRMLT entries are ten zeros, eleven
copies of 0.000269230775 m and three zeros. DISAG fits the wet
hours. The maximum and mean of equal inputs are identical.
At scale 1 each fitted interval must deliver 0.269230775 mm/h,
or 7.47863264e-8 m/s. No interval average may exceed that peak.

1. [DISAG](https://github.com/wepp-in-the-woods/wepp-forest/blob/0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1/src/disag.for#L189-L211)
   sums 0.00296153827 m in single precision. Dividing by eleven
   gives 0.000269230746 m. Peak divided by mean rounds to
   1.00000012, one representable step above unity.
2. This selects [DBLEX](https://github.com/wepp-in-the-woods/wepp-forest/blob/0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1/src/dblex.for#L94-L142).
   Near unity the logarithm arguments round close to one before
   division by a small coefficient. The first interval ends at
   3600 s with normalized intensity 1.57142854. It delivers
   1.17521360e-7 m/s, 57.14% above the physical peak. The later
   intervals average about 0.943 times the mean. Both models
   report zero runoff that day.
3. Rust [melt_shape](../../../src/event.rs) and the
   [climate adapter](../../../third_party/openwepp/crates/openwepp-climate-runtime-adapter/src/lib.rs)
   reproduce the same seven intervals. The parent Arcane P1 test
   `eight_equal_melt_hours_reproduce_arcane_disag_intensities`
   records another instance of this numerical behavior.

The unmodified Forest history has 90 calls where all positive hours
are equal but the calculated peak ratio exceeds unity. This count
describes the branch condition, not a count of runoff events.

## Why the models separate on 1993/073

On 1993/072 Forest and Rust close with 67.34 and 67.34482 mm of
profile water and 848.13 and 848.12604 mm of snow. Day 73 has
11.4 mm precipitation and nine equal wet hours of 0.000814285711 m
each (entries 12–20). The hydraulic inputs agree in single precision
at 3.23208518e-8 m/s conductivity and 0.0238695815 m suction.
Depression storage is zero.

[IRS](https://github.com/wepp-in-the-woods/wepp-forest/blob/0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1/src/irs.for#L270-L288)
multiplies the melt depth by 72.5 m then divides by 72.5 m.
[IDAT](https://github.com/wepp-in-the-woods/wepp-forest/blob/0f764214dbc6a4c13e98fb0adb2bd449e7ac3da1/src/idat.for#L138-L154)
divides this depth by the original. The resulting scale is
1.00000012. DISAG applies it to the mean and again to the peak
ratio. Here the ratio rounds to exactly 1 and selects CONST.
Rust uses the single OFE profile directly. With unit scale the
ratio rounds one step above 1 and the artificial peak appears.

The scratch control changes only MELTSCALE to 1 in that one call.
The hourly depths, entering stocks and all earlier history are
unchanged. This isolates the branch choice. Forcing Forest down
the peaked path reproduces Rust's error.

| OFE 1 on 1993/073 | Forest | Forest control | Rust |
|---|---:|---:|---:|
| First interval rate, m/s | 2.26190480e-7 | 2.90816331e-7 | 2.90816331e-7 |
| Excess before recession, mm | 0.627807342 | 0.552734826 | 0.55273485 |
| Runoff, mm | 0.5173659 | 0.4472333 | 0.44723326 |
| Closing profile water, mm | 73.01 | 73.08 | 73.081505 |

Over 14,245 dates matched by OFE, calendar year and Julian day,
Forest WAT reports runoff with seven significant digits and stocks
to 0.01 mm. Rust prints round-trip single precision. The largest
daily gap is 0.07013264 mm on 1993/073. Full-period totals are
16110.7492157 mm in Forest and 16110.6788796 mm in Rust. The
one-call control totals 16110.6788721 mm. Its largest remaining
daily gap is 0.000028 mm on 2016/268 (4.173924 vs 4.173896 mm).

## Reproduce

From the Rust root with the Forest revision available locally, run
the [replay](barred_trace.sh) in a new directory.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/barred_trace.sh" "$work/p22" ../wepp-forest
```

Both pinned trees build in scratch. The [observer](barred_native.diff)
leaves WAT and ELEMENT byte-identical to the uninstrumented build.
The control is enabled by a marker in its own run directory.
The script passes the observed hourly vectors to Rust and compares
all seven fitted end times and rates on each date bit for bit
against unit-scale Forest. Inspect `observe/413/forest/log` and
`control/413/forest/log` for MELT, HOURS, FIT, INPUT, EXCESS and
RECESS. Each lane has its own metrics.csv.

## Corrected replay

The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/tree/91c023ad6ac7fec68bba031b34d6b56067dd1e6f/docs/work-packages/20261213_uniform_melt)
includes the P22 inputs, observer, probe and replay. Production
sources are Forest `c90c26ec82779f10a095ef4ed14d77b2b4cfffe0` and
Rust `e8f83ed9195925800641a526d2488a8a640c3519`. The archive
parent Rust `f54ca9c` has the same production code as c22c6ee.

DISAG and Rust melt_shape select unit peak ratio directly when
every positive hourly depth is identical. A single wet hour and
gaps between wet hours obey the same rule. No tolerance is needed.
The equal-hour change alone left a peak 71% too high for 0.001 m
and its next smaller single-precision neighbor. In the existing
EQROOT Taylor domain (inverse IP at least 0.999) both models now
use double precision for the inverse distribution, cumulative
fractions and widths before rounding rates and times. The 0.999
boundary comes from the Taylor approximation in EQROOT. It is
independent of the equal-hour decision.

The [matched probe](uniform_match.sh) feeds Forest's measured arrays
to Rust. All 80 ending times and rates across eight unit-scale
profiles match bit for bit. The separate two-hour rain test uses
three adjacent peak ratios straddling the reciprocal Taylor boundary.
All conserve depth and stay under their supplied peak. A small
rounding difference remains on the ordinary Newton side, where
the first endpoint is 720.490479 s in Forest and 720.49023 s in
Rust. This branch retains its existing arithmetic.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/uniform_match.sh" "$work/match" ../wepp-forest
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
```

The parent fails the new peak checks. All 374 corrected Rust tests
pass. The earlier Arcane expectation has been replaced with the
input peak bound and independent depth integration. For the full
archive use [the replay instructions](package.md#reproduce) with
the revisions here and WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
For the three primary histories append `--only 413 728 748` to
both Python commands. Apply the [ordered updates](package.md#full-archive-parity)
when comparing against the historical metrics.

On P22, 1986/118 now has ten intervals of 7.47863211e-8 m/s in
Forest. On 1993/073 both models select constant intensity. Runoff
is 0.5173659 vs 0.51736593 mm. Over the entire rotation the corrected
profiles differ by at most 0.005 mm. On Arcane 1980/288 runoff
changes from 21.45553 to 21.46308 mm in Forest and from 21.455526
to 21.463081 mm in Rust.

| Runoff (mm) | Old max gap | New max gap | OFE, date | Forest | Rust | Forest sum | Rust sum |
|---|---:|---:|---|---:|---:|---:|---:|
| P22, 413 | 0.07013264 | 0.000028 | 1, 2016/268 | 4.173924 | 4.173896 | 16113.4972758 | 16113.497328 |
| P128, 728 | 0.0433636 | 0.000073 | 1, 1991/013 | 11.27432 | 11.274393 | 883.04690706 | 883.047017216 |
| Arcane, 748 | 0.000038 | 0.000038 | 1, 2005/018 | 38.6809 | 38.680862 | 11893.5941759 | 11893.5940984 |
| P126, 726 | 0.000466 | 0.0043043 | 1, 2017/061 | 4.809493 | 4.8051887 | 510.67887994 | 510.673842562 |

Both corrected replays reproduce all 1,674 outcomes, including
the two malformed decks and three water-only fallbacks, and agree
on all 20,064 metrics. Forest WAT or ELEMENT changed on 164 histories
and Rust daily CSV on 175. Over the 175 affected histories the
largest runoff gap fell on 12, held on 154 and grew on nine.
P126 has the largest increase. On 666 the profile maximum rose
from 0.01725 to 0.0468 mm and the percolation maximum from 0.00118498
to 0.00370089 mm. These remain open. The [1,242 replacement rows](uniform_impact.csv)
record both values, worst dates and period sums.
