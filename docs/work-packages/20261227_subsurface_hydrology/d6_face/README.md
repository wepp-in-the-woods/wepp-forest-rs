# Integrated lateral flow across changing slopes and materials

27 December 2026 UTC · [D6](../d6/README.md) · [Campaign](../package.md) · [Equations, experiments and replay](methods.md)

**Carry the discharge reconstruction into the next coupled test.** Use the local slope, conductivity, area, stock and hydraulic ceilings. Reserve the analytical cascade for missing or incompatible neighbors, sealed contacts and extreme rates. A flat profile, a local extremum or an inactive donor can still produce a zero correction. No soil parameter or selectable process was added.

The evidence covers numerical benchmarks, one prescribed-input Blackwood window and an isolated drainage hour on each of 75 hills. The hills started at their first January 1980 opening with no external water entering that hour. Their initial drainage is useful for testing the algorithm. Flood timing, infiltration feedback, dry-season ET and cumulative differences require uninterrupted coupled histories. The [subsequent coupled experiment](../d6_coupled/README.md) and [interactive comparison](../d6/lateral-flow.html#faces) cover five multidecade profiles. Production still uses the inherited drainage calculation.

## Why the old restriction mattered

The D5 algorithm could improve transport only when three consecutive columns had identical geometry and layer laws. Grade enters the lateral rate through the gravitational projection of the slope. Even gentle changes usually broke equality. Separately, the original driver stopped the entire line if any lateral rate times the interval exceeded 0.5. The [field screen](field.csv) uses a local fallback as its comparison so that all 75 lines can run.

| Screen at 1 m target, 8 intervals/h | Layer positions |
| --- | ---: |
| All 10,835 columns | 71,485 |
| Identical neighbors before testing the rate | 8,748 |
| Identical neighbors at or below 0.5 | 8,053 |
| Compatible depths and variable coefficients at or below 0.5 | 67,847 |
| Compatible depths with the continuous correction bound | 70,349 |
| Missing a neighbor | 1,128 |
| Interior rate times interval at least one | 8 |

All eight extreme positions were in the upper two layers of Blackwood 61, columns 120–123 counting from one. None of the openings had a sealed neighbor or incompatible depth layout. Those cases need separate checks. The eligibility gain from 11.3% to 98.4% includes changes in area and hydraulic properties as well as slope.

The new calculation actually changed 479,621 of 562,792 eligible interval departures (85.2%) on all 75 hills, compared with 19,002 departures on 28 hills under the equality rule. These counts include differences as small as one representable value. See the absolute volume change in the [field ledger](field.csv) for magnitude. The largest absolute one-hour balance residual across all four methods and clocks was below 6.3 × 10⁻¹² mm.

## Steady flow identifies the right quantity to reconstruct

Consider three equal-area cells with lateral rates 1, 2 and 4 per hour and mobile depths 4, 2 and 1 mm. Each transports 4 mm/h. A steady inlet leaves all three stocks unchanged. After 450 s the [middle-cell calculation](wave.csv) gave the following results.

| Trial | Closing mobile water (mm) | Lateral departure (mm) |
| --- | ---: | ---: |
| Analytical cascade | 2.000000 | 0.500000 |
| Remove equality and reconstruct water directly | 2.152783 | 0.347217 |
| Reconstruct discharge using local coefficients | 2.000000 | 0.500000 |

The raw water gradient represents a change in carrying capacity. Applying it as a transport correction creates storage where the discharge is already constant. The [discharge method](face.rs) also preserved this test with unequal areas and a binding lateral ceiling. The raw method produced new discharge extrema at a sixfold speed change.

**Which steady state should survive leakage?** If lateral inflow is 5 mm/h and the center loses 1 mm/h vertically and 4 mm/h laterally at opening, the cascade holds the stock fixed. Reconstructing discharge along a 5, 4, 3 mm/h profile increased it by 0.04144 mm. An extra bound based on the cascade's net storage change eliminated that difference. It also locked in much of the cascade's error against an independent solution for continuously leaking flow.

| Trial at 1 m with vertical loss coefficient 0.05/h | Mean absolute stock drift after 64 h (mm) | Excess downstream discharge (mm·m/h per unit width) |
| --- | ---: | ---: |
| Cascade | 0.04553 | 0.03614 |
| Discharge reconstruction | 0.01971 | 0.00568 |
| Additional net storage bound | 0.04006 | 0.03438 |

The continuous solution distinguishes a cell average from the discharge at its downstream face. Favor the discharge reconstruction without the extra storage bound. It preserves constant discharge. General steady recharge and leakage remain open numerical questions.

## The slope file affects conclusions

Compare closing storage from the 1 m, 8/h trial with quarter-length cells at 64/h. Average the fine stocks back into each original cell before taking absolute differences. Sum by depth, weight by area within a hill and give each hill one vote. The [profile comparison](profile.csv) integrates the supplied slope knots over each subcell. Both fine calculations are numerical references.

| Fine reference | Hills | Equality rule (mm) | Discharge reconstruction (mm) |
| --- | --- | ---: | ---: |
| Integrated | Blackwood | 0.20172 | 0.16211 |
| Integrated | Cedar | 0.21150 | 0.17864 |
| Integrated | All | 0.20746 | 0.17181 |
| Cascade | Blackwood | 0.16162 | 0.12488 |
| Cascade | Cedar | 0.17253 | 0.15264 |
| Cascade | All | 0.16802 | 0.14116 |

The discharge method reduced the difference on **66 of 75 hills** against the integrated reference and **54 of 75** against the cascade. The largest increase against the integrated reference was 0.0240 mm on Cedar 381. At a common 64/h, the pooled comparison against the integrated reference also improved, from 0.17727 to 0.13921 mm.

[Holding each coarse grade constant](refinement.csv) inside its four subcells instead changed the result. Only 19 hills improved against the integrated reference. Cedar's mean increased from 0.11145 to 0.16663 mm. On Cedar 681 alone the change reversed from a 0.432 mm deterioration to a 0.336 mm improvement when we restored the slope detail. A staircase and a continuously varying profile have different local transport rates even when total fall agrees. Inserting redundant collinear knots preserved every tested subcell mean exactly. This checks the slope mapper. Full producer and management regrouping still need verification.

## Clock sensitivity and the fallback

At fixed spacing, the mean absolute stock difference from each method's own 64/h calculation increased from 0.04252 mm under the equality rule to 0.05050 mm under discharge reconstruction at 8/h. For discharge reconstruction this fell to 0.01426 mm at 16/h and 0.00352 mm at 32/h. Each refinement reduced the difference on all 75 hills. The largest 8/h difference was 0.167 mm on Blackwood 241.

We isolated the high-rate treatment on [the 11 affected Blackwood hills](limit.csv). Both trials used the same discharge reconstruction below 0.5. One disabled it above 0.5. The other reduced its permitted magnitude continuously to zero at one. The continuous bound reduced differences on every hill against all three references.

| Mean absolute closing storage difference (mm) | Stop correction above 0.5 | Continuous bound |
| --- | ---: | ---: |
| Same cells at 64/h | 0.08460 | 0.05856 |
| Quarter cells, cascade at 64/h | 0.10871 | 0.08139 |
| Quarter cells, integrated at 64/h | 0.18185 | 0.15463 |

## What survives from D5

All [72 activation and 2,520 competition cases](uniform.csv) passed. The discharge method preserved ordering on 65,536 variable-rate ramps. In the [prescribed-intake experiment](december.csv), going from 1 to 0.5 m changed December 16–31 Blackwood lateral export by −0.00881 mm, compared with +0.43416 mm for the cascade. The January 1 soil return difference remained +0.10981 mm. The additional storage bound increased it to +0.21576 mm.

The [wave tests](wave.csv) also have a failure worth preserving. At a sixfold drop in speed, an eight-hour wave travels only 2 m per period downstream. Its 2 m cell averages hide the whole wave there. Errors grew over the first refinements. At a 32-hour period, the discharge method's mean absolute errors decreased from 0.394 through 0.115 and 0.034 to 0.014 across the same four grids. An extreme rate fallback cannot recover unresolved input structure.

**Original recommendation before the coupled trials.** Retain the local bound and test the discharge method in the synchronized driver with the accepted surface thaw. First reproduce the December storage and January return traces and Cedar 381, 681 and Blackwood 61 on unchanged physical profiles. Include true material changes, frozen contacts, dry activation, unequal final depths and equivalent management regrouping. Keep the prior equality runs separate. Resolve standard-mode synchronization before claiming paired verification. Leave nonlinear conductivity, calibration and production adoption pending.
