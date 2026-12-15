# Hourly runoff trial in Rust

**Executed 2026-12-14.** Use **wepp_261010** as the historical reference
for hourly soil return. Its published peaks already separate the direct
storm from the soil surplus. The Rust trial raises the median mixed peak
from 8.24 mm/h in October to 14.37 mm/h. It also raises sediment delivery
by 73.9% relative to October, on just 0.91% more runoff. Keep the trial
isolated until the route from soil return to rill discharge is tested.

![Peak quantiles by source against October and hourly depth on three storms.](trial.png)

## Which October repair?

The [April analysis](../20261214_disturbed_hourly_peak/package.md) used
wepp_260430_hill. On October 9 Forest commit
`803db03292e8145346b4506640b243c845856fec` added MIXPEAK. For a single,
hourly, noncontoured plane, `src/irs.for` captures the direct solve before
adding SURDRA to the excess intervals. It overrides the resulting IRS peak
with the direct peak plus the maximum hourly return divided by 3,600 s.
The intermediate augmented profile still exists. This distinction matters
when reading the code.

We ran wepp_261010_hill and wepp_261029_hill on all 60 inputs. The
October 10 binary reproduces the October 9 source build exactly for
daily ELEMENT runoff, peak and delivery at printed precision. The
[paired source builds](../20261214_disturbed_equifinality/mixpeak.csv)
isolate the repair. The October 26 late-return change added handling
for return after the ordinary event solve. The October 30 return
allocation change in `631aed1d1` applies to upstream water on receiving
OFEs. Current Forest still uses the October peak formula for this case.

## Full histories

Each variant ran all 36,525 days on each distinct Disturbed slope with
its own evolving stores and rill width. All use the same synthetic McKenzie
climate, 9002 soils, hourly sidecars and unchanged Ki, Kr and critical
shear. The 60 equal-width, equal-area slopes are repeated simulations of
the same weather. Totals sum the 60 histories for comparison. They do
not represent a watershed yield.

| Model or trial | Median mixed peak (mm/h) | Direct-only P99 (mm/h) | Total runoff (mm) | Total delivery (kg/m) |
| --- | ---: | ---: | ---: | ---: |
| April 260430 | 41.50 | 55.44 | 1,762,516 | 83,280 |
| October 261010 | 8.24 | 55.44 | 1,762,512 | 73,726 |
| 261029 revision 7 | 7.97 | 55.28 | 1,762,470 | 72,979 |
| Current Forest | 7.90 | 56.27 | 1,760,731 | 71,243 |
| Rust control | 7.90 | 56.27 | 1,760,731 | 71,243 |
| Hourly sum only (`aggregate`) | 4.03 | 24.48 | 1,760,709 | 71,920 |
| Timed soil input with MIXPEAK (`timing`) | 17.86 | 56.71 | 1,778,554 | 126,289 |
| Timed input and hourly sum (`hourly`) | 14.37 | 24.49 | 1,778,532 | 128,175 |
| Same with latest start (`late`) | 13.98 | 24.43 | 1,777,348 | 127,251 |
| Timed input retaining direct peak (`direct`) | 14.70 | 56.27 | 1,778,554 | 127,008 |

[Peak statistics](peaks.csv) hold the previous sample fixed at 46,745
slope-days with a positive climate peak, no control melt flag and positive
April and control peaks. Source groups follow control depths. There are
2,657 mixed days, 9,016 direct-only days and 35,072 return-only days.
All dates contribute to [volumes and sediment](histories.csv).

* None of the 2,007 April exceedances exceeded rain in either October
  version, the hourly trial or the hybrid. Across all 46,745 days there
  were 630 exceedances in 261010, 632 in Rust, 163 in the early hourly
  trial and 605 in the late trial. Start time matters for individual
  events even when totals look similar.
* In the [example storms](events.csv), H42 on 2065-04-12 rises from
  6.445 in October to 19.098 mm/h hourly, with zero sediment in both.
  H93 on 2088-02-10 rises from 4.992 to 26.590 mm/h. H44 on 2079-07-16
  falls from 125.392 to 64.995 mm/h. The hybrid retains 125.330 mm/h.
  [Hourly source depths](hours.csv) show the change in timing.
