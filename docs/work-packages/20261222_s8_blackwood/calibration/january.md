# Where the runoff difference appears

[Daily contributions](jan1997-daily.csv) · [Window totals](jan1997-windows.csv) ·
[Hourly S7 hillslope runoff](jan1997-hourly_s7.csv) · [Outlet and inflow](jan1997-10min.csv)

## Original inputs

Use the complete unadjusted histories of [the paired runs](../paired.md).
The two models receive the same forcing. The 601 hills cover 26.579114 km²
and 2,335 OFEs. This trace uses the archived S7 water history at
`0d8853d6`. The calibration replays check the effects of the later sediment
corrections separately. Each cell gives Fortran 260430 / S7 in thousands of m³.

| Quantity | Jan 1, 1997 | Jan 2 | Dec 29–Jan 4 |
|---|---:|---:|---:|
| Precipitation | 4,694 / 4,694 | 2,363 / 2,363 | 12,302 / 12,302 |
| Net snow water released | 1,067 / 698 | 266 / 238 | −3,727 / −4,169 |
| Liquid supplied | 5,761 / 5,392 | 2,629 / 2,601 | 8,575 / 8,132 |
| Soil storage gain | 2,968 / 2,692 | 891 / 479 | 2,945 / 2,543 |
| Surface delivery | 2,764 / 2,405 | 1,487 / 1,964 | 4,366 / 4,444 |
| Lateral delivery | 119 / 129 | 243 / 203 | 1,259 / 972 |
| Baseflow in passes | 1 / 1 | 1 / 1 | 7 / 7 |
| All hillslope passes | 2,884 / 2,535 | 1,730 / 2,168 | 5,632 / 5,423 |
| Outlet | 2,844 / 2,522 | 1,748 / 2,183 | 5,653 / 5,431 |

On Jan 1 S7 delivered **349,192 m³ less** to the channels. Over Jan 1–2
it delivered **88,249 m³ more**. Over the week S7 surface delivery was
77,686 m³ higher, lateral delivery 286,958 m³ lower, and baseflow about
22 m³ higher. The remaining 12,385 m³ of the 221,635 m³ outlet gap includes
downstream exchanges, storage and routing. A surface reinfiltration
explanation alone fails to account for the sign of the weekly difference.

### Entering conditions and snow

Only 185,433 / 139,769 m³ of liquid reached the hills during Dec 29–31,
despite 4.754 million m³ of precipitation. At Jan 1 opening, modeled
snow water equivalent (SWE) was 16.854 / 17.289 million m³ and soil
water was 9.730 / 9.769 million m³ against about 15.465 million m³ pore
capacity. Mean top saturation rose from 0.322 / 0.344 to 0.996 / 0.907
over Jan 1. Minimum air temperature was at least +4.3 °C on every hill.
WAT shows zero frozen water on the preceding evening and throughout the
week. S7 day-close frost and surface thaw ponding stocks were also zero.

