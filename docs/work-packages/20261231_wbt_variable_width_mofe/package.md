# Variable-width hillslopes and runoff persistence

**Optimization closed · Blackwood 4c held · H roadmap deferred · 1 January 2027** · [Work packages](../README.md) · [Cedar comparison](stage4b/cedar.html) · [Cedar evidence](stage4b/README.md) · [Hillslope report](stage4a/hillslopes.html)

Does a narrower receiving area change the onset and persistence of runoff? Does accounting for mapped width improve flood response enough to justify the cost? The first question can be tested on individual hillslopes. The second requires gauge data and complete watershed histories.

**[Production closeout](stage4c/hourly/closeout.md).** Distributed hillslopes with unequal widths use adaptive ten-minute soil exchange with one extra hour. Rectangles retain hourly exchange. Erosion stays hourly. On five mapped histories, deposition capture rose from 77.10% to 94.28% against the 30-second calculation. The final release replay used 1.95 times rectangular CPU. The watershed gate remains unmet.

Keep H2–H6, the 4c watershed runs and 4d on hold. Trace the 2012 class allocation on 549 separately before qualification. No further optimization is scheduled.

## Optimization results

The [hourly correction](stage4c/hourly.md) spreads completed soil return over the next receiving hour. Connected surface routing takes six steps per hour. All eleven short histories finished. The [five full histories](stage4c/hourly/five.md) used 2.325 times rectangular CPU. The [548 CPU profile](stage4c/hourly/profile548.md) attributes 66% of the excess to Green–Ampt inversion. The [ponded infiltration study](stage4c/hourly/intake.md) reduced G2 CPU on 548 from 86.49 to 37.02 s. The [conductivity tolerance test](stage4c/hourly/ks.md) found little additional saving. The [bounded profile](stage4c/hourly/bounded.md) puts the largest remaining gap in surface discharge. The [discharge comparison](stage4c/hourly/discharge.md) cut G2 CPU by 16.9% with direct lookup and preserved every annual peak hour on 548. The [five-hill follow-up](stage4c/hourly/lookup.md) preserved all 460 annual peak hours. G2 used 1.805 times rectangular CPU. The [paired profile](stage4c/hourly/profile-pair.md) puts the largest gaps in surface work on 350 and erosion on 548. The [zero soil room test](stage4c/hourly/no-room.md) preserved the full output. The [combined trial](stage4c/hourly/combined.md) preserved the lookup outputs across all ten profiles.

The [production solver](stage4c/hourly/adoption.md) adopted all five changes in `08d80fcc` with matching outputs. The [sediment comparison](stage4c/hourly/sediment.md) links summer sensitivity on 581 to the hourly renewal of pore space. The [transport profile](stage4c/hourly/transport.md) finds that 83.4% of timed mapped solve work produces no sediment. The [dry screen and flowing-outlet trials](stage4c/hourly/screen.md) preserve all ten output sets. The [adopted flowing screen](stage4c/hourly/deferred.md) saved another 5.6% of mapped CPU. The dry depth bound remains experimental.

The [mean-slope shear change](stage4c/hourly/shear.md) preserves hourly width and peak shear. The [pore-space study](stage4c/hourly/pore.md) isolates the hourly drop on 581. The [coupled storm replays](stage4c/hourly/exchange.md) show that spreading access over the next hour misses the 350 peak and 548 deposition. The [D6 reuse trials](stage4c/hourly/reuse.md) cut coupled CPU by 30.7% on mapped slopes. The [350 deposition trace](stage4c/hourly/transfer.md) links the shift to first arrival across OFE 9.

## Report roadmap

Author one standalone interactive HTML report per stage in this Forest-RS package. Review each report before starting the next. Peridot owns the WBT profiles and initial hillslope replay. Forest owns the Cedar experiments, report sources, embedded data, browser checks and interpretation.

