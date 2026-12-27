# Where the flood response changes

[Plan](plan.md) · [Control recipe](control.sh) · [Original control](../d5/README.md) · 27 December 2026 UTC

Use the same 12,800 m² Blackwood plane throughout. Differences below are 0.5 m minus 1 m soil at fixed 0.5 m surface spacing. Positions start at the upper edge. In the [38-day ledger](days.csv), depths are mm over the plane, liquid excludes the immobile reserve and column labels are counts. The three continuous histories begin in January 1980. Ice is gone before the storm.

## December builds a different liquid profile

The finer soil already holds 0.0049 mm more liquid at the end of December 1. The small net masks offsetting depth differences. At opening on December 16 the plane has +0.877 mm in 400–600 mm and −0.604 and −0.315 mm in the next two layers. Free space below the mobile layer affects how much water moves down. Over December 16 the finer grid sends 0.294 mm less across 400 mm, even though the intake histories agree to roundoff. The [front record](front.csv) gives daily downward amounts at 200 and 400 mm and the net lateral divergence of the intervening layer. Its position measure is the first spatial moment of opening mobile fraction divided by its sum, blank if none. A change in centroid can include local recharge.

Monthly cumulative terminal divergence crosses 0.1 mm at the end of December 20 hour index 9. After +0.0044 and +0.0433 mm on the 18th and 19th, the 20th adds +0.1803 mm. The gap grows on recession, pauses on the 25th and 26th, then increases by 0.4123 mm on the 29th. The 200–400 mm layer accounts for both increments to four decimal places. No other layer changes either daily terminal depth by as much as 0.000000014 mm. On the 30th and 31st that layer starts filling completely in more places. The upper layers then carry part of the discrepancy. At January 1 opening the six layer differences are +0.235, −0.300, −0.461, −0.623, +0.091 and −0.235 mm. The −1.294 mm total follows +1.300 mm of December lateral flow, very similar ET and the small initial offset.

![December fronts, signed storage and flow differences](december.png)

## The local reversal precedes the surface response

[Hourly strip ledger](strip.csv) for [36,37) m, in local mm. Use column 37 or combine 73 and 74. Multiply each layer draw by donor area, subtract arriving volume W[2], cancel the common face, and divide by 160 m². Inlet and outlet are the two exterior crossings over this same area. K[0] is surface intake. The independent check uses the change between opening W and closing F minus root draw.

| Soil | Opening | Intake | Net lateral | Basal | Soil ET | Return | Closing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 m | 409.941575 | 170.816826 | 30.316063 | 0.018550 | 0.002103 | 0 | 550.421684 |
| 0.5 m | 408.588216 | 158.804683 | 14.592884 | 0.018550 | 0.002103 | 0 | 552.779362 |

The opening difference includes −1.353351 mm at 200–400 mm and −0.0000025 and −0.0000049 mm in the top two cells. The deeper three match. The third layer fills by hour 5 on both grids. Its daily downward loss is only 0.01855 mm in each. The fine strip loses less laterally each hour through hour 6 and ends that hour 0.09845 mm wetter. By hour 10 it has 0.9002 mm less top-layer space. Intake differs at roundoff before then, falls by 0.08792 mm in hour 10, then by 0.58045 and 1.02796 mm. The daily net lateral difference of −15.723 mm splits into −14.238, −0.747 and −0.738 mm in the top three layers. The initial deficit at depth eventually matters through shallow drainage and surface acceptance.

![January 1 fronts and hourly differences](january.png)

## Where that water goes

[Band ledger](bands.csv) gives contributions in mm **over the full plane**, including each 1 m interval on January 1. For a local depth, multiply by 80 divided by band length in m. Route surface export as outgoing minus the upstream transfer, accounting separately for change in transit. The signed external soil term is the remaining between-hour change, including the daily frost update. Pond includes retained and moving surface water. The charts use individual color scales to resolve the location of each change. December intake differences are at arithmetic precision.

| Band, m | Opening | Net lateral | Intake | Closing | Net surface | Pond change | Transit change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0–20 | −0.825 | −0.396 | 0 | −0.429 | 0 | 0 | 0 |
| 20–40 | +0.254 | +0.315 | −0.235 | −0.295 | +0.033 | +0.202 | +0.0003 |
| 40–60 | −0.866 | +0.005 | +0.873 | +0.0004 | −0.876 | −0.005 | +0.010 |
| 60–80 | +0.143 | +0.097 | −0.043 | ≈0 | +0.044 | −0.022 | +0.024 |
| Plane | −1.294 | +0.021 | +0.595 | −0.724 | −0.799 | +0.174 | +0.034 |

The [36,37) strip is a poor proxy for the whole plane. The next two metres take in 5.580 and 1.500 mm less locally, then [39,40) and [40,41) take in 0.317 and 1.369 mm more. Over 40–60 m added intake almost exactly fills the initial shortfall. Surface export rebounds by 0.529 mm on January 2. Over January 1–7 the difference is −0.270 mm with +0.238 mm additional surface storage, +0.039 mm intake and a small return difference. January 7 closing liquid still differs by −1.283 mm.

## Verification

[Archive reduction](archive.py) repeated the 20 primary and six extension summaries, time and surface controls, repeat comparisons, all 28 groupings and nine crossed runs using private regular files. Compare the [hash manifest](manifest.csv) with [D5 inputs and methods](../d5/methods.md). Original hourly traces covered 1994 days 299–300, 1997 day 1 and 1999 day 329. The [observer](instrument.py) adds hourly contact rates, receiver bounds, actual depths and daily stocks from December 1 to January 7. On all three grids daily WAT and PASS and hourly HBP match by bytes, as do the parsed January 1 W, K, P, G and F arrays. The six thicknesses are 100, 100, 200, 200, 200 and 170 mm to REAL precision.

[Trace checks](trace.py) and [common intervals](localize.py) use binary64 epsilon times arithmetic count and stock or flow scale. See the [original storm audit](event_audit.csv) and [extended audit](series_audit.csv). Link error is in m³, column and layer errors in m, and hill error in m³. Drift is the signed sum. The 255,360 column-hours have a maximum absolute pre-evaporation layer residual of 5.56 × 10⁻¹⁷ m or less. In the tables s and n number opening storage and lateral divergence from the surface, down and up denote contacts at the bottom of that layer. Restricted counts intervals with a reduced vertical ceiling, even when the full potential was never requested. Full uses the closing liquid limit.
