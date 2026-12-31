# S13–S16 · Blackwood snow and seasonal discharge

**December 26, 2026 · S13 complete · S14 exploratory snow studies closed. Candidate qualification pending.**

[**Hourly single-layer snowpack implementation**](../20261226_hourly_snowpack/package.md) · [Calibration controls](../20261226_hourly_snowpack/controls.md) · [Transfer study](../20261226_hourly_snowpack/qualification.md)

**Current decision.** Keep one analytic hourly layer with immediate
drainage. Preserve 0.50 albedo as the legacy reference. Test the same
candidate across more SNOTEL stations and multiple gauged watersheds
before considering additional physics. Earlier proposals below record
the questions at each stage. Hold calibration, S15 and adoption.

[**Col de Porte · Four coupled radiation trials**](coupled/coupled.html) · [Findings, conservation and reproduction](coupled/README.md)

**Surface and interior temperatures constrain different errors.**
With the station rain and snow held fixed, measured incoming longwave
cut survey SWE error from 182 to 88 mm. Measured solar absorption alone
gave 123 mm. Together they gave 47 mm and improved all 18 winters.
The layer became too cold relative to buried probes and mean storm
peaks remained high. The solar trial depends on observed snow and
albedo. Defer the [proposed surface test](coupled/README.md#next-experiment-for-review)
until the broader station and watershed evaluation is complete.

[**Col de Porte · Interactive radiation and pit balances**](radiation/radiation.html) · [Energy audit, uncertainty and reproduction](radiation/README.md)

**Keep one layer and test longwave cooling before fitting drainage.**
On dry nights the empirical calculation lost 35.8 W/m² less heat than
the station benchmark at freezing. All 18 winters agreed on the sign.
During rain the mean difference was −0.5 W/m². The [coupled
station replay](coupled/README.md) above tests both changes with
a responsive snow temperature. No parameter or production change.

[**Col de Porte · Interactive snow storage and hourly release**](col_de_porte/replay.html) · [Storms, physical balances and reproduction](col_de_porte/README.md)

**Check the heat supplied to snow before fitting drainage.** With
archived rain and snow at a French meadow, the whole-pack calculation
retained 76 mm SWE on average against 257 mm at 297 surveys. Measured
albedo reduced survey error in all 18 winters. Even with snow present
at storm onset, simulated peaks were too high and release began too
early. The [radiation comparison](radiation/README.md) follows up on these histories.
Hold production, S12 settings, adoption, fitting and basin runs.

[**Measured snowpack outflow and temperature · Interactive events**](outflow/outflow.html) · [Observations, balance checks and reproduction](outflow/README.md)

**Keep one layer. Test drainage during rain and dry thaws separately.**
At Col de Porte both lysimeters reached 0.4 mm/h during 24 hours with
all sampled snow below −0.2 °C. These fell on three dates during or
shortly after rain. At Weissfluhjoch, sustained outflow also occurred
in some dry thaws. Neither site measures Blackwood. The
[Col de Porte comparison](col_de_porte/README.md) follows up on the
French observations.

[**Surface melt and refreezing · Interactive winters and matched hours**](conduction/conduction.html) · [Findings, balances and reproduction](conduction/README.md)

**Keep a single layer and hold both new melt calculations.** With
identical hourly starting snow, surface drainage supplied an additional
104.47 mm per station winter in January–April. Full contact refroze
104.75 mm on passage. Through continuous winters surface drainage
reduced daily H–P SWE error from 113.70 to 107.22 mm, still above the
98.95 mm gated comparison on the same storm clock. Winter dry losses
worsened. The [field observations](outflow/README.md) examine where
the two assumptions are plausible.

[**Continuous single-layer temperature · Winters and hourly storms**](enthalpy/enthalpy.html) · [Evidence, equations and replay](enthalpy/README.md)

**Earlier whole-pack trial.**
Through 43 scored winters the temperature trial improved dry-spell loss
MAE from 14.23 to 11.12 mm and increased daily SWE MAE from 99.37 to
113.70 mm with H–P. It delayed 114.42 mm of January–April delivery to
soil on average. Extra pore storage increased refreezing and the spring
excess. The [matched surface test](conduction/README.md) isolates how
much of the pack participates in hourly heat exchange.

[**Hourly melt and release · Interactive dry spells**](melt/melt.html) · [Findings, equations and reproduction](melt/README.md)

**Earlier dry-spell trial.** In 61,608 dry hours the archived H–P control
drained 63% of its melt while its tracked bulk ice was below freezing.
Requiring the layer to warm to freezing before releasing melt reduced
mean absolute error in SWE loss from 14.23 to 11.11 mm per spell. The
trial still lost too much water in January and too little in May.
The [continuous test](enthalpy/README.md) carries that calculation through snowfall and rain.

[**Continuous surface layers · Storms and full winters**](surface/surface.html) · [Findings and hourly balances](surface/README.md)

**Earlier test of additional layers.** Carrying
a fresh surface improved depth changes during 673 storm and dry sequences.
Daily H–P depth MAE stayed near 0.240 m. The three treatments lost
22.31 mm SWE on average during dry spells against 11.65 mm observed.
The [hourly analysis](melt/README.md) follows the same 673 spells.

[**Fresh snow and spring settling · Interactive storm sequences**](mixing/mixing.html) · [Matched loads and uncertainty](mixing/README.md)

**Earlier diagnostic at observed SWE.** Across 673
accumulation and dry sequences, separate settling reduced final depth
MAE from 14.68 to 10.15 cm at measured SWE. The advantage narrowed to
0.86 cm in 85 cold sequences with every SWE gain within gauge precipitation.
The [continuous experiment](surface/README.md) tests this result using modeled SWE.

[**Snow load · Interactive comparison and hourly calculator**](load/load.html) · [Findings and analytical solution](load/README.md)

**Separate errors in snow mass and density before changing physics again.**
A continuous load- and temperature-dependent settling law reduced daily
depth MAE from 0.382 to 0.241 m for H–P with immediate drainage. SWE
stayed identical. The archived fixed 500 kg/m³ experiment gave 0.188 m.
At Palisades, too little water concealed low density. The [matched station analysis](mixing/README.md)
separates accumulation from uninterrupted settling.
Keep the melt calculation, S12 settings and production defaults fixed.
No basin run, adoption or refitting is proposed at this stage.

## Previous S14 station experiments

[**Hourly compaction and ice temperature · Interactive station histories**](compaction/compaction.html) · [Evidence and reproduction](compaction/README.md)

**Keep settling separate from the melt decision.** With H–P and immediate
drainage, tracking bulk ice temperature reduced mean absolute depth error
from 0.491 to 0.382 m. A fixed 500 kg/m³ limit reached 0.188 m, with
opposing January and May density errors. All four laws gave identical
SWE. The Palisades settling discontinuity disappeared. The tracked
variant still changes rate abruptly when ice starts at 0 °C and air
crosses zero. The [continuous load experiment](load/README.md)
subsequently replaced this rate switch in scratch.

[**Hourly drainage · Interactive station comparison**](storage/storage.html) · [Results, hourly checks and reproduction](storage/README.md)

**Earlier drainage comparison.** At four stations over 43 winters,
separating ice and liquid with immediate drainage reduced Harder–Pomeroy
daily SWE error from 326.6 to 99.4 mm. Holding 1% of pore space gave
102.1 mm. With RST, immediate drainage increased error from 117.6 to
149.5 mm. The immediate H–P pack was 0.45 m too deep on average.
Excess March loss and insufficient May loss offset each other.
The [Palisades trace](storage/settling.csv) shows the inherited 250 kg/m³
cutoff causing an extra 30.64 mm of settling in standard mode. Review
the station results before another experiment. Hold adoption, basin
runs, precipitation changes and calibration.

[**Spring retention · Interactive dry spells**](retention/retention.html) · [Mechanisms, controls and reproduction](retention/README.md)

**Matched restarts identified a storage problem.** Across 5,591 matched
dry station-days, observed SWE fell by 14.83 mm/day. With smoothed daily
temperatures RST released 9.13 and H–P 3.36 mm/day. Matching the opening
SWE, age and density gave both rules 9.10 mm/day. On wet days the phase
response remained different at the same opening state. Immediate drainage
overpredicted March loss and underpredicted May loss. The [single-layer design](retention/architecture.md) informed the
[full-history comparison](storage/README.md).

[**Interactive snowpack comparison at four stations**](air/stations.html) · [Methods and findings](air/README.md) · [Paired changes](air/changes.csv)

**Keep smoothed daily temperature as the control.** With matched gridMET
weather and precipitation ×1.20, embedded ERA5-Land increased mean daily
absolute SWE error from 117.6 to 124.9 mm for RST and from 326.6 to
328.4 mm for Harder–Pomeroy over water years 1983–2025. Hourly air helped
both rules at Ward Creek in 2022. Across the record, Harder–Pomeroy
accumulation improved while post-peak error grew. The five reversed
Rubicon temperature pairs were present in the source gridMET files.
[Testing the repair](air/README.md#rubicon-input-audit) changed daily
SWE by less than 0.113 mm. These are common-plot station runs with
fixed phase settings. See the [matched restarts](retention/README.md) for the subsequent storage analysis.

## Earlier S14 comparisons

[**Interactive fitted watershed comparison**](watershed/watershed.html) · [Findings](watershed/README.md) · [Methods and data](watershed/methods.md)

**Keep S12 as the control.** The four connected replays show that the
station fits reduce daily discharge NSE from 0.620 to 0.559 for RST and
0.531 for H–P in distributed mode. Both underestimate April 9, 2022 SWE
more severely than S12. Top-20 flood volume bias improves, but larger
overpredictions hide missed floods. Both fits increase the sum of absolute
weekly volume errors. Standard confirms these findings. Review retention
in January 2017 and temporary hillslope storage in February 1986 before
another experiment.

[**Interactive station calibration**](calibration/fit.html) · [Station map](calibration/fit.html#locations) · [Results](calibration/README.md) · [Design and reproduction](calibration/design.md)

Fitting daily SWE at four local SNOTEL stations gave a mean NSE/KGE
of 0.5317 for RST at −1.90890634 °C and 0.5015 for hourly
Harder–Pomeroy at +3.25717 °C. Historical wepp_260430 scored 0.5252.
Leaving Tahoe City Cross out nearly eliminates the difference between
the refitted rules. Standard verified the two selections on the four hills.
Hold the defaults and precipitation ×1.20. Stop before further calibration
or adoption.

We used the [archived S12 calibration](../20261223_blackwood_diagnosis/calibrated/methods.md)
with distributed (D) primary, standard (S) paired and Fortran
`wepp_260430` (F) as the historical control. During S13 no model rerun,
change to physics or precipitation, calibration or qualification took place.

**Earlier S14 trial · Original settings.** The operator subsequently
authorized the [hourly Harder–Pomeroy implementation](phase.md) and
[basin-wide trial](basin/README.md). We ran all 601 hillslopes and
315 channels from 1980 through 2025 in distributed and standard modes.
Only the [phase selector](../../run-files/v1/README.md#snow-and-precipitation-phase)
changed in the run files. The candidate reduced the April 9, 2022 ASO
deficit from 272.87 to 84.69 mm, but exceeded both March and May SWE.
Daily SWE and depth RMSE increased on all seven station–hill pairs.
Distributed daily NSE fell from 0.620 to −0.276 and the April–July
half-volume date moved from 0.5 to 18.0 days late. Top-20 flood volume
bias worsened from −26.52% to −79.00%.
Keep hourly Harder–Pomeroy opt-in for diagnosis. Review storm retention and release before
a further experiment. Precipitation adjustment and qualification remain
on hold.

## Interactive reports

[**S14 · Coupled radiation, snow storage and storm outflow**](coupled/coupled.html) · [Methods and physical checks](coupled/README.md)

[**S14 · Snow radiation and pit balances**](radiation/radiation.html) · [Methods and energy attribution](radiation/README.md)

[**S14 · Col de Porte snow storage and hourly release**](col_de_porte/replay.html) · [Methods, uncertainty and balances](col_de_porte/README.md)

[**S14 · Measured snowpack outflow and temperature**](outflow/outflow.html) · [Sources and methods](outflow/README.md)

[**S14 · Surface melt and refreezing**](conduction/conduction.html) · [Results and reproduction](conduction/README.md)

[**S14 · Continuous single-layer temperature**](enthalpy/enthalpy.html) · [Results and reproduction](enthalpy/README.md)

Inspect 172 station winters, four hourly storms and a long dry interval.
Compare SWE, depth, melt, refreezing, rain, snowfall and release. Select
a station winter to see where the temperature calculation helps or hurts.

[**S14 · Single-layer melt and release**](melt/melt.html) · [Methods and checks](melt/README.md)

Compare hourly air, ice temperature, signed melt potential, release and
SNOTEL storage. Inspect the largest errors or export a spell with flags.

[**S14 · Continuous surface layers**](surface/surface.html) · [Methods and verification](surface/README.md)

Follow modeled and observed depth and SWE through storms or full water
years. Compare compaction and burial rules without station resets.

[**S14 · Fresh snow and uninterrupted settling**](mixing/mixing.html) · [Findings and reproduction](mixing/README.md)

Compare one layer and two at the same water mass. Filter by station,
temperature and gauge agreement, inspect a storm and export its daily values.

[**S14 · Load-dependent snow compaction**](load/load.html) · [Full results and reproduction](load/README.md)

Compare settlement at the four stations, examine density at observed
SWE and vary pressure, temperature and liquid volume for one hour.

[**S14 · Hourly compaction and tracked ice temperature**](compaction/compaction.html) · [Methods and thermal checks](compaction/README.md)

Compare station depth, density and SWE under four settling laws. Inspect
the simulated temperature, cold content and melt on the same dates.

[**S14 · Hourly ice and liquid storage**](storage/storage.html) · [Experiment and verification](storage/README.md)

Compare inherited, immediate and 1% drainage against daily station SWE
and depth. Select an event or water year and inspect liquid delivered
to the ground or held in the pack.

[**S14 · Spring snow retention**](retention/retention.html) · [Dry and wet controls](retention/README.md)

Select a dry spell, change the initial SWE, age or density and compare
snow loss with SNOTEL. The 43-spring comparison separates monthly bias
from the full sample. The wet-day table uses identical opening packs.

[**S14 · Daily and hourly temperature at four snow stations**](air/stations.html)
· [Study design](air/README.md) · [Daily error by winter](air/years.csv)

Select a SNOTEL station, winter and phase rule to compare observed SWE
and depth with two temperature profiles. The station map, annual bars
and Rubicon source dates open their corresponding records.

[**S14 · Watershed comparison after station calibration**](watershed/watershed.html)
· [Findings](watershed/README.md) · [Reproduction](watershed/methods.md)

Compare both station-selected rules with the earlier S12 threshold,
zero-offset hourly trial and historical Fortran. Select a flood to inspect
its hydrograph and phase split or a survey date to match SWE and discharge.
The station tab and map reuse the verified hillslope histories.

[**S14 · Harder–Pomeroy snowpack and streamflow**](basin/phase.html)
· [Findings and methods](basin/README.md) · [Storm partition](basin/README.md#rain-and-snow-by-storm)

Start with water year 2022. The shared cursor compares basin SWE,
SNOTEL and hill SWE, and USGS discharge on the same day. Select an
ASO or SNODAS date for a comparison over the same cells. **Rain or snow?**
shows hourly phase totals for a study storm, any date range or individual
wet spells. On January 8, 2017 the distributed candidate split 192.11 mm
into 110.75 mm of rain and 81.36 mm of snowfall SWE. Legacy classified
all 192.11 mm as rain. Both packs released zero liquid that day.

[**S13 · Original Blackwood observations and controls**](blackwood.html)
· [Methods and data](snow/methods.md) · [Rebuild the report](snow/methods.md#interactive-report)

Compare USGS daily discharge and SNOTEL measurements with both Rust
controls and [wepp_260430](forest/README.md). Choose a station and water
year to inspect SWE, depth, density, precipitation and temperature.
Fortran depth and density are unavailable. Open **Airborne & gridded snow**
for the 2022 surveys, water budgets and 2017–18 storm snapshots.
The storm charts follow the
same date through snow storage and streamflow. Hillslope budgets are modeled
quantities. Each view exports CSV data. The standalone HTML works offline.

## Operator review

The findings below describe the original S13 controls. See the
[original phase trial](basin/README.md), [fitted watershed results](watershed/README.md)
and [station temperature study](air/README.md)
for the subsequent S14 comparisons.

**All three models carried too little snow into spring 2022.** The
[three airborne surveys](spatial/README.md) now provide in-basin evidence.
Distributed was already 219.88 mm below the airborne SWE estimate on
March 11. That gap grew by 52.99 mm through April 9 despite a close
match in discharge over those 29 days (155.71 mm against 152.46 mm).

From October 1 to March 11, distributed received 1,228.33 mm of
precipitation and passed 990.44 mm to the soil surface as rain plus
melt. Its outlet exceeded
the gauge by 309.22 mm over that interval. April–July discharge then fell
280.86 mm short. The first priority for review is to distinguish too little
accumulation from too much early release **before March 10**. A single
water year cannot settle the precipitation adjustment or identify the
responsible process.

[**Airborne & gridded snow** in the interactive report](blackwood.html) · [Survey dates and elevation bands](spatial/comparison.csv) · [2022 water budgets](spatial/balance.csv)

The table compares 29,393 identical 30 m hillslope cells with valid ASO
depth and SWE in all surveys. Values are means including snow-free cells.
Model columns use the last flight day's close. ASO derives SWE from
lidar depth and estimated density. F has no archived physical depth.

| 2022 survey | ASO SWE mm | D mm | S mm | F mm | ASO depth m | D / S depth m |
|---|---:|---:|---:|---:|---:|---:|
| March 10–11 | 456.91 | 237.03 | 237.03 | 236.88 | 1.192 | 0.693 / 0.693 |
| April 8–9 | 291.14 | 18.27 | 18.27 | 14.76 | 0.596 | 0.052 / 0.052 |
| May 14 | 296.30 | 103.45 | 103.45 | 92.39 | 0.583 | 0.327 / 0.327 |

**Timing and density alone cannot explain the April contrast.** From
April 7 through 9, D had 18.27–30.04 mm. At or above 2,300 m the April 9
comparison was 45.53 mm D against 468.18 mm ASO. Below 2,100 m D was bare
against 105.38 mm. Each model fell short in each elevation band at all
three survey closes. Individual sites vary. H149 exceeded the March
estimate on just 11 mapped cells, while H195 fell short on 129.

**Keep the opposite storm responses in view.** On the shared hillslope
mask, NOAA SNODAS estimated a 52.79 mm gain across January 8, 2017 against
192.11 mm in D. Over April 6–8, 2018 it estimated a 58.40 mm decline
against 8.53 mm in D. SNODAS snapshots lead the paired model closes by
two hours and assimilate observations. Using the preceding close reduces
the January model gain to 58.31 mm. These comparisons cannot measure
pack drainage or establish a general storage bias.

| Evidence | What survived the comparison |
|---|---|
| [Snow and forcing](snow/README.md) · [Site-years](snow/years.csv) · [Storms](snow/events.csv) | H195 mean peak SWE is 346 mm below Ward but 216 above Tahoe. All seven pairings gain less on wet bare starts and lose more on jointly dry packed days in aggregate, including ±1 day shifts. Sparse V samples and a reversal on the stricter Palisades dry subset limit transfer. |
| [Water and timing audit](balance/README.md) · [Signed residuals](balance/totals.csv) | All 873,704 OFE-days match the receiving clock at WAT precision. No omitted P. H195 held all 192.60 mm on January 8, 2017 as depth fell. Basin RM was zero and D discharge 4.37 versus 64.89 mm observed. |
| [Matched donors](soil/README.md) · [Event budgets](soil/events.csv) | On April 7–8, 2018 H14/H16 received 57.39/57.99 mm and delivered 31.02/4.48 in D and 34.65/4.46 in S. The deeper profile gained 47.68 mm in D against 16.16 on H14. Ward provides little evidence for deep frost. |
| [Basin accounting](outlet/README.md) · [Recessions](outlet/recession.csv) | November–December lateral export alone averaged 127.56 mm against 72.54 at the gauge. April–July RM averaged 893.76, ET 366.36 and soil drawdown 145.64. Terminal delivery was 673.84 versus gauge 877.70. Net channel effects were +0.16 and −0.16 mm in those two seasons. |

**The [Fortran comparison](forest/README.md) preserves the main findings.**
H195 peak SWE in F averaged 387 mm below Ward and 175 above Tahoe.
F daily NSE was 0.5462 against 0.6195 in D. The F mean April–July shortfall
was 226.68 mm against 204.02 in D. On April 6–8, 2018, F soil gained
101.83 mm and the outlet delivered 18.46 mm. Keep [322 unexplained
Fortran snow balances](forest/gaps.csv) separate from observation errors.
The largest leaves 47.45 mm unaccounted for on H417 OFE 2. Check the
reported fluxes before using F to attribute a snow mechanism.

**The April 2018 deficit survives comparable local inputs.** April 6–8
P at Ward/H195 was 101.60/101.76 mm and ΔSWE −48.26/−45.64. Higher
sites disagree and neither station constrains basin drainage directly.
Basin RM was 118.43 mm, soil gained 88.79, and outlet D/S gave
21.83/21.53 against 105.21 at the gauge. The soil response merits a
separate test even if the snow timing changes. Gross infiltration and
changes in surface stores are directly recoverable for only the archived
trace windows. See the [first snow contrasts](snow/contrasts.csv),
[donor audit](soil/audit.csv) and [outlet days](outlet/daily.csv).

### Observation review

- **Use the fixed UTC−8 clock for flood timing.** The [USGS record](observations.md#observations-checked)
  has two equal January 8, 2017 maxima at 20:15 and 21:15 PST. Keep
  both when evaluating timing. The April 7, 2018 maximum was at 09:45
  PDT, or 08:45 on the [storm replay clock](../20261223_blackwood_diagnosis/storm/methods.md).
- **Keep Blackwood 2 as riparian evidence.** The published location
  lands on TOPAZ 434, channel 875, with H81 and H82 on either side.
  The two installed soil probes have no confirmed depths, coordinates
  or overlap with the target storms. Do not assign them to upland hills.
- **Check snow storage independently of release.** Regional SNOTEL,
  aircraft estimates and gridded reanalyses have different measurement
  support. None directly measures water draining from the pack.

### Recommended experiments for review

1. **Prioritize the 2022 pre-March deficit.** If authorized after review,
   separate early rain, retained snowfall and dry depletion against
   [independent observations](observations.md). Seek the outstanding
   May 2023 grids for a wet-year check. Compare in-basin open and
   forest sites at the lower and higher elevations. Pair shielded gauge
   catch, wet-hour temperature, humidity and phase with SWE, depth and
   pack drainage. Check the catchment delineation independently. A point
   record or a smaller outlet error alone cannot identify a forcing bias.
2. **Keep opposite snow responses in the same test.** If authorized later,
   separate mixed-day accumulation (November 2002 and 2014) from dry
   loss with measured forcing and a signed energy budget. Check warm
   rain retention independently on December 30–31, 1996 and January 8,
   2017. Reject a uniform storage change that deepens missed floods.
3. **Check antecedent wetness and travel time.** Pair profile moisture,
   lateral discharge and return flow across shallow and deep soils through
   an April-like event and the next dry week. Compare against November
   2002 and the December 2005 timing control. Keep the S12 conductivity,
   anisotropy, frost settings and channel controls fixed.

**S13 decision.** Keep the calibration fixed. The subsequent
[phase candidate](phase.md) remains experimental after the
[basin trial](basin/README.md). [Reproduction instructions](snow/methods.md)
and the [manual archive check](verify.sh) cover all five analyses. The
362 fixture checks, original baseline and byte comparisons of all 40
saved CSVs passed. The [spatial follow-up](spatial/README.md#reproduction)
uses the six Git LFS rasters at `532e5013`. A separate manual replay
matched all four additional CSVs byte for byte.

## Opening evidence

Run from the repository root with the [analysis environment](../../python.md).
[baseline.py](baseline.py) reads the copied observations, H195 history,
[S12 daily flow](../20261223_blackwood_diagnosis/calibrated/daily.csv) and
[observed event mask](../20261223_blackwood_diagnosis/drainage/flows.csv).
It needs no model executable, network, donor checkout or original run directory.

```sh
sha256sum -c tests/fixtures/snow.sha256 --quiet
.venv/bin/python -B docs/work-packages/20261223_blackwood_snow/baseline.py
```

Signed outlet errors are mean mm per season over 26,579,114.31 m² of hills.
Keep unscaled discharge in m³/s for scoring. The modeled catchment is 8.12%
smaller than the gauge catchment. A precipitation multiplier can compensate
for this difference.

| Control | Daily NSE / KGE | Nov–Dec | Jan–Mar | Apr–Jul |
|---|---|---:|---:|---:|
| F · Forest 260430 | 0.5462 / 0.7683 | +83.19 | +100.89 | −226.68 |
| S · Rust standard | 0.6201 / 0.7712 | +75.45 | +81.78 | −204.08 |
| D · Rust distributed | 0.6195 / 0.7699 | +75.19 | +81.45 | −204.02 |

For the 43 complete winter–spring pairs ending in 1983–2025, average the
smaller of positive winter excess and positive following spring shortfall,
counting zero if either is absent. D could shift 60.11 mm from November–December
or 133.90 mm from November–March against a 201.59 mm spring shortfall under
perfect recovery without overshooting either season. This bookkeeping ignores
feedbacks on ET and soil stocks. April–May accounts for 163.54 mm of the
44-year mean deficit. D's April–July center averages only 0.54 day late.
Check both volume and release timing.

Ward Creek #3 and H195 are about 3.1 km apart at 2,057 and 2,066 m.
All amounts below are mm. P is precipitation, ΔSWE is the change in stored
snow water, and RM is modeled rain plus melt reaching the surface before
interception. Ward is a nearby point outside the basin.

| Dates | Ward P / ΔSWE | D H195 P / ΔSWE | D H195 RM | Reason to inspect |
|---|---:|---:|---:|---|
| Nov 6–12, 2002 | 332.74 / +121.92 | 324.96 / 0 | 324.96 | Largest outside-week daily excess on Nov 8 |
| Nov 29–Dec 1, 2014 | 66.04 / +50.80 | 67.32 / 0 | 67.32 | Both start bare, similar precipitation |
| Dec 29, 1996–Jan 4, 1997 | 556.26 / 0 | 553.80 / +201.29 | 352.51 | Storage difference reverses before the crest |
| Jan 8, 2017 | 223.52 / +25.40 | 192.60 / +192.60 | 0 | All three basin controls released zero new liquid |

On 104 jointly wet, initially bare November–December days outside the top
20 observed weeks, Ward gained 596.90 mm and H195 gained 169.95 mm in total.
Requiring V at both ends for PREC and WTEQ leaves only 11 dates. On 682
jointly dry days with snow initially present at both sites, Ward gained
25.40 mm and H195 lost 1,482.40 mm in total. These are preliminary comparisons
of daily endpoints. Gauge catch, pillow resolution, redistribution, exposure
and timing can all affect the sign.

## Fixed controls

Use `graceful-ratification`, 601 hills, 2,335 OFEs, 315 corrected channels and
outlet 916. F is `dac3c950d8b16cc73774bf5ce2e7e11f80baac70`. S and D used
`fd74808543b620dd1bed8b90b78678e1c182919e`, reproducible at
[4587bff7](../20261223_blackwood_diagnosis/package.md#reproducing-the-model-revisions).
Initialize January 1980. Score 1982–2025 with no holdout.

Keep positive daily precipitation ×1.20, original temperature, RST −1.5 °C,
new/settled densities 100/250 kg/m³, albedo 0.50, Kcb 0.95, soil-file 10 → 25
only where originally 10, existing conductivity, hourly balance, Forest
resistance, MC4 at 600 s and channel Manning’s n = 0.040. Preserve the
[receiving clock](../20261223_blackwood_diagnosis/winter-placement/README.md)
and [hourly percolation](../20261223_blackwood_diagnosis/lateral/availability/adoption.md).
Keep [internal anisotropy](../../backlog/20261223-internal-anisotropy.md) deferred.

S and D share winter calculations. Their March 31 SWE agrees to 0.001 mm
in the [seasonal means](../20261223_blackwood_diagnosis/calibrated/water.csv).
Use D for discovery, check S at each discriminating case and expand paired
tests if they disagree. F retains its [historical defects](../20261223_blackwood_diagnosis/winter-placement/review.md).
Keep the [original-weather spring study](../20261223_blackwood_diagnosis/spring/README.md)
separate from this calibration.

The opening comparison reads saved tables only. For planning a later replay,
the seven archived hills sum to 182.03 s for [D](../20261223_blackwood_diagnosis/calibrated/distributed-passes.csv)
and 31.92 s for [S](../20261223_blackwood_diagnosis/calibrated/standard-passes.csv)
in the S12 pass logs. These are sums of recorded job times. Measure serial
performance and watershed routing separately for qualification.

## S13 Where does the water go?

**Completed protocol.** Extend the H195 comparison to H149 at a different exposure.
Use Tahoe City Cross as a same-elevation forcing contrast, Rubicon #2 with
H417 and Palisades Tahoe with H210 for higher terrain. Report elevation,
aspect, cover, separation, missing records and usable years for every pair.
Use CSS Lab as a regional check. Keep station and basin quantities separate.

1. Match calendar year, Julian day and OFE. Difference continuous stocks
   before masking. Use received P, account for midnight tails and trace
   omissions, and repeat with ±1 day alignment. Preserve edited and missing
   flags, gauge decreases and ΔSWE greater than P. Compare the primary
   record with strict subsets. Separate the S12 top 20 weeks and repeat
   with 50 and the union of observed and modeled weeks.
2. From November through March compare precipitation, wet-hour temperature
   where observed, daily extrema (°C), measured depth (m), density (kg/m³)
   and SWE (mm). Contrast jointly wet bare starts, rain on existing snow
   and jointly dry spells. Classify warm, mixed and cold spells from
   measured extrema around freezing. Check discrepancies in forcing first.
3. For complete water years compare opening SWE plus all precipitation to
   observed peak SWE on its date, allowing zero loss. Account for the
   October precipitation reset explicitly. Report peak magnitude and date,
   March 31 stock, dry decline, disappearance and April–July release by year.
   Report uncertainty across years and sites. Station P minus ΔSWE cannot
   directly measure pack drainage.
4. Independently check opening SWE + received P − omitted P − RM − closing
   SWE on these rainfed hills. Recover SWE in mm as depth in m times density
   in kg/m³ from HBP fields 200 and 201 where available. Compare to WAT
   at native precision. Distinguish potential melt, retained water and
   release. Keep snow and soil ice separate.

### Soil and outlet comparison

In parallel, match H14/H16 on supply and terrain, then H417/H572 on storm
dates. Use [S12 donor methods](../20261223_blackwood_diagnosis/drainage/methods.md)
to track entering stocks, interception, infiltration, storage change, ET,
deep drainage, lateral and surface export, groundwater, channel exchanges
and discharge. Cancel internal runon and count terminal delivery once.
Compare wetting, two following days and seven-day recessions. Differences in
length, bed, vegetation and profile depth limit causal inference.

All 601 hills have frost disabled in S12. Channels enable it separately.
Check Ward soil temperatures and moisture as field context before considering
a frost experiment. Retain the [conductivity controls](../20261223_blackwood_diagnosis/drainage/conductivity/README.md)
and [storm schedules](../20261223_blackwood_diagnosis/storm/README.md) as
comparisons. December 2005 isolates timing sensitivity. April 2018 tests
the soil path despite substantial liquid supply.

**Review criteria.** Deliver paired site-year and event tables, flags,
signed balances, first unexplained date and both values in physical units.
If the accumulation and depletion gaps disappear after accounting for
forcing and site uncertainty, redirect work to the soil and outlet comparison.
If station choice reverses the finding, seek in-basin evidence before fitting.

## S14 Fixed-input attribution

**Coupled radiation comparison complete in scratch.** From the same
[103,968-hour control](coupled/README.md#experimental-contract), both
radiation changes reduced the error in first snow-free noon from 41.71
to 7.35 days across 17 complete pairs. The [storm comparison](coupled/coupled.html#flow)
still shows 2.99 mm/h against 1.97 at the larger collector across 308
events. On [matched dry nights](coupled/coupled.html#cold) the surface
averaged −9.49 °C, the combined layer −5.88 and buried probes −0.83.
Carry those discrepancies into the [transfer evaluation](../20261226_hourly_snowpack/qualification.md).
The diagnostic surface and new basin runs remain on hold during implementation.

**Radiation audit complete on fixed histories.** The [18-winter comparison](radiation/README.md)
uses station radiation and identical surface temperatures. On dry
nights, simulated net longwave was −19.5 W/m² against −55.2 W/m²
at freezing. Across [147 continuous pit intervals](radiation/radiation.html#pits)
the SWE deficit increased 125 times. The lower estimate of excess
radiation was large enough to account for 94 increases, falling to
16 when reference fluxes were stressed by ±10%. This establishes
a plausible energy source. The [four-way experiment](coupled/README.md)
tests how much snow survives when the state responds.

**Col de Porte replay complete in scratch.** The [station study](col_de_porte/README.md)
supplies archived hourly rain and snow on 103,968 hours. Whole-pack
warming released excess water in winter and too little in spring.
Changing to measured albedo when available reduced pit SWE MAE from
181.97 to 126.18 mm. Free surface drainage increased the primary error
by 15.50 mm. In [161 storms with ice in every run](col_de_porte/replay.html#storms)
the whole pack averaged 3.29 mm/h peak delivery against 1.85 mm/h
measured, even though the apparent post-rain volume deficit disappeared.
The [heat comparison](radiation/radiation.html) examines these losses on
the archived trajectories without changing liquid routing.

**Independent outflow comparison complete.** The [two-site study](outflow/README.md)
pairs buried temperatures with collector outflow in 95,363 hours.
The [individual sequences](outflow/outflow.html#events) show that water
can reach the base with cold snow elsewhere in the pack. Dry releases
were uncommon and sensitive to the observation screen. No evidence
here establishes an hourly contact fraction or a Blackwood outflow rate.
The [follow-up replay](col_de_porte/README.md) checks snow mass and
heat using the archived phase split.

**Matched surface heat experiment complete in scratch.** The
[station comparison](conduction/README.md) fixes arrivals and separates
one-hour responses from the effects of accumulated snow. Surface
drainage reduced first-zero MAE from 13.46 to 12.49 days relative to
whole-pack warming, while dry-spell MAE rose from 11.12 to 12.58 mm.
It reduced excess storage at Ward and Rubicon and increased deficits
at Tahoe City Cross and Palisades. The gated reconstruction on the
common clock differs from the earlier live control because winter
activation can shift storm arrivals. The paired field study above
keeps S12 fixed and adds no calibration.

**Continuous hourly temperature experiment complete in scratch.**
The [paired replays](enthalpy/README.md) show that warming the whole
pack suppresses dry losses at all four stations. Daily SWE improved
at Palisades and Tahoe City Cross and worsened at Ward and Rubicon.
Peak timing improved while peak magnitude, depth and disappearance
errors increased. The change also affected winter activation on some
dates with identical source climate. Hold adoption, calibration and
basin runs pending review.

**Hourly dry-weather attribution complete.** The [single-layer trial](melt/README.md)
starts each dry spell with archived mass and temperature. Opening ice
never limited the primary comparison. Removing the daily cutoff alone
increased loss. A temperature-dependent calculation improved loss at all
four stations, with a residual mean excess of 6.01 mm per spell. SNOTEL
measures storage and cannot identify the hour water left the snowpack.
The [follow-up](enthalpy/README.md) checks water and heat budgets through wet hours and scores late melt.

**Continuous surface experiment completed in scratch.** The
[96 full histories](surface/README.md) show a small benefit to depth
changes under strain transfer. Neither transfer corrected the spring
density deficit or changed snow water storage. The [dry spell
losses](surface/dry.csv) motivated the hourly study.

**Matched snow depth study completed from archives.** The
[storm and dry spell comparison](mixing/README.md) uses all four sites
and verifies 32 archived histories. Retaining a fresh surface improved
486 of 673 final depths. Spring settling remained too slow on dry days
with unchanged SWE. The two-layer test uses observed SWE endpoints.
The subsequent continuous replay keeps the same sequence dates.

**Load-dependent compaction experiment completed in scratch.**
The [192 paired histories](load/README.md) compare the previous
temperature regimes with a continuous viscosity equation and its 0 °C
control. The earlier spring melt discrepancy remains open.

**Hourly compaction experiment completed in scratch.** The
[256 station histories](compaction/README.md) compare the settling
cutoff, two fixed limits and one temperature-dependent rate. The
tracked temperature affects compaction only. Keep adoption on hold.

**Hourly drainage experiment completed in scratch.** The [three treatments](storage/README.md)
used identical S12 settings and 1980–2025 inputs. The inherited 350 kg/m³
drainage switch was removed in both experiments. The 250 kg/m³ settling
cutoff and the daily midpoint melt gate remain. Review the measured
depth, spring and runtime tradeoffs before further work.

**Station retention diagnosis completed.** The [matched-state replays](retention/README.md)
isolate inherited snowpack effects and current phase at four sites.
The station plots provide no outlet attribution. Keep the connected
storm and groundwater questions open.

**Fitted watershed evaluation completed.** The [station-selected runs](watershed/README.md)
retain the January 8, 2017 rain and miss most of the observed flood.
They release more liquid than the April 6–8, 2018 precipitation and still
miss most of the measured discharge. Keep attribution open.

**Earlier hourly phase trial completed.** [Methods, findings and next experiment](basin/README.md)
cover the coupled replay. The flood criterion below rules out promoting
this candidate under the fixed calibration. The [station study](retention/README.md) subsequently compared
phase with identical entering snow states. Stop for review
before another physics experiment or S15.

Select only a mechanism supported by S13. Reproduce the control pass first.
Keep probes in scratch and replay all preceding state from January 1980.
Trace the [winter dispatch](../../../src/continuous/driver.rs#L628-L638),
[hourly supply and release](../../../src/continuous/winter.rs#L94-L299),
[solar geometry](../../../src/continuous/solar.rs), [storm inputs](../../../src/continuous/forcing.rs)
and [drainage](../../../src/continuous/soil.rs). Compare identical entering
operands through the responsible routine before attributing a difference.

| S13 signal | Smallest follow-up |
|---|---|
| Too little P even with zero loss | Audit catch, area, elevation and Daymet/PRISM scaling. Proceed to S15 if supported. |
| Enough P, too little gain from bare starts | Separate temperature bias and timing from the hourly phase rule. Compare observed phase classifications before testing humidity dependence. |
| Excess loss on jointly dry days | Reconstruct daily midpoint branch, shortwave, air/cloud, wind/dewpoint and rain heat. Check energy limits independently. |
| Warm rain stored while depth falls | Check density-based retention around 350 kg/m³ separately from settling. Examine Dec 30–31, 1996 and Jan 8, 2017 before testing bounded liquid storage. |
| Similar liquid, different export | Trace soil and groundwater response. Close the snow hypothesis if no independent snow failure remains. |

Test below, at and above each implicated branch. Require water conservation
and, for thermal candidates, a signed heat budget in J/m² including storage,
phase change and exported heat. Reject improvements confined to depth or
obtained by worsening rain-on-snow floods. Defer multilayer, fractional-cover
and canopy processes absent a measured need. See the [donor evidence](evidence.md).

## S15 Precipitation adjustment

After diagnosis, adjust precipitation in a separate experiment. Retain the
×1.20 control. Use station and elevation evidence to choose the direction
and range before examining fit. Compare original ×1.00 and ×1.20 on the
same corrected build and soils, then test the supported adjustment. Use
the [original climates](../../../tests/fixtures/blackwood_snow/original-weather/)
for the seven hills and watershed weather check. Cross
the retained snow treatment with the same precipitation levels if S14
selected one. Vary only positive CLIGEN depths on hills and watershed,
preserving temperature, duration, shape, timing and all other controls.
Do not regenerate CLIGEN. Keep any later joint recalibration separate.

Report precipitation, storage, release and discharge effects individually.
Reject a multiplier that masks a timing error or requires implausible snow
storage. If exposure or catchment area dominates, record that uncertainty
before assigning a basin-wide correction.

## S16 Qualification

Repeat complete F/S/D control comparisons and evaluate the selected Rust
candidate in both modes. Follow [S8 scoring](../20261222_s8_blackwood/calibration/design.md)
for all 16,071 USGS 10336660 days and 528 equally weighted monthly means.
Report NSE, original KGE and components, bias, estimates and native-flag
sensitivities, seasonal volumes, spring center and half-volume date, observed
snow skill and site-level regressions. Compare top 20/50 peaks within ±1 day,
centered seven-day volumes and the five S9 subdaily events. Assess the 36
sediment windows through September 29, 1992 after discharge selection.

Apply [performance and conservation requirements](../../requirements/distributed-hydrology-performance.md).
Use paired serial release timings with warmup and three alternating rounds.
Five-deck median ≤2× native, each of eight ≤4× water-only and ≤8× coupled.
Report hill batch and watershed routing CPU, wall and RSS separately.
Reconstruct water and sediment event balances independently, including
the 10⁻⁷ relative target and precision limits. Keep long histories manual.

**Production decision.** Use the small S/D separation to focus experiments.
Qualify distributed hydrology separately against the fixed control, including
event behavior, transfer and sediment stability, runtime and compatibility.
Report unresolved [S7 holds](../20261222_s7_wave1/package.md). Keep any
default change and release approval separate from snow calibration.
