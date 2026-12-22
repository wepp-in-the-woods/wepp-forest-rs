# Rectangular admission and propagation

Started 21 December 2026 at 41c1c933ea8d32832b0755044d054232cc6d2175
on feature/distributed-hillslope-hydrology. Follow the
[analytical front handoff](../20261221_front_exposure/decision.md#next-action).
Manual scratch only on the W06 f64 pin. Keep production, hourly toe return,
2A.4, A06 and the historical studies unchanged.

## Frozen design

Use the same 1641 dry profiles, day-one inputs and 600 s windows.
Cross 20, 40, 80, 160, 320 and 640 receiver strips with two nominal
Courant numbers, 3/4 and 3/8, based on plateau celerity. Leave stability
headroom below unity and halve the step for an independent clock check.
Split at release end and cutoff. Keep the short rectangle with sediment
and clear water, the quarter-duration challenge and long control.

1. Compare the prior right-end installments to imposing the integrated
   face flux in the upwind balance. With no first-cell loss, supplying
   the closing stock or the next opening may be algebraically identical.
   Check every step on all 20 section outlets and all terminal ledgers.
   Retain historical 64 Hz clocks and the separate instantaneous pulse
   as controls. A pulse has no finite plateau celerity.
2. To isolate propagation, impose the exact analytical outflow through
   the first strip, then the whole first physical section, then all
   strips. Keep the same local sediment update, admission, clock and
   mineral sources. These are diagnostic substitutions with known dry
   inflow. No production solver change.
3. Integrate section hydrograph errors over every accepted interval
   against the dry shock and recession. Check outlet history, front,
   exposure, potential, realized losses, class transport and stocks.
   Require relative water and source-class closure within 10⁻⁷, exact
   empty paths and unchanged history products. Check both clocks,
   changes upon doubling and every section's critical-shear switch.
   No field tolerance. Report unresolved tails. No freeze on unsupported
   timing or erosive decisions. Publish a single-file local comparison.

## Complete locally

[Decision and next test](decision.md) · [Reproduction](methods.md) ·
[Single-file offline comparison](admission.html). Keep mesh selection
held. No production or native changes.

The manifest matched. The two observer replays reproduced both archived
contacts and unchanged consumer products, including P11 water quality.
Clean mesh SHA-256 was
`6b48a6313bdac39afc46565fa812b50417410e9190a6a1ac30aad807b2477e5b`.
Final observer SHA-256 was
`f12ac03e959599dfe378f12da3caa27e06e6401962d9914c0072b8ae9d9da468`.
Observer peak resident sizes were 34,356 KiB and 81,556 KiB for 1641
and 1617. Timings include analysis and binary traces and are outside
the performance campaign.

The initial comparison retained the old packet arithmetic on only one
side. Reconstructing water from the mineral fraction via V × (ΔV / V)
changed some low bits in 28 of 48 paired histories. For the clear short
rectangle, 160 strips, C = 0.750, section 2, interval ending at
5.6279657961069836 s, packet outflow was 0.001125914800290739 m³ and
flux outflow 0.0011259148002907408 m³. This was the largest difference
(1.735e−18 m³). Used the same unrounded ΔV for matched cases, kept the
historical 64 Hz arithmetic and reran both decks. No tolerance replaced
the equality check.

All 48 matched pairs then agreed exactly on all recorded discharge
histories and class ledgers. The 20 historical controls passed, including
the four instantaneous pulses. The final reduction covered 260 trials,
5,200 sections and 42,746,200 interval crossings. Maximum relative errors
were 4.21e−14 for water and 6.72e−14 or less for each source and class.
All imposed outlet histories agreed with independent cumulative volumes
within 1.80e−12 of the supply in integrated absolute difference.

Ruff and rustfmt passed. Independent repeat reduction and rendering
matched four CSVs, scratch plot data and HTML byte for byte. Chrome
loaded the HTML alone with networking disabled, exercised all 576
combinations, checked curve visibility and fit a 390 px viewport.
The design was recorded at 78cc01b3, scratch tools at b46a05af and
evidence at 49cea2f2.
