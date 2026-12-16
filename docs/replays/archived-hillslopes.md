# Archived hillslope comparisons

[Comparison index](README.md) · [Current CLI](../user-guide.md)

These results apply to the revisions identified below. Run commands from the repository root.

## M5 archived hillslope replay

Build with `cargo build --release --locked`, then run
`python3 tools/replay_real.py ../wepp-forest NEW_DIR --validate`.
The original inputs and dated hillslope executable come from Forest
`b96bfced25b7388e930100693f5549df93375a99`. P325 and the Charleston road benchmark use the mixed-snow
reference `b84898a8f992a818bf0a4fcc82d6610329b4bcb0`. The replay
reconstructs its sources from the archived `src` and `fpm-src` trees and
`tools/p325-local-winter-water.patch`, verifies both complete Git tree IDs,
then builds with `make -C src -j8 FC=/usr/bin/gfortran wepp_hill`.
A checkout containing the dated commit suffices. To run with the original
verified binary instead, append `--mixed-snow-hill /path/to/wepp_hill`.
Its SHA-256 is `0bbcd01bc1418954f2ca5af5e946c8e86f0b7f91fe07909e21f3bcbcea1db502`.
Each case records its actual reference commit and executable hash in
`NEW_DIR/report.json`. The remaining archived cases use the dated hillslope.
The channel reference `2219599f` applies to watershed replays.

At e334e66 the three-year delicate-game P165 run matched all 1,095 daily and
72 element keys with zero outlet events. On year 1 day 139 the two-decimal
Forest WAT prints 95.40 mm of soil water versus 95.405045 mm in Rust.
Increasing only the reference output precision gave 95.4049835 mm.
P326 and P962 completed 2,192 and 6,210 days in Forest, with seven and zero
outlet events respectively. Both Rust runs stopped opening wepp_ui.txt.
Its absence selects daily WATBAL in Forest. H5 is a reference failure on
OFE 1 on August 25, 2025, where EVAPPM receives NaN dew point from climate
line 2079. The Charleston road benchmark is a separate 16-year,
three-OFE comparison. The dated Forest release produced 17,532 daily OFE rows and 441 outlet
events. The baseline Rust executable stopped at its CLIGEN 4.31 header.

The daily balance now runs P326 from 2020 through 2025 using the five
archived files. On January 1, 2020, the dated executable entered EVAP from
WATBAL. Rust reproduces 0.751373 mm transpiration, 0.220110 mm residue
evaporation and 0.001671157 mm deep percolation. The full history has all
2,192 daily keys, 151 element records and seven outlet events. The maximum daily
runoff difference is 0.0000304 mm on December 27, 2022. On December 18,
2025, 15.48342 mm of daily return flow joins 3,802.06 seconds of positive
storm excess. Including it in HDRIVE changes the peak from 34.258
to 18.06813 mm/h and exported sediment from 0.19436 to 0.03331 kg/m.
Forest prints 18.068 mm/h and 0.033 kg/m. INPUT accumulates the 0.2 m
boundaries before differencing them for the water balance. In the reference
the fourth and tenth layers are 0.200000018 and 0.200000048 m thick.
On February 10, 2022 the resulting P326 storage is 960.03534 mm in Rust.
Forest holds 960.03497 mm and prints 960.03 mm. The Rust boundary output
and archived-format Forest pass agree on all 2,192 dates, including three
positive surface-volume days and 136 lateral-flow days. On December 18,
2025 the surface volumes are 116.181305 and 116.18 m³, and the five-class
sediment totals are 8.730301 and 8.730207 kg (Rust and Forest).

