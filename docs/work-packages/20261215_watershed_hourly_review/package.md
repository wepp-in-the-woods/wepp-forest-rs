# Hourly watershed processing in openWEPP and Rust

**Investigated, 15 December 2026.** Implement an experimental channel sediment solver on the existing Rust water grid. First test the erosion clock, then the added information in HBP sediment timing. Keep the current water routing and calibration fixed. No production behavior changed.

Compared Rust `2549e849934af550738982611190af3abd980d36` with [openWEPP ce22bcd2](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel). Both are Rust codebases. The comparison covers the direct channel path without ponds. Rust ran complete histories. openWEPP ran isolated channel experiments and its 31 W11 tests. Its [supervisor](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-runner/src/watershed_supervisor.rs#L505) takes the latest state per pass for dispatch. The kernel accepts prior state, but these tests establish neither continuous Blackwood parity nor an accuracy improvement.

## Where the paths diverge

| Process | wepp-forest-rs | openWEPP hourly path |
| --- | --- | --- |
| Hillslope source | [Hourly HBP 2.1](../../../src/continuous/hbp.rs#L183) carries 24 m³, 24 kg and one maximum hour-mean flow. [HillDay](../../../src/pass_day.rs#L24) retains hourly water and reconstructs daily class kg from concentrations times volume. | Requires paired arrays. Projects totals by time overlap. Estimates hourly classes using each hill's daily fractions. |
| Water | [Reach routing](../../../src/channel.rs#L301) spreads each admitted hour across six 600 s steps. Top hill and tributaries enter at the head. Side hills enter laterally. Includes subsurface, tile, baseflow, local water and transmission loss. | Sums all local hills laterally. Routes upstream channels at the head and includes uniform local baseflow. The contribution type lacks subsurface and tile volumes. This branch reports zero channel loss. |
| Routing and volume | Parabolic fixed Muskingum–Cunge (MC4), carries nodes and midnight endpoints, corrects the outlet and integrates its ordinates by trapezoids. | Kinematic wave, fixed or variable MC with grid checks. Daily outflow follows physical inflow plus opening storage less closing storage. Checks MC coefficient signs. |
| Sediment | [Once per reach-day](../../../src/channel.rs#L640) with routed peak, volume and daily upstream class kg. [CHNRT](../../../src/channel.rs#L2556) has capacity, deposition, incision and persistent bed geometry. | Uses each step's routed discharge, head flow and lateral rate. Applies the interval duration to exposure and normalization, updates geometry, passes class export to the next reach in that step, checks class balances each step and day. |
| Dry intervals | At daily volume ≤0.001 m³ or zero peak, CHNRT returns zero. No incoming mass hit that guard in this Blackwood run. | Deposits all arriving mass at zero flow. No suspended carry. A routed water front can lag the imposed sediment source, so test this assumption independently. |

Source map for openWEPP in the pinned kernel above. See [direct.rs](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/direct.rs#L178) for dispatch and line 1340 for mixed inputs. [hourly.rs](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly.rs#L1208) covers water at 219–544, volume at 937, sediment at 1208–1561, geometry at 1562, overlap at 1681, class budgets at 1817 and dry flow at 1976. See also `routing/01_ws22_ws23_ws26_detachment.rs:167` and `routing/02_ws20_segment_routing.rs:1128`.

## Why start with the erosion clock

[Bed::rate](../../../src/channel.rs#L2151) uses a triangular approximation. Above critical shear with available capacity, modeled exposure is `2 V / Qpeak × (1 − critical shear / shear)`. With sustained flow, V/Qpeak can approach a day. The [diagnostic patch](observe.patch) recorded the maximum computed exposure per reach-day along the retained bed updates, including accepted trial states. This is a model weight before floor and rate limits. It is neither an observation of time above critical shear nor a measured error in erosion.

* Of 1,453,194 Blackwood reach-days, 890,756 detached material. **387,236 (43.5%)** had at least one exposure over 24 h. Those days accounted for 11,643 of 14,018 t of gross channel detachment. The amount of excess mass, if any, remains unknown.
* The maximum was 43.70 h on 1980 day 17, element 891, with 187,366.4 m³, 2.1758602 m³/s and 60.063 kg detached. Outlet reach 892 exceeded a day on 3,632 of 4,643 detaching days.
* On 1 May 1987 no hillslope produced a surface EVENT. Outlet volume was 117,550.94 m³, peak 1.6460606 m³/s and export 7,647.310 kg. The network detached 7,647.317 kg across 242 reaches. On 158 of these the modeled exposure exceeded a day. Changing HBP sediment timing alone cannot address this case.

A hard 24 h cap would leave the assumed shear history and rate normalization unresolved. Test actual time steps over the full day including slow flow and midnight carry.

## Does sediment timing matter independently?

M4 sediment case, H3 (P23, V9003), year 2 day 219. The first three hours delivered 127.044832, 18.464677 and 3.752378 m³. Moved all 796.655113 kg from hour 1 to hour 2, holding water and daily class totals fixed. Rerouted all 1,095 days with the unchanged Rust executable. **All watershed files were byte-identical.** Element 4 exported 796.655133 kg at 158.44254 m³ and 0.03636628 m³/s. M4 has zero bed exchange here. The code trace establishes why even the transmitted timing is unavailable to Rust.

Applied the same H3 series, diameters, daily fractions and concentrations to a fresh openWEPP test channel. Used the event fractions for bed composition, no other hills or upstream inputs, steady first-step initialization and no extra baseflow. Interpolated the fixture's two cross sections to eleven for ten profile segments. Also stretched that profile to M4's 894 m length. All other fixture properties remain synthetic. Water routing computes its own segment count. Compare only the two timings **within each row**.

| Channel and profile | Step (s) | Hour 1 input, daily export (kg) | Hour 2 input, daily export (kg) | Change (kg) |
| --- | ---: | ---: | ---: | ---: |
| 12 m kinematic, 1 segment | 600 | 803.908 | 803.908 | 0.000 |
| 12 m kinematic, 10 segments | 3600 | 803.711 | 803.770 | +0.059 |
| Same | 600 | 801.837 | 755.787 | −46.050 |
| Same | 300 | 801.650 | 750.139 | −51.510 |
| Same | 150 | 801.556 | 746.957 | −54.599 |
| Same | 60 | 801.501 | 744.871 | −56.630 |
| 894 m MC4, 10 segments | 150 | 1,211.091 | 1,114.739 | −96.352 |
| Same | 60 | 1,211.098 | 1,114.501 | −96.596 |

The one-segment 600 s case moved first-hour export from 802.892 to 6.236 kg. With ten segments the delayed 600 s case deposited 46.278 kg, versus effectively zero for early delivery. The two timings had identical peak and volume in each pair. On the 894 m MC4 profile, a 150 s step gave 187.058 m³ including initial storage and 0.03529023 m³/s in both runs. MC4 rejected 600 and 300 s there and every tested MC step on the short profile. **Grid sensitivity matters.** These experiments demonstrate a mechanism. They cannot determine the sign or size of the effect at Blackwood.

## Blackwood controls

Replayed [rock25](../20261214_blackwood_hydrology/package.md) from January 1980 through December 1992, 4,749 days, 586 hills, 306 channels, 584 V9002 hills with frost off and two V7778 hills (233 and 372) with frost on, hourly PM, V7778 channel soil, 19 Pa and K = 10⁻⁶. Retained the calibrated Kcb 0.65, bedrock multiplier 0.25, rain–snow threshold 0 °C and baseflow coefficient 0.04/day. Regenerated hourly passes.

* Of 58,968 EVENTs, 10,056 carried sediment. 8,545 spread sediment over multiple hours, representing 98.36% of admitted mass. Only 43 had different peak hours. Yet allocating sediment by water share would move 3,078.7 of 15,419.4 t (19.97%) between hours. This is half the sum of absolute hourly mass differences per hill-day, before routing. The three-OFE McMinnville road control had different peak hours on 13 of 26 sediment days and 36.61% redistribution. Three copies populated M4's slots.
* Hills supplied 233.319 million m³ of subsurface plus tile water, 71.085 million m³ of admitted surface water and 1.171 million m³ of pass baseflow. The 158 head hills supplied 9,125 t. Local contributors included both EVENT and NO_EVENT on 25,160 reach-days. Three diameter sets occurred. Local EVENT diameters differed on 543 reach-days, none with two differently sized positive loads.
* At least one MC coefficient was negative on 1,353,274 of 1,353,632 positive-volume reach-days. Raw outlet rates went negative on 24,435 reach-days before correction. These counts describe Rust's grid. They do not imply that many negative final discharges or predict exact openWEPP rejections.

The Rust `--interval-average` control changes the lateral water stencil. Both runs use daily channel sediment. The default averages adjacent lateral values as openWEPP does. Against the [17 existing validation windows](windows.csv) both scored **7/17 within ±50%**. WEPP reports total export and USGS 10336660 reports suspended load. The two largest observed floods totaled 5,227.76 t versus 602.63 and 602.57 t. This comparison provides no evidence that a stencil change resolves the flood gap.

| Quantity at element 892 | Default | Interval average | Largest absolute daily difference, date |
| --- | ---: | ---: | --- |
| Period volume (m³) | 305,619,617.56 | 305,619,727.54 | 1,034.5 on 1986-02-17 (645,051.1 to 646,085.6) |
| Peak (m³/s) on largest difference day | 21.556885 | 22.29929 | 0.742405 on 1981-11-13 |
| Period export (kg) | 29,417,768.12 | 29,412,204.03 | 271.212 on 1982-10-25 (649,579.564 to 649,308.352) |
| Validation windows (t), observed 6,654.52 | 2,253.68 | 2,253.36 | See event table |

## Implementation sequence

1. Retain hourly kg for admitted events in the bounded [pass store](../../../src/pass_store.rs). Check the sums against volume, peak, concentration-derived class totals and net detachment using serialization precision. Preserve the legacy and Forest-source readers. Treat NO_EVENT as zero surface input with its slow water intact. Define a conservative mapping for different particle diameters. HBP supplies only daily class fractions.
2. Run a second sediment calculation on the same accepted MC4 hydrographs. Keep separate bed states. Compare current daily, interval hydraulics with mass proportional to runoff, and interval hydraulics with actual HBP mass. Hold everything else fixed. Use the existing capacity and geometry routines with an explicit interval clock. Keep head, lateral and upstream loads separate. Transfer each class once per step. Enforce opening stock + inputs + detachment = export + deposition + closing stock per class, reach and day.
3. Test pulses, slow flow, a dry front, two tributaries, midnight, the road and M4 before Blackwood. Compare immediate deposition with suspended carry when the water wave lags. Require nonnegative stocks, balanced transfers, bounded time exposure and convergence under time and profile refinement. Log signed MC coefficients, outlet corrections and storage residuals. Investigate grid selection before adding strict rejection or alternative wave methods. Verify unchanged water and rescore the held-out windows before any calibration.

## Reproduction

Run `bash docs/work-packages/20261215_watershed_hourly_review/replay.sh` from the Rust root at the revision above. The [commands](replay.sh) use a scratch archive of openWEPP, Forest fixture revision `b96bfced25b7388e930100693f5549df93375a99`, the mounted Blackwood archive and the WEPPpy Python environment. The scratch observer produced byte-identical watershed files to the uninstrumented run. The HBP audit reads binary doubles. Rust MC4 outputs are printed from f32 and sediment totals from f64. Tables round for display.

[HBP audit](check.rs) · [Analysis](analyze.py) · [Full counts and precision](summary.txt) · [openWEPP test fragment](probe.rs) · [Kernel results](probe.txt). In the probe, branch 3 is kinematic, branch 4 is fixed MC, slots 0 and 1 are hours 1 and 2. The hours lines show the first three hourly exports in kg.
