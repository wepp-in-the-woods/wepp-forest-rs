# Review record for the retrospective study

**Working evidence, December 17, 2026 UTC.** The [six-page comparison](evidence.pdf) accompanies the [plan and historical appendix](../review.pdf). It is separate from the earlier [0.1 review](../../publication-review.md). This record tracks preparation for drafting. It grants no approval.

## Readiness

| Work in the plan | Evidence available | Still open |
| --- | --- | --- |
| Historical coverage | All 479 reachable Rust commits assigned to 28 groups. Direct dependencies checked against Cargo.lock. All 275 Forest entries mapped and the open timestamp issue tracked separately. | Confirm the proposed groupings and dispositions with maintainers. Resolve or label the nine uncertain cases. |
| Matched runs | 195 hillside cases, 187 complete pairs, 1,102 irrigation histories and direct Washington reproductions. Repeating the hillside analysis regenerated the same CSVs. | Physical interpretation of the large differences in drainage, erosion and soil nitrogen. |
| Connected runs | Two calibrated basins and a synthetic storm. Fourteen complete routes, three incompatible combinations, full source-file checksums and two archive matches. | Assess which changes can be attributed to the hillside, layout or channel settings. |
| Migration | [Reader checklist](migration.md) and a successful check using the packaged Linux binary and complete example. | Review with a project owner using an existing working directory and downstream reader. |
| Figures | [Charts](charts.py) generated from named tables. All six pages inspected at preview scale. [Audit script](verify.py) checks the inventory, control relationships and arithmetic. | Independent scientific, implementation, readability and disclosure reviews. |

## Questions for independent reviewers

Give each reviewer the [methods](methods.md), [data tables](data), [release comparison](README.md) and [archive of earlier work](../evidence.csv). Record the reviewer, date, figure, decision, evidence checked and any corrective action. Use only the limited claim supported by each exercise. Where the evidence stays uncertain, name the uncertainty in the caption.

- [ ] **Hydrology.** Reconstruct the first snowfall from precipitation and density. At Hoytville, inspect the original bed controls, daily and hourly water files and storage before drainage starts. Check that the trigger sweep describes a decision boundary. Recompute one flood mean and both later volume biases from the outlet files and gauges. Confirm the settings, scoring dates and warm-up.
- [ ] **Erosion and sediment.** Check soil, cover, width and terminal section at Grand Lake and McMinnville. Reconcile an event day with the finer ELEMENT report and account for other dates. Verify the stream sediment comparisons distinguish total export, measured suspended sediment, the fitted channel exchange terms and changes in layout.
- [ ] **Crop chemistry.** Independently integrate the Wilke layers to 609.6 and 1,219.2 mm. Compare the full profile at harvest and the following spring. Check how residue enters each budget. Confirm the Pullman March medians, field reference and dry grain conversion against the distributed example. Review whether changes in immobilization, mineralization or crop uptake can be distinguished before attributing the discrepancy. Do not infer a process from a balanced sum.
- [ ] **Implementation.** Reproduce the original program hashes and the small storm. Review headers and role declarations, time steps, units, source order, file conversion, class delivery and final storage. Check the date and precision used for each comparison. Trace entries 066, 069, 076, 109, 110, 116 and 145 through the appendix, crosswalk and source cut. Read the original Forest history via the separate maintainer key where available.
- [ ] **First-time reader.** Hide the surrounding report text and show the six pages one at a time. Ask which marks represent measurements, what changed, what remained uncertain and what the reader would check in an existing project. Record misread labels and cases where a caption needs the missing context. Repeat with the corrected figure.
- [ ] **Disclosure and owner review.** Check public evidence links, project identifiers, observation and study reuse, authorship, figure text and accessible descriptions under the [authoring guide](../../../AUTHORING.md). Keep restricted revision keys and source materials separate. Reconcile the final report register and manifest with the exact reader PDF. Obtain owner approval of that revision independently of binaries or deployment.

### Unresolved historical records

The [crosswalk](forest-crosswalk.csv) leaves H036, H040, H041, H046, H055, H062, H067, H080 and N001 unverified. For each, recover the triggering input and relevant date or inspect the change in its historical dependency. If a comparable path exists, replay the two named programs before claiming a correction. A later patch, a source location or an improved aggregate score cannot supply that evidence.

### Handoff to the writer

Keep the normal opening and first snowfall from the [preview](../report-plan.pdf). Carry the gauge hydrographs, soil inventory plots, migration guidance and adverse results into the draft. Pair the historical patch descriptions and source inspection cues with their release disposition. Keep repeated trials, later investigations and qualification runs separate. Use the original study references for historical evidence. Leave unsupported numerical claims out of the summary.

The scientific reviewers and a newcomer have yet to assess these figures. No public report, publication hash, binary change or deployment follows from these checks.
