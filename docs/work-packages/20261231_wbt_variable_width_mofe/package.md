# Variable-width hillslopes and runoff persistence

**Stage 4a ready for review · 31 December 2026** · [Work packages](../README.md) · [Interactive hillslope report](stage4a/hillslopes.html) · [Methods and evidence](stage4a/README.md)

Does a narrower receiving area change the onset and persistence of runoff? Does accounting for mapped width improve flood response enough to justify the cost? The first question can be tested on individual hillslopes. The second requires gauge data and complete watershed histories.

## Report roadmap

Author one standalone interactive HTML report per stage in this Forest-RS package. Review each report before starting the next. Peridot owns the WBT profiles and replay scripts. Forest owns the report sources, embedded data, browser checks and interpretation.

| Stage | Evidence | Decision |
| --- | --- | --- |
| 4a · [Individual hills](stage4a/hillslopes.html) | Five Blackwood footprints, synthetic weather, two OFE caps, width isolation and rain omission | Review carryover, sediment and runtime before Cedar. |
| 4b · Cedar Creek | Pending approval. Use a common WBT delineation, retain TOPAZ as historical context, replay full antecedent histories and inspect October 1994 and November 1999. | Compare observed hydrographs, volume, recession, sediment, budgets and cost. |
| 4c · Blackwood Creek | After 4b review, compare full paired histories including January 1997. Check performance outside the flood. | Identify regressions and separate width from assignment or length effects. |
| 4d · Synthesis | After 4c review, compare both basins, mapped geometry, observed agreement, conservation and throughput. | Decide whether to revise G2, retain the experiment or propose adoption. |

## Current interpretation

A narrowing profile can keep water moving long after the preceding rain ends. On hill 191, the model exported more surface water over a wet week with G2, yet adding the last storm increased runoff less than it did on the rectangular hill. Compare the antecedent hydrograph before assigning a flood response to a new pulse. The direction and magnitude depend on hill shape, soil, aggregation and weather.

Keep G2 experimental. Hold forcing, model revision, parameters and initialization fixed within each pair. Document spatial changes to treatment and soil. Check both water and sediment mass, timing, CPU, elapsed time and peak resident memory. No pressure-head changes, calibration or default changes are part of this study.

**Stop after 4a.** The next decision is whether to authorize the Cedar comparison.
