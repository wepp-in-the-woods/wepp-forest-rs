# WEPP Forest Rust roadmap

The first delivery target is a continuous forest hillslope run that takes an existing WEPP deck and produces daily water balance and event sediment results close to the dated Forest executable. The next target is a watershed fed by Rust-generated hillslope passes.

**Working today** — The continuous CLI routes surface water, hourly return flow, lateral drainage and sediment through P11 in slope order. It carries temporary rill width into subsequent events. P1 passes all five daily tolerances. P23 reproduces all 99 outlet event dates, and P11 reproduces all 28 across 2000–2015. [Reproduction commands](docs/replays/hillslopes.md#m3-erosion-and-multi-ofe-replay)

| Milestone | Work to connect | First observable result |
| --- | --- | --- |
| **1. One runoff event** | Capture the actual P23 storm inputs and entering soil state. Wire the storm forcing and Rust infiltration solver into the active branches of `irs`, `grna`, `depsto` and `reid`. Check effective conductivity, available storage and the source of runoff. | For one event, print the rainfall intervals, cumulative infiltration and excess depth. Compare the first diverging interval, then the final runoff depth. |
| **2. A continuous one-OFE hillslope** | Follow `main → contin` from initialization through the daily loop. Bring in winter, vegetation, soil updates and the daily or hourly water balance selected by the deck. Read the legacy run control. Carry state between days. | Run P1 and P23 from day one. Compare precipitation, runoff, snow water, total soil water and lateral flow by date. Reproduce the P23 event from evolving state. |
| **3. Erosion and multiple OFEs** | Wire `route` and `sloss` into the same day loop. Carry runon, subsurface flow and sediment from one OFE to the next. | Compare event runoff and sediment yield at the outlet and inspect per-OFE rows for the first mismatch. Use a multi-OFE deck such as `mofe_coefficient_ownership/default/p11.run`. |
| **4. A routed watershed** | Write hillslope passes, read them through the watershed input path and connect `wshdrv`, channel routing and sediment transport. Reuse openWEPP’s pass and channel readers. | Drive a small channel network with Rust-generated passes. Compare contributing hillslope volumes, outlet hydrograph and sediment against a same-build Fortran replay. |
| **5. Broader Forest coverage** | Expand from the first forest decks into disturbed and post-fire soils, roads, management, impoundments and water quality as their callers come online. | Replay representative existing decks. Track the earliest material differences by run, date, OFE or channel, field and units. Use those cases to prioritize fixes. |

## M5 original project replays

The hillslope driver now runs P326 with Forest’s daily water balance and P962
with its corn/soybean management history. The five-OFE P325 hillslope and
three-OFE Charleston road benchmark use b84898a for mixed snow and bare ground. The 45-year hand-to-mouth-drought P1 tests hourly
adjusted conductivity and return flow. Palouse routes all three original passes from either producer. The
subtle-shipowner watershed routes 37 dated hillslope passes through
15 channels and preserves all 5,479 outlet dates. P1 now completes its annual herbicide rotation and writes a Rust pass. Open paths include verifying the remaining hillslopes and resolving water and peak-time differences at natural channel outlets. The Charleston
road benchmark completes all 16 years. On the unchanged fractious-injustice
deck the dated executable enters CASE34 III on 1992/201 at channel 11,
element 156. Rust now completes all 14,245 dates with either pass producer. With Rust passes, the frozen-soil correction at `47a8a6b` reduced the summed daily printed Rust outlet export from 21.28 million kg to 6,819,527.94 kg. The largest remaining same-pass daily gap against candidate Forest is 552.40 kg on January 10, 1995. [Measured outputs and replay commands](docs/replays/detachment.md#case34-iii-in-the-fractious-injustice-watershed)

## M5 channel frost

Both M4 decks now route either producer’s HBP through a weather-driven fallow channel soil column. Run `python3 tools/replay_m4.py ../wepp-forest NEW_DIR` for the eight-run comparison or `python3 tools/run_m4.py --case sediment ../wepp-forest NEW_DIR` for the standalone P23 watershed.

The day-28 QINF caller and Green-Ampt precision defects have independent before/after tests in Forest candidate `2219599fb`. The candidate and Rust give 0.01 m³ loss, 525.34 m³ outflow and 15.52 m³ storage on P23. The dated release remains the three-year comparator. Pass `--candidate-watershed PATH` to the M4 replay to compare both references with each producer.

The day-2 rise at 2,400 s, day-28 recession and day-61 thaw match their controls. On day 61 the channel uses 86,400 s for transmission loss, and on year 3/day 243 suction is 0.000341444 m. The positive incoming storm on 1/210 uses 13,788 s. With Forest passes, total P23 outflow is 49,319.34 m³ in Rust and 49,319.66 m³ in the candidate. The first daily discrepancy above 0.05 m³ is day 64, with losses of 1.46 and 1.53 m³. The 286 missing candidate timestep keys fall equally on days 261 and 262 of year 1. Both engines print zero daily outflow on those dates.

The P23 low-shear deck now routes bed detachment with either pass producer. Same-pass Rust and candidate outlet exports sum to 10,054.83 kg over three years. The shallow floor exhausts first at the downstream endpoint. With Forest passes the three-year sum falls to 9,792.14 kg. The low-gradient fixtures cover deposition and capacity-limited detachment at the outlet. At erodibilities of 0.003 and 0.01, CASE34 IV now locates the end of detachment inside a segment. The top-fed P23 replay covers constant-discharge deposition and the return to detachment at the outlet. The original 39-year fractious-injustice watershed now exercises CASE34 III, including deposition in all five classes and a constant-discharge endpoint. An original deck for the alternate all-at-capacity onset remains open. [Commands and event comparisons](docs/replays/detachment.md#m5-channel-bed-detachment)

## M3 measured histories

The release executable produced 1,095 daily rows and 165 element rows for P23, and 17,532 daily rows and 1,230 element rows for P11, including all four leap days. Daily, element and outlet keys matched the pinned executable in both runs. The erosion solver uses the openWEPP `ce22bcd` particle, shear, erodibility and spatial continuity kernels under `third_party/openwepp/erosion`. The daily driver supplies Forest soil, cover, profile and event operands. Flow ending within an OFE deposits its remaining load there.

| Event | Quantity | Rust | Forest |
| --- | --- | ---: | ---: |
| P23 year 3/day 153 | WAT Q (mm) | 15.298834 | 15.298950 |
| P23 year 3/day 153 | Rill width (m) | 0.16113679 | 0.161136776 (probe) |
| P23 year 3/day 153 | Element sediment leaving (kg/m) | 26.00065 | 26.004 |
| P11 2013/271, OFEs 1–3 | WAT Q (mm) | 13.44849, 12.21778, 15.69225 | 13.44521, 12.21734, 15.69194 |
| P11 2013/271, OFEs 1–3 | Element sediment leaving (kg/m) | 0.012068, 0.012068, 0.003247 | 0.012, 0.012, 0.003 |

P23 year 3/day 153 accumulates 19.266278 mm liquid and 3.625798 mm infiltration by 9,600 seconds. Forest gives 19.26628 and 3.6257864 mm. Width first grows on year 2/day 219. The revised maximum daily Q difference is 0.000304 mm, down from the M2 value of 0.093447 mm. The first daily miss remains year 1/day 126 at 5.809765 versus 5.809712 mm. Entering GRNA, the second layer holds 0.004326029 m in Rust and 0.00432604318 m in the pinned-source probe. Conductivity is 3.1430396e-8 versus 3.14305098e-8 m/s. Storm runoff differs by less than 0.000002 mm before recession infiltration.

On P11 the first daily miss is OFE 2 soil water on February 12, 2000 at 363.86496 versus 363.87 mm. The maximum daily runoff difference is 0.003277 mm on September 28, 2013. All P11 element sediment values agree within 0.000501 kg/m. Peak discharge and daily storage still exceed their comparison tolerances on some dates. Watershed routing is the next milestone.

## First event replay

Milestone 1 executes P23 OFE 1, year 1, day 94 through the melt, interception, ponded infiltration and recession-infiltration branches. Run `python3 tools/replay_event.py` for the interval and WAT comparison. The continuous `run` command supplies winter, vegetation and soil operands from evolving state.

The pinned `wepp_261207_hill` completed `tests/fixtures/delicate_game_pw0/runs/p23.run`. For simulation year **1**, Julian day **94**, OFE **1**, its daily water balance reports **4.20 mm precipitation**, **4.20 mm rainfall plus irrigation and snowmelt**, **0.04380913 mm runoff** and **0.00 mm ending snow water**. That runoff is the end-of-day comparison. The M1 scratch capture supplies independent entering operands and interval depths for comparison with the continuous driver. [Pinned P23 inputs](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/tests/fixtures/delicate_game_pw0/runs/p23.run)

## Work that can start together

- **Storm and water balance.** Start with openWEPP’s disturbed-soil conductivity calculation and climate interval arrays. Translate the remaining Forest branches with the same operation order and floating-point precision.
- **Driver and state.** Build the run-control reader and the `contin` loop. Give each OFE its own soil, vegetation and winter state. Let the first real callers determine the interfaces.
- **Erosion and routing.** Harvest openWEPP’s sediment and channel routines where their inputs match. Translate missing Forest routines in batches while hillslope hydrology comes together.

These are integration targets. Independent translations can land as soon as they compile. When a replay differs, keep the smallest reproducible example and the two values, then continue on unaffected routines.
