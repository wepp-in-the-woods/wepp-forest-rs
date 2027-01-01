# Variable-width hillslopes and runoff persistence

**Solver adopted · Sediment under review · Blackwood 4c held · H roadmap deferred · 1 January 2027** · [Work packages](../README.md) · [Cedar comparison](stage4b/cedar.html) · [Cedar evidence](stage4b/README.md) · [Hillslope report](stage4a/hillslopes.html)

Does a narrower receiving area change the onset and persistence of runoff? Does accounting for mapped width improve flood response enough to justify the cost? The first question can be tested on individual hillslopes. The second requires gauge data and complete watershed histories.

**Review the [hourly correction and refinement](stage4c/hourly.md).** Completed soil return now supplies the next receiving hour. Connected D6 advances six times per hour and computes erosion hourly. All eleven short histories finished. The [five full histories](stage4c/hourly/five.md) used 2.325 times rectangular CPU. The [548 CPU profile](stage4c/hourly/profile548.md) attributes 66% of the excess to Green–Ampt inversion. The [ponded infiltration study](stage4c/hourly/intake.md) reduced G2 CPU on 548 from 86.49 to 37.02 s. The [conductivity tolerance test](stage4c/hourly/ks.md) found little additional saving. The [bounded profile](stage4c/hourly/bounded.md) puts the largest remaining gap in surface discharge. The [discharge comparison](stage4c/hourly/discharge.md) cut G2 CPU by 16.9% with direct lookup and preserved every annual peak hour on 548. The [five-hill follow-up](stage4c/hourly/lookup.md) preserved all 460 annual peak hours. G2 used 1.805 times rectangular CPU. The [paired profile](stage4c/hourly/profile-pair.md) puts the largest gaps in surface work on 350 and erosion on 548. The [zero soil room test](stage4c/hourly/no-room.md) preserved the full output. The [combined trial](stage4c/hourly/combined.md) preserved the lookup outputs across all ten profiles. The [production solver](stage4c/hourly/adoption.md) adopted all five changes in `08d80fcc` with matching outputs. The [sediment comparison](stage4c/hourly/sediment.md) links summer sensitivity on 581 to the hourly renewal of pore space. The [transport profile](stage4c/hourly/transport.md) finds that 83.4% of timed mapped solve work produces no sediment. The [dry screen and flowing-outlet trials](stage4c/hourly/screen.md) preserve all ten output sets. The [adopted flowing screen](stage4c/hourly/deferred.md) saved another 5.6% of mapped CPU. The dry depth bound remains experimental. The [mean-slope shear change](stage4c/hourly/shear.md) preserves hourly width and peak shear. The [pore-space study](stage4c/hourly/pore.md) isolates the hourly drop on 581. Spreading access upstream changes storm delivery on 350 and 548. Keep that rule experimental and test soil exchange within the hour. Trace the unresolved 2012 class allocation on 549. Keep the watershed on hold.

## Report roadmap

Author one standalone interactive HTML report per stage in this Forest-RS package. Review each report before starting the next. Peridot owns the WBT profiles and initial hillslope replay. Forest owns the Cedar experiments, report sources, embedded data, browser checks and interpretation.

| Stage | Evidence | Decision |
| --- | --- | --- |
| 4a · [Individual hills](stage4a/hillslopes.html) | Five Blackwood footprints, synthetic weather, two OFE caps, width isolation and rain omission | Cedar authorized at full depth with two fixed anisotropy settings. |
| 4b · [Cedar Creek](stage4b/cedar.html) | Four full WBT histories, six width controls, 100 observed floods and the archived TOPAZ context. | Reviewed. Keep the [sediment and runtime exceptions](stage4b/README.md) visible. |
| 4c · [Computational work](stage4c/speed/README.md) | The Blackwood histories stopped after 1,224 of 1,803 completed. Resolve the hill 549 sediment deficit and reduce cost on rocky and ordinary hills. | Review speed and conservation before any more watershed runs. |
| 4c · Blackwood Creek | On hold. Compare paired full histories including January 1997 and performance outside that event. | Separate width, assignment and length effects. Publish the interactive report after qualification. |
| 4d · Synthesis | After 4c review, compare both basins, mapped geometry, observed agreement, conservation and throughput. | Decide whether to revise G2, retain the experiment or propose adoption. |

## Current interpretation

At Cedar, the first narrowing can cause excess soil water to return upstream of the toe. The 10/1 basin entered autumn flood weeks with 103 mm less empty pore space under G2. Lower mineral intake accounted for 36 of the 40 mm increase in surface export. Both G2 histories increased weekly gauge delivery in 20 of 23 autumn events. The recession deficit persisted, normalized shape generally deteriorated, and simulated outlet sediment more than quadrupled. The six width controls help distinguish local convergence from changes in length, segmentation and material assignment. The full comparison cannot isolate width alone.

A narrowing profile can keep water moving long after the preceding rain ends. On hill 191, the model exported more surface water over a wet week with G2, yet adding the last storm increased runoff less than it did on the rectangular hill. Compare the antecedent hydrograph before assigning a flood response to a new pulse. The direction and magnitude depend on hill shape, soil, aggregation and weather.

Keep G2 experimental. Hold forcing, model revision, parameters and initialization fixed within each pair. Document spatial changes to treatment and soil. Check both water and sediment mass, timing, CPU, elapsed time and peak resident memory. No pressure-head changes, calibration or default changes are part of this study.

## Computational gate before resuming Blackwood

The model must run fast enough to investigate a hypothesis while it is still useful. Apply the [modeling philosophy](../../../MODELING_PHILOSOPHY.md). Use representative geometry and a coarse calculation when the change in runoff, timing or sediment is immaterial at the application scale.

* For a matched set of complete 1980–2025 histories, require total G2 CPU seconds ≤1.10 times the rectangular total and **every** G2 history ≤1.50 times its rectangular CPU seconds. Count user and system time. Ratios of sums and paired per-hill ratios answer different questions.
* Also screen **each geometry** for wall time per 46-year history on the study host. Target median ≤30 seconds, 95th percentile ≤90 seconds and maximum ≤180 seconds. Keep the 180-second limit as a stop on screening runs. A timeout fails the screen. Do not drop censored hills or average them away. Use identical worker counts, build, forcing, initialization and outputs. Include memory and aggregate CPU.
* The [bounded Green–Ampt experiment](stage4c/speed/README.md) reduced CPU from 246.34 to 63.41 seconds across twelve one-year runs. The largest water difference across 56 hill-years was 0.0061 mm in closing soil water. Both coarser mesh trials exceeded the 5 mm annual screen. Keep the 2 m mesh for comparison. Preserve the release conservation and sediment checks.
* The bounded G2 runs still used 2.96 times rectangular CPU across six difficult first-year pairs. Trace repeated wave advances, representative lengths, OFE counts and the scalar sediment request on 549 before resuming. Keep experiments in scratch with no retuning or production change.
* A one-year screen can reject an idea. Only representative full histories can establish speed and scientific adequacy. Include the previously slow hills and report interruptions separately. Retain both successful and failed inputs.

**Hold the watershed runs and 4d.** Review the bounded computations and hill 549 separately before returning to the Blackwood science comparison.
