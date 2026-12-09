# WEPP Forest Rust roadmap

The first delivery target is a continuous forest hillslope run that takes an existing WEPP deck and produces daily water balance and event sediment results close to the dated Forest executable. The next target is a watershed fed by Rust-generated hillslope passes.

**Working today** — Four input readers, CLIGEN forcing, a ponded infiltration solver and a connected P23 event replay. The three-year delicate-game P1 replay matches Fortran daily precipitation on all 1,095 dates. P23 supplies the positive runoff comparison. [Run the replays](README.md)

| Milestone | Work to connect | First observable result |
| --- | --- | --- |
| **1. One runoff event** | Capture the actual P23 storm inputs and entering soil state. Wire the storm forcing and Rust infiltration solver into the active branches of `irs`, `grna`, `depsto` and `reid`. Check effective conductivity, available storage and the source of runoff. | For one event, print the rainfall intervals, cumulative infiltration and excess depth. Compare the first diverging interval, then the final runoff depth. |
| **2. A continuous one-OFE hillslope** | Follow `main → contin` from initialization through the daily loop. Bring in winter, vegetation, soil updates and the daily or hourly water balance selected by the deck. Read the legacy run control. Carry state between days. | Run P1 and P23 from day one. Compare precipitation, runoff, snow water, total soil water and lateral flow by date. Reproduce the P23 event from evolving state. |
| **3. Erosion and multiple OFEs** | Wire `route` and `sloss` into the same day loop. Carry runon, subsurface flow and sediment from one OFE to the next. | Compare event runoff and sediment yield at the outlet and inspect per-OFE rows for the first mismatch. Use a multi-OFE deck such as `mofe_coefficient_ownership/default/p11.run`. |
| **4. A routed watershed** | Write hillslope passes, read them through the watershed input path and connect `wshdrv`, channel routing and sediment transport. Reuse openWEPP’s pass and channel readers. | Drive a small channel network with Rust-generated passes. Compare contributing hillslope volumes, outlet hydrograph and sediment against a same-build Fortran replay. |
| **5. Broader Forest coverage** | Expand from the first forest decks into disturbed and post-fire soils, roads, management, impoundments and water quality as their callers come online. | Replay representative existing decks. Track the earliest material differences by run, date, OFE or channel, field and units. Use those cases to prioritize fixes. |

## First event replay

Milestone 1 executes P23 OFE 1, year 1, day 94 through the melt, interception, ponded infiltration and recession-infiltration branches. Run `python3 tools/replay_event.py` for the interval and WAT comparison. Milestone 2 will supply the captured winter, vegetation and soil operands from evolving state.

The pinned `wepp_261207_hill` completed `tests/fixtures/delicate_game_pw0/runs/p23.run`. For simulation year **1**, Julian day **94**, OFE **1**, its daily water balance reports **4.20 mm precipitation**, **4.20 mm rainfall plus irrigation and snowmelt**, **0.04380913 mm runoff** and **0.00 mm ending snow water**. That runoff is the end-of-day comparison. The interval solver needs the actual soil state and rainfall supplied to it by its caller. Capture those operands in a scratch reference run so the storm translation can proceed while the continuous driver is under construction. [Pinned P23 inputs](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/tests/fixtures/delicate_game_pw0/runs/p23.run)

## Work that can start together

- **Storm and water balance.** Start with openWEPP’s disturbed-soil conductivity calculation and climate interval arrays. Translate the remaining Forest branches with the same operation order and floating-point precision.
- **Driver and state.** Build the run-control reader and the `contin` loop. Give each OFE its own soil, vegetation and winter state. Let the first real callers determine the interfaces.
- **Erosion and routing.** Harvest openWEPP’s sediment and channel routines where their inputs match. Translate missing Forest routines in batches while hillslope hydrology comes together.

These are integration targets. Independent translations can land as soon as they compile. When a replay differs, keep the smallest reproducible example and the two values, then continue on unaffected routines.
