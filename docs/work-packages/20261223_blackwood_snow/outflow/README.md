# Outflow and buried snow temperature at two alpine sites

26 December 2026 · Blackwood S14 · Observations only · Follow-up to the [single-layer experiment](../conduction/README.md) at `ab50e77d`

[Interactive events and frequencies](outflow.html) · [Blackwood package](../package.md) · [Observation inventory](../observations.md)

**Water reached the base of the snow while several buried sensors were
still cold. This was rare during dry weather.** At Col de Porte, France,
both lysimeters exceeded or equalled 0.4 mm/h during 24 cold hours.
All were on three dates during or shortly after rain. At Weissfluhjoch,
Switzerland, a single lysimeter also recorded sustained outflow in some
dry spring thaws. These records help distinguish two hypotheses raised
by the [Blackwood comparison](../conduction/conduction.html). They do
not measure Blackwood outflow or validate either Forest calculation.

## Implication for the single-layer experiment

For identical hourly starts in Blackwood, free surface drainage added
104.47 mm of January–April delivery per station winter relative to
whole-pack warming. Letting the water equilibrate with cold ice on
passage refroze 104.75 mm. The field observations make two tests useful.

* **Dry winter heating.** Can surface melt remain in the pack or refreeze
  without causing large immediate losses? Check hours with warm air,
  incoming sunshine and cold buried snow, including those with zero flow.
* **Rain and spring thaw.** Can water exit before every measured depth
  reaches freezing? Check the onset, duration, recession and integrated
  volume of outflow separately. Earlier water can still be draining
  when surface melt stops.

Keep one persistent layer. The evidence gives no defensible value for
a bypass fraction, liquid capacity or new temperature threshold.
A subfreezing point reading does not determine the bulk enthalpy, and
the collectors cannot identify whether a given drop came from current
melt, rain, earlier storage or adjacent snow.

**Follow-up, 26 December 2026.** The [Col de Porte replay](../col_de_porte/replay.html)
completed the French comparison below. The [findings](../col_de_porte/README.md)
separate the effects of missing snow, absorption of sunlight and early
storm release. Swiss precipitation phase remains unresolved.

**Original recommendation.** Run the existing, unchanged
whole-pack and surface calculations at Col de Porte in scratch with
the archive's hourly rain and snow. First establish continuous forcing,
initial snow and energy inputs across the observation intervals. Report
any missing winter history. Keep all three calculations on the same
clock. Compare each with both collectors on complete dry intervals,
rain events and spring recessions, including low flows, and retain
SWE, depth and energy closure as independent checks. Use the Swiss
record as a separate check where phase can be bounded. Test how much
of any apparent error comes from atmospheric heat supply before
introducing a routing parameter. Keep S12, production and calibration
fixed. No watershed, soil, discharge or sediment simulations were run.

## What the observations show

[Profile totals](profiles.csv) · [Season counts](seasons.csv) · [Every qualifying hour](detections.csv) · [Uninterrupted runs](runs.csv)

Each cell shows hours with outflow ≥0.4 mm/h divided by eligible hours.
At Col de Porte both collectors must meet the screen in the same hour.
At Weissfluhjoch only one is available. The sites differ in climate,
snow depth, sensor layout and measurement support. Keep the denominators
separate.

| Sample | All sensors cold | Mixed temperatures | All near freezing |
|---|---:|---:|---:|
| Col de Porte, all | 24 / 5,018 | 80 / 9,227 | 3,205 / 18,576 |
| Col de Porte, dry 24 h | 0 / 3,588 | 26 / 5,816 | 1,178 / 8,845 |
| Col de Porte, rain reported | 21 / 67 | 15 / 133 | 744 / 1,467 |
| Weissfluhjoch, all | 146 / 44,314 | 65 / 2,212 | 4,230 / 16,016 |
| Weissfluhjoch, dry 24 h | 106 / 20,736 | 44 / 1,073 | 1,832 / 5,975 |

