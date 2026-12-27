# Cedar’s March 2 runoff change starts with refreezing in February

27 December 2026 UTC · [D5 findings](README.md) · [Methods](methods.md) · [Original exception](../d5_sync/exceptions.csv)

**The winter calculation has a discontinuity.** At 2 m soil spacing, one column enters March with surface ice at 8/h and none at 16/h. The ice can activate winter processing while the heat calculation sees no soil frost front to thaw. The same state occurs on the provisional grid. A small response to clock refinement there does not rule out a shared error.

![The 16 per hour case runs out of ponded water first, establishes a frost front and subsequently thaws](winter.png)

## The split at 48–50 m

Trace one-based column 25 on the original Cedar plane with 2 m soil and 1 m surface strips. Start both clocks in 1980. February 4, 1997 already has different amounts of ponded thaw water in the frost calculation, 2.364 versus 1.108 mm. This storage is separate from water in the surface routing calculation. Both columns subsequently freeze equal amounts of ponded water through hour 21 of February 8. The difference in ponded stock persists. The replay isolates what amplifies it. Its earlier origin remains open.

[Hourly heat trace](heat.csv) · [Matched freezing calls](pond.csv). February 8 is day 39. At hour 22 both columns have the same forcing, an adjusted temperature of −3.203 °C, a surface heat flux of −3.591 W/m² and a lower heat flux of +2.542 W/m². Both select freezing. The routine computes available cooling for ponded water separately using snow, residue and first-cell soil resistance.

| Quantity in column 25, mm | 8/h | 16/h |
| --- | ---: | ---: |
| Opening surface ice | 1.092487 | 1.092487 |
| Opening ponded water | 1.271475 | 0.015923 |
| Ponded water that can freeze this hour | 0.038464 | 0.038464 |
| Remaining ponded water | 1.233011 | 0 |
| Closing surface ice | 1.130951 | 1.114860 |
| Closing soil frost-front depth | 0 | 2.229719 |

In [the freezing calculation](../../../../src/continuous/frost.rs#L853), freezing ponded water adds surface ice without advancing a front. At 16/h time remains to freeze soil. The [incipient front calculation](../../../../src/continuous/frost.rs#L795) uses the accumulated ice divided by 0.5 to locate the front. The two runs differ by 0.0161 mm of ice at the end of the hour. They now follow different paths during thaw.

The [scratch probe](pond.rs.in) reruns that exact function on private copies of the opening mesh and exchange arrays at each freezing hour with zero front. It changes only ponded water. For hour 22 on either history, setting ponded depth to 0.010 mm establishes a front of about 2.207 mm. The next representable depth above that strict ponded-water cutoff gives 2.221 mm. Setting the depth to the hour’s freezing capacity gives no front. The nearest representable depths on either side also give no front. The remaining time or energy is too small to advance soil ice. The trace brackets the change between finite supplies. It does not locate a one-bit switch at equality. See tests under, at, over and less, full, more in the table. Actual repeats use the unmodified opening.

At hour 13 on February 10 (day 41), the 8/h column receives +11.97 W/m² at the surface and +2.56 W/m² below. With zero front and no separated layers, [branch selection](../../../../src/continuous/frost.rs#L1360) returns 0. The 1.746 mm of surface ice remains. At 16/h the front enables thaw from below and then above. Ice falls to zero by hour 24. The warm zero-front state can persist because new cooling can add ponded ice while heating selects no thaw. This is a concern for physical interpretation even with a closed water ledger.

## What changes on March 1?

[Daily gate trace](gate.csv). March 1 (day 60) has 55 mm precipitation, minimum temperature +0.6 °C and maximum +6.1 °C. Column 25 opens with no snowpack, no pending snow input and zero frost-front depth on both clocks. The 8/h run still has 2.121 mm of surface ice. The 16/h run has zero. The [winter decision](../../../../src/continuous/driver.rs#L629) calls [Frost::frozen](../../../../src/continuous/frost.rs#L1800), which includes surface ice ≥0.010 mm. That is the only active condition in column 25 at 8/h.

Winter processing separates 2.548 mm of snowfall and retains 1.211982 mm of snow water at midnight. Bypassing winter sends 55 mm to the ordinary precipitation path. Both clocks enter winter on March 2 because the minimum is −1.1 °C. The winter path releases 14.012211 mm of liquid and the bypass path releases 12.800229 mm. Their difference equals the overnight carry. The whole-plane carry difference is only 0.03030 mm because this is one of 40 equal columns.

[Intervention](winter_runs.py) · [Plane results](march.csv). Invert only the March 1 decision in column 25, separately for each uninterrupted history. All other decisions remain live. This intervention changes phase, within-day delivery and frost processing together. It is a diagnostic branch change, with no proposed replacement physics.

| Clock | March 1 decision | March 2 surface, mm | Hourly peak, mm/h | March 2–8 surface, mm |
| --- | --- | ---: | ---: | ---: |
| 8/h | Winter, observed | 4.280195 | 0.588373 | 33.287078 |
| 8/h | Bypass, imposed | 4.532126 | 0.594425 | 33.286898 |
| 16/h | Bypass, observed | 4.761027 | 0.700675 | 33.297580 |
| 16/h | Winter, imposed | 4.476793 | 0.588701 | 33.297702 |

Changing that decision moves March 2 by 0.252 or 0.284 mm depending on history. The original increment is 0.481 mm. With both clocks using winter, 0.197 mm remains. With both bypassing it, 0.229 mm remains. The two interventions shift the seven-day totals by less than 0.0002 mm each. The gate explains part of the daily response. It cannot explain the full clock effect.

## Does the provisional spacing avoid it?

[Fixed 0.5 m surface](grids.csv) · [Provisional openings](candidate.csv). At 1 m soil the same 50–53 m strip enters March 2 with snow and ice at 8, 16 and 32/h. The 0.5 m soil grid gives the same extent. On March 1 at 1 m and 8/h all three affected columns have zero front and 2.095 mm surface ice. All columns holding ice at the end of March 1 first report zero again on April 5. The 2 m soil grid instead changes from 48–54 m to 50–54 m with time refinement.

* March 2 export from 8 to 32/h changes from 4.775 to 4.777 mm at 1 m and 4.719 to 4.723 mm at 0.5 m.
* At 8/h, 1 m minus 0.5 m is +0.056 mm on March 2 and +0.866 mm over March 2–8. Time refinement and spatial refinement test different sensitivities.

The [February trace](frost_runs.py) and [reducer](winter_check.py) use the synchronized source with observation code in scratch. Day is the 1997 Julian day, hours are 1–24, temperatures °C, fluxes W/m², resistance m² °C/W, and depth fields ending in `_m` are metres. An empty heat record means a return before branch selection. The resulting gap in the pond trace marks those unobserved hours. The [manifest](winter_manifest.csv) records binaries and exports. Check all observational HBP, PASS and WAT bytes against the synchronized archive and check pre-intervention WAT and PASS records on both forced paths.

The archived frost source matches the repository at `03404740`. Native Forest at `b96bfced` has related ponded freezing in `src/frzng.for` but its outer entry condition in `src/contin.for` lines 873–875 tests front depth, snow and minimum temperature. These experimental Rust runs establish a discontinuity and an unresolved surface-ice thaw path. They do not establish a native Forest defect. Review the intended heat and water balance for ice with no front before interpreting this as ordinary discretization uncertainty. No winter rule was changed in the candidate.
