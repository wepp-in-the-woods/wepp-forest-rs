# Snow retention and streamflow in Blackwood and Cedar Creek

26 December 2026 · [Interactive comparison](transfer.html) · [Hourly snowpack](../package.md) · [Design](plan.md) · [Methods and reproduction](methods.md) · [Numerical check](precision.md)

**Retain the single layer as an opt-in candidate. Keep the legacy defaults.**
The combined change improves Blackwood discharge but leaves too little
snow at all three 2022 flights. Cedar Creek does not repeat the discharge
gain. The two changes have large opposing effects. Good daily discharge fit
in one basin can conceal an error in the water stored as snow.

## Experiment

Forest Rust `69ba651b` ran from 1980 through 2025 at Blackwood and
through 2003 at Cedar Creek. Use distributed hydrology (D) first and
standard (S) to check the result. The four cells combine local legacy
RST or hourly Harder–Pomeroy (H–P) with the legacy pack or a single
hourly layer. All runs use smoothed daily air and 100 kg/m³ new snow.
The legacy settling density is 250 kg/m³. The hourly pack uses fixed
albedo 0.50 and unit compaction multiplier. The H–P offset is zero.
Both hillslopes and channel planes get the selected treatment. No
calibration or precipitation change was made.

The [Blackwood S12 controls](../../20261223_blackwood_diagnosis/calibrated/methods.md)
include precipitation ×1.20 and corrected channel widths. RST is −1.5 °C.
The [Cedar frost-on calibration](../../20261214_cedar_calibration/frost/README.md)
keeps the local forcing and −2 °C RST. Blackwood has been studied repeatedly.
Cedar validation years were held out of its original fit. Both basins
have prior modeling history. The archived `wepp_260430` Blackwood series
is a historical comparison under its own executable and forcing rules.

**D legacy at Blackwood is a numerical sensitivity.** The release
rejected one minute on hill 180 in 1986. A [centered evaluation](precision.md)
of the same analytic equation passed the original checks in a scratch
replay from 1980. The remaining 600 passes were unchanged. The unmodified
standard comparison provides a separate check. This does not qualify
the numerical change for production. Sediment evaluation is deferred.

## What changed at the gauge

[Distributed discharge scores](skill.csv) use every eligible day.
The values in parentheses are monthly KGE.

| Gauge period | Legacy | H–P only | Pack only | Both |
| --- | ---: | ---: | ---: | ---: |
| Blackwood 1982–2025 | 0.787 (0.807) | 0.437 (0.447) | 0.633 (0.566) | 0.876 (0.877) |
| Cedar 1982–94 | 0.639 (0.814) | 0.185 (0.152) | 0.689 (0.826) | 0.609 (0.746) |
| Cedar 1995–29 Sep 2003 | 0.771 (0.868) | 0.312 (0.257) | 0.773 (0.856) | 0.746 (0.877) |

Either change alone worsened Blackwood daily fit. H–P with the
legacy pack shifted excessive water into April–July (962.6 mm).
The hourly pack at local RST shifted too much out (460.8 mm).
Their combination partly offsets these errors. Cedar's pack-only
daily KGE change in validation has a paired interval of −0.026 to
+0.020. Monthly KGE rose slightly with both changes despite lower
daily skill. Neither result supports general adoption.

The combined run raised daily KGE from 0.787 to 0.876 at
Blackwood. Standard repeated the change from 0.788 to 0.877. Across
44 calendar years the [paired 95% interval](paired.csv) for the distributed
gain is +0.042 to +0.131. Removing estimated days and the eight flagged
native dates gives KGE 0.870 with both changes. The historical executable
scored 0.768. The result is conditional on the fixed S12 inputs.

Blackwood still sends too much water in winter and too little in spring.
In November–December the gauge recorded 72.5 mm per year, compared with
153.0 mm legacy and 124.5 mm combined. In April–July the same comparison
was 877.7, 657.5 and 707.9 mm. These equivalent depths use the same
modeled hillslope area. The combined run increased spring liquid supply
by 31.8 mm and drew 24.1 mm more from soil storage. ET rose 6.5 mm.
Lateral delivery rose 37.5 mm and surface runoff 12.1 mm. Groundwater
changed little. The [spring centroid](timing.csv) moved from 0.28 day
early to 5.14 days early. Mean absolute error rose from 5.55 to 6.29
days. Annual volume bias within 3% masks these seasonal differences.

For the [50 largest observed daily peaks](floods.csv), seven-day volume
bias improved from −20.0% to −8.9%. The [half-hour observations](blocks_summary.csv)
show a mixed response. In April 2018 the peak rose from 5.45 to 31.23
m³/s against 32.21 observed, but the peak arrived eight hours early. In January 1997 the already high peak rose
from 120.94 to 151.86 against 82.54 observed. In January 2017
the combined run partitioned 60.0 of 243.7 mm as snow compared with
10.3 mm in legacy. It nevertheless released 190.1 mm compared with
44.0 mm. Legacy increased pack storage by 199.7 mm while the combined
run stored another 53.6 mm. The combined peak arrived six hours early.
Phase alone cannot explain this event. The December 2005 peak
fell from 175.40 to 121.58 against 63.85 observed. A 48-hour maximum
can improve while still arriving at the wrong time. Compare the actual
[hydrographs](storms.csv) and rain and snow inputs in the report.

