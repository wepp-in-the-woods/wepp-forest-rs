# Time refinement through the three-reach watershed

**Passed after correcting the interval writer · 22 December 2026.**
Retain the 2 m mesh and current adaptive step with its 60 s ceiling for
development. Six-year outlet sediment changed by −0.55% between the
original and finest steps. The largest storm peaked at the same time.
Differences decreased under refinement across the six-year record.
Individual event timing and small sediment loads remain sensitive.

The first 15 s run exposed a [pass writer defect](defect.md) on 1143.
Rounding shifted part of a step into a closed hour. The strict reader
caught the inconsistency and stopped the watershed run. The correction
in `674b0e54` keeps each departure within its time interval. Both hills
were regenerated at all three steps. The water solver, erosion equations,
reader tolerances, routing model and production clock are unchanged.

[Methods](methods.md) · [Totals](totals.csv) · [Peaks](peaks.csv) ·
[Differences](changes.csv) · [Timing changes](timing.csv) · [Selected days](events.csv)

## Six years on the same network

Use corrected 1143 and 925 in the [side configuration](../20261222_side_inflows/package.md).
Divide the hydraulic ceiling and Courant limit together. The receiving clock
remains ten minutes. Each run covers 2,192 days, 2020–2025.

| Quantity | 60 s | 30 s | 15 s |
|---|---:|---:|---:|
| Outlet water, m³ | 444,774.70 | 444,774.51 | 444,774.42 |
| Peak discharge, m³/s | 0.277950 | 0.277653 | 0.277464 |
| Hillslope sediment, tonnes | 3,205.99 | 3,192.06 | 3,186.91 |
| Outlet sediment, tonnes | 1,359.53 | 1,354.06 | 1,352.08 |
| Final loose bed, tonnes | 1,846.56 | 1,838.10 | 1,834.93 |
| Largest daily outlet load, tonnes | 80.67 | 80.68 | 80.66 |

On 2025/352 all three runs reached their maximum discharge at 02:10.
The ten-minute maxima for volume and sediment also occurred in the slot
ending at 02:10. The full-record peak discharge fell 0.175% with refinement.
The total variation of both ten-minute series decreased.

| Sum of absolute changes | 60 to 30 s | 30 to 15 s |
|---|---:|---:|
| Ten-minute outlet water, m³ | 405.65 | 167.54 |
| Ten-minute outlet sediment, kg | 7,349.85 | 2,802.64 |
| Daily outlet sediment, kg | 5,621.15 | 2,048.58 |
| Daily closing suspension, kg | 63.39 | 25.67 |

## Event sensitivity

- **2024/358.** [At the hillslope](pulse.csv), 1143 delivered 4.238,
  0.043 and 0.046 m³ in slot 21. In slot 23 it delivered 4.028,
  7.987 and 7.958 m³. The watershed peak shifted from 05:20 to 04:40
  and stayed there. It rose from 0.01481 to 0.01784 and 0.01783 m³/s,
  about 20% higher at the finest step. The second refinement changed
  outlet load from 1.593 to 1.597 kg. Retain this pulse for timing checks.
- **2021/358.** The largest daily load difference on the finer pair
  was 64.58 kg. Outlet sediment declined from 858.53 to 742.47 to
  677.89 kg. Hillslope supply already showed this change, falling
  from 2,324.90 to 2,016.41 to 1,864.04 kg. The daily outlet volumes
  differed by less than 0.06 m³ on roughly 1,078 m³. On 2021/003,
  another sensitive day, outlet mass fell from 167.43 to 142.51 to
  130.65 kg. Period totals alone would miss these changes.
- **2023/344.** Closing suspension was 4,315.12, 4,318.21 and
  4,318.17 kg. Both finer runs peaked ten minutes later. All stocks
  reached the next day without a gap.
- **Peak selection.** Daily peak times changed on 28 days in the first
  comparison and 20 in the second. On 2020/012 the winner moved from
  00:40 to 22:20 on the finer pair. At 30 s the competing peaks were
  0.018802 and 0.018791 m³/s. The two pulses exchanged rank.
  Four days per comparison switched between positive and zero discharge.
  The largest affected peak was 1.70 × 10⁻¹⁹ m³/s. No tail was clipped.

## Checks and limits

All six [hill histories](hill_totals.csv) passed the independent
[budgets](hill_budgets.csv) and [source checks](hill_source.csv).
The maximum relative water residual was 5.04 × 10⁻¹⁴ and the largest
class residual was 3.95 × 10⁻¹⁵ or less. See [step counts](hill_steps.csv),
[hill changes](hill_changes.csv), [OFE events](hill_events.csv) and
[pass deliveries](delivery.csv).

Each [network](windows.csv) met the 10⁻⁷ target in all 314 adjacent
windows and their union. Maximum relative residuals were 4.60 × 10⁻⁸
or less for water and 1.91 × 10⁻¹⁵ or less for each class and total
sediment. The conservative water rounding bound exceeds the target
in every window. Full-period water drift was at most 0.512 L in magnitude.
Accepted discharge and storage stayed nonnegative despite negative raw
MC4 estimates on 851, 859 and 854 days. All 946,944 reach intervals
per configuration reconciled by [class](hills.csv) and [origin](years.csv).
The 900 m erodible depth left ample substrate. No exhaustion or field
accuracy claim follows from this replay.

All 19 watershed files per configuration matched across one worker,
eight workers and the scratch probe. Requesting full hydrographs changed
only the discharge table. Endpoint reconstruction matched every published
daily peak and every interval volume. The locked workspace passed 646
tests with five ignored. All four clock tests and seven subhourly
harness tests passed.

## Next action

Refresh the eight development histories and both P11 chemistry ledgers
with the corrected writer before profiling. Use the corrected 2 m control
as the byte reference for subsequent optimization. Keep 2024/358 and
2021/358 for checks of any change to the hydraulic step. Keep A06, the
archive, H2637 and P181 on hold.
