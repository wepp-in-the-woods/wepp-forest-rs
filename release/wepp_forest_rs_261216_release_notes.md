# WEPP-Forest 1.1.0 release notes

**Candidate 261216, built 2026-12-17 UTC.** The identifier follows the
source date. The owner approved the [scientific report, revision 1.0](../docs/release-notes/wepp_forest_rs_261216/wepp_forest_rs_261216_release-notes-r1.0.pdf).
The binaries remain unpublished. No release tag, deployment or DOI
has been issued for this build.

## Executive summary

Continuous simulations now carry unfinished events across midnight.
Regenerate hourly passes together, check downstream reader support and
revisit peak timing and erosion before comparing management scenarios.
Mixed furrow transport remains the default.

## Highlights

- [Receiving-hour forcing](../docs/work-packages/20261216_midnight_review/package.md)
  keeps late storms, winter precipitation and irrigation on their actual dates.
- [Event state](../docs/requirements/midnight-rollover.md)
  preserves ponding, recession, runon and five sediment classes across reports.
- [Channel routing](../docs/work-packages/20261216_science_110/package.md)
  uses only known inflow and retains physically funded discharge after a cap.
- [Chemical delivery](../docs/work-packages/20261216_mr13_operations/package.md)
  follows water and sediment. [Reporting](../docs/work-packages/20261216_mr14_reporting/package.md)
  retains erosion on zero-outlet dates and exposes terminal stocks.
- [HBP 2.2](../docs/work-packages/20261216_wepppyo3_hbp22/package.md)
  conveys ten-minute arrivals. Older hourly passes lack that resolution.

## Scientific basis

The [scientific report](../docs/release-notes/wepp_forest_rs_261216/README.md)
compares 1.0.0 with the rollover campaign and separates the final
routing correction. Mass conservation, clock alignment and independent
hydraulic controls test implementation. Absolute field response remains
uncertain. In the late P2 barley test, 66.225 mm applied gives 6.184 mm
runoff. Export rises from 0.66 US short tons per acre in 1.0.0 to
3.67 with mixed transport. The optional spatial method gives 5.46
with the same water. The conditional Kimberly comparison shows substantial
bias for both methods. P2 is steeper than the measured furrows.

## Validation

The [native build](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49951855609)
ran locked workspace tests and release builds, extracted both roles
and exercised the run-file contract on each target. The three systems
agreed on 1,095 hillslope rows and 365 routed days. The connected
example produced 19 Parquet tables, 52,560 steps and 3,650 bed rows.
The Cargo workspace package and publication dry run passed.
Day-one water residual was +0.00002623 m³. The largest absolute daily
sediment residual was 4.55 × 10⁻¹² kg. A second run with the downloaded
Linux pair reproduced the daily hillslope rows and both Grand Lake
water and sediment series.

