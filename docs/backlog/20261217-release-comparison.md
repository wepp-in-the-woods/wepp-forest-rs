# Follow-up to the 1.0.0 comparison

**Promoted and evaluated.** The [follow-up package](../work-packages/20261217_defects_100/package.md) records the Rust fixes and results for all five questions. The [1.0.0 report](../release-notes/wepp_forest_rs_261215/README.md) describes the historical executables.

| Question | Starting evidence | First check for the follow-up |
| --- | --- | --- |
| Can an invalid plant height change runoff without stopping the run? | [H036 barley control](../release-notes/wepp_forest_rs_261215/planning/pre-draft/data/crop_height.csv). Zero height removed 6.93 mm of runoff in Rust 1.0.0. | Check the supported management formats and the point where the reader can reject nonpositive height. Carry the valid control through harvest. |
| Can an hourly demand leave negative soil water? | [H062 direct call](../release-notes/wepp_forest_rs_261215/planning/pre-draft/review.md#hourly-withdrawals). No negative input occurred in the 168 hourly histories. | Establish reachability first. Compare each layer’s available stock and total funded withdrawal. |
| Why do nitrate inventories diverge after harvest? | [Wilke history](../release-notes/wepp_forest_rs_261215/planning/pre-draft/data/wilke_daily.csv). The gap rose from 0.84 to 19.35 kg N/ha across harvest and spring. | Reconcile roots, surface residue, organic pools, uptake and gases. Compare at the sampled depths. Cross-check Pullman and Indian Head. |
| What stopped the 1.0.0 Cedar trial on hillside 298 in 1993? | [Cedar refit](../release-notes/wepp_forest_rs_261215/planning/calibration/README.md#stopped-cedar-trial). At ⅛ bedrock conductivity and a crop coefficient of 1.00, ENRICH stopped at section 3, day 341, hour 19. | Replay the same inputs on the current release and reconcile the five sediment supplies before attributing the stop to the separate 1990 KTRATO case. |
| How much do estimated gauge days influence the assessment? | [Blackwood and Cedar](../release-notes/wepp_forest_rs_261215/planning/pre-draft/data/gauge_unflagged.csv). Blackwood volume bias in Rust changed from −5.73% to −7.23%. | Retain the full record and a comparison without estimated dates. Check basin area and season before changing any fitted settings. |

Use the [reproduction instructions](../release-notes/wepp_forest_rs_261215/planning/pre-draft/methods.md) and the [review record](../release-notes/wepp_forest_rs_261215/planning/pre-draft/review.md) when preparing the work package. The gauge result describes a choice of sample. It establishes no code defect. Keep each result tied to its source and version.