P962 runs its 17-year corn/soybean rotation, including tillage, planting,
growth, harvest and residue carry. Both engines produce 6,210 daily rows,
408 element rows and zero runoff events. On June 1, 2008 (day 153), the
release gives LAI 0.005754, root depth 0.029175 m and biomass 0.0009022
kg/m². The largest soil-water difference against the unrounded reference
is 0.00289 mm on August 11, 2012. The dated P26 reference divides by zero in PROFIL on OFE 3 at two
coincident profile ordinates. Rust reports a slope-point ordering error. Charleston reads its 4.31 CLIGEN and 97.3 management files. Its road OFE
has a day-152 blade operation. FILL and FOREST plant on day 121 each year.
Native PTGRP clears structural biomass and root mass at planting while
retaining living interception mass. On year 1 day 123, FILL and FOREST
start with 0.000143818 and 0.00756563 kg/m² of aboveground biomass.
Their roots reach 0.000678843 and 0.00998663 m. The day-258 date enables
senescence after the heat threshold. In year 3 this occurs on day 342.
On year 1 day 297 the incoming sediment deposits within OFE 3. Integrating
the deposition rate through that steep segment closes the numerical flux
check. The Charleston replay compares all 16 years against the selected
mixed-snow reference, with 17,532 daily OFE rows, 2,394 element rows and 441
outlet dates in each engine. On year 9 day 60, bare OFE 1 receives 35.50 mm
of rain. OFEs 2 and 3 each release 16.30 mm of stored snow, bringing liquid
input to 51.80 mm in both Rust and Forest b84898a. The historical b96bfced
executable reported 35.50 mm on those snow-covered OFEs.
At Rust d9316fc on year 10, August 17, road-surface sediment leaving OFE 1
was 3.281 kg/m against 6.900 kg/m in Forest.

For the [vendored diagnostic hillslopes](../../diagnostics/hillslopes/README.md), run
`python3 tools/replay_local.py ../wepp-forest NEW_DIR --archive diagnostics/hillslopes/cloud`.
Each manifest pins the project inputs and sidecars. The refuge P1 canopy
input is 89.0. Forest bounds that value before computing 0.493412 kg/m²
initial biomass. With the same bound, Rust completes the 2,192-day history,
including all 144 element records. Across P1, P165, P23 and P11 the scheduled
element reports reproduce Forest's precipitation column on all 1,539 keys.

Three production decks extend the geographic range of the local replay.
The climate labels below come from the archived CLIGEN station headers.
Precipitation and freezing-day statistics use the actual daily forcing for
the replay period. A freezing day has a daily minimum below 0 °C.

| Project and hillslope | Climate station | Replay period | Mean precipitation (mm/year) | June–August share | Freezing days/year |
| --- | --- | --- | ---: | ---: | ---: |
| Declassified-ruse P22 | Palma de Mallorca, Spain (39.56° N, 2.63° E) | Simulation years 1–30 | 421 | 8.1% | 0.5 |
| August-settler P130 | Tahoe, California (39.17° N, 120.15° W) | 1980–2023 | 1,442 | 2.5% | 179 |
| Plastic-bundling P1 | Middlebourne, West Virginia (39.48° N, 80.87° W) | Simulation years 1–120 | 1,147 | 29.8% | 119 |

At Rust `e8838c9` and Forest `421330687` all 70,857 daily keys matched.
On Palma P22, Rust and Forest both recorded nine outlet events, and the
largest daily runoff difference was 0.00002 mm. Tahoe P130 recorded 2,446
outlet events in Rust and 60 in Forest, with 52 shared dates. On October 16,
2016, Rust produced 91.23951 mm of runoff and Forest 17.33455 mm.
Middlebourne P1 recorded 69 outlet events in Rust and 77 in Forest. On
December 30 of simulation year 38, Rust produced zero runoff and Forest
18.22713 mm. Both Forest references gave the same daily runoff values on
these events.

At Forest `d90359b3c`, the Tahoe density correction restored matching
daily, element and outlet dates. With the archived density settings, the
first 1 mm snowfall now supplies 1 mm of water equivalent in both models.
October 16 runoff is 20.45136 mm in Forest and 20.451363 mm in Rust.
[Forest density regression and 44-year replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/d90359b3c/docs/work-packages/20261211_snowfall_water_equivalent/package.md)