On Linux, `cargo test --workspace --locked` passed 541 tests with
four external checks ignored. The Python tool suite passed 23.
Running the [four fixture checks](../docs/work-packages/20261216_midnight_acceptance/package.md#external-fixtures)
separately passed the tile inlet and importer controls. The agricultural
date equality and native tile parity tests reproduced prior failures.
At Hoytville on 2017/194, native hourly tile volume was zero and Rust
reported 232.902283 m³. Period totals were 227.116304 and 23,491.497051 m³.
Keep tile generation under review.
The [reproduction commands](../docs/work-packages/20261216_science_110/package.md#verification-and-reproduction)
cover 18 P2 schedules and five ordinary histories. All 25 output files
across 25,567 OFE-days matched merged rollover parent `36c3c57`.
Against 1.0.0, McCall surface volume rose from 178,178.23 to
178,195.32 m³. The largest daily shift was −787.07 m³ on 4/123.
See the [matched history results](../docs/work-packages/20261216_midnight_acceptance/package.md#candidate-evidence).

Grand Lake showed zero export through rain onset on day 59 at 23:30
after regeneration. The annual sum of channel water residuals was
+0.000095 m³. The 1.0.0 router with the paired intermediate HBP 2.1
pass gave 39.67 kg through onset and −20.716832 m³ for the year.

On the [560-reach replay](../docs/work-packages/20261216_science_110/network.csv)
with unchanged daily inputs, 1990–2010 outlet volume rose from 3.52646
to 3.54770 billion m³ and sediment from 2.56629 to 2.86989 billion kg
versus the merged parent. On 2006/025 the largest daily peak change
was from 3,742.99 to 7.83 m³/s. The candidate maximum was 771.42 m³/s
on 1996/323. The former solver reused a rejected crest, withheld flow
and later released it in artificial pulses. No observed hydrograph was
available for this network.

[Direct integration](../docs/work-packages/20261216_science_110/package.md#how-much-water-crossed-the-outlet-in-ten-minutes)
of 1,104,480 intervals per build showed that the largest ten-minute
share fell from 52.56% to 4.71%. The number of dates with all discharge
within twenty minutes fell from 2,722 to zero. A single peak reading
is shared between two neighboring intervals.

## Output schema and downstream compatibility

Keep the [TOML v1 hillslope](../docs/run-files/v1/hillslope.md)
and [watershed](../docs/run-files/v1/watershed.md) controls with their
inputs. HBP 2.2 adds 144 dated water and five-class arrival bins per day.
Use Parquet for internal deposition without surface export. The wepppyo3
source reader at `4a38afa` passed both APIs on ten fixtures and 10,590
rows. Refresh the packaged Python 3.12 reader before distribution.
The updated reader checked 3,285 hill-days and the 1,095-day channel
tables in the interchange replay. The pinned native Forest executable
rejected newer hourly passes. The daily pass variant completed the
native LOSS comparison and P11 readback.

## Legacy parity and rollback

The designated [1.0.0 baseline](wepp_forest_rs_261215_release_notes.md)
is `122577e229dd88acdc4f02e86d008949a79e5936`. Retain the original
pair, JSON files, decks, sidecars, pass set and all dated outputs.
To roll back, restore that set together in a separate directory.
Remove the optional transport key in older controls and regenerate
from the start if any input changed.

## Known limitations and follow-up work

Agricultural date and tile discrepancies in native comparisons remain
open. Pond verification is library-only. Continuous in-memory carryover
does not provide restart files. Watershed breakpoint forcing remains
unsupported. Do not treat the erosion examples as field calibration.

## Operational guidance

Test the matching `wepp_forest_rs_261216_hill` and
`wepp_forest_rs_261216` binaries and their adjacent JSON files in
isolation. Windows uses the same names with `.exe`. Use GNU Linux
x86-64 with glibc through 2.35 and `libgcc_s.so.1`, Windows x86-64
with `VCRUNTIME140.dll` and the Universal CRT, or Apple Silicon
macOS. The runners used Ubuntu 22.04, Windows 2025 and macOS 26.
Compare `capabilities --json` with each sidecar, stage new output
directories and monitor balances, first arrival, peaks and ending stocks.

For a furrow deck, omit `furrow_transport` or set it to `"mixed"`
under `[inputs.irrigation]`. Use `"spatial"` only for an experimental
sensitivity run. No command-line argument is involved. Duplicate and
reversed breakpoint times now fail validation.

## Provenance and references

Source [main](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/0df6466e5848979e24fa58e0e1147c876fa3ca7b)
at `0df6466e5848979e24fa58e0e1147c876fa3ca7b`, Rust 1.92.0.
The executable package is 1.1.0. The three support crates remain 1.0.0.
Each row covers both role names. The [archive checksums](../docs/release-notes/wepp_forest_rs_261216/archive-sha256.txt)
and [report manifest](../docs/release-notes/wepp_forest_rs_261216/publication-manifest.json)
identify the reviewed artifacts. No approved prior Rust report was identified.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| macOS Apple Silicon | `aarch64-apple-darwin` | `16977db1c9462ad7336bae87fe7f3b598f5f5d888b2fe6e03b7f15365708a05c` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `b3d1809490e6700c2dfc28178bd313d28ac0b5f0a2cf463a341a9c91b53b9db9` |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `7061a47f07a0e31bbd78bf25c9221d40e6e1d73dc900aa96d20a983d9644a7db` |
