# D6 · Separating management geometry from return timing

27 December 2026 UTC · [Interactive experiment](../d6/lateral-flow.html#grouping) · [Campaign](../package.md#current-handoff) · [Prior boundary study](../d6_boundary/README.md) · [Replay](methods.md)

## Decision

**Keep integrated discharge at 1 m and eight intervals per hour for distributed development. Hold adoption.** Use a finer paired run for flood peaks and the groundwater split. Preserve the analytical cascade at genuinely incompatible faces. The standard experiment has a separate problem when a downstream soil state can alter an upstream return that was already used to determine surface connectivity. A whole-hill fallback can change the flood peak substantially.

## Two ways of changing the number of OFEs

An overland flow element (OFE) specifies a management reach. On the fixed 80 m planes, each of the seven layouts resolves to the same 80 soil columns in both climates and both hydrology modes. That gives four histories and 28 reporting checks. A split through a column gives each adjoining management unit its share of that column’s area. The share affects reporting only. [Layer reconstruction](storage.csv) across 1,324,800 distributed layer-hours reproduced the area means of closing liquid, ice, root withdrawal, lateral flux and basal leakage within 1.28 × 10⁻¹³ mm.

The [field mapper](../d6/geometry.py) used for the original experiments rounds length divided by target spacing separately in each reach. Repeating it with [18 layouts](terrain.csv) moved the grid in ten. The four-way split on Cedar 681 turned six columns into four. At Blackwood 101 it turned 26 into 24. Distributed mean annual results follow, in mm/year except the peak in mm/h.

| Profile | Cells | ET | Lateral | Basal | Surface | Peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar 681 original | 6 | 516.570 | 3,167.874 | 63.806 | 0 | 0 |
| Cedar 681 split | 4 | 518.302 | 3,161.399 | 68.384 | 0 | 0 |
| Blackwood 101 original | 26 | 509.999 | 931.982 | 3.168 | 0.956 | 3.665 |
| Blackwood 101 split | 24 | 510.233 | 931.746 | 3.178 | 0.948 | 3.745 |

Even though nothing about the trees changed, Cedar’s ET rose 0.34%. The largest distributed summer ET difference was 1.48 mm at Cedar. At Blackwood, a change of only 0.043 mm was 1.50% of the very small 1995 summer total. The two-reach controls on these hills kept the same count. Their daily water fields agreed exactly, apart from one double-precision unit of area on Blackwood 101. All their pass volumes and hourly files matched byte for byte.

The [fixture-specific join](join.py) preserves slope knots and rejoins identical soil and complete management records before selecting spacing. All [18 profiles](joined.csv) recovered the original model geometry. Four complete replays of the repaired four-way splits, both hills in both modes, matched all 11 output files each. The proof covers the five single-source profiles tested. A general mapper must retain the original reporting areas and any actual management or material changes. Never infer equivalence from the slope alone.

### Fixed-grid results and cost

All [28 checks](regroup.csv) passed. The largest relative difference in 2,016 ET comparisons was 1.21 × 10⁻¹⁴% or less. Daily whole-profile water, frozen water and snow agreed within 9.10 × 10⁻¹³ mm. This tests reporting invariance on a fixed grid. The [plane histories](plane.csv) also expose a difference between hydrology modes.

| 80 m plane | ET | Surface | Lateral | Groundwater | Delivery | CPU seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blackwood distributed | 515.073 | 2.328 | 551.227 | 3.258 | 556.812 | 446 |
| Blackwood standard | 515.115 | 2.627 | 550.895 | 3.258 | 556.780 | 332 |
| Cedar distributed | 685.915 | 557.581 | 1,715.362 | 369.860 | 2,642.802 | 1,045 |
| Cedar standard | 685.914 | 587.350 | 1,685.359 | 369.856 | 2,642.565 | 2,655 |

Fluxes are mm/year. Cedar standard exported 29.77 mm/year more surface water and 30.00 mm/year less lateral water. The difference in total delivery was −0.237 mm/year. On January 7, 2002, peak export was 10.299 versus 4.771 mm/h. See [daily extremes](plane_changes.csv). Neither of the two short Cedar field profiles produced surface runoff, so those profiles alone could not expose the issue.

The wet Cedar plane averaged 6.94 passes per day and reached 194 on January 25, 2002. The Blackwood plane averaged 1.02 and reached 91. There were [repeated returns](plane_cycles.csv) on 104 Cedar and three Blackwood days. CPU times include output and different diagnostic loads. They illustrate the expense of this verification algorithm, especially on a wet slope. They cannot predict production speed.

## The standard calculation contains a feedback loop

The distributed surface solver advances on the same physical grid as the synchronized soil calculation, with 0.5 m target surface strips. Standard hydrology first determines the surface connection across an equivalent plane for the day. Water returning to the surface can connect the next cell. Integrated drainage uses that next cell’s state to reconstruct the upstream flux. This can change the return used to establish the connection.

In scratch we replay the day until every interior cell’s 24 hourly returns agree exactly with the values used by the surface solver. With the one-way analytical cascade, two independent schedules gave byte-identical files on all five hills. With integrated reconstruction, the unmodified iteration repeated a previous set of returns on all three Blackwood profiles. Without intervention those histories stop. On a repeated cycle, the local experiment uses the analytical cascade at the first varying donor face for the day and restarts from the same morning. The whole-hill experiment switches every face for the day. Both restore integrated reconstruction the next morning. These are tests of numerical sensitivity. Neither is a user setting.

| Hill | Days with cycles, local | Most passes | Annual delivery S − D | Annual surface S − D | Annual lateral S − D | Largest daily surface S − D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar 381 | 0 | 1 | −0.014 | 0 | −0.049 | 0 |
| Cedar 681 | 0 | 1 | +0.051 | 0 | +0.047 | 0 |
| Blackwood 101 | 1 | 39 | −0.024 | −0.104 | +0.080 | −8.172 on 1997-01-01 |
| Blackwood 161 | 5 | 145 | −0.385 | −4.980 | +4.595 | −51.175 on 1997-01-01 |
| Blackwood 561 | 98 | 162 | −0.234 | −9.604 | +9.370 | +35.428 on 2021-10-24 |

S is standard with local fallback. D is distributed. Annual differences are mm/year over 1982–2002 at Cedar and 1982–2025 at Blackwood. The signed daily extreme in mm uses the full histories beginning in 1980. Delivery includes surface, lateral and groundwater export. Basal leakage enters groundwater. Counting it again would double count water. These modes differ in surface transport and precision. Their difference cannot isolate reconstruction error. See [histories](field.csv), [first changes, extremes and totals](changes.csv), [annual and summer ET checks](field_et.csv) and [cycles](cycles.csv).

## Why one day changes the decision

On January 2, 1997, Blackwood 101 experienced two cycles, beginning at cells 16 and 17. At the first face the largest hourly return mismatch was only 0.06989 mm. The two fallback histories started from identical states and produced no direct storm runoff. At cell 17, 97.2897 mm of net local water entered the soil in both. The first hour received **17.906 mm** when return connected the cell and **4.162 mm** when it did not.

Standard uses the local hourly winter release to allocate net input on a connected cell. An isolated cell uses the fitted storm profile. That distinction changes the hourly intake even when there is no storm water to route between cells. The [trace](iteration.csv) shows the change propagating downslope. At the toe, the extra 81.004 mm of return over one cell is 3.116 mm over the 26 equal cells. The whole-hill alternative left 3.116 mm more in the soil. Its cumulative delivery difference through 2025 was only −0.0000013 mm.

We replayed that day only, making every cell use its own hourly winter release to distribute the original net input. Each run starts with the same January 1 closing state and keeps upstream returns separate. The two fixed sets of faces repeat the switches made by the original runs. The third allows reconstruction at all eligible faces.

| January 2 treatment | Passes | Surface mm | Peak mm/h | Closing soil water mm |
| --- | ---: | ---: | ---: | ---: |
| Original timing, local fallback | 39 | 32.007 | 5.685 | 507.274 |
| Original timing, whole-hill fallback | 16 | 28.891 | 3.122 | 510.390 |
| Local timing, faces 16–17 on cascade | 15 | 36.673 | 8.791 | 502.608 |
| Local timing, whole hill on cascade | 14 | 35.803 | 8.727 | 503.478 |
| Local timing, no additional fallback | 15 | 36.614 | 8.791 | 502.666 |
| Distributed reference | — | 27.767 | 3.665 | 494.022 |

With timing held in common, the fallback peak gap shrank from 2.563 to 0.064 mm/h. Both standard peaks rose. The experiment identifies an amplification mechanism. It gives no observational basis for choosing the higher peak. Distributed has a different antecedent history. Compare the [two-day hydrographs](hourly.csv), [cell 17 intake](connection.csv), [week](storm.csv) and [controlled clock replays](clock.csv).

### Starting the timing experiment in 1980

When each cell uses its own local winter schedule from 1980 whenever no direct storm water enters or leaves, Blackwood 101’s January 2 peak becomes **5.445 mm/h**. The previous day’s runoff increases by 10.198 mm. The January 2 replay now encounters one two-pass cycle of 0.00000373 mm at cell 16, instead of the two large oscillations. The one-day test and the full simulation answer different questions. Only the first holds the entering state fixed.

| Original → local melt timing | Days with cycles | Largest local mismatch, mm | Mean annual surface change, mm/year | Largest absolute daily peak change, mm/h |
| --- | ---: | ---: | ---: | ---: |
| Cedar 381 and 681 | 0 → 0 | 0 → 0 | 0 | 0 |
| Blackwood 101 | 1 → 1 | 1.657 → 0.00000373 | +0.150 | 2.715 |
| Blackwood 161 | 5 → 5 | 0.0000149 → 0.0000149 | +3.384 | 14.035 |
| Blackwood 561 | 98 → 104 | 2.709 → 0.00140 | +3.948 | 17.849 |

Many cycles are small. Of 118 original field cycles, 113 had a local mismatch of at most 0.00001491 mm. The next largest was 0.06989 mm. Those sizes describe the sample and supply no physical tolerance for accepting an inconsistent day. Local timing reduces large mismatches but leaves 130 cycles across 110 hill-days. Keep the current distributed winter calculation unchanged.

## Unequal depths

A second test placed different profiles on the two halves of Blackwood 101 and reversed their order. Of 2,773.995 m³ crossing from 970 mm to 380 mm depth in 46 traced days, 1,918.768 m³ originated below the shallower base. The last cell received 2,515.047 m³ including ordinary overlap. In the reverse direction the deepest cell received zero. Independently integrating the vertical distribution reproduced each hourly credit within 7.11 × 10⁻¹⁵ m³. Full-history daily volume discrepancies at this contact stayed below 0.000038 m³ in both modes. See the [contact ledger](interface.csv).

The 69% unmatched fraction makes bottom placement consequential on this constructed contact. It does not tell us how water traverses an actual bedrock step. Before extending the rule, compare bottom receipt, return and travel time where depth and downslope connectivity are independently constrained.

## Balance and verification

Across the 46 [field and sensitivity records](field.csv) and four planes, the largest absolute daily hillslope residual was below 3.61 × 10⁻¹² mm in distributed and 0.00124 mm in standard. The largest absolute cumulative standard residual was 0.126 mm or less over a full history. The largest absolute standard column-hour residual was below 0.000322 mm. Standard keeps single-precision state at hour close. All accepted trials passed the applicable link and hourly volume checks. The tests establish numerical closure at those scales. They do not establish physical accuracy.

Rebuilding the reductions reproduced all 17 CSV tables and the report. See the [methods and executable identities](methods.md). The analytical control and the passive trace tests each matched all 11 files per hill. Repeating the local fallback on Cedar 381 and Blackwood 101 also reproduced all outputs exactly.

## Review priorities

1. Keep the physical grid independent of equivalent management boundaries. Test a general mapper with repeated and genuinely different schedules, material contacts and preserved reporting areas before applying it to long profiles.
2. For standard hydrology, establish one timing rule for local winter water when direct storm transport is zero. Check the zero-flow limit from both sides, interception and the distinction between local release and arriving water. Preserve a connected-plane calculation for actual transported excess. Audit the first remaining cycles with higher-precision returns and explicit mass accounting before considering an iteration tolerance. Keep fallback automatic and local.
3. Review cost and balance on long profiles before expanding the synchronized test beyond these five. Keep the previous divide treatment experimental, use paired refinement for flood and groundwater claims and hold adoption. None of these tests establishes outlet, disturbance or sediment performance. No calibration settings or production model options changed.
