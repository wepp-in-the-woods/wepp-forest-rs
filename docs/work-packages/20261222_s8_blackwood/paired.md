# Blackwood Creek · Fortran 260430 and S7

[Offline comparison](blackwood.html) · [Annual results](paired-annual.csv) ·
[Daily differences](paired-changes.csv) · [Hillslopes](paired-hills.csv) ·
[Flagged peaks](paired-flags.csv)

**22 December 2026. Both models completed 601 hillslopes and both
watershed routes for 1980–2025.** These runs use the 11-OFE build of
`graceful-ratification`. Each route has 16,802 consecutive daily records
at WEPP outlet 916 (TOPAZ 24). Fortran peak inconsistencies affect both
width cases. Retain the raw outputs for diagnosis and hold flood-peak
comparisons until they are resolved.

In the self-contained HTML, select a year for daily values or use the
buttons to inspect the flagged periods. The default shows widths based
on corrected upstream areas. The peak axis uses log(1 + Q) to keep
ordinary flows visible alongside extreme values. **Daily CSV** exports
all years and both geometries.

## Outlet results

| Widths | Model | Mean discharge (m³/s) | Total volume (million m³) | Sediment export (t) |
|---|---|---:|---:|---:|
| Captured | Fortran 260430 | 0.72946 | 1,058.949 | 17,987.42 |
| Captured | S7 | 0.72055 | 1,046.013 | 9,684.92 |
| Corrected | Fortran 260430 | 0.72957 | 1,059.115 | 17,428.00 |
| Corrected | S7 | 0.72066 | 1,046.183 | 4,068.65 |

**The sediment difference reverses between the hills and outlet.** With
corrected widths, the Fortran outlet exported about 9,009 t more than
the sum of the hill passes. S7 exported 21,270 t less than its hill
passes. In S7 the network budget records 4,283 t of fresh erosion and
a net increase of 25,553 t in channel stores including suspension.
The native pass-to-outlet difference alone cannot separate erosion
from changes in stored mass.

Correcting the widths reduced Fortran outlet sediment by 3.1% and S7
outlet sediment by 58.0%. With corrected widths, S7 outlet sediment was
76.7% lower than Fortran. Total water volume was 1.22% lower and daily
volumes correlated at Pearson r = 0.955. The largest volume difference
was on 24 October 2021 (3,092,487.50 versus 793,779.69 m³). The largest
sediment difference was on 17 May 1996 (519.02 versus 33.54 t).

These are full-model comparisons. Isolating the channel contribution
would require matched incoming water and sediment histories. Gauge
evaluation remains separate.

## Fortran outlet peak warning

**Do not use the raw native maximum as a flood estimate.** Run both
width cases from 1980 using the archived 260430 binaries. At outlet 916
(channel 315) the first inconsistency occurs on **27 July 1998**, day
208. Fortran reports a 458.08063 m³/s peak with 76,972.61 m³ of daily
outflow for the captured widths. A single nonnegative, linearly
interpolated 600 s interval adjoining that peak would require at least
137,424 m³, even with zero flow at the other endpoint. This is a
consistency check on the reported hydrograph. Neither S7 series fails it.

A stronger contradiction occurs on 29 July, day 210. With corrected
widths, the native channel file reports **44,600 m³/s** at 1,200 s,
the water balance reports **0.00 m³** of daily outflow, and the outlet
event file reports zero peak. S7 reports 1.28117 m³/s and 95,611.42 m³
that day. With captured widths, the native event file reports
40,337.83203 m³/s with only 27,203.88 m³ of daily outflow.