At Cedar, combined daily validation KGE fell from 0.771 to 0.746
(standard 0.781 to 0.758). The distributed paired interval for the
change was −0.065 to −0.002. NSE fell from 0.629 to 0.600, with a
change interval of −0.090 to +0.016. Volume bias improved from −2.13%
to −1.55% but seven-day flood bias worsened from −14.2% to −19.6%.
Retaining the original partial final year leaves nine annual blocks.
The paired intervals describe sensitivity to the available years only.

## What the snow observations distinguish

[ASO SWE](grids.csv) in mm over 29,393 common terrain cells, sampled at
the end of each flight window. Columns show the distributed comparison.

| 2022 close | ASO | Legacy | H–P only | Pack only | Both | wepp_260430 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 March | 456.9 | 326.5 | 577.3 | 143.1 | 311.0 | 236.9 |
| 9 April | 291.1 | 70.9 | 270.8 | 8.0 | 59.9 | 14.8 |
| 14 May | 296.3 | 130.7 | 471.1 | 7.5 | 59.4 | 92.4 |

The [whole-hillslope balance](retention.csv) explains why increasing
snowfall alone is inconclusive. From 1 October through 9 April, 1,264.4
mm of precipitation yielded 414.3 mm of snow under legacy, 814.1 mm
under H–P only and 813.9 mm under both changes. H–P with the legacy
pack released 991.9 mm of liquid and ended with 272.5 mm SWE. Changing
only the pack under H–P increased release to 1,204.1 mm and reduced
SWE to 60.3 mm. Release includes rain. The change in storage follows
from almost identical total supply. Small snowfall differences at
fixed phase are possible because surviving snow affects winter dispatch.

H–P alone matches April SWE most closely but gives 0.774 m depth
against 0.596 m observed. March and May SWE are both high. Its daily
Blackwood NSE is −0.30 and seven-day peak volume bias is −58%.
With both changes the March, April and May depths are 0.968, 0.166
and 0.215 m against 1.192, 0.596 and 0.583 m. Density alone cannot
explain simultaneous mass and depth deficits.

The [nine-station repeat](../frost/repair.md) provides an independent
scale of comparison. At the four Tahoe plots, combined daily SWE MAE
changed little (117.6 to 116.7 mm) while peak-date MAE fell from
21.6 to 10.0 days. At the five additional plots, SWE MAE rose from
135.7 to 238.0 mm. Their [individual scores](../frost/updated/sites.csv)
use local weather. They cannot validate a specific watershed OFE.

## Accounting and evidence

All 11,720 hillslope histories have [pass hashes and water checks](passes.csv)
including the one diagnostic pass. They span 447,385,072 OFE-days.
The selected hillslope and watershed runs took 81.44 CPU hours,
excluding the extra routes used for storm sampling. The absolute
cumulative basin snow discrepancy stayed below 0.00868 mm in each
complete run. The largest distributed daily audit
residual across all five checks was 1.02 × 10⁻⁹ m³. Across both modes
the largest daily area-mean snow residual was 0.000234 mm. The largest
individual OFE discrepancy was 0.00338 mm. The maximum absolute daily
routing residual reported by the solver was 1.91 m³. The separate
published-volume reconstruction reached 2.02 m³. The [full ledger](account.csv)
also records requested withdrawals that could not be supplied. At
Blackwood these total 419,200 m³ for D legacy and 425,005 m³ for D both
over 46 years. They are unmet demand, separate from the routing residual.
See [methods](methods.md) for omitted hillslope stocks and execution cost.

The [Blackwood](blackwood.csv) and [Cedar](cedar.csv) discharge files
contain the gauge series, estimate flags and paired daily predictions.
The [seasonal ledger](seasonal_water.csv), [monthly pathways](pathways.csv),
[mean flows](season.csv), [event records](events.csv) and
[largest daily differences](differences.csv) retain the inputs to
the interpretation above. Use the interactive window download for
date-specific snow, soil and discharge series.

## Limits and next decision

* Blackwood has 2,021 estimated daily means. Its modeled area is 8.12%
  smaller than the gauge catchment. [Cedar's mapped basin](../../20261214_cedar_calibration/package.md)
  is about 5.9% smaller. No area correction was applied to gauge skill.
  A volume match can offset area and forcing errors.
* The [survey evidence](../../20261223_blackwood_snow/spatial/README.md)
  spans one spring. Depth and SWE are related through the survey density
  model. April estimates used local density information. Flight timing,
  canopy, registration and correlated cells limit inference. SNODAS
  is a separate analysis. Cedar lacks a matched snow survey.
* Prioritize a gauged, snow-dominated basin with independent SWE,
  depth and weather. Cedar is a useful contrast but only 4.7% of
  legacy precipitation fell as snow there, versus 36.1% at Blackwood.
  Reserve later winters for a genuine holdout. Compare measured
  precipitation phase, melt-season radiation and release against the
  frozen treatments where possible. The storage deficit by itself
  cannot isolate albedo, radiation or precipitation timing.
* Keep one layer and the current controls. Require a replicated failure
  and a measurement capable of distinguishing causes before adding
  complexity. Resolve the [numerical rejection](precision.md) separately
  before treating distributed legacy as a production baseline. Stop
  here for operator review before calibration, new physics or adoption.