The local replay builds Forest `1ae4b17f0` for Tahoe and Middlebourne.
Both models now adjust the CLIGEN wind speed for snowmelt using a real
one-sixth exponent. On the Middlebourne event above, Forest releases 63.34 mm
of liquid and produces 10.54492 mm of runoff. At Rust `69874bc`, the corresponding values were
42.15422 mm and zero runoff. Resetting the perennial senescence-day counter
at the year boundary, as Forest CONTIN does, restores year 38 winter canopy
cover to 19.98%. Rust then gives 63.343605 mm of liquid and 10.544918 mm of
runoff. The two models match all 43,829 daily, 2,951 element and 75 outlet
keys. The largest daily runoff difference over 120 years is 0.000015 mm. Tahoe matches all 16,071 daily, 1,081 element and
29 outlet keys with this correction.
[Forest wind-height regression and Middlebourne replay](https://github.com/wepp-in-the-woods/wepp-forest/blob/1ae4b17f0/docs/work-packages/20261211_snowmelt_wind_height/package.md)

Four more original P1 decks use the same Forest snowmelt reference. The
precipitation column is the mean of the archived daily forcing over the
simulated period. Both models reproduced the same daily, element and outlet
dates on all four hillslopes.

| Project | CLIGEN station | Period | Precipitation (mm/year) | Outlet events | Largest daily runoff difference (mm) |
| --- | --- | --- | ---: | ---: | ---: |
| Addicted-reservist | Alpine, Arizona | Synthetic years 1–100 | 569 | 100 | 0.002367 |
| Shut-chlorofluorocarbon | Walden, Colorado | 1990–2010 | 662 | 0 | 0 |
| Warming-championship | Headworks Portland Water, Oregon | 1980–2003 | 3,295 | 221 | 0.000080 |
| Barred-pro | Alta, Utah | 1986–2024 | 1,140 | 222 | 0.000641 |

At Alpine, the largest difference occurred on synthetic year 5, day 215.
Forest reported 3.780760 mm of runoff and Rust reported 3.7831266 mm.

The 23 archived local hillslopes use three soil formats according to their
`.sol` headers: nine V7778, ten V9002 and four V9003. The separate
delicate-game P1 and P165 fixtures also exercise V9003.

| V9003 local deck | Soil conductivity adjustment | Period | Outlet events |
| --- | --- | --- | ---: |
| Apochromatic-eelgrass P23 | High-severity forest fire, enabled, 0.1 mm/h lower limit | 2020–2022 | 159 |
| Srivas42-polymorphous-wok P36 | High-severity forest fire, enabled, 0.1 mm/h lower limit | 2007–2022 | 277 |
| Backward-susurration P1 | Low-severity forest fire, disabled | 2020–2022 | 0 |
| Doubting-miscarriage P1 | Tall grass, disabled | 2020–2022 | 0 |

Both models matched all daily, element and outlet keys for these four
decks. The largest daily runoff difference was on P36 on May 15, 2014
(Forest 25.248620 mm, Rust 25.248596 mm).

Two other archived formats exposed limits of end-to-end coverage. Forest
completed the V7777 single-input-acceptance P1 run for 2020–2021. Rust
rejected a nonfinite dew point on December 10, 2025 in the longer climate
file. Forest completed the V9005 mipa-rap P1 run with its archived
`p1.cov` sidecar. Rust stopped at the unsupported soil conductivity
policy. Both probes used their original input data.

The [subsequent RAP implementation and seven paired replays](../work-packages/20261213_hillslope_support/rap_parity.md) cover continuous perennial management and V9005. Keep the cover, fire and mode sidecars beside the deck. The MIPA run now completes 1986–2020.

WEPPpy's [Forest2006 soil library](https://github.com/rogerlew/wepppy/tree/4f5088e1cdc4b06696f00887195446d9a30f8c69/wepppy/wepp/soils/soilsdb/data/Forest2006)
provides 32 V2006.2 files. Substituting each soil independently into the
Apochromatic-eelgrass P23 slope, climate and management gives 1,096 daily
Rust outputs per soil. These controlled substitutions supplement the 23
original decks.

With `High sev fire-sandy loam.sol` and its archived bed conductivity of
0.00036 mm/h, first-day deep percolation is 0.017279426 mm in Rust and
0.01727943 mm in corrected Forest. The
[restrictive-bed work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/aebc25480/docs/work-packages/20261211_legacy_restrictive_percolation/package.md)
documents the boundary calculation and its reproducer.

On 2021-04-02 both models received 21.68 mm of snowmelt. Correcting
refreezing of infiltrated water in frozen soil reduced the daily runoff gap
from 4.07474 mm to 0.06202 mm (Rust 16.084707 mm, Forest 16.02269 mm).
Across 1,096 days, cumulative runoff is 141.19538 mm in Rust and 140.57550 mm
in Forest. The largest remaining daily gap occurs on 2021-03-07, with
5.8741245 mm in Rust and 5.736631 mm in Forest. The
[refreezing work-package](https://github.com/wepp-in-the-woods/wepp-forest/blob/9abd7ac3a/docs/work-packages/20261211_frozen_zone_refreezing/package.md)
includes the March 29 fine-cell regression and replay instructions.

The April 2 single-cell experiment and the corrected full replay have
different starting states. The table gives daily runoff in mm when only
the indicated event inputs in Rust are replaced with the matching native
Forest values. Rust retained its meteorology and preceding simulation.

| Inputs supplied by Forest | Before refreezing fix, with one ice cell replaced | After refreezing fix |
| --- | ---: | ---: |
| No additional substitution | 20.234680 | 16.084707 |
| Effective conductivity | 20.228477 | 16.016277 |
| Matric suction | 20.207468 | 16.091064 |
| Both | 20.201141 | 16.022700 |
| Forest reference runoff | 20.201140 | 16.022690 |

In the historical experiment the top 20 cm contained 12.14467 mm of
available liquid in Rust and 9.22522 mm in Forest before the event.
Substituting the two Forest layer stocks reproduced its matric suction
(21.00573 mm). In the corrected replay, substituting the 20 Forest
fine-cell ice amounts solely for the conductivity calculation and the two
layer stocks solely for suction gave 16.022688 mm of routed runoff.
This localizes the difference to the soil state entering the event.
Tracing the corrected P23 replay from January 1 exposed a shared defect
in winter soil-water redistribution. On January 2, 2020 at hour 3, Forest
moved 0.453096 mm upward between 10 mm cells 4 and 3 of soil layer 1.
The receiving cell went from 0.145165592 to 0.190475196 m³/m³, while the
donor fell from 0.202175379 to 0.156865776 m³/m³ in the same pair update.
The two would meet after a transfer of just 0.285049 mm. To reproduce,
run the high-severity sandy-loam substitution above and inspect the pair
inside WATDST before it advances to the next cell. The limiter compares
the proposed receiver against the donor's **starting** concentration.
It can accept a transfer that reverses the moisture gradient.
[Forest WATDST pair update](https://github.com/wepp-in-the-woods/wepp-forest/blob/9abd7ac3a/src/watdst.for#L231-L282)

The first end-of-day layer-water difference above 0.01 mm occurred on
March 22, 2020 (layer 2, Rust 14.065674 mm, Forest 14.080047 mm).
On October 11 at hour 7, the two models took different branches at
cells 9 and 10 of layer 3. Forest averaged the pair. With the Rust
starting concentrations (0.18391675 and 0.23232502 m³/m³), native Forest
also accepted the full transfer, leaving 0.23216894 and 0.18407282 m³/m³.
Across all 28 redistribution calls on March 20, March 22 and October 11,
Rust supplied with Forest's entering cell states and soil coefficients
reproduced every outgoing concentration within 9 × 10⁻⁸ m³/m³.

Forcing just the October pair to average in Rust moved April 2, 2021
runoff from 16.084707 to 16.113184 mm (Forest 16.022690 mm). This
demonstrates sensitivity to the October redistribution. The share of
the April runoff difference attributable to that single decision cannot
be extrapolated to a full replay.

With the limiter corrected throughout the three-year history, April 2,
2021 runoff was 20.206017 mm in Rust and 20.195360 mm in Forest, a
0.010657 mm gap. The largest daily gap shifted to March 29, 2021
(Rust 0.5753338 mm, Forest 0.3991838 mm). The Rust test
`grand_lake_winter_pair_transfers_match_forest` checks the January and
October pairs, a downward transfer across unequal thicknesses, and the
donor dry-point limit. [Forest reproducer and replay results](https://github.com/wepp-in-the-woods/wepp-forest/blob/a99371e77/docs/work-packages/20261211_winter_pair_redistribution/package.md)

On Hangman P181, March 31, 2009 (day 90), legacy Forest 260803 routed
1.40132979e-12 nondimensional sediment load into enrichment at OFE 5,
segment 2, with zero incoming and interrill sediment. In class 1, positive
excess shear gave sigma 2.07994060e-4 but negative transport capacity.
The normalized transport coefficient was −5.29437720e-8. Replaying the
same inputs with the [stable Forest Yalin factor](https://github.com/wepp-in-the-woods/wepp-forest/commit/ba9f2ad91)
changed that coefficient to +2.53742996e-7. OFE 6 received zero sediment
and the 17-year replay completed with class-supply checks enabled.
Rust hillslope and channel capacity now share this stable evaluation;
the Rust Hangman check uses the captured sigma because the executable
does not support the full management schedule.

The local replay includes two further hillslopes with downstream OFEs. The
table records the largest observed differences for the indicated quantities
at Rust `1353a69` against Forest `522319df2`. The dated comparator used by
the local replay (`b96bfced`) gave the same values on these dates.

| Production deck | Date and location | Quantity | Rust | Forest |
| --- | --- | --- | ---: | ---: |
| Awake-versatility P1 (1986–2020, 2 OFEs) | 2006-02-04, OFE 2 | Liquid input (mm) | 6.789493 | 4.00 |
| Equestrian-bonheur P10 (2002–2023, 5 OFEs, low-severity fire soil) | 2023-03-09, OFE 5 | Daily runoff (mm) | 0.680108 | 0.059509 |
| Equestrian-bonheur P10 | 2004-12-09, hillslope outlet | Sediment delivery (kg/m) | 95.5373 | 113.1 |

Forest default-branch commit `421330687` corrected the P10 March 9 runoff
to 0.6801084 mm. The local replay checks that Rust delivers 1.00 mm of rain
plus each OFE's own opening snow water when the downstream packs empty.
[Forest work-package and P325 reproducer](https://github.com/wepp-in-the-woods/wepp-forest/blob/421330687/docs/work-packages/20261211_local_winter_release/package.md)

On December 9, 2004, the P10 rainfall-excess calculation produced 0.0702 mm
before depression storage and zero local storm runoff. Downstream runon and
soil-water return still supplied runoff. Forest IRS cleared the local excess
duration and used the 8.8-hour rain duration for the return-flow peak. Rust
had reused the excess intervals on the receivers and propagated a 1.297-hour
effective duration through the five connected OFEs. Using only intervals
that produced local storm runoff changes the last OFE's peak from 38.713 to
5.706 mm/h and its sediment from 95.537 to 113.105 kg/m. The replay checks
peak and sediment on all five OFEs. Across 2,180 outlet events the largest
remaining sediment difference is 0.04965 kg/m against Forest's one-decimal
outlet report.

The manifest pins the five original model inputs and six support files per
deck. Both models matched every daily OFE, element and outlet key. P1 added
25,568 daily OFE records and seven outlet events. P10 added 40,175 daily OFE
records and 2,180 outlet events.

Clogging-starch P11 and meaningful-starvation P35 replay the original local
WEPPcloud decks. Clogging-starch is the source project for the M3 P11
coefficient-ownership fixture, which combines three archived soil blocks.
With its own soil and support files, P11 now completes all 17,532 daily OFE
rows, 1,413 element records and 94 outlet events. Its 2015/017 OFE 3 had
previously stopped in the deposition flux check.

On meaningful-starvation P35, OFE 4 absorbs the flow from OFE 3 on
year 2/day 184. Forest IRS computes the group's peak using the previous
OFE's flow and the receiving OFE's ponding flag. Rust now gives 0.04356
mm/h for OFE 3, compared with 0.05753 before and 0.044 in Forest.
On 54/209 the two terminating groups give 0.13068 and 0.04356 mm/h at
OFEs 1 and 3 (Forest 0.131 and 0.044). The same selection changes the
M3 P11 control peak on 2003/066 from 15.58552 to 14.73180 mm/h, against
14.733. Charleston 7/173 OFE 2 reproduces 9.738 mm/h in the selected
local-winter reference.

P35 uses Forest b84898a for the OFE-local winter release, as do P325 and
Charleston. On year 1/day 104, OFE 3 is bare and OFE 4 receives 62.87 mm
of rainfall and local melt. The selected Forest comparator and Rust match
all 182,620 daily OFE keys, 21,320 element keys and 1,999 outlet keys.
The maximum daily runoff difference is 0.02421 mm on 29/211 at OFE 4.
On 28/137 Rust retains the CLIGEN 4.12 h rain duration on bare OFE 5.
In the selected reference, DISAG updates the shared duration to 13 h for
OFE 2's melt. The three subsequent bare OFEs inherit that duration and
its peak-intensity parameters. OFE 5 receives 12.5 mm of rain and zero
surface runon. Its 3.55754 mm of daily runoff peaks at 0.86348 mm/h in
Rust and 0.274 mm/h in Forest. `replay_local.py --mixed-snow-hill PATH` accepts the
verified b84898a executable. Both original decks retain separate input
SHA-256 manifests.

On P325, each OFE selects bare-ground rain or local winter release using
its own entering snowpack. On January 31, 2020 the bare planes receive 2.20 mm.
Snow-covered OFEs 4 and 5 receive 2.5285 and 6.3898 mm of liquid. All
10,960 OFE/day keys, 1,810 element keys and 233 outlet keys match the mixed-snow reference.
On September 18, 2021, IRS routes the connected 101.1 m plane. The dated
Forest executable gives a shared runoff duration of 238.652 s. Using that
plane's length and hydraulic coefficient reduces the Rust OFE 1 peak from
15.367 to 3.50235 mm/h against Forest's 3.502. On February 9, 2020 the
connected OFEs melt across five distinct hours, yielding an outlet peak
of 1.25734 mm/h against 1.257. On February 1 the outlet receives 4.223 mm
of late return water with zero erosion peak in both engines.

On November 4, 2023 the shortened flow path at OFE 5 gives an effective
conductivity of 1.74937e-5 m/s, above the maximum rainfall intensity of
9.03363e-6 m/s. Forest and Rust skip infiltration-excess runoff there.
On December 3 of that year, the erosion calculation uses the equivalent
plane's runoff depth and Rust exports 11.50045 kg/m against 11.500 kg/m.
The connected group enters HDRIVE with the previous
inverse-characteristic origin at 1,916.551 s. Rust now gives 97.97089 mm/h
on OFE 4. On December 18, 2025 GRNA copies the next forcing rate to the
inserted ponding endpoint. With that rate, OFE 3 effective rain intensity
is 8.494397e-6 m/s (Forest 8.494395e-6) and outlet delivery is 18.522527 kg/m
(Forest 18.522524). Across all 1,810 P325 element records the largest peak
difference is 0.00050018 mm/h and the largest delivery difference is
0.00047904 kg/m against the selected Forest b84898a executable.

The 45-year hand-to-mouth-drought P1 run exercises adjusted conductivity
and the hourly MIXPEAK calculation. On January 9, 2023 its rain excess is
0.00348 mm and its highest hourly return is 5.25416 mm. The combined
peak is 5.25428 mm/h in Rust and 5.254 mm/h in Forest. Both return
16,437 daily rows and 219 outlet events. On mdobre P1, the three-OFE run
reproduces all 603 element peaks within 0.00051 mm/h.
