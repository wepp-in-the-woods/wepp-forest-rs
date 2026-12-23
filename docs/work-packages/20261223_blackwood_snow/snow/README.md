# S13 · What do the snow records support?

December 23, 2026 · [Blackwood package](../package.md) · [Water audit](../balance/README.md) · [Soils](../soil/README.md) · [Outlet](../outlet/README.md)

**Keep three questions separate.** The lower forest hills gain less SWE
than Ward on wet days starting bare, lose more on dry days and can hold an
entire warm storm on an existing pack. Increasing retention across the board
could make the January flood misses worse. The direction of the **annual
peak** error reverses at a second station at essentially the same elevation.
Obtain in-basin observations before fitting a basin response.

## Site and forcing differences

[Inventory and missing values](inventory.csv) · [Daily paired statistics](climate.csv) · [Cover by OFE](../../20261223_blackwood_diagnosis/drainage/conductivity/inputs.csv)

The four local stations span 43 complete water years ending 1983–2025.
CSS Lab is a regional check with 41 ending 1984–2024. H195, H149 and
both H210 OFEs are forest. H417 is half shrub and half forest by area.
The station files do not establish matching canopy, aspect, wind exposure
or redistribution. Distances are from station to hill centroid. These
comparisons reuse hills and stations and share storms.

| Station / hill | Elevation m, site / hill | Hill aspect ° | km | Mean P mm/day | Mean Tmin °C | Mean Tmax °C |
|---|---:|---:|---:|---:|---:|---:|
| Ward 848 / H195 | 2057 / 2066 | 111 | 3.12 | 8.96 / 9.35 | −6.42 / −3.41 | 7.16 / 6.27 |
| Ward / H149 | 2057 / 2059 | 188 | 3.25 | 8.96 / 8.48 | −6.42 / −3.97 | 7.16 / 6.39 |
| Tahoe City Cross 809 / H195 | 2060 / 2066 | 111 | 8.49 | 4.85 / 9.35 | −4.88 / −3.43 | 6.39 / 6.25 |
| Tahoe / H149 | 2060 / 2059 | 188 | 7.37 | 4.85 / 8.48 | −4.88 / −3.99 | 6.39 / 6.37 |
| Rubicon 724 / H417 | 2304 / 2335 | 119 | 12.58 | 5.25 / 9.97 | −3.72 / −3.86 | 3.69 / 5.50 |
| Palisades 784 / H210 | 2441 / 2442 | 54 | 9.68 | 7.82 / 10.44 | −4.35 / −4.44 | 3.28 / 4.16 |
| CSS Lab 428 / H195 | 2100 / 2066 | 111 | 27.77 | 8.49 / 9.16 | −5.32 / −3.54 | 6.11 / 6.17 |

Each forcing column is station / distributed (D) on paired November–March
dates in calendar 1982–2025. Compare received precipitation with gauge
increments and CLIGEN extrema with measured extrema. Ward is closest in
distance and mean precipitation to H195, but its nights are colder. Gauge
catch, storm placement, local cooling and terrain can all affect the comparison.
A single elevation correction would miss the Ward–Tahoe difference.

Depth and inferred density can even point in different directions. At Ward
and H195, mean November–March SWE was 425/239 mm, depth 1.14/0.82 m
and density 330/263 kg/m³. At Palisades and H210 it was 626/441 mm,
1.31/1.55 m and 390/249 kg/m³. H210 was deeper despite having less water.
Each statistic uses its own paired dates. Depth starts in 2002 or later,
and density requires positive depth and SWE on both sides. Pillow and
depth sensors can sample different snow, particularly when the pack is thin.

## Mass feasibility, timing and annual variability

[Paired years](years.csv) · [Year-to-year spread](spread.csv) · [Basin years](../outlet/years.csv)

Add opening September 30 SWE to all P from October 1 **through the first
observed peak date**. Subtract that peak to obtain the signed zero-loss
margin. Negative means insufficient water even if none left. Actual modeled
stock on that date also subtracts cumulative RM, within reporting precision.
The table uses mm and unshifted complete years. Peak differences compare
each series' own maximum. The middle half is the interquartile range of
annual D minus station differences. Last two columns give median D minus
station timing in days, with negative meaning earlier.

| Pair | Negative margins D / site | Mean peak site / D | Mean gap [middle half] | Mean March 31 gap | Peak day | Disappearance |
|---|---:|---:|---:|---:|---:|---:|
| Ward / H195 | 0 / 0 | 947 / 601 | −346 [−502, −151] | −412 | −3 | −10 |
| Ward / H149 | 1 / 0 | 947 / 567 | −380 [−497, −236] | −446 | −8 | −12 |
| Tahoe / H195 | 0 / 0 | 385 / 601 | +216 [+57, +360] | +210 | +11 | +16 |
| Tahoe / H149 | 0 / 0 | 385 / 567 | +181 [+36, +294] | +176 | +8 | +12 |
| Rubicon / H417 | 0 / 6 | 741 / 782 | +41 [−78, +213] | −45 | 0 | −4 |
| Palisades / H210 | 2 / 19 | 1346 / 1076 | −270 [−405, +20] | −266 | +9 | −0.5 |
| CSS Lab / H195 | 0 / 0 | 968 / 575 | −392 [−510, −213] | −411 | 0 | −11.5 |

