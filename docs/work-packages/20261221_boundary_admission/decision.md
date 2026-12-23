# The main error develops as the wave travels

**Keep mesh selection on hold.** Across 48 matched pairs, placing
each delivered increment into closing storage as a face flux or giving
it as a packet at the next opening produced byte-identical discharge
histories. All measured water, sediment and source ledgers agreed.
On this dry fixture, changing that posting alone cannot restore the
missing erosive reach.

[Open the offline comparison](admission.html) · [Methods](methods.md) ·
[Section results](sections.csv) · [Trial totals](totals.csv)

## Separating admission from propagation

The reference is the [dry shock and recession fan](../20261221_front_exposure/methods.md).
The 3.663 s laboratory rectangle carries 35.963 L and 658.902 g into
the same empty 4.57 m plane. All comparisons keep the friction,
topography, incoming concentration, erosion equations and 600 s cutoff.
An imposed interior flux replaces the water crossing through that face
with the integral of the analytical discharge. It is a diagnostic
intervention available on this fixture.

At 640 strips and plateau Courant number 0.375, the first strip is
7.14 mm long. The first physical section comprises 32 strips, extending
228.5 mm to the slope break. The last column includes sediment delivered
at the inlet. The hydrograph error sums absolute volume differences
on the original clock, divides by the released volume and averages over
20 section outlets.

| Prescribed flow | Mean hydrograph error | Peak shear in section 9 (Pa) | Rill potential (g) | Detached (g) | Outlet sediment (g) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inlet only, either posting | 6.74% | 5.393 | 297.655 | 291.414 | 921.074 |
| Through first strip | 6.25% | 5.409 | 300.475 | 294.171 | 923.743 |
| Through first section | 2.98% | 5.492 | 319.329 | 312.596 | 941.797 |
| All faces | <10⁻⁹% | 5.804 | 333.948 | 326.872 | 968.303 |

The difference in potential between the inlet-only and all-face trials
is 36.293 g. Prescribing the first strip recovers 7.8% of that difference.
Extending the prescription through the first 5% of the plane recovers
59.7%. At Courant number 0.750 the corresponding fractions are 9.2%
and 61.1%. These fractions measure changes in the whole solution,
including downstream consequences. They are specific to this release.

The analytical critical reach ends inside section 9. At both clocks,
only the all-face treatment exceeds 5.6528 Pa there. Even with exact
flow through the slope break, the section 9 outlet has a 3.29%
hydrograph error at C = 0.375. The peak within section 9 and the
discharge at its downstream edge refer to different physical locations.

## What refinement resolves

The following are inlet-only runs with the same short loaded input.
At each Courant number a spatial doubling also halves the nominal step.

| Strips | Mean error at C = 0.375 | Mean error at C = 0.750 | Potential (g), C = 0.375 | Potential (g), C = 0.750 |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 59.12% | 51.98% | 22.68 | 40.12 |
| 40 | 43.94% | 36.84% | 77.62 | 112.35 |
| 80 | 29.98% | 23.69% | 153.28 | 190.30 |
| 160 | 18.95% | 14.52% | 222.11 | 247.64 |
| 320 | 11.47% | 8.49% | 268.92 | 285.32 |
| 640 | 6.74% | 4.91% | 297.65 | 307.22 |

Mean discharge error decreases on every doubling. The larger Courant
number gives less error here, consistent with spreading in the explicit
upwind update. Finer time resolution at fixed spacing can increase that
spreading. Neither setting resolves all nine active sections. At
C = 0.375, the last two doublings increase export by 46.29 and 29.30 g.
The continuous potential is 336.023 g. This is an integral of unrestricted
erosion under the analytical wave, with no transport inhibition.

Across all four inputs the inlet-only trials give 34 section activation
changes in 40 spatial pairs and eight in 24 time pairs. With all water
faces prescribed, the corresponding counts are 12 and one, from
sampling the analytical wave on different faces and intervals. Positive
detachment switches match exposure switches. These counts include the
clear twin of the loaded case. See [paired changes](changes.csv).

## Limits of hydraulic correction

At 640 strips and C = 0.375, supplying every exact crossing still leaves
2.075 g between continuous and sampled potential. Transport inhibition
reduces the sampled potential by another 7.076 g. Clear inflow at the
same volume has identical water histories and produces 332.204 g of
detachment against 326.872 g with sediment. In the loaded all-face runs
at 640 strips, changing C from 0.750 to 0.375 moves deposition from
16.19 to 12.75 g and export from 964.67 to 968.30 g. Exact water alone
does not establish class convergence. The [outlet classes](outlet.csv)
retain the original and local sources separately.

The 7.327 s input at C = 0.375 activates one to seven sections over the
inlet-only meshes, versus eight analytically. The long 29.307 s control
remains subcritical. For the separate historical instantaneous pulse,
20 to 160 strips increase peak shear from 10.85 to 56.92 Pa and
detachment from 30.91 to 239.09 g. Equivalence of the two rectangular
postings says nothing about replacing that pulse, infiltration, simultaneous
soil updates, or the missing [return timing](../20261221_front_exposure/decision.md#toe-return-has-no-identified-delivery-time).

## Next decision

Keep fixed 32 for same-grid cost comparisons only. Test propagation in
isolation with an initially wet, uniform plane and a small smooth traveling
disturbance. Compare phase and amplitude loss at fixed physical stations
to the linearized wave and the discrete upwind amplification factor
over the same Courant pairs. Use the present dry-front results to check
whether the predicted spreading also explains the lost threshold
exposure. Retain independent measurements as a requirement for a new
toe delivery law. There is no authority here to change a production
solver, smooth return, freeze a candidate or begin A06.
