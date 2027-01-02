# When should a rectangular hillslope return to hourly soil exchange?

1 January 2027 · [Storms and decision](../transition.html) · [Hillslope study](../package.md) · [Reader checks](review.md) · [Original exchange study](../exchange/README.md)

**Keep ten-minute exchange while any section with soil still produces direct runoff. Carry pending selections across midnight.** This recommendation replaces the earlier proposal for connected rectangles. It preserves the existing rising-flow trigger and its extra hour. The experiments leave production unchanged.

## Two storms isolate the effect of available space

We chose the [two exceptions](../exchange/exceptions.csv) before testing alternatives. On each hillside these are the hours when the original adaptive rule increased absolute outlet volume error most relative to hourly exchange against a 30-second calculation. We replayed from 1 January 1980. All experiments keep width fixed within each comparison. The model treats each connected section as an overland flow element with its own soil column.

The [hourly records](events.csv) give the outlet volume and the full day total. On 350 the switch occurred at 04:00 on 24 October 2010. On 581 it occurred at 16:00 on 6 June 1996. Each intervention below changes only that hour, on the whole hillside. Later hours follow the original adaptive logic with their new history. The original rule uses one exchange at hour close and eight internal drainage steps in these hours. A selected hour uses six exchanges and two five-minute drainage steps per exchange.

| Intervention | Change during the switch hour | 350 outlet (m³) | 581 outlet (m³) |
| --- | --- | ---: | ---: |
| `adaptive` | Original schedule | 177.04 | 44.89 |
| `steps` | Twelve internal steps and one exchange | 177.04 | 44.89 |
| `freeze` | Six exchanges, withhold changes in remaining space until hour close | 177.04 | 44.89 |
| `force` | Six exchanges, update space each time | 2.07 | 25.26 |

The [ten-minute records](intervals.csv) number sections from one at the divide and steps from zero at the start of the hour. Each row gives the available space before infiltration and the remaining space after it, before the soil update. The next row for that section includes any update. The soil calculation gives the surface a new mean depth of available space in the top two layers. It adds increases uniformly across the section and distributes decreases in proportion to remaining space. The `freeze` control withholds both increases and decreases. Infiltration still consumes space.

For each interval, opening surface storage plus local liquid on soil, direct inflow and the interval share of hourly inflow equals infiltration plus direct outflow plus closing storage. The hourly inflow includes water from exposed rock and soil return from uphill. The separate local rock volume in `rock_hour_m3` repeats on all six rows. Count it once per section-hour. It bypasses local soil. The outlet also includes any local return to the surface. Internally, return passes to the next section over the following hour. These schedules leave that transfer, tile removal, erosion and reporting hourly.

At the foot of 350, the first ten minutes reduced 134.19 m³ of space to 32.72 m³. With six exchanges the next interval began with 144.34 m³. Under hourly exchange it began with 32.72 m³. The 174.97 m³ of direct outflow that disappeared with six exchanges left 2.07 m³ of local rock water at the outlet. On 581 the last section filled 4.28 m³ in the first interval and took in that much each interval under frequent exchange. Delaying the switch once restored the 16:00 volume but produced 40.28 m³ at 17:00 against 20.83 m³ with fixed ten minutes.

## Test the rule over all hours

We compared 350, 547, 548, 549 and 581 over 1980–2025. Each schedule has 2,016,240 hillside-hours. The [scratch patch](patch.py) applies adaptive exchange to connected rectangles. A rise in net rain or melt on any section selects the current and next hours. A rise in completed direct outflow selects the next two. Both comparisons start each day at zero. Surface routing stays at ten minutes in all the trials except the reference. The reference uses 30-second surface and soil updates. It measures sensitivity to resolution. It cannot establish predictive accuracy.

For the conditional extensions, each section can select one more hour before the final exchange of an already selected hour. A single section selects the whole hillside. `carry` and `space` retain all pending selections, including those from the original triggers, by shifting the selection bits forward one day at midnight. The other adaptive schedules clear them.

| Schedule | Rule | Frequent hours (%) | Hourly volume gap (%) | Daily deposition capture (%) |
| --- | --- | ---: | ---: | ---: |
| `hour` | Production rectangle | 0.00 | 3.905 | 70.290 |
| `adaptive` | Original trigger | 15.62 | 2.992 | 87.881 |
| `extra` | Three hours per trigger instead of two | 17.50 | 2.480 | 87.935 |
| `rain` | Local net rain or melt on soil continues | 22.55 | 1.650 | 87.933 |
| `entry` | Any water infiltrates | 24.74 | 1.545 | 87.943 |
| `room` | Positive infiltration over the hour equals or exceeds remaining space before the last exchange | 18.68 | 1.551 | 87.943 |
| `flow` | Any direct runoff on a section with mineral soil | 20.42 | 1.549 | 87.945 |
| `space` | Remaining space rule with midnight carry | 19.87 | 1.310 | 87.966 |
| `carry` | Direct runoff rule with midnight carry | 20.80 | 1.258 | 87.968 |
| `ten` | Six exchanges every hour | 100.00 | 1.232 | 87.978 |