| Stage | Evidence | Decision |
| --- | --- | --- |
| 4a · [Individual hills](stage4a/hillslopes.html) | Five Blackwood footprints, synthetic weather, two OFE caps, width isolation and rain omission | Cedar authorized at full depth with two fixed anisotropy settings. |
| 4b · [Cedar Creek](stage4b/cedar.html) | Four full WBT histories, six width controls, 100 observed floods and the archived TOPAZ context. | Reviewed. Keep the [sediment and runtime exceptions](stage4b/README.md) visible. |
| 4c · [Computational work](stage4c/speed/README.md) | The Blackwood histories stopped after 1,224 of 1,803 completed. The original hill 549 sediment deficit remains open. | Review speed and conservation before any more watershed runs. |
| 4c · Blackwood Creek | On hold. Compare paired full histories including January 1997 and performance outside that event. | Separate width, assignment and length effects. Publish the interactive report after qualification. |
| 4c · [Production closeout](stage4c/hourly/closeout.md) | Five paired 1980–2025 histories. All 100 output files reproduced the selected schedules. | Optimization closed. Keep the watershed hold. |
| 4c · [Adaptive ten-minute exchange](stage4c/hourly/flow10.html) | [Continuous histories](stage4c/hourly/flow10.md) · 460 hillslope-years | Adopt for variable widths. Keep equal widths hourly. |
| 4c · [Adaptive five-minute exchange](stage4c/hourly/flow5.html) | [Continuous histories](stage4c/hourly/flow5.md) · 460 hillslope-years | Retain as a sensitivity comparison. |
| 4c · [Deposition capture by water step](stage4c/hourly/onset.html) | [Methods and results](stage4c/hourly/onset.md) · 695 paired hillslope-days | Use slope-day deposition capture to compare steps. |
| 4c · [Event and timed erosion on identical water](stage4c/hourly/clocks.html) | [Methods and checks](stage4c/hourly/clocks.md) · [Daily balances](stage4c/hourly/clocks/comparison.csv) | Retain hourly erosion. |
| 4c · [Detachment and deposition by length](stage4c/hourly/length.html) | [Four events and 42 simulations](stage4c/hourly/length.md) · [Daily checks](stage4c/hourly/profiles.csv) | Use the events to interpret changes in deposition. |
| 4d · Synthesis | After 4c review, compare both basins, mapped geometry, observed agreement, conservation and throughput. | Decide whether to revise G2, retain the experiment or propose adoption. |

## Current interpretation

At Cedar, the first narrowing can cause excess soil water to return upstream of the toe. The 10/1 basin entered autumn flood weeks with 103 mm less empty pore space under G2. Lower mineral intake accounted for 36 of the 40 mm increase in surface export. Both G2 histories increased weekly gauge delivery in 20 of 23 autumn events. The recession deficit persisted, normalized shape generally deteriorated, and simulated outlet sediment more than quadrupled. The six width controls help distinguish local convergence from changes in length, segmentation and material assignment. The full comparison cannot isolate width alone.

A narrowing profile can keep water moving long after the preceding rain ends. On hill 191, the model exported more surface water over a wet week with G2, yet adding the last storm increased runoff less than it did on the rectangular hill. Compare the antecedent hydrograph before assigning a flood response to a new pulse. The direction and magnitude depend on hill shape, soil, aggregation and weather.

Keep G2 experimental. Hold forcing, model revision, parameters and initialization fixed within each pair. Document spatial changes to treatment and soil. Check both water and sediment mass, timing, CPU, elapsed time and peak resident memory. Keep pressure head, calibration and geometry selection fixed.

## Computational gate before resuming Blackwood

The model must run fast enough to investigate a hypothesis while it is still useful. Apply the [modeling philosophy](../../../MODELING_PHILOSOPHY.md). Use representative geometry and a coarse calculation when the change in runoff, timing or sediment is immaterial at the application scale.

* For a matched set of complete 1980–2025 histories, require total G2 CPU seconds ≤1.10 times the rectangular total and **every** G2 history ≤1.50 times its rectangular CPU seconds. Count user and system time. Ratios of sums and paired per-hill ratios answer different questions.
* Also screen **each geometry** for wall time per 46-year history on the study host. Target median ≤30 seconds, 95th percentile ≤90 seconds and maximum ≤180 seconds. Keep the 180-second limit as a stop on screening runs. A timeout fails the screen. Do not drop censored hills or average them away. Use identical worker counts, build, forcing, initialization and outputs. Include memory and aggregate CPU.
* The [bounded Green–Ampt experiment](stage4c/speed/README.md) reduced CPU from 246.34 to 63.41 seconds across twelve one-year runs. The largest water difference across 56 hill-years was 0.0061 mm in closing soil water. Both coarser mesh trials exceeded the 5 mm annual screen. Keep the 2 m mesh for comparison. Preserve the release conservation and sediment checks.
* The bounded G2 runs still used 2.96 times rectangular CPU across six difficult first-year pairs. The later [production replay](stage4c/hourly/closeout.md) missed both CPU limits. Check the unresolved sediment transfer on 549 independently before qualification.
* A one-year screen can reject an idea. Only representative full histories can establish speed and scientific adequacy. Include the previously slow hills and report interruptions separately. Retain both successful and failed inputs.

**Hold the watershed runs and 4d.** Review the bounded computations and hill 549 separately before returning to the Blackwood science comparison.
