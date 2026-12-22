# S2 methods

## What changes

[Replay](sweep.py) builds the [S1 control](../20261222_s1_wave1/methods.md)
from commit `eae2e1ffb697647899120bca51b6dd65c8bfbd66` in scratch
and adds five [interval calculations](interval.rs) beside it.
The reference and every Wave-1 interval see one accepted hydrology
history. The distributed solver can refine a minute further at a
water arrival or hydraulic step. The diagnostic records net liquid,
local excess and direct depth in the minute that generated them,
including zero minutes. Divide unclocked canopy release evenly as in
the hourly control. Check the sums against the hourly partition.

Group consecutive minutes from midnight into 30, 15, 10, 5 and
1 minute intervals. Each positive direct or receiving interval
uses the existing Wave-1 solve with the interval duration and mean
rates. Keep the S1 full-length dry branch, no rain energy from melt,
and the same hourly width inputs across all six calculations.
The latter deliberately holds geometry fixed within the hour.
Use the accepted crossing times for each donor and receiver.

- A direct packet departing at bin close enters the next receiving
  bin. Packets departing earlier enter the current bin. A clean toe
  return enters at the next hour, including midnight. Every bin
  checks its received volume against the water packets.
- Retain S1's uniform class concentration within a donor interval,
  summed incoming class masses and latest direct donor coefficients.
  Only inter-OFE packets persist between intervals. The reference
  continues to drive chemistry, pass delivery and production state.
- Preserve a positive flow when the f32 rate falls below the normal
  range. On 1143, 2020/014, OFE 4, 00:00–00:10, direct depth was
  6.21062831176403 × 10⁻⁴⁵ m. The f32 rate became zero despite
  3.7628334965498067 × 10⁻⁴¹ m³ at the face. The first attempt
  stopped at this check. Use the accepted f64 depth and duration
  to compute the rate and discharge for these intervals. Normal
  rates retain the S1 arithmetic. No water or sediment is discarded.

## Verification

[Readback](readback.py) checks S0's daily observations, ordered
water trace and consumer counts and the 92 production hashes.
It reproduces the entire [hourly results table](../20261222_s1_wave1/periods.csv)
before replacing diagnostic sediment columns with each finer series.
For each interval, reconcile every class on every link by donor,
receiving bin and date. Include the previous bin's carry and check
for unreceived mass after the last day. Repeat S1's station balance
at each solve, retaining the largest local and link residuals in kg.

Reconstruct scalar budgets across each full history, adjacent weeks
and the 12 [prespecified windows](../20261221_hydrology_architecture/audit.py).
Carry only endpoint loads at internal faces across midnight. Close
the final OFE in the departure interval. Use the S1 sum-of-magnitudes
bound with 440 operations per active solve plus one for the hourly
sum. Test the separate 10⁻⁷ relative target whenever scale is positive.
Count all windows in checks.csv. Omit weekly rows with zero scale
and zero endpoint stocks from budgets.csv.

Compare common hourly totals, including the fixed S1 recession
hours and total variation, before comparing the peak of each finer
series. Peak bin rates in kg/h are the bin mass divided by duration
in hours. Bin times give the start in 24-hour time. Hourly peak times
and the event records retain S1's one-based hours. Dates use year and
Julian day. The two minute_rebinned columns show the peak after
aggregating one-minute mass into the same aligned bins as each
comparison. The events file omits inactive outlet hours. In changes.csv
the signed change is coarse minus fine. Sum absolute changes separately
before cancellation at hourly and daily scales.

## Internal pulse

[pulse.py](pulse.py) repeats the entire 1641 history with a trace
of the first hour of 0008/130 on OFE 2. For each segment evaluate
Wave-1's classifier at both ends and any interior quadratic maximum.
Convert to Pa with the average-slope shear and compare with adjusted
critical shear. The [trace](pulse.csv) includes runon, direct outflow,
incoming sediment and the station totals for every active interval.

## Spatial check at fixed sediment time

Only two calls on 1143 needed closer station spacing. The original
100 intervals failed the built-in `erosion.wave1.flux_closure`
test on OFE 4, 2023/093 at 03:00 and 04:00, both in the five-minute
series. The first strict run stopped at 03:00. A diagnostic copy
logged each refusal and continued with the coarse station values to
locate both cases. Those values were excluded from the final sweep.

In the first case the unit inflow was 1.832 × 10⁻⁴ m²/s and the
outflow was 2.751 × 10⁻⁸ m²/s. Load rose steeply through the first
four station intervals and then fell in deposition. The legacy
station sums balanced, but integrating the rates back to the station
loads gave a relative discrepancy of 0.1289. The same check on the
second input gave 0.0147. The existing limit is 0.005.

[grid.rs](grid.rs) reruns only that error with the identical
continuity inputs, fresh loads and enrichment, halving the normalized
spacing four times. The scratch build substitutes the point count and
spacing throughout the same continuity code. Only the sediment
stations change. Each solve must still satisfy the original gates.
The final sweep uses the coarsest passing result for which all finer
trials also pass. Any other error or failure at the finest spacing
stops the experiment. The [station trials](stations.csv) include
rejections and the chosen rows. The first case required 400 intervals
and the second 200. Both exports were invariant at all five spacings. The final 1143
history and the coarse diagnostic had identical focal outlet series, class
totals and daily change metrics. Only internal detachment, deposition
and associated budget arithmetic changed.
The original S1 arithmetic bounds were kept even on these two calls.

## Reproduce

Use the [project Python environment](../../python.md), local archive
and cached release dependencies on forest. Run from the repository
root with a fresh scratch directory. This is a manual diagnostic.
Rust 1.92.0 and NumPy 2.5.5 were used. The final sweep executable
had SHA-256 `62ddf8201fb844d5f3876a543a28b4261914a927015dae94f320a946e901bb92`.
Scratch paths are embedded in the build.

```bash
set -eo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s2_wave1
a=docs/work-packages/20261221_hydrology_architecture
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --locked --release --offline
w=$(mktemp -d)
"$p" -B "$s/sweep.py" "$w/run"
"$p" -B "$s/readback.py" "$w/run"
"$p" -B "$s/pulse.py" "$w/trace"
for f in "$s"/*.csv; do
    if [[ ${f##*/} == pulse.csv ]]; then
        cmp "$f" "$w/trace/pulse.csv"
    else
        cmp "$f" "$w/run/${f##*/}"
    fi
done
```