[WSHCHR](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/wshchr.for#L619)
takes the peak from the routed samples. It computes daily volume
separately from inflow and storage and floors negative volume at zero.
The channel report retains the sampled peak.
[SEDOUT](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/sedout.for#L510)
writes a zero peak and yield when volume is at most 0.005 m³. This
explains the reporting discrepancy. The origin of the extreme routed
samples remains unresolved.

The [flag table](paired-flags.csv) retains both reports. A row is marked
when the channel peak is positive with zero printed outflow, or when
the event peak implies more than the daily volume under the linear
interval check, allowing half a printed unit for both values. The
charts and summaries keep every event-file row. The daily download
also retains the native `chan.out` peaks at three significant digits.
No values were replaced. Treat peak statistics, correlations and loads
in the affected period as diagnostic.

The check flagged 15 days with project widths and 18 with corrected
widths, all in 1998, 2013 and 2015. In those sets, three and six days
respectively had a positive channel peak and zero daily outflow. The
remaining channel peaks agreed with event peaks within printed precision.
Daily event volumes matched `chanwb.out` exactly for all 33,604 records.
Fortran's largest printed event peaks were 40,337.83 m³/s with project
widths and 4,236.93 m³/s with corrected widths, both on flagged days.
S7 peaked on 31 December 2005 at 136.80 and 136.96 m³/s respectively.

## What entered the channels

Across all 601 hillslopes S7 delivered 0.47% less surface runoff and
3.01 times as much sediment as Fortran. The 416 multiple-OFE hillslopes
account for 99.6% of the difference in total mass. They also supply most
of the surface runoff in both models.

| Hillslopes | Count | Fortran surface water (million m³) | S7 surface water (million m³) | Fortran sediment (t) | S7 sediment (t) |
|---|---:|---:|---:|---:|---:|
| One OFE | 185 | 4.47 | 5.27 | 120.11 | 186.61 |
| Multiple OFEs | 416 | 326.70 | 324.34 | 8,298.76 | 25,152.22 |
| All | 601 | 331.17 | 329.61 | 8,418.87 | 25,338.83 |

Of 10,098,002 paired hill-days, 5,646 had positive pass sediment in
Fortran and 68,497 in S7. The 5,413 days with export in both models
accounted for 8,363.41 t in Fortran and 11,901.75 t in S7. The rest
of the difference is concentrated on days when only S7 exported
sediment.

| Daily condition at the same hill | S7 minus Fortran (t) |
|---|---:|
| Both export sediment | +3,538.33 |
| S7 exports sediment, Fortran reports surface runoff and zero sediment | +11,947.04 |
| S7 exports sediment, Fortran reports no surface runoff | +1,490.04 |
| Only Fortran exports sediment | −55.46 |

The second row accounts for **70.6%** of the net gap. The native
[1 mm event threshold](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/wshpas.for#L155)
alone cannot explain it. These counts describe pass records. Different
hydrology, erosion timing and midnight transfers can affect the same
date. They do not identify the physical cause.

Both largest single-hill daily differences occurred on H386 on
1 January 1997. Fortran recorded 99,731 m³ and 1,843.35 kg, compared
with 51,400.27 m³ and 44,466.73 kg in S7. Terminal OFE 10 recorded
251.860 versus 129.806 mm of runoff and 2.678 versus 64.604 kg/m of
outgoing sediment. By OFE 2 the outgoing values were already 2.678
and 6.028 kg/m. The full 46-year H386 passes delivered 283.73 and
728.08 t. This is a useful event for tracing the model difference.

## Matched inputs and checks

* The [S7 replay](../20261222_s7_wave1/blackwood11.md) used `0d8853d6`
  with distributed hydrology and R3. Both models started on
  1 January 1980. The comparison includes startup and all days through
  December 2025. No parameters were fitted.
* Fortran used the archived `wepp_260430_hill` and `wepp_260430` binaries
  at [`dac3c950`](https://github.com/wepp-in-the-woods/wepp-forest/commit/dac3c950d8b16cc73774bf5ce2e7e11f80baac70).
  Both executable SHA-256 hashes matched their release records. Each
  hill used the same management, slope, soil, climate, PMET and groundwater
  inputs as S7. The empty `wepp_ui.txt` selected hourly soil water in
  Fortran. All 601 hills completed and H352 repeated its standalone
  native pass byte for byte.
* Each model routed its own 601 passes twice. Fortran used text passes
  and a mode 2 master pass. Rust used HBP 2.2. All 1,202 copies of the
  native passes matched the original hashes. Network, climate, soil,
  management, channel profiles and routing settings matched across models
  within each width case. Both used 315 reaches and a 600 s routing
  interval. The width correction changed 239 widths, including the outlet
  reach from 0.6 to 5.3 m. All work ran in scratch.
* Hillslope surface volume and sediment are sums over pass days. Export
  is surface volume times summed class concentrations. Native PASS prints
  five significant digits. The watershed outlet includes subsurface
  contributions. Sediment can erode, deposit and move again in channels.
  Outlet results include both hillslope and channel differences.
* Outlet records use the native [event file](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/sedout.for#L502)
  and Rust `ebe_pw0.parquet` for element 916, aligned by calendar date.
  Native volume, peak and sediment print to 0.01 m³, 0.00001 m³/s and
  0.01 kg. Rust values retain Parquet precision. Calendar-year peak is
  the maximum daily outlet rate. Mean discharge divides volume by elapsed
  seconds. Masses in tonnes use 1,000 kg/t.

The complete native runs are on forest under
`/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/260430`. The parent folder
holds S7 outputs and input manifests. To reproduce in fresh scratch,
keep the same directory layout. The native hill driver `native.py` uses
the H352 text control for each ID. `routes.py` creates the two watershed
controls using only the prompt sequence from `template.run`, all 601
new pass names and a duration of 46 years. `pass_check.py` checks the
calendar and sums the native passes. Run `pair.py verify` before
`pair.py` to verify files and build daily and annual comparisons.
`hill_delta.py` writes the individual hill comparisons. `view.py` embeds
the daily data into the HTML file.
