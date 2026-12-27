# D5 decision on routing

27 December 2026 UTC · [Campaign](../package.md) · [Numerical review plan](plan.md) · [Methods, failures and reproduction](methods.md)

**Hold D6.** The candidate closes the measured water balances and preserves ET when the same cells are grouped differently. Blackwood's January 1, 1997 surface export still changes substantially as the physical grid is refined. The effect grows on the finer grids and comes primarily from the liquid profile built up before the flood. No tested grid qualifies for a panel run.

This decision concerns one experimental law on two 80 m planes. It leaves the production model and distributed surface target unchanged. Calibration, field-hill qualification, routed scores and the reserved sites remain outside this result.

## Why the Blackwood flood fails the gate

The first series held surface spacing at 1 m. Soil refinement from 4 to 2 to 1 m lowered January 1 surface export from 33.343 to 33.302 to 32.686 mm. To check the next increment, hold surface spacing at 0.5 m for all three finer grids. The executable allocated 160 surface strips in each. The hourly peak is the largest hourly surface depth divided by one hour. Storage includes ice above the wilting reserve. These depths are over the full plane.

| Soil spacing | December lateral, mm | Dec 31 profile, mm | Jan 1 lateral, mm | Jan 1 surface, mm | Peak, mm/h |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 m | 148.180 | 396.227 | 27.316 | 33.303 | 6.012 |
| 1 m | 150.198 | 394.215 | 27.349 | 32.687 | 5.787 |
| 0.5 m | 151.498 | 392.922 | 27.370 | 31.888 | 5.553 |

The surface change grew from 0.616 to 0.799 mm. Both exceed the 0.1 mm event screen. At fixed 1 m soil, changing just the surface strips from 1 to 0.5 m changed runoff by 0.0011 mm. At 2 m soil and 1 m surface, the 60–30 second time refinement changed it by 0.000021 mm.

[Original grid and time runs](planes.csv) · [Original event comparisons](storms.csv) · [Half-metre extension](half.csv) · [Extension events](half_events.csv)

### Which grid matters on January 1?

[Cross the December 31 liquid profile with the January 1 solver grid](swap.csv). The entries below are January 1 surface export in mm. All nine runs have the same 0.5 m surface target. Each row keeps its original weather, snow, frost, vegetation, surface and pending water. Only the liquid by depth changes. A finer solver inherits uniform subcells within each coarse column. Coarser receivers get the area mean.

| Storm grid | 2 m history | 1 m history | 0.5 m history |
| --- | ---: | ---: | ---: |
| 2 m | 33.303 | 32.555 | 31.733 |
| 1 m | 33.431 | 32.687 | 31.842 |
| 0.5 m | 33.488 | 32.739 | 31.888 |

Start with the 1 m diagonal. Changing the storm grid to 0.5 m while retaining the 1 m opening profile adds 0.052 mm. On that same fine grid, replacing the opening profile with its own history removes 0.851 mm. The net is −0.799 mm. Reversing the sequence gives −0.846 then +0.047 mm. Both paths implicate antecedent storage. The 1.300 mm extra December lateral export is close to the 1.294 mm reduction in opening storage. The added storm-day lateral export is only 0.021 mm. [Matched strip budgets](profile.csv) trace intake, return, storage and gross movement. A gross crossing can count the same water many times.

## Checks that passed

