# Keep mesh selection on hold

A finite release bounds the first-strip response in the tested range.
**Agreement at that strip can still hide increasing erosion downstream.**
At the same 3.663 s laboratory inflow, doubling the 1641 receiver from
80 to 160 strips changed the first peak by −0.003 Pa, increased the
above-critical wetted area integral by 19.75 m² s and added 0.138 kg of
detachment in a minute. The exposure and detachment gaps grew over the
last three doublings. Restrict fixed 32 to same-grid engineering.

[Protocol](package.md) · [Reproduction and definitions](methods.md) ·
[All trials](trial.csv) · [Matched differences](changes.csv)

## What changed at the boundary

The day-one captures reproduced **all** first-step water strips and both
[peak contacts](anchor.csv). The 1641 donor released 0.0359632 m³ and
0.658902 kg in one 29.306754 s step ending at 1709.306754 s. The 1617
toe returned 0.0351445 m³ and no minerals at 3600 s, alongside
0.000210977 m³ of direct flow with suspension. The original steps
lasted 1.49918 and 1.22033 s and reached 11.18674 and 3.81900 Pa.
The following results instead use a common 64 Hz clock with splits at
known edges. Each series reads from coarse to fine. The two original
profiles, including incoming concentrations and opening stocks, stay
fixed within each series.

| Receiver and treatment | First peak (Pa) | Rill detachment in 60 s (kg) |
| --- | --- | --- |
| 1641, 20 → 40 → 80 → 160, pulse | 11.168 → 20.565 → 35.938 → 57.050 | 0.04476 → 0.11604 → 0.24594 → 0.40742 |
| Same, 29.307 s | 2.152 → 2.170 → 2.164 → 2.152 | 0 throughout |
| Same, 3.663 s | 6.962 → 8.075 → 8.236 → 8.233 | 0.02088 → 0.08082 → 0.18956 → 0.32706 |
| 1617, 32 → 64 → 128 → 256, pulse | 3.821 → 6.084 → 8.947 → 11.604 | 5.06e−9 → 1.24e−8 → 2.22e−8 → 3.89e−8 |
| Same, 3.663 s | 2.153 → 2.335 → 2.357 → 2.358 | 0 throughout |
| Same, 1.832 s | 2.761 → 3.329 → 3.498 → 3.507 | 0 → 1.68e−9 → 5.48e−9 → 1.19e−8 |

On the common dry receiver, pulse depth scales as N and discharge as
N^(3/2), as required by the fixed volume and the flux law. Sediment-free
and loaded direct pulses have identical hydraulics. At 160 strips they
detach 0.2432 and 0.2391 kg respectively. At the same resolution the
dry return pulse peaks at 56.16 Pa. Its own real receiver has different
friction, geometry, antecedent water and soil capacity. A common
volume scale alone cannot predict the response.

On 1641 the first sampled slope is 0.28 and the rest is 0.50, preserved
on all grids. At 7.327 s the first peak remains below 5.6528 Pa on every
grid, while the reach peak increases from 5.97 to 7.41 Pa. At 3.663 s
the reach peak increases from 6.96 to 11.33 Pa and above-critical area
time runs 8.29 → 20.25 → 37.53 → 57.28 m² s. At 29.307 s even the reach
peak remains subcritical. Detachment in these windows is entirely rill.

On 1617, 29.307 s gives precisely the same first peak as the coincident
direct-only background at each resolution (0.656 to 0.813 Pa).
A 1.832 s rectangle crosses 3 Pa between 32 and 64 strips. Retain this
switch even though the detachment is tiny and no water reaches the toe
in 60 s. None of these durations has independent physical support for
hourly return. Assigning one would decide the erosion outcome by assumption.

## Separating the donor, receiver and clock

| Axis | Pairs | First strip above critical switched | Reach above critical switched | Detachment switched | Toe wet/dry switched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Donor cells | 240 | 2 | 2 | 2 | 6 |
| Receiver cells | 498 | 32 | 36 | 36 | 90 |
| Clock halving | 332 | 0 | 0 | 0 | 0 |

Each pair holds the other axes fixed. Counts include both clocks when
comparing space and the dry controls, so they are repeated comparisons
of two input packets. All toe switches occur on 60 s dry fixtures with
at most 2.19e−23 m³ difference, consistent with numerical spreading ahead
of a dry front. Clock halving changes some magnitudes. Its largest
absolute rill change is 0.00910 kg on the 160-strip 1641 pulse, versus
0.16149 kg on the last receiver doubling at 64 Hz.

At fixed 20-strip 1641 reception the fast laboratory donor (3, 6, 12,
24 cells) reduces its maximum stored-fraction error against the analytical
solution from 0.1692 to 0.1138, 0.0738 and 0.0456. The corresponding
reach peaks are 5.244, 5.516, 5.709 and 5.840 Pa. Detachment starts
at 12 cells and reaches 0.00149 kg at 24. First-strip exceedance begins
only at 24, by 0.00114 Pa at 64 Hz. Both clocks preserve these switches.
Improving donor resolution alone changes the decision.

## Does the extra sediment leave?

[Ten-minute dry runs](recession.csv) track the loaded packet through
passage. The analytical fronts arrive at 81.08 s for the pulse, 84.74 s
for 3.663 s and 110.38 s for 29.307 s. At 3.663 s the water storage
error falls from 478 to 257, 140 and 76 mL. At the same time, outlet
sediment rises from 0.63464 to 0.68202, 0.75343 and 0.82760 kg.
Successive increments grow. Of the last 0.07417 kg increase, the
[origin and class ledger](class.csv) attributes 0.07221 kg to newly
detached receiver material and 0.00196 kg to the original load.
Deposition increases from 0.02274 to 0.02407 kg. The last trial still
holds 0.00614 kg suspended. The pulse exports 0.65540 to 0.86690 kg
across grids. The long rectangle exports 0.62319 to 0.63324 kg with
shrinking successive gaps and zero detachment. It cannot establish
convergence in the erosive regime.

## Next decision

Keep the hourly posting intact. For direct flow, test the known short
rectangle against an independent space-time integral of above-critical
area on the dry analytical wave. Resolve the front and slope break,
then compare local capacity limitation, detachment and class export at
fixed physical sections. That separates hydraulic spreading from the
mineral update. For return, obtain independent information on when water
emerges at the toe before choosing a delivery law. The two cases establish
sensitivity. They provide no field tolerance, full-history response to a
changed boundary, chemistry qualification or authority to adopt a mesh.
