# U3 · Pausing and retrying the distributed wave

28 December 2026 UTC · [Methods and reproduction](methods.md) · [Campaign handoff](../package.md#current-handoff) · [Coupling roadmap](../coupling.md) · [Winter replay](../d6/lateral-flow.html#winter-clock)

**The hourly extraction passed.** The [U4 follow-up](../u4/README.md) connects both clocks to live soil. The surface can pause at hour close, discard a trial and retry it without changing a single accepted step. The reference calculation also reproduces the within-minute timing problem found in U2. I recommend preserving its clock for the matched comparisons and testing the fixed forcing window separately when connecting live soil.

## What we tested

Two scratch builds used the D6 distributed model at `ef7d1509`, with the [existing forcing and calibration](methods.md#control-and-scope). The recorder ran the complete 1980–2003 Cedar and 1980–2025 Blackwood histories. All 77 hill output files matched their archives byte for byte. The new hourly interface replayed **21 selected dates** from those histories with the recorded soil replies and arrival times. It did not run the intervening years or feed results back into drainage.

| Test | Result |
| --- | ---: |
| Cell-days across five field profiles and two planes | 6,531 |
| Hourly trials discarded and retried | 156,744 |
| Hydraulic advances checked, including quiet steps | 31,718,670 |
| Steps retained for consumers | 28,094,381 |
| Direct departures checked against the next receiver | 26,932,011 |
| Positive midnight carries checked on the following date | 531 |
| Hourly state or posting differences | 0 |
| Repeat ledger differences | 0 |

Of 650 positive midnight carries, 531 had a recorded next morning. The other 119 were verified through queue closure only.

Each transaction retains the wave, remaining supply, pending arrivals, output cursor and unsealed event row. Dropping the trial leaves all of them intact. The retry matched the original day calculation for infiltration, strip states, minute totals, mixing, event rows and timestamped departures. The synchronized driver independently supplied the original hourly closing states and remaining room. The [per-profile counts and balances](parity.csv) use sparse recording. A separate full-recording replay also matched.

On [Blackwood 101, cell 17](blackwood.csv), January 2, 1997, hour 4 supplied 5.537245 m³. The soil accepted 4.362901 m³. The remaining 1.174344 m³ stayed on the surface. The hour had no incoming flow or direct export. A fixed local input schedule leaves the partition free to respond to the opening state.

**Independent balances.** The largest absolute hourly surface residual was 4.52 × 10⁻¹² m³. The signed sum was 5.72 × 10⁻¹² m³. The largest cumulative within-day queue residual was 1.3 × 10⁻¹⁰ m³. Direct packets were also compared individually, so equal and opposite packet errors could not conceal a changed time or volume. See [extremes by cell and hour](extremes.csv).

## What changes when a later packet arrives

A pulse at 3,599 s can shorten the interval used to estimate wave speed. At Blackwood 101 cell 16 the reference step starting at 3,540 s ended at 3,567.979 s without that pulse and at 3,568.215 s with it. Both endpoints precede the packet. The [alternate calculation](window.py) keeps the forcing window fixed when estimating speed and still ends an open step at the actual arrival.

| Resumed pulse tests | Original | Fixed window |
| --- | ---: | ---: |
| Changed local supply out of 3,528 cases | 0 | 0 |
| Earlier completed steps changed in this many cases | 360 | 0 |
| Largest hourly export change at the smallest positive pulse, mm | 0.002309 | 0.002211 |

Both raw logs reproduced the archived test lines byte for byte. See the [U2 summary](../u12/pulses.csv). The fixed window addresses how far ahead the calculation looks. A packet can still cut a step in progress. Inserting an otherwise empty timestamp changed a result in 66 of 504 deliberately invalid zero cases per method. Keep the existing rule that zero volume produces no event. Accept a real arrival at its timestamp without a minimum depth.

**Recorded-input sensitivity.** Across all seven profiles, the largest absolute fixed-window changes in a single cell-hour were 0.009139 mm of infiltration, 0.012209 mm of direct export and 0.013047 mm of closing surface storage. All local supply bins and incoming volumes stayed fixed. These [differences](sensitivity.csv) measure local numerical sensitivity. Propagation through soil, downstream cells and subsequent days remains unknown.

On the wet Cedar plane, the largest hourly change was a 0.009278 mm reduction in direct export. The same depth remained on the surface. Intake was unchanged across that plane.

On [Blackwood 561, cell 51](storage.csv), December 31, 1996, the fixed window increased the number of steps in hour 15 from 446 to 468. Direct export fell by 0.012209 mm with unchanged infiltration. Extra stored water reached 0.013047 mm at hour 16. By hour 18 only 0.000401 mm remained. Here the change mainly shifted when water left the cell.

## Independent controls and next decision

- The [surface-only test](synthetic.csv) preserved a 0.005 m³ direct arrival and a 0.006 m³ return at midnight. The following hour received exactly 0.011 m³ from transit. The [prescribed soil column](prescribed.rs) closed with 18.400547 mm in storage, 36.082306 mm of lateral loss and 7.517147 mm of basal loss. The largest difference from the analytical hourly solution was 1.39 × 10⁻¹⁷ m.
- The [mapping checks](maps.py) reproduced [28 regroupings](../d6_group/regroup.csv), [18 field layouts](../u12/mapping.csv), [material and management contacts](../u12/contacts.csv) and [both 970 ↔ 380 mm transitions](../d6_group/interface.csv) on the original controls. Live transfers across these interfaces remain a U4 test.
- The seven recorder histories consumed 2,041.8 CPU seconds. One verification pass over the recorded profiles consumed 90.2 CPU seconds and peaked at 79.0 MiB per process. The harness runs multiple calculations and stores detailed step histories. These costs do not predict the performance of a coupled scheduler. [Measured costs](cost.csv) · [Inputs and outputs](identity.csv) · [Build identities](builds.sha256)

**Decision requested for U4.** Use the original timing path to isolate interface errors. Evaluate the fixed window in a separate matched experiment, with the same soil sweep, hourly exchange, forcing, geometry and calibration. Preserve the [final-hour evaporation, return and uptake order](methods.md#state-and-time). Keep the two timings internal to the study. No production physics, options, defaults, release artifacts or qualification criteria changed.
