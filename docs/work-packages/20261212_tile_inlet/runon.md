# B2 review of rainfall, runon and soil uncertainty

**The earlier Forest work left a direct runon connection unresolved.**
It tested how much runoff one modeled slope could generate, how much that
slope's runoff could contribute to the observed outlet, and what happens
when rain is concentrated on part of the field. None of those tests
routed runon from an upslope contributing area into a tile intake or trench.

This is the same Wood County ECB-WQ B2 subsurface outlet. On April 5–7,
2017, the reported depths were 20.066 mm rain, 11.700 mm B2 tile,
13.449 mm B4 tile and zero at the B1 surface flume. The paired tile
response makes this a useful event to investigate. B1 measures water
that reached its flume. Water intercepted upstream could miss that flume,
and surface and subsurface contributing areas differ. The documented
surface riser at A3 cannot establish a B2 connection.
See the [field methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC12065054/)
and [release](https://doi.org/10.15482/USDA.ADC/27153825.v1).

## What we did in Forest

Reviewed the scripts, results and tracker under
[the measured-field package](https://github.com/wepp-in-the-woods/wepp-forest/tree/86924d1f7728f2d5676e8e0584d0e38326ce1508/docs/work-packages/20261206_weppwq_measured_fields).
The [audit](review_runon.py) reads the archived numbers directly. These
are historical revision 5 studies. The later studies used a 2009–18
history and scored October 2015 through September 2018. The original
selection used inferred open days in WY2016–17 and checked WY2018.

| Forest work, commit | What moved | What remained unresolved |
| --- | --- | --- |
| Calibration and spin-up, c630535d3, 25e4c8d30 | Repeated 81 combinations of profile depth, basal conductivity and pipe layout. Earlier starts and contrasting initial saturation retained the selected combination. | The selection optimizes a monthly score. Neither the soil nor the pipe survey was measured at B2. |
| ET, perched flow and percolation, f84d56f1f, 0f58438b4, 5426361f2 | PMET variants moved discharge. The isolated perched-flow study drained connected test profiles. April 2017 had 8.99 mm of downward percolation across 1 m in the control. | No wet band activated the pipe in April. The perched study changed none of the 1,096 scored daily tile depths. Vertical passage through pipe depth does not establish lateral connection. |
| Spatial concentration, b06ca5e50 | On warm days 25% of the field received 1.5× or 2× rain. The rest received 5/6 or 2/3 to conserve precipitation. April 5–7 tile flow rose to 0.303 or 1.413 mm. | The wet quarter still went through interception, infiltration and matrix drainage. At 2×, April reached 11.00 of 41.64 mm and July fell to 13.86 of 45.46 mm. |
| Evaporation and outlet attribution, 7629f5900, 2372485f2 | With half potential bare-soil evaporation, three-year tile flow was 415.24 mm. Adding the fitted 19.11% of simulated surface runoff gave 452.93 mm. Adding all gave 612.45 mm against 542.87 observed. | The assignment subtracted the same water from modeled surface delivery after simulation. It did not feed back on soil stocks. Assigning all runoff worsened daily RMSE from 1.385 to 1.710 mm/day. April 5–7 had no generated runoff to divert. |
| Storm duration, 3b6ea0acc | Compressed each April wet day from six hours to as little as ten minutes at fixed depth. April 5–7 yielded at most 0.125 mm runoff with half evaporation demand, 0.091 mm with original demand. | Even sending all 0.125 mm to B2 supplies only about 1% of measured discharge. The old WAT rain total of 20.07 mm reflects daily output rounding. |
| Soil and storm interaction, 5555d470a | Crossed four effective surface conductivities, two till depths and two basal conductivities with six-hour and 30-minute storms. | Maximum April 5–7 combined flow at the fitted share was 0.572 mm. Even taking all runoff, the largest simultaneous tile plus runoff was 1.183 mm. The two component maxima came from different cases. |

The Forest tracker parked further fitting. The later hydraulic correction
added an hourly capacity limit and a connected perched branch. Current
Rust [tile withdrawals](../../../src/continuous/soil.rs) still draw from
eligible soil layers. The single-OFE B2 deck has no contributing upstream
OFE. A short circuit from ponded runon to the outlet would require a
separate connected pathway.

## How strongly do our assumptions affect that conclusion?

The Soil-5 OH0007 profile is a proxy. [Blevins and Wilding, Research
Bulletin 1006, Table 5 and pp. 21–24](https://www.bgohio.gov/DocumentCenter/View/1103/Hoytville-Soils-PDF)
report horizon summaries for selected Hoytville soils and a separate
drainage experiment. The latter gave an auger-hole estimate of 0.005 in/h
and an open-drain equivalent of 0.82 in/h from field drawdown. The
164-fold difference illustrates how scale and measurement method matter.
These are different estimates from another site. Neither is a B2
measurement or a confidence limit. The field equivalent could itself
include fast paths.

[Scratch experiment](soil_sensitivity.py) crosses two textures, two
basal conductivities, three tile conductivity treatments and both balance
modes. It reruns each entire 2014–18 history with the [integration
fixture](package.md#water-and-schedule), retaining the six-hour storms
and original evaporation. It changes no production parameters.

* Compare library sand and clay to a synthetic profile from Table 5 mean
  thicknesses and texture, ending at 1.35 m. Preserve the original
  organic matter, CEC and rock fractions at each depth. The surface
  effective input remains 4.45 mm/h. WEPP rederives soil properties.
* Compare basal leakage inputs of 0.01 and 0.001 mm/h from the earlier
  Forest sensitivity. The basal input controls downward escape.
* Use the derived layer conductivities or supply the tile routine alone
  with a uniform unfrozen equivalent of 0.127 or 20.828 mm/h, retaining
  each layer's relative frost adjustment. Continue to update storage
  and later fluxes at every step. The substitutes do not change the
  vertical conductivity inputs. No bypass is included.

[Three-year tile totals](soil-sensitivity.csv) range from 49.332 to
599.842 mm against 542.871 mm measured. At most 146/676 positive days
fell within ±50%, or 119/368 for inferred open days separately. One
case gave 544.371 mm and only 46/676 days in band. Matching volume
alone cannot identify the soil or pathway.

| 2017 window | Rain mm | B2 mm | B4 mm | Range of tile + all runoff mm | Runs with enough water in total |
| --- | ---: | ---: | ---: | ---: | ---: |
| April 5–7 | 20.066 | 11.700 | 13.449 | 0–0 | 0/24 |
| May 4–6 | 64.745 | 22.275 | 14.597 | 1.406–13.912 | 0/24 |
| July 10–12 | 40.564 | 17.221 | 7.344 | 3.773–26.653 | 8/24 |

[Event rows](runon-events.csv) count each run's OFE 1 tile and surface
outflow once on the same modeled area. This generous bound allows all
runoff to be reassigned within three days. It says nothing about runoff
generated outside that slope or intercepted before it reaches the
surface outlet. Even excluding all four balance exceptions below, the
April and May conclusions hold.

For an independent area check, supplying all April 5–7 flow with new
runon alone would require a connected source area times its runoff
fraction and capture efficiency equal to **58.3%** of the B2 drainage
area under uniform 20.066 mm rain. A quarter of that area yielding all
of its own rain would provide at most 5.017 mm. A small receiving
depression can collect from a much larger source area. Antecedent
storage release would reduce the new-water requirement. The ratio
cannot determine how much came through an inlet.

## What would separate the explanations?

Prioritize the earlier Forest data request for April 1–15, 2017. Include
10-minute rainfall, 30-minute B2 and B4 discharge and stage, clock and
quality flags, board and tailwater elevations, lateral survey, field
depressions, potential intakes and contributing area. Look for local
ponding and shallow heads at the pipe and between laterals. Matching
the rise in tile discharge to ponding while heads remain below the pipe
would favor a fast connection. A rising head could also release older
water. The [sampler limitations](b2.md) prevent timing that distinction
from chemistry timestamps alone.

If testing a bypass, first separate upstream runon from local rainfall.
Use only intercepted runon, debit it from its donor once, and route the
remainder through the existing surface and infiltration balance. Track
incoming solutes separately from matrix withdrawals. Compare against a
no-connection control with the same soil, forcing and history. Keep
field fitting parked until there is evidence for a contributing area.

## Separate checks on the public outlet record

The [three release files](https://doi.org/10.15482/USDA.ADC/27153825.v1)
provide the producer notes and daily discharge. I found no B2-specific
pipe survey, stage or head series, board levels or collection intervals
in that release or the Forest archive. Using the B1 and B3 logs for
their respective paired outlets, both report closure June 6, 2018.
B3 reports opening August 5 and B1 September 12. During August 6 to
September 11 B2 recorded 0.127 mm and B4 zero despite 144.678 mm rain.
The nearest positive B4 dates were July 22 and September 25. There
were eight B2 sample timestamps and none at B4 during the split.
The zeros span the operation dates. They do not isolate the effect
of opening the structures. Earlier B3 log entries contain out-of-order
dates and a duplicate. No correction or extrapolation was applied.

[Outlet check](outlets.py) uses the original fixture as **one conditional
case**. Using the largest simulated conductivity for each layer,
the largest thickness-weighted mean over any contiguous suffix is
1.556 mm/h. At 1 m depth and 10 m spacing this bounds the connected rate
at 2.60415 mm/day. Even crediting the whole profile transmissivity in
the perched formula at 1 m head gives only 2.092 mm/day or less.
Allow 2.605 mm/day inflow every day. Full 0.10 m laterals on that grid
hold at most about 0.786 mm per field area, using pipe cross section
divided by spacing. This excludes mains, soil, ditches and other
storage. The assumed grid and conductivity remain unverified.

Starting full, use the daily allowance and stored water to meet measured
discharge, then retain any remainder up to pipe volume. A second check
finds the largest cumulative excess above the allowance over any
contiguous interval. That excess is the minimum storage needed if
no other inflow is allowed. The [tests](test_outlets.py) compare both
calculations to exhaustive small cases.

* December 27–30, 2015 discharged 40.989 mm. Under the assumed inflow
  cap it would take 30.569 mm carried into the event. Pipe volume alone
  cannot provide that much. A different soil could change the inflow cap.
* On 40 of 65 B2 days above the allowance in the scored period, B4
  also exceeded that depth. In 2019–22 the corresponding count was
  49 of 83. The later dates are an observation check only. No later
  operation state or simulation was assumed. [All windows](outlets.csv)
  report first and peak values and cumulative shortages for the
  full target and half the target. Windows overlap.

## Verification and reproduction

Rust 632c4d6d34f91a1227df258f6e36b30f2f5e30a1, Forest
86924d1f7728f2d5676e8e0584d0e38326ce1508. Use the [integration environment,
release build and tile replay](package.md#run-the-integration-checks).
The first command below downloads the three pinned files if absent.
The scratch soil build reuses the native driver from the step check.
The archive audit verifies published tables without rebuilding revision 5.

```sh
p=docs/work-packages/20261212_tile_inlet
python3 "$p/timing.py" "$FOREST" "$TMP/tile" "$TMP/ecb"
python3 "$p/b2_steps.py" "$FOREST" "$TMP/tile" "$TMP/steps"
python3 "$p/outlets.py" "$TMP/ecb" "$TMP/steps" "$TMP/outlets.csv"
python3 "$p/soil_sensitivity.py" "$FOREST" "$TMP/tile" "$TMP/steps" "$TMP/study"
python3 "$p/review_runon.py" "$FOREST" "$TMP/ecb" "$TMP/study" "$TMP/events.csv"
cmp "$p/outlets.csv" "$TMP/outlets.csv"
cmp "$p/soil-sensitivity.csv" "$TMP/study/soil.csv"
cmp "$p/runon-events.csv" "$TMP/events.csv"
python3 -m unittest discover -s "$p"
```

The 287 workspace tests and standard tile replay passed. All 547,800
identical-input steps matched native DRAIN at single precision, including
the eight closing stocks. The modified conductivity cases are scratch
experiments. The native comparison covers the routine at the same state,
not an independently evolving Forest history. The first and largest
observed daily differences and totals are in the soil CSV. Flow outputs
use round-trip single precision in mm. The two event-day columns and
five-year balance diagnostics repeat for both scoring groups.

Every daily water residual was below 0.000215 mm. Four hourly experiments
exceeded the 0.05 mm cumulative tolerance with the 0.001 mm/h base.
For auger and drawdown respectively, the library profile gave −0.062021
and −0.050580 mm and the regional profile +0.051402 and +0.050268 mm.
The same scratch substitutions on parent 2d5487f reproduced all four
daily files byte for byte. Retain these exceptions with the
[earlier precision review](geometry.md#numerical-checks-and-exceptions).
