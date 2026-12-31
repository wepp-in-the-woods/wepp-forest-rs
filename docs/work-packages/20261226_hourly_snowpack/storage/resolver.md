# Forest-owned soil specialization

26 December 2026 · Implementation and cross-repository checks · [Package](../package.md) · [Schema and migration](../../../run-files/v1/soil.md)

This follows the [Cedar investigation](README.md) and supersedes the
[earlier YAML sketch](soil-yaml.md) for input preparation. The original
sketch illustrates a separate physical question about pore volume.
The implemented YAML preserves the existing V7778 retention basis.

The operator chose one editable specialization per OFE. Forest-RS owns the
application order and compatibility export. WEPPpy chooses treatments and
keeps NoDb, source databases and Parquet. The wepppyo3 kernel derives base
properties. No solver physics, production defaults, precipitation or S12
settings changed.

## Evidence

Starting from Forest-RS 71cffe47 on feat/forest-rs-soils, run
`cargo test --workspace --locked` and `cargo build --locked --release`.
The workspace passed 722 tests with five ignored. Compare the same N5
hill 1 controls with archived soil, exported soil and direct YAML. The
consumer script in WEPPpy, docs/work-packages/20261226_forest_rs_soils/artifacts/replay.py,
copies the inputs to scratch, checks component and horizon selection and
replays the entire preceding history with one thread.

| Basin and hill | Days | OFEs | Distributed H1.hbp SHA-256 prefix | Standard prefix |
| --- | ---: | ---: | --- | --- |
| Cedar 1 | 8,766 | 1 | 792751c5cac743f1 | 749571023e7093fb |
| Blackwood 1 | 16,802 | 2 | f5dc3152a699eb65 | 91925bb1862b545f |

All three inputs returned identical pass bytes within each comparison.
Cedar retains KSFlag, frost and the N5 bottom conductivity 0.04677734375 mm/h.
Blackwood retains the upper/lower ratios 25 and 1. These are 12 hillslope
runs. They verify input equivalence for two decks. They do not qualify
new storage physics, watershed discharge, or deployment.

## Integration on 27 December UTC

The hydrology branch fast-forwarded to 962f6446. The [WEPPpy integration record](https://github.com/rogerlew/wepppy/blob/084acd29037d57d6d36f75e3b9eef835c71a47cb/docs/work-packages/20261226_forest_rs_soils/tracker.md) covers [WEPPpy master](https://github.com/rogerlew/wepppy/pull/897) at 084acd290 and [wepppyo3 main](https://github.com/wepp-in-the-woods/wepppyo3/pull/10) at 8e83eea. The adapter reproduced 121 source profiles and 1,465 prepared stacks across the two basins. The development environment imports the API 1 extension. The separate resolver and a live project still require qualification.

The [2022 design history and initialization probes](horizons.md) distinguish the treatment boundary, last-bottom rounding and Forest’s increment. Keep the [working example](../../../run-files/v1/cedar.soil.yaml) on the existing retention basis while evaluating whole-soil water limits in scratch.
