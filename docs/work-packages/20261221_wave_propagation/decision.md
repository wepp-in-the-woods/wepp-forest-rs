# Why smooth spreading misses the dry front

**Keep mesh selection on hold.** Upwind attenuation accounts for the
smooth wet response and much of the loss in total erosion potential.
Its transfer to a dry front makes the front too broad at fine resolution.
It misses individual shear thresholds and even one clock response.
There is no defensible cell count or correction factor from this test.

[Open the offline comparison](propagation.html) or see the
[reproduction and equations](methods.md). The default view highlights
the first disagreement on the short, fine C = 0.375 run.

## The wet prediction works

Across 11,520 complex observations, quartering the disturbance amplitude
reduced the maximum error by factors approaching 16 for both periodic
and inlet tests. At relative amplitude 1/4096 the worst gain errors were
1.68 × 10⁻⁶ and 2.24 × 10⁻⁶ respectively. The largest phase discrepancies
were 0.000071° and 0.000111°. All 480 station, clock, frequency and time
series at this amplitude gained strength and decreased absolute phase
error on every grid doubling. See [amplitude checks](errors.csv) and
[station measurements](wet.csv).

The resulting attenuation can still be large. These are measured gains
for four cycles per reach. The periodic sample follows 0.75 transits.
The driven sample is at the last station.

| Cells | Periodic C = 0.375 | Periodic C = 0.750 | Driven C = 0.375 | Driven C = 0.750 |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 0.000398 | 0.049830 | 0.001143 | 0.044074 |
| 40 | 0.023483 | 0.226219 | 0.012372 | 0.157323 |
| 80 | 0.156177 | 0.476650 | 0.091483 | 0.378881 |
| 160 | 0.396116 | 0.690592 | 0.294071 | 0.611771 |
| 320 | 0.629560 | 0.831048 | 0.540306 | 0.781548 |
| 640 | 0.793476 | 0.911621 | 0.734716 | 0.883963 |

At 640 cells the periodic spatial phase error is +0.04338° at
C = 0.375 and −0.03470° at C = 0.750. The driven temporal leads are
0.37566° and 0.11555°. Reducing the step at fixed spacing increases
damping here, as predicted by the discrete update.

## The dry prediction misses critical sections

The centered wet delay distribution brings total exposure and potential
closer to W06 routing than analytical face sampling in all 24 erosive
comparisons. Across their 480 section decisions, disagreement with routing
drops from 63 for analytical faces to 14 for the wet prediction. Nine
are false activations and five are missed activations relative to routing.
All three treatments keep the 12 long controls subcritical. These are
numerical comparisons on the same impermeable fixture.

At 640 cells each entry below gives **sampled analytical / wet prediction /
upwind routing**. Exposure integrates wetted area above 5.6528 Pa. Potential
is unrestricted detachment. No mineral limits or export are inferred.

| Duration (s) | C | Active sections | Exposure (m² s) | Potential (g) |
| ---: | ---: | --- | --- | --- |
| 3.663 | 0.375 | 9 / 7 / 8 | 32.448 / 31.160 / 31.541 | 333.95 / 286.89 / 297.65 |
| 3.663 | 0.750 | 9 / 8 / 8 | 32.429 / 31.653 / 31.476 | 333.69 / 304.30 / 307.22 |
| 7.327 | 0.375 | 8 / 6 / 7 | 36.690 / 32.269 / 33.823 | 190.22 / 145.41 / 157.70 |
| 7.327 | 0.750 | 8 / 7 / 7 | 36.667 / 33.878 / 34.394 | 190.13 / 161.98 / 169.06 |

Increasing C raises predicted and routed potential in every erosive pair.
At 640 cells the short exposure changes by **+0.49311 m² s** in the wet
prediction and **−0.06496 m² s** under routing. At C = 0.375 the eighth
section contributes 0.59842 m² s and 0.38905 g under routing, both zero
under the wet prediction. In the ninth section only analytical sampling
activates, contributing 0.05709 m² s and 0.01236 g. The
[section data](sections.csv) distinguish contacts over the section from
peak discharge and early volume at its downstream edge.

## The front is narrower than the wet prediction

The wet distribution improves the mean station hydrograph distance to
routing in 21 of 36 trials. At 640 cells it worsens all six. For the
short C = 0.375 case, the mean absolute integrated discrepancy divided
by input volume rises from 0.06740 to 0.07798. See [all grids](totals.csv).

At every one of the 120 fine-grid station comparisons the prediction
puts more water ahead of the analytical shock than routing, even comparing
the prediction's lower bound against routing's upper bound. At the eighth
outlet on the short C = 0.375 run, the predicted early volume is at least
0.912 L. Routing sends less than 0.000001 L even including the straddling
interval. The [arrival tie check](methods.md#arrival-ties) removes a
rounding ambiguity in the earlier diagnostic.

A smooth signal samples nearly constant characteristic speed. On a
dry front the deeper water behind the leading edge travels faster.
This can steepen the front while the trailing fan reduces peak depth.
The present comparison cannot separate those effects or quantify how
much is due to the cutoff interval.

## Next decision

Isolate the leading shock and the trailing fan on the same grids and
clocks. Sustain the short plateau rate until the shock has passed all
stations. Separately cut that rate to zero on a plane already at
plateau depth. Compare early volume, arrival, peak and above-critical
duration with each analytical solution. Then locate the first loss of
exposure in the original short release relative to the shock and fan
meeting at x = 3vT, about 0.9203 m from the inlet. Keep the section
slopes and compare cutoff on a clock edge and inside a step.

Keep fixed 32 for same-grid costs only. Independent delivery timing
remains necessary for a toe-return rule. Production behavior, solver
choice, 2A.4 and A06 remain unchanged.
