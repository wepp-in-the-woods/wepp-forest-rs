# Variable-width hillslopes and runoff persistence

**Stage 4b ready for review · 31 December 2026** · [Work packages](../README.md) · [Cedar comparison](stage4b/cedar.html) · [Cedar evidence](stage4b/README.md) · [Hillslope report](stage4a/hillslopes.html)

Does a narrower receiving area change the onset and persistence of runoff? Does accounting for mapped width improve flood response enough to justify the cost? The first question can be tested on individual hillslopes. The second requires gauge data and complete watershed histories.

## Report roadmap

Author one standalone interactive HTML report per stage in this Forest-RS package. Review each report before starting the next. Peridot owns the WBT profiles and initial hillslope replay. Forest owns the Cedar experiments, report sources, embedded data, browser checks and interpretation.

| Stage | Evidence | Decision |
| --- | --- | --- |
| 4a · [Individual hills](stage4a/hillslopes.html) | Five Blackwood footprints, synthetic weather, two OFE caps, width isolation and rain omission | Cedar authorized at full depth with two fixed anisotropy settings. |
| 4b · [Cedar Creek](stage4b/cedar.html) | Four full WBT histories, six width controls, 100 observed floods and the archived TOPAZ context. | Review the [findings](stage4b/README.md), especially width attribution, sediment and runtime. |
| 4c · Blackwood Creek | After 4b review, compare full paired histories including January 1997. Check performance outside the flood. | Identify regressions and separate width from assignment or length effects. |
| 4d · Synthesis | After 4c review, compare both basins, mapped geometry, observed agreement, conservation and throughput. | Decide whether to revise G2, retain the experiment or propose adoption. |

## Current interpretation

At Cedar, the first narrowing can cause excess soil water to return upstream of the toe. The 10/1 basin entered autumn flood weeks with 103 mm less empty pore space under G2. Lower mineral intake accounted for 36 of the 40 mm increase in surface export. Both G2 histories increased weekly gauge delivery in 20 of 23 autumn events. The recession deficit persisted, normalized shape generally deteriorated, and simulated outlet sediment more than quadrupled. The six width controls help distinguish local convergence from changes in length, segmentation and material assignment. The full comparison cannot isolate width alone.

A narrowing profile can keep water moving long after the preceding rain ends. On hill 191, the model exported more surface water over a wet week with G2, yet adding the last storm increased runoff less than it did on the rectangular hill. Compare the antecedent hydrograph before assigning a flood response to a new pulse. The direction and magnitude depend on hill shape, soil, aggregation and weather.

Keep G2 experimental. Hold forcing, model revision, parameters and initialization fixed within each pair. Document spatial changes to treatment and soil. Check both water and sediment mass, timing, CPU, elapsed time and peak resident memory. No pressure-head changes, calibration or default changes are part of this study.

**Stop after 4b.** Review Cedar before authorizing Blackwood. Keep the sediment failures and direct peak reporting sensitivity visible in that decision.