The [pooled scores](summary.csv) use sums over all hillsides. For water and sediment delivery, divide the sum of absolute differences by the corresponding reference total. The peak comparison uses each day's largest hourly volume. Count shifts in the first maximum hourly volume in each calendar year. Deposition capture credits the smaller of the two whole-hill gross deposition totals on each day. Excess counts deposition above the reference that day. Divide both by total reference deposition. No position enters these calculations.

The [per-hillside scores](scores.csv) use fixed ten minutes for switch tests to hold surface routing constant. Count the first hour back on hourly exchange and the following hour, including overnight. The original windows contained 98,163 m³ of absolute volume differences. The extended rule left 288 m³ in those same hours and 262 m³ across its own windows. Across **all** hours the gap fell from 146,276 to 2,319 m³. That checks for spikes moving outside the original windows. Keeping pending selections across midnight reduced the midnight-to-02:00 portion from 15,396 m³ with `flow` to 781 m³ with `carry`. Both comparisons include changes accumulated earlier.

The direct runoff rule reads a quantity the model already calculates. It needs no new threshold or sum over surface cells. With midnight carry it moved all five hourly records closer to the 30-second comparison than the original adaptive rule. The remaining gap from fixed ten minutes concentrates on 548 (1,416 m³). The largest single residual occurs on 581 on 30 December 2022 at 15:00. The extended rule gave 105.91 m³ against 85.69 m³. Do not infer agreement for every flood hour. The worst daily fields compare with 30 seconds. All times label the start of an interval.

## Check the synthetic storms

We [replayed](synthetic.py) the [twelve rectangles](synthetic.csv) from the [synthetic study](../exchange/README.md) with the extended rule. Each case runs through 1980. Totals span 7–13 January. The three grades, two storm histories and two cover arrangements are alternative scenarios. Summing them gives a comparison across tests, never a catchment yield. The earlier runs give the original and fixed-ten values. The extended rule uses the daily interchange water volume, which can differ in the last digits from the earlier internal hourly sum. The sediment columns give gross detachment, gross deposition and outlet mass.

Delivery summed to 74,139 kg for the original adaptive rule, 74,128 kg for the extended rule and 74,111 kg with fixed ten minutes. The uniform rectangle with rock, a burn and forest under the six-hour storm still delivered 295.14 kg under both adaptive rules. The original hourly calculation gave 4,714 kg. The change preserves the example that prompted this investigation.

## Verification and cost

The [driver](run.py) checks the [archived decks](../exchange/decks.json) before running the 46 histories of 16,802 days each. All five water ledgers must pass their model bounds. The ten output files per original adaptive run matched the [Blackwood archive](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10.md). We reused that study’s 6c29f5d4 hourly, fixed ten-minute and 30-second histories. New runs start from Forest-RS `1872d0741c40138299178bd1e1627f0c7bbb04ce`. The [analysis](analyze.py) checks daily water, five nonnegative sediment classes and gross detachment minus deposition against reported outlet mass. It uses absolute tolerance 10⁻⁸ in m³ or kg and relative tolerance 10⁻⁹.

All prior days of hourly outlet water matched exactly for each intervention. On the study day, the internal surface traces matched exactly up to the switch and through its first ten-minute interval, apart from the schedule flag. The pass writer scales hourly shares to the single-precision daily volume. Its comparison with internal volumes uses absolute tolerance 10⁻⁷ m³ and relative tolerance 10⁻⁶. We used internal volumes to check the timing of the first change.

The [release comparison](benchmark.csv) used the uninstrumented binaries with one worker on each of five concurrent hillsides on a dual Xeon E5-2697 v2 host. We rotated the four schedules through four positions, alternating cores 0–4 and 12–16 by block. Each hillside ran the full history four times per schedule. The [benchmark](bench.py) checks all ten output files against the previous benchmarks or the new instrumented run. Timings vary with host load. We used separate cores for diagnostic work during part of the benchmark. Sum the five per-hill means for wall time and CPU time. Use maximum resident memory per process.

## Reproduce

Use the [project Python environment](../../../python.md) from the repository root, the archived Blackwood decks, cache and pass reader (`water.py`), locked Cargo dependencies, GNU time and taskset. The paths below refer to the study host. All model changes apply to an extracted tree. The second build re-extracts the same source with only the extended rule and no tracing.

```sh
study=docs/work-packages/20270101_synthetic_hillslopes/transition
archive=/home/workdir/scratch/blackwood-flow10.UmVSintq
work=$(mktemp -d)
bash "$study/build.sh" "$work"
.venv/bin/python -B "$study/run.py" "$archive" "$work"
.venv/bin/python -B "$study/analyze.py" "$archive" "$work"
.venv/bin/python -B "$study/synthetic.py" "$work"
for file in scores summary events intervals synthetic
do
    cmp "$work/results/$file.csv" "$study/$file.csv"
done
bash "$study/build.sh" "$work" carry
bash "$study/../exchange/candidate.sh" "$work"
.venv/bin/python -B "$study/bench.py" "$archive/decks/rect" "$work" "$work" carry
.venv/bin/python -B "$study/render.py" "$work/transition.html"
cmp "$work/transition.html" "$study/../transition.html"
```

The report uses the recorded timings. The replay writes fresh timings under the scratch directory. Keep production unchanged pending review. A production change should preserve single-section and mapped behavior, test midnight continuity and dry exits, and repeat these release comparisons with the integrated build.
