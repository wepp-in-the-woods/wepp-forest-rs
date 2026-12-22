# S4 · Wave-1 transfers and storage

**Verified in scratch · 22 December 2026.** Advance the revised
clock and mineral accounting to S5. A short pulse crossing an hour
lost most of its detachment under the [S3 rule](../20261222_s3_reduction/package.md#handoff).
The revised clock recovered the one-minute result at every tested
placement. No additional sediment storage or recovery process was
needed. Production still runs transient sediment.

[Standalone interactive comparison](compare.html) · [Methods and replay](methods.md) ·
[Performance and conservation](../../requirements/distributed-hydrology-performance.md)

## The hour boundary

Move the first hour of 1641 on 0008/130 by 0–59 minutes in a
two-hour window. Keep the accepted water, geometry, soil and
erosion relationships fixed. For 10 of 60 placements (shifts 42–51)
the old test lost the dry minutes on one side of the pulse. It then
averaged over five minutes. The results below use a 45-minute shift.

| OFE 2 quantity | S3 | S4 | Fixed one minute |
|---|---:|---:|---:|
| Peak classifier shear, Pa | 6.981 | 9.466 | 9.466 |
| Detachment, kg | 18.338 | 68.849 | 68.849 |
| Delivered to OFE 3, kg | 32.172 | 85.857 | 85.857 |

[OFE 3 retained all of it](phase.csv). Checking only hill export
would have missed the timing defect. The [revised clock](clock.rs)
uses one minute when a wet/dry change belongs to a continuous run
of direct flow shorter than the hourly soil exchange. Inspect both
sides of the hour using the available day of water. Otherwise keep
S3's five-minute and hourly choices. At midnight a partial run may
receive more resolution than needed. The [original pulse](pulse.csv)
and the shifted controls all preserve the six detaching minutes'
combined mass and maximum shear where the minute clock is used.

For each placement also force each of the six possible changes
among one, five and 60 minutes. Repeat the schedules around midnight.
The paired mineral fluxes agreed at both joins, including transfers
of up to 2.947 kg across the join. Maximum class and source transfer
errors were 3.56 × 10⁻¹⁵ and 8.89 × 10⁻¹⁶ kg. The controlled tests
use the same schedule on either side of the comparison to isolate
day handling. They do not shift the soil or weather calendar.

## Class supply and stocks

The [first replay](trial.py) found one class supply failure on the
revised clock. On 1143, OFE 5, 2020/356 at 05:56, the normalized
terminal load was 9.890277 × 10⁻⁶. The inherited 10⁻⁵ ENRICH
cutoff skipped the blend despite 0.001300 kg of local detachment.
With no deposition, the outlet must contain exactly the incoming
and newly generated grains. Class 3 had 0.000636041724 kg available
and exported 0.000636097451 kg. The overall balance concealed the
class error. The [five observed differences](blend.csv) are small.

The second replay used the existing weighted average for every
positive load on the candidate. Class 3 then exported
0.000636041724 kg. The largest change in total interval export
between the two builds was 8.68 × 10⁻¹⁹ kg. This exception to
the legacy cutoff preserves class supply. It changes no erosion
or transport rate. The tests cover the adjacent floating-point
values and equality at the cutoff.

- The first source ledger formed a small surviving load by subtracting
  two nearly equal amounts. At 05:55 on 1143 OFE 4, 2020/352,
  9.6623 × 10⁻⁵ kg deposited and 3.7973 × 10⁻¹⁰ kg passed on.
  At OFE 5 the class discrepancy reached 2.90 × 10⁻²² kg, above
  the local 2.78 × 10⁻²² kg bound. Withdrawing the survivors
  directly preserved precision. The final replay kept the bound.
- [Source totals](sources.csv) follow generating OFE and day
  through deposition and delivery. The maximum full-history
  discrepancy for a single source and class was 7.28 × 10⁻¹² kg.
  The maximum discrepancy between an individual class deposit
  and the bed increment was 9.10 × 10⁻¹³ kg.
- [All 22,368 balances](balances.csv) passed across five classes
  and their sum, 12 events, 3,708 adjacent weeks and eight histories.
  All 21,528 zero scales closed exactly. Maximum relative error was
  2.78 × 10⁻¹⁵. No conservative bound exceeded 10⁻⁷ of a positive
  scale. No sediment remained in transit at any history end.
  The 278 duration changes with mineral carry included 0.0913 kg
  crossing midnight on 1143.
- On 1143, 25,004.351 kg of class deposits matched the accumulated
  bed. Station decreases totaled 25,004.205 kg. Simultaneous inputs
  and deposits can cancel between adjacent stations. The station
  increases differed from class generation by the same 0.145 kg
  to rounding. Keep the physical and reporting quantities separate.

## Full histories and cost

| Hill | S3 solves | S4 solves | S3 export, kg | S4 export, kg |
|---|---:|---:|---:|---:|
| 1143 | 116,447 | 302,560 | 3,489,586.57 | 3,493,860.87 |
| 485 | 245,016 | 275,082 | 0.001040 | 0.001040 |
| 1641 | 279 | 328 | 0 | 0 |
| 925 | 700 | 1,740 | 629.791 | 630.017 |
| 1 | 3,133 | 3,326 | 0 | 0 |
| 1617 | 2,188 | 10,074 | 0.682 | 0.633 |
| 1660 | 1,867 | 8,363 | 1.024 | 0.976 |
| 459 | 4,989 | 22,613 | 0.000244 | 0.000244 |
| **Total solves** | **374,619** | **624,086** | | |

The [counts](checks.csv) exclude station retries. The revised
clock saves 20.0% against fixed five minutes and 83.7% against
one minute across these histories. On 1143 alone it costs more
than twice the fixed five-minute count of 126,998. Measure coupled
runtime before deciding whether that cost matters.

The [periods](periods.csv) show a 4.274 t increase on 1143
(+0.122%). Absolute daily differences summed to 7.504 t. The
largest change was on 2021/047, from 26.864 to 26.347 t. Fixed
one minute gave 26.188 t that day. Recession export rose from
38.625 to 38.790 t. Both peak magnitudes and times held on 1143
and 925. The S3 control repeated both [station retries](stations.csv)
on 1143 OFE 4, 2023/093 at 03:00 and 04:00. The new clock selected
one minute in both hours and needed no spatial retries.

## Handoff

Build a single candidate for S5 in scratch. Connect its source
and bed ledger to actual P11 chemistry, reports and pass output.
Remove the duplicated controls and tracing for timing. Compare
the eight complete histories with native and set coupled requirements
using the measured costs and fidelity. Retain the pulse, station
and supply checks. Accepted water, counters and 92 production files
matched in S4. These exercised the production transient consumers.
S4 establishes no coupled runtime or chemistry result for Wave-1.
A06, the full archive, H2637, P181 and the 240-control suite stay held.