Net snow draw is opening minus closing SWE. It includes the effects of
both melt and retention. The weekly precipitation minus liquid minus
SWE gain is 0.34 / 0.03 m³. One difference in available melt energy
is directly verifiable. In [historical MELT](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/melt.for#L209)
the exponent −1/6 is integer division. The 10 m wind factor is 1.57000005
in the [trace](h386.txt). [S7](../../../../src/continuous/winter.rs)
uses the real exponent and a factor of 1.06962855. At common native
cover and daily midpoint temperature, that term alone differs by the
energy equivalent of 278,904 m³ of potential melt on Jan 1. This is
before energy limits, retention and antecedent storage. The 368,781 m³
liquid difference cannot be attributed to this term from those outputs.

### Historical water creation at H386

**Confirmed in the archived 260430 hill executable.** On Jan 1 at OFE 10,
incoming return was 1.25171268 m on the local area, incoming direct
was zero, liquid 0.242486626 m and outgoing direct 0.673954129 m.
[WATBAL_HOURLY](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/watbal_hourly.for#L378)
formed FIN = −0.431467503 m. The fallback at line 382 replaced the local
supply with total upslope runoff. FIN became +0.577758610 m. The 24
hourly returns at lines 471–473 still contributed the entire 1.25171268 m.
The extra 1.009226113 m over 39,597.9 m² adds **39,963.235 m³**.

An independent water balance gives 9,602.095 m³ local liquid,
49,565.206 upstream surface and 816.509 lateral inflow. Surface and
lateral outflow, ET and soil gain were respectively 99,731.390,
203.137, 4.356 and 7.524 m³. Outflow and storage exceed supply by
39,962.597 m³, within 0.64 m³ of the traced increase. H386 surface
delivery was 99,731 / 51,400 m³.

The Forest investigation stopped at confirmation. The archived series
is unchanged. Neither the current Forest default branch nor the outlet
response to a repair was tested here. Subtracting the local error from
the historical outlet would ignore state propagation and routing.

Use the [GDB commands](h386.gdb) and [numbered values](h386.txt) with
the unmodified `wepp_260430_hill` and source at
`dac3c950d8b16cc73774bf5ce2e7e11f80baac70`. Copy the original
`260430/hills/386/runs` into scratch beside an empty `output`
directory and place the source files in its parent for line display.
From the copied runs directory use `gdb -nx -q -batch /path/to/wepp_260430_hill -x /path/to/h386.gdb`.
This replays from 1980 and stops at the Jan 1 WAT write. Its partial
files are excluded from the totals.

## Calibrated forcing

[Event contributions](attribution.csv) · [Totals](aggregate.csv) ·
[Snow](snow.csv) · [Storm clock](clock.csv)

At +20% precipitation, −1.5 °C and Kcb 0.95, the Jan 1 week has a
different split. Fortran delivers 698,850 m³ more surface runoff and
311,779 m³ more lateral flow. Those two terms account for nearly all of
the 1.024 million m³ outlet difference. S7 has 14.20 mm more net SWE
gain over the week. Neither model matches the observed 13.065 million m³.

| Seven-day center | Observed (million m³) | 260430 | S7 | Precipitation (mm) | SWE gain (mm), 260430 / S7 |
|---|---:|---:|---:|---:|---:|
| Feb 16, 1982 | 3.995 | 0.928 | 0.792 | 271.80 | 154.85 / 147.11 |
| Jan 1, 1997 | 13.065 | 8.282 | 7.258 | 555.40 | 209.71 / 223.91 |
| Jan 8, 2017 | 4.171 | 1.351 | 1.151 | 516.78 | 447.44 / 447.44 |
| Apr 7, 2018 | 3.939 | 0.938 | 0.568 | 122.24 | −70.91 / −54.23 |

* On Jan 8, 2017 all hills had Tmin above the −1.5 °C rain–snow
  threshold. Both packs gained the day's 192.11 mm of precipitation.
  On all 2,335 S7 OFEs depth fell, density rose, and initial storage
  to the 350 kg/m³ limit exceeded local precipitation. Mean depth fell
  from 2.117 to 2.066 m and density rose from 191.2 to 292.5 kg/m³.
  SWE gain matched precipitation to 0.000111 mm on every OFE.
  This points to retention of rain in [the snow routine](../../../../src/continuous/winter.rs#L274).
  The catchment response challenges that assumption. The gauge cannot
  establish actual snow liquid content.
* The Feb 15, 1982 storm moves 86.685 mm across midnight in the
  model clock. Both dates lie in the same week.
* Apr 7, 2018 has no such carry. Both packs lose water over the
  week. The outlet shortfall persists with substantial liquid available.
  The pass deficit includes 268,425 m³ less lateral flow and 96,968 m³
  less surface flow in S7. A change to winter partition alone cannot
  explain all three misses.

## Calculation notes

For WAT, apply the local area to millimetres of liquid, soil stocks,
ET, percolation, incoming surface, lateral inflow and lateral outflow.
Apply cumulative area to Q at each face and use only the toe to form
hillslope totals. PASS delivery adds surface, lateral, tile and baseflow.
The native text pass applies thresholds and rounding. In HBP 2.2 the
stored daily water volumes use 10⁻⁹ m³ increments. Recover SWE in mm
as snow depth in metres times density in kg/m³. Against 117,614 H565
OFE-day WAT rows the largest difference was 0.000344 mm. Weight by
individual OFE areas before aggregation. The calibrated SWE residual
in the event file is precipitation minus SWE change, a proxy for
liquid delivery that can cross calendar boundaries.

The daily WAT remainder cannot isolate gross reinfiltration. On Jan 1
net local declines between incoming surface water and face delivery
sum to 1,251 / 1,504 m³. Concurrent local generation, storage and
delayed transfers can hide infiltration. S7 interception rose by
10,118 m³ that day and fell by 9,725 the next day. Its internal ledger
also includes mobile surface, retained and transfer water. The S7
1997 hourly pass maximum before calibration was 131.37 m³/s during
09–10 model time. The finer ten-minute series resolves a larger maximum.

The [capture](design.md#reproduction) contains the manual analysis
scripts in `event1997` (extract, balance, hbp, wind) and
`gauge/events` (screen, supply, snow, holding, attribution, timing).
The ten-minute surface reconstruction is in [arrivals.py](arrivals.py).