- H195 had less peak water than Ward in 42/43 years and less than CSS in
  40/41. It exceeded Tahoe in 37/43. At Ward's peak H195 averaged
  1,550.0 mm of received P, 1,006.6 mm RM and 543.4 mm remaining.
  April–July H195 averaged 235.4 mm P and 691.7 mm RM. Ward received
  229.0 mm P and its stock changed by −868.4 mm. **Station P minus
  ΔSWE is not a measurement of drainage.** The gauge and pillow have
  different catch and resolution, and losses can include sublimation
  and redistribution. No station volume is added to basin discharge.
- H149 received 794.04 against Ward's 815.34 mm peak on March 22, 2021.
  H210 received 752.88 and 2,397.48 against 845.82 and 2,537.46 on March
  23, 1987 and April 18, 1993. All three opened bare. Counts of negative
  model margins persist at ±1 day. The **station's own** 1993 Palisades
  margin was −899.16 mm. These comparisons cannot establish a multiplier.
- Disappearance is the first bare close after the final positive stock
  through September 30, missing when censored. There are 41 paired dates
  per local comparison except Palisades (40), and 38 for CSS. Late
  dustings can move this metric. Standard (S) and D agree in snow
  presence. Tiny numerical changes can move the first peak by up to 18
  days on flat stretches. In every unshifted pair S's chosen date is
  also a D maximum. S is at most 0.00184 mm below its peak on D's date.
  Use the magnitude and on-date stock alongside the timing.
- Among years with March 31 hill SWE at least as large as the station's,
  April–July D still fell below the gauge in 16/20 Rubicon comparisons,
  8/10 Palisades and 29/33 Tahoe–H195, but only 1/2 Ward–H195. Basin
  liquid equaled or exceeded gauge depth in 22 of 44 springs, yet
  discharge was low in 18 of those. ET and storage changes still matter.
  These counts condition on different sets of years and cannot establish
  the correct basin snow or soil stocks.

## Daily contrasts and spells

[Selections and flags](samples.csv) · [All-day accounting](partition.csv) · [By water year](by_year.csv) · [Spell totals](spell_summary.csv) · [First and largest differences](contrasts.csv)

Values below sum signed changes in SWE across selected November–March
days in mm, station / D. Parentheses give days. Both series must start
bare or both must have snow. Warm wet days with a pack are rain candidates
based on station minima above 0 °C. This classification cannot prove phase.

| Pair | Wet starting bare | Dry with pack | Warm wet with pack |
|---|---:|---:|---:|
| Ward / H195 | +615 / +170 (115) | −1811 / −8597 (2490) | +127 / +519 (48) |
| Ward / H149 | +610 / +173 (113) | −1646 / −8592 (2492) | +119 / +513 (49) |
| Tahoe / H195 | +704 / +483 (214) | −6383 / −8727 (2578) | −386 / +563 (48) |
| Tahoe / H149 | +704 / +491 (212) | −6365 / −8672 (2571) | −386 / +590 (49) |
| Rubicon / H417 | +381 / +272 (92) | −513 / −7227 (2570) | +58 / +521 (49) |
| Palisades / H210 | +683 / +193 (51) | −2197 / −3566 (2789) | +183 / +433 (26) |
| CSS / H195 | +808 / +210 (82) | −4755 / −8091 (2172) | +472 / +361 (52) |

**Accumulation.** Ward and H195 received 2,743.20/2,743.78 mm on the
115 bare dates. Of the 444.73 mm gain difference, 406.02 mm occurred
on 75 days spanning freezing. On 21 warm days neither gained. The three
cold dates alone are weak evidence. Restricting to daily P within one
gauge increment and removing gains larger than P leaves 45 dates,
668.02/685.32 mm P and 86.36/15.89 mm gain. V endpoints alone leave
12 days with 38.10/21.23 mm gain. The direction is more robust than the size.

**Dry loss.** H195 lost more than Ward in 42/43 complete winters on jointly
dry packed days. Across all Nov–Mar dates, 1,834 mixed days account for
−1,559.56/−7,011.62 mm. On the 118 cold days changes were −30.48/0.
Grouping contiguous days instead gives 545 mixed dry spells with
−1,788.16/−7,228.51 mm. Requiring V endpoints, joint dryness on either
side and no unexplained pillow gain leaves −411.48/−816.80 mm on 131
dates. Only 16 dry dates began within one pillow increment of the same
stock (−5.08/−28.22 mm). Initial conditions remain a major confounder.
Palisades reverses on the stricter dry interior sample, with D losing
218.10 mm **less** over 70 days. A universal excess melt rate is unsupported.

