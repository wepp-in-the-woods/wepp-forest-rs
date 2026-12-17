# WEPP-Forest 1.1.1 release notes

**[Release 261217](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217), built 2026-12-17 UTC.** Download the [matching source archive](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/995f11f9765b94e21a9133ca19d907532b3684c9.tar.gz) and follow the [build instructions](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/995f11f9765b94e21a9133ca19d907532b3684c9/release/README.md#native-build-and-comparison).

[Approved report revision 1.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/release-notes/wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf) adds the Cedar repair on page 12 and calibration results on pages 13–15. The [approved 1.1.0 report](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/release-notes/wepp_forest_rs_261216/README.md) remains unchanged. The PDF records the status at report approval, before binary distribution.

## Executive summary

Version 1.1.1 lets hillslopes finish when the model computes a very small positive sediment transport ratio. Rerun affected histories from the beginning with the original inputs. The fix requires no parameter or file changes.

## Highlights

- [Cedar hillslope 298](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/work-packages/20261216_blackwood_cedar_110/cedar-298.md) stopped in 1.1.0 on 26 November 1990. With 1.1.1 the same crop coefficient trial finishes December 2003.
- [Blackwood and Cedar](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/work-packages/20261216_blackwood_cedar_110/package.md) have additional calibration potential. The highest scoring Blackwood trial overpredicts winter volume by 80%. At Cedar the smaller conductivity reduction recovers most of the flow improvement with a smaller increase in predicted sediment. These sensitivity runs leave defaults unchanged.

## Scientific basis

On frozen soil, water can have a small transport capacity and carry no sediment. In the failed hour the model calculated a positive dimensionless ratio of 5.03 × 10⁻¹³. The previous minimum of 10⁻¹² rejected that physical result. The repair accepts finite positive values, preserves the calculated ratio in the capacity and particle equations, and still rejects zero, negative and nonfinite values.

## Validation

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49965079262) built both roles on three targets. The downloaded packages agree on all 1,095 daily hillslope records and 365 routed days. The connected example produced 19 tables, a day-one water residual of +0.00002623 m³ and a largest absolute daily sediment residual of 4.55 × 10⁻¹² kg. The Cargo workspace package and publication dry run passed.

On Linux, 544 workspace tests passed with four external fixture checks ignored. All 23 tool tests passed. The new tests check the exact Cedar ratio and adjacent values around the former cutoff with and without incoming sediment. They verify five class supply limits and an analytical deposition solution.

The extracted Linux pair reproduced all 8,766 outlet days for the previously blocked Cedar trial. All 864 reference passes at a basal crop coefficient of 1.10 and three nearby hillslope 298 controls matched 1.1.0 byte for byte. At 1.00 the completed simulation scored 0.835 daily Kling–Gupta efficiency on 3,194 later dates. No completed 1.1.0 simulation exists at that setting.

## Legacy parity and rollback

Both native Forest and Rust report zero sediment at the affected element on the failure date. The 24-year totals differ substantially, including on a neighboring control unchanged by this patch. Keep absolute sediment yield under review. Historical agricultural date and tile drainage discrepancies also remain open.

To roll back, restore the [1.1.0 pair](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/release/wepp_forest_rs_261216_release_notes.md), matching metadata, inputs, passes and output directory together. The prior pair can reproduce the stop. Preserve the 1.1.1 results separately.

## Operational guidance

Check the downloaded archive against [SHA256SUMS](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261217/SHA256SUMS). Use the matching hillslope and watershed executables from the same target. The TOML v1 schema, mixed furrow default and HBP 2.2 contract are unchanged from 1.1.0. For upgrades from 1.0.0, regenerate timed passes from the first date and verify downstream reader support. The packaged Python 3.12 reader still needs a separate refresh for HBP 2.2.

## Provenance and references

Source [build/1.1.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/995f11f9765b94e21a9133ca19d907532b3684c9) at `995f11f9765b94e21a9133ca19d907532b3684c9`, Rust 1.92.0. The executable package is 1.1.1. All three supporting crates remain 1.0.0. Each digest covers both role names on that target. See the [candidate archive checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/release-notes/wepp_forest_rs_261217/archive-sha256.txt) and [report manifest](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5c2e17a2a5e4c46f0c48243938b78ec068b41664/docs/release-notes/wepp_forest_rs_261217/publication-manifest.json).

| Platform | Target | SHA-256 |
| --- | --- | --- |
| macOS Apple Silicon | `aarch64-apple-darwin` | `26dd3bd381bf6fd03de2d6be2ed98b0397f1ae980b2699f668aa8a854b94961e` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `363ad2857d99428f46853f5c4fc1d58a2425f4bf82afe3a2f815d0dd780aa150` |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `fab1916a2eb7ddeda6be8f8b18bd03bab2aa3dff9b0a587e4d93043d91e9a63b` |