* Against Rust, changing aggregation alone adds 0.95% sediment. Changing
  soil timing alone adds 77.3%. Together they add 79.9%, with 1.01% more
  runoff. The count of days with positive Rust delivery rises from
  23,687 to 44,994. Native sediment prints to 0.001 kg/m, so avoid
  comparing counts near zero across languages.
* [Days with only return in both runs](sources.csv) account for
  55,520 of the 56,932 kg/m net increase, or **97.5%**. Of this increase
  on common return-only days, 33,705 kg/m occurred on the winter-input
  path and 21,816 kg/m on the rain path. The winter flag describes the
  forcing branch and cannot distinguish all melt from rain on snow.

## Implementation and physical checks

The [Rust module](hourly.rs) and [integration patch](trial.patch) run
only in a scratch build. They implement the hourly aggregation of
openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`,
`crates/openwepp-hillslope-orchestrator/src/direct_runtime/runoff.rs`
lines 1454–1620. The soil loop remains Rust's percolation, end-of-day
evapotranspiration and drainage, with saturation return evaluated each
hour. Its stores carry into the next day.

1. Split cumulative GRNA liquid and post-depression excess increments
   across intersected hours. Below the conductivity gate, use the storm
   shape and remove interception first. Scale excess to the direct depth
   after QINF and apply the remaining liquid to the soil. This assigns
   depression retention and recession infiltration within the producing
   hours because the daily recession routine supplies no timing. Check
   daily FIN, direct depth, per-bin supply and combined runoff independently.
2. With no measured storm start, use midnight and the latest whole hour
   that fits. Keep DISAG's fitted melt depths and restore gaps using the
   original positive melt hours. Dry canopy releases retain uniform input.
   No test depends on a new calibrated threshold.
3. Sum concurrent direct and return depths and use the first maximum.
   Divide by one hour to obtain the hourly mean. Event duration for
   erosion is daily runoff divided by the selected rate. Keep the existing
   IRS activation gate for erosion. The hybrid uses the larger of the
   combined hourly mean and the direct event estimate. It is a sensitivity
   test. Neither option reconstructs a routed subhourly return hydrograph.

The largest hourly-trial daily water residual was 0.000417 mm, versus
0.000375 mm in the control. The largest absolute signed 100-year residual
per slope was 2.834 mm versus 2.652 mm. Closure includes canopy carry,
soil, snow, thaw storage, winter trace, evaporation, transpiration, deep
percolation, lateral drainage, tile and surface runoff. Detachment less
deposition and delivery closed within 5 × 10⁻¹⁴ kg/m across all variants.

Changing peak alone can affect later runoff. Erosion updates rill width,
which enters the next day's composite cover and hydraulic friction.
[Checks](feedback.csv) verify a width change preceded the first runoff
difference in every affected comparison. The largest such daily shift
was 0.069395 mm on H56. [Daily differences](differences.csv) save the
largest change per slope and quantity against both October and Rust.

## Reproduction and decision

Run [replay.sh](replay.sh) with the workspace from the
[preceding hourly study](../20261214_disturbed_hourly_peak/package.md).
It builds isolated executables from Rust
`911211cb69a78e3b01c6ff0db097057118678f30`, checks the October hashes,
and runs [six variants](run.py), [comparisons](analyze.py),
[source attribution](sources.py) and [plotting](plot.py). Use
`PEAK_TRIAL=hourly` on that scratch executable with `run p42.run --output daily`
from the staged runs directory. Only single-OFE hourly rainfed runs
without contour routing are supported. No production executable changed.

Forest source revisions from the release metadata are
`7471bb5e981d14d0b8c1cdb88a16af305aed1b67` for 261010 and
`e0abe0581f77c6f66917e90daf8f8f429e9315c8` for 261029 revision 7,
built November 3. Current Forest is `23918d27f54dde8e45ee55b244080f1091fec517`.
Keys are single OFE, calendar year and Julian day. ELEMENT reports to
0.001 mm, mm/h and kg/m. Missing event rows contribute zero. The 19
original control columns matched the production executable byte for
byte on every day. All 306 scratch library tests including six timing
tests passed. The unchanged workspace passed 419 tests.

**Next action.** Route hourly saturation return to the hillslope outlet
before using it for rill shear. Compare its magnitude and duration against
observed subdaily discharge, especially on winter return-only days.
Preserve a separate direct-event peak diagnostic. Hold model defaults
and erodibility fixed until those checks discriminate between trials.
