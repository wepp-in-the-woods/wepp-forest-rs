# Hydrograph routing · 18 December 2026

**In progress.** R12 at WEPPpy 8e219dd16cacfe284026b2d828b03a29dce4755c.
Does the terminal hourly hillslope export reach the assigned MC4 inlet and outlet at the modeled time, with its five classes?

1. Compare issued 1.2.0, clean main 24007a720633ac1a0a9f0299dd94700dd3b013c5 and a candidate on fresh connected decks.
2. Locate lost timing. Preserve accepted departures, hour totals, return, stocks, hourly peak and duration. Keep P6b independent and R3 at two exchanges.
3. Check analytical time integrals, decoded 600 s amounts, connected reports and full histories. Use exact edge ownership, nonnegative finite fluxes, binary64 summation error for partitions, binary32 precision for hourly model values and half a stored unit per rounded field. Measure response to finer resolution separately.
4. Run locked Cargo tests and rebuild release before final replays. Leave publication and integration separate.

Next action is to reproduce Grand Lake and stage the seven-year paired Blackwood inputs.

## Baseline

The two binaries reproduced the 80 mm Grand Lake controls in fresh directories.
The untimed parent has 0.04119482 m cumulative excess by 3600 s and
0.041765217 m by 4680 s, then no further input. The pass continues
at 0.012893304 m³/s until 7200 s. Timed 4680 s rectangles moved the
maximum HBP bin from 4200 to 4800 s and the outlet mean from 4800 to
5400 s. The parent Blackwood replay is running.

Test the same within-hour assumption as the hourly partition. Integrate
positive post-storage excess increments at interval edges, condition on
the accepted direct amount, retain surviving runon shape and use uniform
shares for sources known only by hour. The independent check interpolates
the traced cumulative depths and requires zero direct delivery past the
last supported bin in this no-storage example. Preserve each hour's
export mixture. Compare finer delivery and routing in scratch.