There were small positive readings on both French collectors in 358
of the 3,588 cold dry hours. None reached 0.2 mm/h simultaneously.
In 163 cold dry hours with air above freezing, positive incoming
shortwave and surface temperature ≥−0.2 °C, 11 had simultaneous
positive readings and none reached 0.4 mm/h. The corresponding Swiss
counts were 60 and 15 in 611 hours. This subset is a proxy for
possible melt conditions. Surface thermometry alone cannot establish
a positive energy surplus.

### Six windows in the interactive report

* **31 December 2005, Col de Porte.** Rain appeared at 01:00. At
  04:00 the 1 and 5 m² collectors recorded 5.3 and 4.6 mm respectively.
  Two disks measured −3.05 and −0.79 °C at heights between 0.083 and
  0.341 m in 0.70 m of snow. Both sampled the lower half. From 04:00
  through 19:00, the collectors received 24.8 and 32.2 mm against
  23.67 mm rain in that interval. Rain preceded it, so dividing those
  amounts by concurrent rain would misrepresent the fraction transmitted.
  The other two cold sequences lasted two hours on 2 March 2001 and
  six on 11 February 2005. Together these three sequences include 21
  rainy hours and three with precipitation earlier in the day.
* **26 March 2002, Col de Porte.** At 11:00 incoming shortwave was
  768 W/m², the measured surface was at 0 °C and the two buried disks
  read −1.49 and −0.98 °C. The collectors recorded zero and 0.1 mm.
  This is the hour with the most incoming shortwave among the 163
  cold dry hours above.
* **22 April 2000, Col de Porte.** At 14:00 both buried sensors were
  near freezing. The collectors recorded 6.0 and 5.8 mm. This is
  the largest simultaneous dry outflow in the near-freezing group,
  selected by the smaller reading.
* **17 April 2003, Weissfluhjoch.** The collector recorded 2.56 mm
  between the labels 16:00 and 20:00, after at least 24 dry hours.
  Three probes at 0.5, 1.0 and 1.5 m read −2.3 to −0.8 °C. The
  two depth records agreed at 2.09–2.10 m. All five hours passed
  the strict test at the primary margin and remained cold under both
  alternative burial screens. The survey residual was −16.51 mm over
  16 April–1 May. Water origin and travel time remain unresolved.
* **16 April 2013, Weissfluhjoch.** From 13:00 through 22:00 the
  collector received 9.92 mm in ten hours. The included 0.5 and 1 m
  sensors were between −1.0 and −0.8 °C. Nine hours passed the stricter
  check below. At 16:00 the two depth records differed by about
  0.16 m. At 13:00 the 1.5 m probe no longer had more than 10 cm
  of cover. With a 2 cm margin that probe stays in the sample, making
  five hours ineligible and the remaining five mixed. The change in
  the sampled profile at 13:00 cannot establish rapid cooling.
* **2–3 April 2011, Weissfluhjoch.** A 35-hour dry sequence measured
  76.96 mm. The survey balance below makes its volume suspect as a
  measure of loss from the surrounding snow. It remains in the primary
  counts so the effect of omitting it is visible.

