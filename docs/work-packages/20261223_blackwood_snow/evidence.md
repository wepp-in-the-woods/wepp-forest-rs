# What the openWEPP studies established

[Back to S13–S16](package.md) · [Fixture inventory](../../../tests/fixtures/snow.md)

Reviewed December 23, 2026. The links pin the evidence snapshots. Each
study identifies its own experimental builds. The [reset specification](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/ecohydrology-incremental-delivery.md)
defines the boundary between the source used for the port and archived
experiments. Keep experimental treatments out of the Blackwood controls.

## Field evidence at 9a640496

| Study | Finding | Blackwood use |
|---|---|---|
| [Density fork](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260625-snowfrost-fidelity-h-snotel-density-three-way-001/artifacts/density-verdict.md) and [retention and compaction](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260627-snowdensity-10-3-15-default-activation-active-cap-001/package.md) | Substituting observed settled density failed to resolve all five sites. Paradise had 291 mm too much depth and 477 mm too little SWE in the original comparison. Later work cut paired depth failures from 1,147 to 498 of 1,415. | Track depth, SWE, density and liquid release separately. A better depth fit alone cannot justify changing storage. |
| [Hourly precipitation phase](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260627-snowdensity-10-3-5b-hourly-partition-jennings-validation-001/artifacts/jennings-validation-report.md) | Harder–Pomeroy scored 90.31% against 85.83% for a 0 °C threshold on 11,711,058 classified reports. | Test the local −1.5 °C control on comparable records. Check available humidity and pressure before considering the [phase routine](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-meteorology/src/phase.rs). |
| [Snowbird forcing](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260803-snowbird-snotel-cligen-swe-response-001/artifacts/scientific-disposition.md) and [seasonal feasibility](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260804-snow-accumulation-target-feasibility-input-loss-discrimination-001/artifacts/scientific-synthesis.md) | Peak SWE ratios were 0.390 with the original fixture, 0.313 after regeneration and 0.360 with station P and temperature. Even with zero loss, fixture P plus opening SWE fell short in 34 of 35 Snowbird years. The median ceiling was 82.3% of observed peak. | Check mass feasibility first. The other three sites usually had enough precipitation. Do not transfer a Snowbird multiplier. |
| [Pre-peak loss](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260804-snow-warm-mixed-prepeak-loss-energy-attribution-001/artifacts/scientific-synthesis.md) | Niwot, Paradise and Snowbird showed excess dry loss. The follow-up reproduced 253 dry intervals. Across 154 annual windows the site medians put over 99.6% of modeled loss on mixed or warm days. | Reuse the [interval analysis](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260804-snow-accumulation-target-feasibility-input-loss-discrimination-001/tools/analyze.py). The composite melt term combines several drivers. Timing alone cannot identify the faulty term. |
| [Canopy correspondence](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260626-snowdensity-10-3-2-canopy-stratum-correspondence-001/package.md) and [frost controls](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260629-frost-step1-current-snow-control-rerun-001/artifacts/current_snow_control_routing.md) | Harvard hemlock lacked a matching pure stand. Only the two Sleepers sites supported frost timing comparisons, both with snow uncertainty. Morris was blocked and Mandan and Reynolds lacked paired snow support. | Match observed cover and method first. A snow pillow in a clearing cannot resolve under-canopy melt. |
| [Multilayer comparison](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260629-paradigm-2-multilayer-promotion-001/artifacts/observed-guardrails.md) and [longwave plus sublimation](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260801-snow-surface-eb-04s-authority-reconciliation-retained-adjudication-001/artifacts/retained-output-adjudication.md) | Multilayer left 15 failures and score 179 unchanged. In 48 retained cells the combined energy treatments raised the ordinal score from 177 to 180 but left 16 failures. | Require evidence for additional processes from the specific observed failure. |

## Integration and cost

The September [accuracy and runtime matrix](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260910-stage3-snow-accuracy-runtime-001/package.md)
completed 15 of 69 executions. Warm continuity timings did not establish
cold performance. The [B01 snow cycle](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260910-stage3-b01-snow-cycle-integration-001/package.md)
stopped with incomplete trajectories.

At 7e59ce7d, December's [thin-snow component](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261208-fractional-snow-thin-snow-coupled-feasibility-001/package.md)
took about 79.65 ms CPU per transition day. The [tolerance study](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261208-snow-tolerance-cost-frontier-001/package.md)
cut costs substantially with 91 of 98 cells complete. [Seasonal stability](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261208-practical-seasonal-stability-001/package.md)
covered 990 synthetic daily rows. Those experiments measured numerical
sensitivity with different workloads. They provide no observed SWE test.

The [May depletion case](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261217-native-snow-depletion-001/package.md)
ended with 0.0294 mm SWE. [Restart](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261217-native-snow-restart-001/package.md)
reproduced the day-two failure. The [bare-return correction](https://github.com/rogerlew/openWEPP/blob/7e59ce7d4b24d8911acd7490fbdf3e148e129166/docs/work-packages/20261218-native-snow-bare-return-001/package.md)
completed all 96 clocks over two days in about 20.64 s wall time and
supported restart. Reuse the depletion and restart checks if additional
state becomes necessary. Measure cost on the Rust decks before drawing
production conclusions.