- **Equivalent management.** All [28 regroupings](regroup.csv) passed the 0.1% ceiling, including unequal boundaries. Maximum full and evaluation difference was zero. The largest annual or July–September change was 2.19 × 10⁻¹⁴%. Four independently regenerated computational decks reproduced layer traces, timing and exports byte for byte.
- **Clock.** At eight internal intervals per hour on the 2 m soil and 1 m surface plane, October 26–27, 1994 Cedar lateral export was 4.328771 mm. At 60 and 30 s both were 4.328775 mm to six decimals. The D2 trigger jump did not recur. The 8 and 120 interval Cedar runs took 327 and 1,127 s. Blackwood took 189 and 745 s. At this spacing the numerical differences do not justify 120 intervals/h for routine use.
- **Balance.** Across 69,120 distributed column-hours in the primary plane series, the largest absolute lateral link discrepancy was 5.33 × 10⁻¹⁵ m³ and the largest column discrepancy 1.44 × 10⁻¹³ m³. The distributed full histories had maximum daily audit magnitude 4.13 × 10⁻¹¹ m³ and maximum absolute signed cumulative drift 7.39 × 10⁻⁹ m³. Standard column discrepancies reached 8.32 × 10⁻⁶ m³. Its REAL handoffs require separate bounds. [Frozen-receiver checks](receiver.csv) required a correction despite closure. In [20 distinct full histories](cold_impact.csv) the correction changed no HBP, WAT or PASS bytes.
- **Propagation.** The linear travel benchmark preserves volume and centroid. Its grid-dependent spreading is a reason to examine spatial error even when timing is stable. See the [impulse moments and capacity checks](methods.md#verification).

## Reading the evidence

[Annual and summer increments](increments.csv), [storm increments](event_steps.csv) and [largest daily changes](daily.csv) use finer minus coarser. Annual fluxes are mm/year for 1982–2002 at Cedar and 1982–2025 at Blackwood. JAS totals are mean mm per July–September. Stock columns give mean summer mm above the reserve in successive 20 m bands. Event centroids use hourly midpoints since storm start. Daily comparisons include spin-up. For soil the full difference is final storage change. Empty timing means no export. In the run keys, the first pair gives distributed surface target in m and internal intervals per hour. Standard ignores the target. The directory name ends with the number of soil cells.

## What is still sensitive?

At Blackwood, the 1 to 0.5 m refinement increased January 1 intake by 0.595 mm. Return grew by 0.004 mm. The other storage and timing terms increased by 0.208 mm in aggregate. This is liquid less ET, basal, terminal surface and lateral export and profile change. It includes water carried beyond midnight. The seven-day surface totals are closer, 74.626 and 74.357 mm. The one-day change cannot all be assigned to infiltration. No interior overfill remained at the sampled hour closes. Top excess reached 0.000996 mm, within the legacy 0.001 mm surface-return deadband. The half-metre extension's largest distributed daily audit magnitude was 6.70 × 10⁻¹¹ m³ or less.

Cedar's July–September stock in the 20–40 m band moved from 269.56 to 248.27 to 237.21 mm at 4, 2 and 1 m soil with 1 m surface. With 0.5 m surface the last two stocks remained 248.27 and 237.21 mm, and the 0.5 m soil result was 231.95 mm. The changes are contracting. Mean annual ET fell a further 0.62 mm/year on the last refinement at Cedar and 1.41 mm/year at Blackwood. This is a real change in modeled moisture availability when the soil grid changes. It cannot be excused or rejected by the management-only ET test.

The 0.5 m surface series gives Cedar October lateral export of 4.329, 4.418 and 4.463 mm for 2, 1 and 0.5 m soil. Each admits 223.878 mm and produces no surface export. None meets the [perching screen](diagnosis.py) at 200 mm during that event. The 100–200 mm layer would have to close full, draw laterally and have a non-full layer below. At 0.5 m soil the November storm has two such column-hours in the last 20 m and 0.123 mm of associated gross draw over the plane. The coarser pair has none. November surface export reverses direction, 1.352 → 1.470 → 1.356 mm. Its centroid moves from 14.565 to 14.277 to 14.122 h. Treat the sparse signal as grid-sensitive. The [D3 restrictive benchmark](../d3/README.md#restrictive-column) alone cannot support perching as the cause of Cedar's missing autumn response.

## Decision and next action

**Revise the spatial calculation before reconsidering this law.** Retain the analytical and linkage tests. A useful next investigation would compare December recession and the advancing wet profile against a converged spatial reference on identical strips. Separate spreading in lateral transport from averaging water available to infiltration and roots. Repeat the crossed opening experiment. Require contracting storage and event export errors before choosing a grid. Keep the actual-hill panel, scoring criteria, interactive outlet report and independent-site replays blocked. There is no routed or observed performance claim here.
