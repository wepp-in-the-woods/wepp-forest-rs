# B2 pipe geometry, conductivity and outlet constraints

**Keep the current defaults.** The regional layout reduced the amount
drained and increased the number of small flows within ±50%. All four
layouts missed the largest observed open-period event. No tested geometry
establishes the B2 installation.

## Independent evidence

[Nazari et al. (2021), section 2](https://acsess.onlinelibrary.wiley.com/doi/10.1002/vzj2.20154)
describe 0.9 m burial and 15.2 m spacing at a freely drained 15.8 ha Wood
County field with Hoytville and Nappanee soils. The 0.3 m diameter in
that study belongs to the main. Keep the assumed 0.10 m lateral.
[Site B methods and Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC12065054/)
give 10.4–11.9 ha for the two subsurface areas. The identity and pipe
survey needed to transfer the regional layout to B2 are missing.
Forest used this layout as its earlier regional prior in
`regional/eastern-corn-belt/replay/results.md`. Its later 1 m by 10 m
fixture came from a retrospective search. These replays reuse the same
years and cannot serve as independent validation.

The [USDA Hoytville description](https://soilseries.sc.egov.usda.gov/OSD_Docs/H/HOYTVILLE.html)
puts dense till at 1.27–1.78 m. The deck ends at 1.35 m and the model
uses 1.4 m. The series classes and [Soil Survey Manual, Table 3-22](https://www.nrcs.usda.gov/sites/default/files/2022-09/The-Soil-Survey-Manual.pdf#page=255)
give vertical saturated conductivity of 0.36 to under 36 mm/h in the
upper solum, 0.36 to under 3.6 lower down and below 0.036 in the substratum.
One µm/s equals 3.6 mm/h. The deck's restrictive boundary at 0.01 mm/h
fits the last class. These vertical classes cannot determine horizontal
conductivity at the pipe. Changing the footer changes deep leakage.

## What the pipe can deliver

Run the [B2 integration deck](package.md#water-and-schedule) unchanged
except for burial depth and spacing in the one active scenario. Cross the
two published regional dimensions with the fixture values. All ten phases
use the same pipe. Keep the entire 2014–18 history in each mode, including
the days inferred closed. Score OFE 1 by calendar year and Julian day from
October 2015 through September 2018. The gauge recorded 301.650 mm on
642 inferred open days, with positive discharge on 368.

| Depth / spacing (m) | Open mm daily / hourly | Within ±50% daily / hourly | Matrix limit (mm/day) | Open days above limit | K for half / full peak (mm/h) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.0 / 10 | 231.931 / 190.560 | 43 / 58 | 2.604 | 36 | 3.197 / 6.394 |
| 1.0 / 15.2 | 175.656 / 141.675 | 61 / 71 | 1.139 | 63 | 7.310 / 14.619 |
| 0.9 / 10 | 222.563 / 178.039 | 56 / 68 | 2.406 | 36 | 3.460 / 6.920 |
| 0.9 / 15.2 | 165.590 / 131.793 | 74 / 74 | 1.062 | 65 | 7.841 / 15.683 |

Widening spacing at 1 m reduced open-period daily drainage by 56.275 mm.
Raising the pipe by 0.1 m at 10 m spacing reduced it by 9.368 mm.
For the regional layout, daily overpredictions fell from 216 to 175
positive-flow days while underpredictions rose from 109 to 119. At best
74 of 368 days (20.1%) met the band. In both regional runs 68 of those
74 matches had less than 1 mm observed. See the [field comparisons](geometry-scores.csv)
for both values on the first and worst days, totals and counts. Observations
are in mm at 0.001 mm precision. The scores include all days in totals,
use positive observations for coverage and count zero predictions as misses.

The [rate calculation](ceiling.py) checks all 256 wet-layer patterns against
Forest at both 20 and 200 mm/day capacity. Full saturation maximized discharge
in each layout. The thickness-weighted peak conductivity is 1.556 mm/h.
For the last column, divide half or all of the May 5, 2017 peak (10.703 mm)
by the full-column daily rate at 1 mm/h. This assumes sustained saturation
and unlimited supply. It describes the conductivity needed under those
conditions, without inferring a site value or changing the model. All eight
runs discharged zero that day. Increasing the rate alone cannot start a dry
pipe at the same entering state.

## Can uncertain operation times explain the closed-period flow?

For each [producer-log setting](https://doi.org/10.15482/USDA.ADC/27153825.v1),
keep only dates for which the setting holds throughout a symmetric window.
Discard incomplete windows at both record ends. Change dates interrupt both
settings. These are overlapping sensitivity checks.

| Days required on each side | Closed days | Positive days | B2 mm | Open days | Positive days | B2 mm |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 446 | 302 | 237.813 | 642 | 368 | 301.650 |
| 7 | 390 | 268 | 205.488 | 572 | 325 | 291.282 |
| 30 | 206 | 144 | 153.661 | 388 | 205 | 166.192 |

Both the December 29, 2015 closed peak and the May 5, 2017 open peak
survive the 30-day check. A zero-flow rule would discard substantial
measured water far from operation dates. The log cannot distinguish
overflow, other connections or undocumented settings. Keep free drainage
as a sensitivity control. Seek outlet and lateral elevations on the same
datum, dated board heights, a map of connected intakes and simultaneous
water levels near and midway between laterals. Those data could distinguish
low head from low transmissivity. The [sampler limitations](b2.md) still
preclude daily nutrient load scores.

## Numerical checks and exceptions

The [full-history checks](geometry-checks.csv) record OFE 1 tile depth,
the first and largest WAT differences by year and Julian day, 1,826-day
sums and water residuals. WAT rounds to 0.01 mm. Rust writes round-trip
single-precision values. The diagnostic reports both existing gates for
every run. The standard integration tests retain their assertions.
The parent release reproduced every daily CSV byte for byte.

**Hourly WAT exceeded 0.00501 mm for the 1 m / 15.2 m case.** On
May 13, 2018 (day 133), WAT printed 0.20 mm against Rust 0.19033153 mm.
Independent scratch traces recovered the following sequence.

* The first step on January 1, 2014 already had slightly different
  surface conductivities, Forest 1.236111075e-6 and Rust 1.236111189e-6
  m/s. Layer 1 liquid first differed January 3 at hour 1, 18.721642
  versus 18.721640 mm. This establishes early state differences. It
  does not identify one arithmetic operation as the cause in 2018.
* The first different withdrawal was May 7, 2018 (day 127), hour 1.
  Both had zero precipitation that day and no ice at the step. Layer 5
  held 38.198818 versus 38.199194 mm across the 38.199037 mm threshold.
  Bottom-connected thickness was 0.6 versus 0.8 m. Flow was 0.003484734
  versus 0.008334640 mm. On May 13 with 2.997 mm rain, hour 19 reversed
  the ordering at 38.202703 versus 38.198233 mm.
* Eleven hours differed. Adding the hourly depths in single precision
  before converting to mm gives different daily sums only on May 7
  (0.190332 / 0.195181), May 13 (0.195181 / 0.190332) and May 14
  (0.161232 / 0.166082). All three gaps are 0.004850 mm. The five-year
  sums before output rounding were 221.616790 / 221.621640 mm.
* With 0.9 m burial, each spacing gave 13 unequal hours. First and
  largest differences were July 13, 2015 at hour 12. At 10 m spacing
  the pair was 0.0590187483 / 0.0590187410 mm. At 15.2 m it was
  0.0255448194 / 0.0255448176 mm. The 1 m / 10 m control matched
  every hour. With identical inputs the native routine matched Rust
  on withdrawal, remaining wet thickness and all eight closing stocks
  at **182,600 of 182,600 steps** across modes and layouts.

**Three hourly histories exceeded 0.05 mm absolute cumulative water
residual.** Each day remained within 0.000173 mm. The scratch audit sums
the single-precision layer stocks in double precision before and after
each operation. It adds percolation input and subtracts deep loss for
the first balance. For the second it subtracts tile, lateral and surface
outflow after upward redistribution. Evaporation falls outside both.
The last column includes all remaining operations and output rounding.

| Hourly depth / spacing (m) | Five-year residual (mm) | Percolation (mm) | Drainage (mm) | Remaining (mm) |
| --- | ---: | ---: | ---: | ---: |
| 1.0 / 10 | −0.042054 | −0.039978 | +0.003017 | −0.005093 |
| 1.0 / 15.2 | −0.056436 | −0.040591 | −0.010872 | −0.004973 |
| 0.9 / 10 | −0.053196 | −0.040110 | −0.008255 | −0.004831 |
| 0.9 / 15.2 | −0.055399 | −0.042479 | −0.007797 | −0.005122 |

The largest single percolation and drainage discrepancies were below
0.000009 and 0.000004 mm respectively. Repeated single-precision updates
account for most of the residual. Retain the failures as regressions to
investigate before changing precision. They cannot explain the observed
flow deficits. No stock compensation or tolerance changes were made.

## Reproduction

Rust 2d5487f12a35cab7cfab59590c534de6eb599f15 and parent
7795f366ee0276f84c5a2240e555a0ad9a2c1652, Forest
86924d1f7728f2d5676e8e0584d0e38326ce1508. Start with the [integration
environment and tile replay](package.md#run-the-integration-checks).
Use a fresh destination each time. The [geometry replay](constraints.py)
reports the known failures above. Compare both CSVs to catch any change.
The [hourly audit](hourly_audit.py) builds only in scratch and verifies
that logging leaves native HBP and Rust daily CSV bytes unchanged.

```sh
p=docs/work-packages/20261212_tile_inlet
python3 -m unittest discover -s "$p"
python3 "$p/b2_steps.py" "$FOREST" "$TMP/tile" "$TMP/steps"
python3 "$p/constraints.py" "$FOREST" "$NATIVE" "$TMP/steps" "$TMP/geometry"
cmp "$p/geometry-checks.csv" "$TMP/geometry/checks.csv"
cmp "$p/geometry-scores.csv" "$TMP/geometry/scores.csv"
python3 "$p/hourly_audit.py" "$FOREST" /workdir/WEPP-WQ "$TMP/geometry" "$TMP/audit"
```

Workspace tests (287), the five package tests and the standard integration
replay passed. All six WQ control histories including Indian Head
`indian_spray` matched the saved daily, carbon, surface and ledger files.