**Rain and storage.** Across all 1,837 jointly wet packed Ward/H195
dates, gain was 34,124.90/27,052.63 mm, a larger cumulative gap than
on bare starts. Removing apparent gains above P reduces that contrast
to 19,189.70/18,573.29. On the 26 warm V dates the direction reverses.
P was 1,346.20/1,344.89 mm, change −101.60/+247.58 mm. Only two entire
packed wet spells were warm throughout, so day and storm selections
answer different questions. CSS also reverses the warm-day comparison.

**Sensitivity.** In all seven pairs, bare gains were lower and dry losses
larger in D with either one-day shift, with V endpoints alone, and outside
each November–March peak mask at lag zero. Ward/H195 P mean absolute
difference rose from 2.87 to 9.31 mm/day with either shift. Excluding
the top 50 weeks of any series left 103 bare and 2,391 dry dates there.
The matched classes exclude important days. For Ward/H195, 724 dates
differed in wetness and another 1,058 in opening snow presence. The
[partition](partition.csv) keeps these separate. Do not extrapolate a
conditional daily loss to all days or treat serial days as independent.

## First differences and named storms

[Event totals with clock shifts](events.csv) · [Daily operands and flags](days.csv) · [Ward readings](ward.csv) · [Depth and density changes](../balance/retention.csv)

- **First available difference.** January 1, 1982 closed at Ward 320.04
  versus H195 91.424 mm SWE. No preceding station stock is available.
  January 2 began with that difference. P was 20.32/21.12 and gain
  17.78/21.12 mm. The first unequal jointly dry change was February 17,
  1982, 0/−8.018 mm from 698.50/564.39. The first bare divergence on
  November 10, 1983 was +7.62/0 from 139.70/108.24 mm P. Station extrema
  were absent. Restricting to near-matched P, varying measured extrema,
  no gain above P and gaps larger than one tick, the first bare divergence
  was November 25, 1995. P was 27.94/26.76, gain +5.08/0, minima
  −1.61/−0.4 °C, both station values edited. These are unexplained field
  contrasts, with no failed model water identity.
- **November 2002 and 2014.** November 7, 2002 is the first gain in the
  November 6–12 window. Ward gained 7.62 mm and D zero with minima
  −0.78/+0.2 °C. By November 12 the difference was 121.92 mm.
  On November 29, 2014, Ward gained 43.18 mm and H195 zero. All 15
  positive hourly gauge increments ended between −0.89 and +2.22 °C,
  above the calibrated −1.5 °C threshold. CLIGEN supplied +0.2 to
  +3.1 °C. Ward's edited opening SWE, a −2.54 mm gauge increment and
  the point sampling limit attribution. Over three days Ward gained
  50.80, Tahoe 5.08 and CSS 55.88 mm. H149 and H195 released all P.
- **December 1996 and January 2017.** Ward gained 30.48 mm from
  205.74 on December 29–31. H195 held all 212.28 while depth fell.
  Six-hour readings include a −10.16 mm correction and absent temperature
  at midnight ending December 29. The next eight wet intervals ended
  at +2.39 to +7.11 °C. On December 31 alone Ward changed −20.32
  against +70.08 mm in H195, with V endpoints. On January 8, 2017
  Ward gained 25.40 from 223.52 mm, Tahoe lost 15.24, Rubicon gained
  its entire 121.92 and Palisades gained 86.36. H195 held 192.60,
  and basin RM was zero. Compaction can accompany retention. Neither
  pillow change nor depth alone identifies release.
- **April 6–8, 2018.** Ward and H195 received 101.60/101.76 and changed
  −48.26/−45.64 mm SWE. Their entering stocks differed by 179.07 mm.
  H210 even gained 53.75 while Palisades lost 96.52. The near agreement
  at low elevation coexisted with a large basin flow deficit and strong
  [soil uptake](../soil/README.md#event-attribution).

### Regional phase context

[Regional counts](regional.csv) use the archived [Tahoe extract](../../../../tests/fixtures/precip_phase_observed/tahoe.csv),
Jennings et al., [Dryad v1](https://doi.org/10.5061/dryad.c9h35) (CC0)
and UCAR RDA ds464.0. At KTRK (1,798 m) and KTVL (1,909 m), 314/316
and 3,080/3,167 classified reports with −1.5 < air temperature ≤ 0 °C
were snow. Above freezing, both phases occur. Dew point, RH and gridded
pressure are populated. This is regional context only. The extract
covers 1998–2007, durations between reports vary, and the clock is not
established here for event matching. No event join, amount weighting,
threshold selection or phase-model trial was made.

See [methods and reproduction](methods.md) for assumptions, flags, clock
conventions and the archived inputs.
