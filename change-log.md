# WEPP-Forest build history

Record each dated build, rebuild and version change with the newest first.
Use the UTC build date. The six-digit identifier follows the source commit
date or the next available code when that date is already in use.

| Date (UTC) | Source | Compiler | Version | Changes and compatibility |
| --- | --- | --- | --- | --- |
| 2026-12-19 | [5caef8c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/5caef8c1a6fa13eed8de04fd29de578a890eb79a) | Rust 1.92.0 | 1.2.1 candidate 261219 | [Release notes](release/wepp_forest_rs_261219_release_notes.md) · [Approved report revision 1.0](docs/release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.0.pdf). Regenerate passes and recheck storm peaks and sediment yield. Select chemistry in the run file. |
| 2026-12-17 | [f672459](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/f6724597f9b819397e547bc5b5dbc696094f56ca) | Rust 1.92.0 | [1.2.0 · 261218](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261218) | [Release notes](release/wepp_forest_rs_261218_release_notes.md) · [Scientific report](docs/release-notes/wepp_forest_rs_261218/README.md). Read the new five-minute direct peak by name. Existing hourly water and erosion outputs remain unchanged. |
| 2026-12-17 | [995f11f](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/995f11f9765b94e21a9133ca19d907532b3684c9) | Rust 1.92.0 | [1.1.1 · 261217](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) | [Release notes](release/wepp_forest_rs_261217_release_notes.md) · [Approved report revision 1.1](docs/release-notes/wepp_forest_rs_261217/wepp_forest_rs_261217_release-notes-r1.1.pdf). Rerun stopped sediment histories. No schema or default changes. |
| 2026-12-17 | [0df6466](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/0df6466e5848979e24fa58e0e1147c876fa3ca7b) | Rust 1.92.0 | 1.1.0 candidate 261216 | [Release notes](release/wepp_forest_rs_261216_release_notes.md) · [Approved report, revision 1.0](docs/release-notes/wepp_forest_rs_261216/wepp_forest_rs_261216_release-notes-r1.0.pdf). Regenerate hourly passes for HBP 2.2. Recheck channel peaks and furrow yield. |
| 2026-12-16 | [122577e](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/122577e229dd88acdc4f02e86d008949a79e5936) | Rust 1.92.0 | 1.0.0 candidate 261215 | [Release notes](release/wepp_forest_rs_261215_release_notes.md) · [Approved scientific report, revision 1.0](docs/release-notes/wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf). Three native builds agree on the example outputs. Use TOML v1 and regenerate matching passes. |
| 2026-12-16 | 18f4de6 | Rust 1.92.0 | Superseded candidate | Three native test suites passed. Two Apple Silicon water residuals differed. |
| 2026-12-16 | 50b90f4 | Rust 1.92.0 | Superseded candidate | Revised evaporation and furrow arithmetic. Windows tile check still failed. |
| 2026-12-16 | d2e079c | Rust 1.92.0 | 1.0.0 preparation | Versioned the four crates and began native qualification. Three Windows regressions required investigation. |
| 2026-12-14 | 93687a3 | Rust 1.92.0 | 0.1.0 development | [Historical source evaluation](release/wepp_forest_rs_unreleased_release_notes.md). Predates the TOML control migration. |
