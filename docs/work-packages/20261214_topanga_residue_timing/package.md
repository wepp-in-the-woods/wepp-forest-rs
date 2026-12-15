# When should unused residue water enter the soil?

**Investigation complete.** The current hourly model creates a peak from
the time it does the daily accounting. On undisturbed Topanga hills, the
last hour had the highest surface return on **99.73%** of return days.
Giving the same top layer an even share each hour reduced that fraction
to **5.35%**. Over 45 years this reduced mean runoff by **0.60%** and
mean hillslope sediment delivery by **22.49%**.

**Follow-up.** [Validation against three gauges](../20261214_residue_validation/package.md)
found lower Cedar storm errors but larger annual peak errors at Blackwood
and South Fork Bull Run. Even release and overnight storage remain
experimental. No production model was changed.

![Same-start hourly return on Hill 106 and full-history runoff and delivery changes on the 131 undisturbed controls](timing.png)

## Why hour 24 matters

The [cover investigation](../20261214_topanga_cover/package.md) changed
how much water residue could intercept. Here we leave that capacity
formula intact and vary what happens to the water left after evaporation.

In Forest, IDAT removes intercepted rain before calculating storm excess.
WATBAL_HOURLY allocates net infiltration over 24 steps. Its comment at
lines 608–611 explains that ET runs in the last step to evaluate it once
per day. EVAPPM lines 464–475 describe the top-layer credit as a water
balance correction. Both blocks date to at least `c70bad57b7` in 2020.
They specify no physical drainage time. The credit comes after the last
percolation call and before the surface excess check. MIXPEAK uses the
largest hourly return rate to compute a peak that also drives erosion.

