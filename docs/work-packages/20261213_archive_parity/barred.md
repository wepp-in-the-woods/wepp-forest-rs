# Equal melt hours produce an artificial peak on Barred Pro P22

**On hold for Forest.** Both implementations can convert a constant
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
   reproduce the same seven intervals. The existing Arcane P1 test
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

## Repair boundary

After authorization, preserve constant intensity for identical
positive melt hours in both models. Use the input values directly
to identify a uniform profile. Avoid a fitted tolerance on IP.
Check the numerical stability of the DBLEX logarithms separately
with genuinely varying inputs near unity. Require increasing times,
depth conservation and a peak bounded by the supplied peak within
floating-point precision. Cover one wet hour, equal hours, adjacent
representable depths and a strongly varying profile. Verify P22,
Arcane P1 and the archive before accepting the change.