The [interactive](outflow.html#events) includes all 43 cold sequences
plus the two French contrasts. It adds 24 hours on each side. Windows
can overlap. The frequency table uses each observation only once.

## Physical checks and limits

### Water between surveys

The [survey comparison](balances.csv) brackets cold detections with
consecutive positive manual SWE surveys in the same season. The
residual in mm is opening SWE + precipitation − collector outflow −
closing SWE. A negative value is apparent excess outflow. These are
comparisons across instruments. They omit vapor exchange, drift,
lateral flow and changes in the effective collection area. Missing
fluxes invalidate totals. The alternative clock column shifts the
integration interval one hour earlier. All entries below use the
5 m² collector.

| Site and survey dates | Opening SWE | Precipitation | Outflow | Closing SWE | Residual |
|---|---:|---:|---:|---:|---:|
| Col de Porte, 8–15 Feb 2005 | 268 | 122.77 | 75.30 | 304 | +11.47 |
| Col de Porte, 29 Dec 2005–5 Jan 2006 | 146 | 87.10 | 42.00 | 198 | −6.90 |
| Weissfluhjoch, 1–15 Apr 2011 | 568 | 37.00 | 202.88 | 563 | −160.88 |
| Weissfluhjoch, 15 Apr–1 May 2013 | 662 | 44.21 | 55.84 | 600 | +50.37 |

For the December storm the 1 m² collector instead gave 34.60 mm and
a residual of +0.50 mm. In April 2011 the apparent Swiss excess exceeds
the entire measured precipitation plus storage loss by 160.88 mm.
The timing evidence is stronger than any estimate of liquid transmission
efficiency. [Wever et al. (2014), sections 3–4](https://tc.copernicus.org/articles/8/257/2014/tc-8-257-2014.pdf#page=8)
also flag unusual Swiss outflow in 2000 and discuss spatial mismatch
and potential instrument problems. Their 1997 case precedes this
paired record.

### How much depends on the observation screen?

The [sensitivity analysis](sensitivity.csv) uses descriptive bins to
inspect reporting precision and sampling. These values are never
applied to model physics.

* With every included temperature below −0.1, −0.2, −0.5 or −1.0 °C,
  respectively, the French count was 25, 24, 13 or zero hours at
  ≥0.4 mm/h. Moving the temperature match one hour earlier or later
  gave 26 or 22. Allowing 2 cm or requiring 20 cm of cover gave 24
  in both cases. The French dry count stayed zero in these checks.
* Requiring temperatures below −0.5 °C in **both halves** of the
  pack at every available sampling time from one hour before through
  one hour after the timestamp, with no missing profiles, gave zero
  detections in 1,098 French hours and 68 in 41,177 Swiss hours.
  This stronger test removes the French December example because
  the available disks did not span the depth. It reduces the ability
  to observe an event.
* Removing Swiss winters 2000 and 2011 leaves 94 detections in 39,380
  cold hours, including 62 in 18,276 dry hours across nine winters
  with detections. Adding the stricter profile test leaves 30 dry
  detections on ten dates in six winters. Also requiring a cold group
  at the matched hour with both 2 and 20 cm of cover leaves 19 of
  15,216 dry hours on seven dates in six winters. Calendar dates and winters
  help show clustering. Consecutive hours do not provide independent
  statistical replicates.

## Data and clock contract

[Source URLs and SHA-256 checksums](sources.py) · [Analysis](study.py) · [Coverage](coverage.csv) · [Collector unit audit](units.csv)

**Col de Porte.** Morin, S., Lejeune, Y., Lesaffre, B., Panel, J.-M.,
Poncet, D., David, P. and Sudul, M. (2012), [Col de Porte snow and
meteorological observations, 1993–2011](https://doi.pangaea.de/10.1594/PANGAEA.774249),
PANGAEA. Join [settling disks](https://doi.pangaea.de/10.1594/PANGAEA.774221),
[hourly collectors](https://doi.pangaea.de/10.1594/PANGAEA.774238)
and [weather](https://doi.pangaea.de/10.1594/PANGAEA.774240)
on the original hour labels. Compare the [daily record](https://doi.pangaea.de/10.1594/PANGAEA.774237)
using [noon survey times](https://doi.pangaea.de/10.1594/PANGAEA.774246).
Multiply published rain and snow rates in kg/m²/s by 3,600 for
hourly mm. The archive's phase split includes interpretation of
ancillary measurements. Use the sum of direct and diffuse shortwave.
[Morin et al. (2012), sections 2.2–2.3](https://essd.copernicus.org/articles/4/13/2012/essd-4-13-2012.pdf#page=6)
describe the measurement geometry, estimated disk precision of 0.1 K
and 1 cm, and the potential for lateral redistribution. Surface
temperatures can exceed freezing in the archive. Retain them as recorded.

Both tabular hourly runoff fields are labelled kg/m²/day. Dividing the
1 m² field by 24 reproduces 4,110 complete daily totals. Dividing the
5 m² field by 24 gives 24,343.65 mm against 23,369.90 mm on 4,721
complete dates. The largest discrepancy is 5.43 mm on 3 March 2007.
**Dividing the 5 m² values by 25 reproduces every paired daily total**
at the printed precision. Use that empirical reconciliation here.
The reason for the scale difference is unknown. Literal units leave
the 24 detections unchanged. The hourly and daily products share
instruments, so agreement checks units and clock alignment only.

**Weissfluhjoch.** Pair [Fierz (2019), WFJ2, EnviDat](https://www.envidat.ch/metadata/wfj2)
with [Wever (2017), WFJ_MOD version 7, EnviDat](https://www.envidat.ch/metadata/10-16904-1).
Both SMET headers specify UTC+1. Use WFJ2 temperature and actual sensor
height fields (0.5, 1.0, 1.5 m), and its surface temperature. Convert
kelvin to °C. Require both depth records, using the smaller of WFJ2
metres and WFJ_MOD centimetres converted to metres. Use WFJ_MOD
air, shortwave, undercatch-corrected total precipitation, lysimeter
amounts and manual SWE adjusted to measured depth. Phase is unavailable
in this pairing. Sum the preceding half hour and the labelled whole
hour for amounts, average shortwave and use temperatures at the whole
hour. Retain missing values. One 5 m² collector here has less spatial
replication than the French pair.

**Shared definitions.** At each timestamp retain valid sensors more
than 1 cm above the ground and more than 10 cm below the surface.
The 10 cm buffer limits surface exposure and is tested at 2 and 20 cm.
Require two or more and exclude profiles with any retained reading
above +0.2 °C. Classify as cold if the warmest is below −0.2 °C,
near freezing if all lie within ±0.2 °C, otherwise mixed. The band
spans two tenths of a degree to avoid interpreting a one-increment
departure as definite cold. The Swiss data show common −0.1 and −0.2 °C
readings. No temperature bias correction is applied.

Use ≥0.4 mm/h to inspect flows at least twice the coarsest nominal
Swiss 0.2 mm recording increment described by [Wever et al. (2014)](https://tc.copernicus.org/articles/8/257/2014/tc-8-257-2014.pdf#page=5).
Report positive, ≥0.2 and ≥1.0 mm/h counts as well. Dry means 24
consecutive zero precipitation amounts including the labelled hour.
Rain includes mixed hours at Col de Porte. A season runs from August
through July, named by the ending year. The paired record covers
32,821 hours in 16 French seasons and 62,542 in 18 Swiss seasons.
They are selected by simultaneous instrument coverage, including burial
of at least two probes. Shallow packs and melt-out are underrepresented.

### Sierra Nevada coverage

The [NRCS Sierra snow temperature cables](https://www.wcc.nrcs.usda.gov/ftpref/support/states/NV/web/snow-temp.html)
at Central Sierra Snow Lab and Heavenly Valley offer regional
temperature profiles. NRCS notes that probes can lose contact with
the snow. The [historic Central Sierra Snow Laboratory archive](https://www.hydroshare.org/resource/11b2f4edd89444ed91872d85f2183a51/)
has lysimeter data and infrared surface temperatures. I found no
concurrent buried profile in the inspected archive. Do not pair these
records across years or infer a Blackwood drainage rate from the
European sites.

## Reproduction

The [project Python environment](../../../python.md) needs the analysis
dependencies. Run the first command that calls `sources.py` once with
network access, or supply the six files already downloaded with the
names and hashes in that script. All subsequent analysis is offline.

```sh
set -e
d=docs/work-packages/20261223_blackwood_snow/outflow
out=$(mktemp -d)
.venv/bin/python -B "$d/sources.py" "$out"
.venv/bin/python -B "$d/study.py" "$out"
.venv/bin/python -B "$d/checks.py" "$out"
.venv/bin/python -B "$d/render.py" "$out"
uv run --offline --no-project --with playwright python -B "$d/browser.py"
```

Two downloads matched the six pinned hashes. Repeated processing
reproduced the eight CSVs and the [standalone report](outflow.html)
byte for byte. The [independent count check](checks.py) works in
millimetres and hundredths of a degree on the source rows, tests
exact boundaries and reconstructs detections using raw collector
units. The [browser check](browser.py) exercises all windows, controls
and export at desktop and mobile widths. Pass a Pages report URL as
an additional argument for the served version.

The French observations are adapted under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
The Swiss source databases and their derived observations are provided
under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/)
with individual contents under the [Database Contents License](https://opendatacommons.org/licenses/dbcl/1-0/).
The scripts above specify the transformations and recreate the extracts.