The [earlier Forest investigation](https://github.com/wepp-in-the-woods/wepp-forest/blob/23918d27f54dde8e45ee55b244080f1091fec517/docs/work-packages/20261007-channel-discharge-closure/hour24-attribution.md)
also found that some late saturation would remain without that credit.
We changed the input to the soil and reran percolation, lateral flow
and surface overflow. We never assumed that all released residue water
had reached the surface.

## Same opening state

On each control day with unused intercepted water, the Rust scratch build
copied the original soil layers, recalculated that day's balance with
an even release, then restored the layers before advancing the original
history. Diagnostics left every original daily and event record
byte-identical. This isolates the immediate change in **surface return**.
Direct storm runoff was already calculated. This comparison uses all
original return days with residue release, with no peak cutoff.

| Controls | Days | Lower return peak | Higher | Median change (mm/h) | Median absolute change in return depth (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Undisturbed | 20,624 | 20,567 | 57 | −1.2791 | 0.0091 |
| Burned | 3,727 | 3,462 | 265 | −0.2658 | 0.00093 |

The [matched runs](matched.csv) include 108 undisturbed days that
lost return entirely. Another 26 days gained return. Some peaks rise
when the release reaches a soil profile that was wetter earlier in
the day. The largest absolute change in undisturbed return depth was
1.154 mm.

### Two storms with a large sediment response

* **Undisturbed Hill 106, 15 February 1986, OFE 1.** Rain was 64.7 mm.
  Of 1.886812 mm intercepted by residue, evaporation consumed 0.670339 mm.
  The remaining 1.216473 mm entered the surface layer either all at once
  or at 0.050686 mm per hour. With the same opening storage (212.348998 mm),
  daily runoff was 43.252572 mm in both cases. The peak fell from 2.980141
  to 1.842970 mm/h and sediment delivery from 0.015665 kg/m to zero.
  Both runs produced only surface return. See [all 24 hours](hourly.csv).
* **Undisturbed Hill 83, 24 January 1995, OFE 1.** With identical entering
  stocks, daily runoff changed from 69.218010 to 69.218032 mm, peak
  from 4.356239 to 2.985049 mm/h and delivery from 26.941 to 2.934 kg/m.
  The daily water balance alone would miss this effect.

The [event replays](events.csv) also show the influence of earlier days.
On undisturbed Hill 95, 31 October 1987, the peak fell from 41.678 to
40.454 mm/h when only that day's schedule changed. Applying the change
from 1980 produced 17.245 mm/h. This was the largest continuous peak
change among controls under even release. Most of that difference
requires the preceding history.

## Four alternatives in full histories

For each day the scratch models compute the same potential soil
evaporation as the production Penman–Monteith path, using weather, solar
radiation and the current plant. They reserve the smaller of available
residue water and nonnegative potential evaporation. Soil-limited ET
and root uptake still run once. Negative potential on 48 control
hill-days remains in the existing ET calculation and is excluded from
the pool distributed here.

| Mode | Allocation of excess over the evaporation reserve |
| --- | --- |
| Current (`legacy`) | Credit the first layer after the last percolation step. |
| Even (`uniform`) | Credit the first layer after each percolation step in 24 equal shares. |
| Infiltration (`input`) | Add to net infiltration before the hourly split. This also changes layer allocation and percolation order. |
| Rain-weighted (`rain`) | Credit the first layer after percolation in proportion to integrated DISAG intensities in each balance hour. The event starts at the computational origin. |
| Overnight (`retain`) | Keep water on residue up to existing capacity. Prior water occupies capacity before new interception and remains available to evaporation. Distribute any remaining capacity overflow evenly. |

The first three alternatives retain same-day drainage. The last tests
a storage limit with no free drainage. The residue pool starts empty,
persists across years and enters the closure calculation. It peaked at
1.965 mm and ended empty on every deck. This is a limiting case.
[Kozak et al.](https://www.ars.usda.gov/ARSUserFiles/3495/72.%20Joe_kozak_HP_fulltext.pdf)
describe event-end storage on residue and evaporation from partially
wet residue. Their formulation motivates testing persistence. It does
not establish the residence time for Topanga.

### Results on the 131 undisturbed controls

| Schedule | Last hour highest | Mean 45-year runoff (mm) | Mean 45-year delivery (kg/m) | Median daily peak change |
| --- | ---: | ---: | ---: | ---: |
| Current | 99.73% | 4,231.40 | 619.10 | — |
| Even | 5.35% | 4,206.11 | 479.84 | −40.37% |
| Infiltration | 5.45% | 4,156.33 | 475.65 | −41.49% |
| Rain-weighted | 4.40% | 4,190.24 | 495.47 | −36.48% |
| Overnight | 5.59% | 4,122.30 | 476.74 | −41.84% |

The hour-24 percentage counts days when return in that hour exceeded
all 23 earlier hours, among days with positive return under that schedule.
The [daily peak comparison](peaks.csv) uses the same
20,338 control events with an original IRS peak at least 0.36 mm/h,
positive return and residue release. This includes mixed peaks.
Totals in [balances](balances.csv) weight hills equally and include
all days. Channel routing was outside this study.

* Even release lowered total delivery on all 131 undisturbed controls.
  The median hill decreased by 17.42%. The mean runoff decrease of
  25.29 mm accompanied increases of 15.46 mm in lateral flow and
  15.48 mm in deep percolation, and a 5.64 mm decrease in ET.
  On 133 burned controls the change was smaller, −0.02% in runoff
  and −0.58% in delivery.
* Rain weighting put the greatest return in the **first** hour on
  14.14% of undisturbed return days and introduced 2,503 new runoff
  days. The even release introduced 19. A storm clock attached to
  residue alone conflicts with the uniform timing of other soil input.
* Overnight storage reduced undisturbed runoff by 2.58%. It also
  affected subsequent interception, transpiration and storm runoff.
  The infiltration alternative modified the depth of application as
  well as timing. Neither isolates the scheduling change as cleanly.

### What happens to the cover reversals?

The [paired comparison](cover.csv) keeps the original ±0.01 rill and
interrill cover changes. A reversal means that increasing cover raised
the peak or decreasing cover lowered it. For undisturbed peaks, 37,186 of 43,066 original
pairs moved with cover. With even release, 23,967 of 39,654 moved
with cover and three tied. Of the original 37,186 reversals, 33,781
remained eligible. Their median absolute response fell from 0.06730
to 0.000067 mm/h. The sum of their absolute responses fell by 85.50%.
The small residual signs should carry less weight than the magnitude
of the resulting peaks and erosion. Undisturbed twofold peak outliers
rose from 7 to 11 on the respective eligibility screens.

Even release left 40,450 of 45,329 eligible undisturbed runoff changes
moving with cover. It addresses peak concentration while leaving other
effects of cover on the water balance. Infiltration produced only 827
strict peak reversals but 19,389 exact ties. Do not select a schedule
by minimizing reversal counts.

## Verification and reproduction

Rust `83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4` and Forest
`23918d27f54dde8e45ee55b244080f1091fec517`. We used the 264 controls
and 528 eligible cover mutations from the [frozen study](../20261214_topanga_mutations/package.md),
preserving the soils, sidecars, PM parameters and hourly mode. All
3,960 Rust histories and 792 native even-release histories span
1 January 1980 to 31 December 2024. The original Rust daily output
was byte-identical with and without the instrumentation.

* [History totals and maximum daily changes](histories.csv) use
  unrounded Rust values. The worst daily absolute closure residual was
  0.000274 mm on undisturbed Hill 67, 1992 day 342. Full-period absolute
  residuals were below 0.786 mm. Closure uses all water inputs less
  runoff, ET, lateral flow, deep loss and storage change, including
  canopy, snow, profile and any residue pool. The largest daily pool
  discrepancy was below 0.000008 mm. The 24 hourly depths reproduced
  each day's return in the model's arithmetic.
* In [native even-release comparisons](parity.csv), maximum gaps were
  0.000179 mm for daily runoff, 0.000120 mm for an hourly return,
  0.017216 mm/h for peak and 0.000608 kg/m for delivery against
  ELEMENT at 0.001 kg/m precision. The largest peak gap remained on
  undisturbed Hill 114, cover plus, 1995 day 3. Forest gave 69.528882
  mm/h and Rust 69.511667 mm/h. The other three alternative schedules
  were tested only in Rust.
* Dates in tables are YYYYDDD. Pair by scenario, hill, case, OFE 1,
  calendar year and Julian day. The cover screen requires a control
  of at least 0.01 mm runoff or 0.36 mm/h peak and a positive mutant
  value for the corresponding metric. Matched rows must pass the
  screen in both schedules. The totals have no such screen.
* From the Rust checkout run
  `bash docs/work-packages/20261214_topanga_residue_timing/run.sh /path/to/topanga-mutations.XXXXXXXX`
  with the original mutation study workspace. The [runner](run.sh)
  uses GNU Fortran, Cargo and Python with NumPy, pandas and Matplotlib.
  Allow about 30 GB. All code substitutions are confined to fresh
  scratch copies. The runner checks eight tables.

**Next action.** Seek direct measurements of residue wetting and
drainage to constrain the release time. The watershed comparisons
do not establish that actual drainage is uniform.
