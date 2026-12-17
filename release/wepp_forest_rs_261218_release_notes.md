# WEPP-Forest 1.2.0 release notes

**Build 261218 · December 17, 2026 UTC** · [Matching source](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/f6724597f9b819397e547bc5b5dbc696094f56ca.tar.gz) · [Scientific report and comparison data](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/main/docs/release-notes/wepp_forest_rs_261218)

## Executive summary

For a rainfed hillslope represented by one overland flow element with hourly water balance, version 1.2.0 adds the highest estimated **five-minute mean of direct surface flow** at the foot of the slope. Keep the original hourly peak for comparisons with earlier studies and for total runoff including soil return. The new estimate leaves erosion, daily runoff and watershed routing unchanged from 1.1.1.

## Highlights

- On a simulated high-severity burn at McKenzie Bridge, Oregon, the peak hour averaged 50.87 mm/h. The new rolling estimate reached 102.59 mm/h, equivalent to 8.55 mm in five minutes. Both describe the same 56.57 mm runoff day.
- The [diagnostic clock](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/subhourly.md) separates the effect of **when rain falls** from **how long we average the flow**. The experimental five-minute erosion calculation remains available for individual studies.
- The [control set](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/work-packages/20261217_peakflow_suite/package.md) covers 13 weather records, four soil textures and four fixed burn severities. Of 19,136 ordinary CLIGEN days with simulated detachment, 2,098 had two or more bursts separated by at least five minutes without detachment.
- The [candidate comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/work-packages/20261217_peakflow_suite/candidates.md) explains the selection of P6b. The [methods](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/work-packages/20261217_peakflow_suite/methods.md) and report page 11 trace the local worktrees and revisions. Only the selected hydraulic estimate entered production.

## Scientific basis

Pages 6–9 of the [approved 1.0.0 report](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/2540a0546dfd5b8edd444e7dd59e4acada4399cc/docs/release-notes/wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf) explain hourly hydrology and erosion. Short intense rain can detach soil while runoff carries sediment downslope. Water that infiltrated earlier can return hours later. Rust assigns that return to the recorded hour. We lack the timing to assign it to a particular five minutes.

For ordinary CLIGEN weather the diagnostic clock reconstructs rain and excess within each hour and repeats erosion while preserving the hourly water budget. For breakpoint weather it observes the existing timed water and sediment calculations. The 240 manual controls cover 30 years each, with 208 ordinary records and 32 generated breakpoint records at four stations on clay loam. Paired five-minute and hourly rain files have the same accumulated depth at each hour. They supply no independent storm observations.

### Why P6b

We compared hourly direct flow (P0), reconstructed runoff without travel (P1), a concentration time (P2), a reservoir (P3), an eight-strip wave (P4), native timed flow (P5) and three adaptive methods. P6a averaged active supply over five minutes. P6b refined at pulse boundaries, possible critical shear or fast travel. P6c used repeated trial steps. P6b resolves travel along 32 strips and finds the largest mean over a full 300 seconds inside the day. This fixed window avoids dependence on the length of an individual solver step.

On 25,632 ordinary hillslope-days, increasing P6b from eight to 32 strips reduced the summed absolute difference in daily peaks from 4.69% to 0.056% of the summed 32-strip reference peaks. Against P5 the differences were 1.842% with five-minute rain and 0.641% with hourly rain. P6c gave 1.816% and 0.645% and required 2.88 times as many erosion solves in the experimental replay. The small gain did not justify the extra work. The production estimate runs without any additional erosion solves.

## Validation

### Fortran 260430 and Rust 1.0.0 and 1.2.0

The [historical comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/main/docs/release-notes/wepp_forest_rs_261218) uses the exact `wepp_260430` executable. The main comparison in the 1.0.0 report used 261210 WQbeta6 revision 2. The new replay matched 236,318 daily rows in 12 full hillslope histories. Three additional long histories had duplicate or unequal date keys and were excluded.

| Model | McKenzie P4 on July 16, 2079, peak (mm/h) | Day runoff (mm) | Day export (kg/m width) | 12 histories runoff (mm) | 12 histories export (kg/m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fortran 260430 | 107.297 event | 56.926 | 21.812 | 121,084.3 | 56,091.9 |
| Rust 1.0.0 | 50.866 hourly | 56.573 | 31.598 | 121,977.2 | 49,931.7 |
| Rust 1.2.0 | 50.866 hourly and 102.592 rolling | 56.573 | 31.598 | 122,330.3 | 49,564.8 |

These are simulation checks across different slopes and periods. The sums have no basin interpretation. Fortran estimates an event crest without a fixed averaging window. None of the peaks establishes an instantaneous field maximum. On January 9, 2023 at Canoga Park, Fortran reported 254.372 mm/h and both Rust versions reported 19.597 mm/h. The new estimate was zero because Rust assigned all the runoff to soil return.

The largest Rust daily runoff change since 1.0.0 was 118.515 to 0 mm at Tahoe on day 297 of 2021. Precipitation on that date already differed after the [intervening timing revisions](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/release/wepp_forest_rs_261216_release_notes.md). The largest daily export change was 23.883 to 101.128 kg/m at Dayton on day 81 of 1984. Every previous daily field matched the published 1.1.1 executable across all 12 histories. In [four additional checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/work-packages/20261217_peakflow_suite/integration.md) all 1,098 peaks matched the experimental results exactly.

### Software checks

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50139711603) ran `cargo test --workspace --locked --no-fail-fast` on each target. Each passed 552 tests and skipped four external agricultural and drainage histories. Linux passed 38 Python tests with one release-tooling skip. Workspace packaging and the locked publication dry run passed. The 240-control research campaign remains manual and outside automated testing and release checks.

Both extracted roles ran on each target. The comparison of 1,095 hillslope records and 365 routed days found zero differences across platforms. The connected example produced 20 tables and 6,263.243 kg of sediment at the outlet. The first-day water residual was +0.00002623 m³ and the largest absolute daily sediment residual was 4.55 × 10⁻¹² kg.

## Output schema and downstream compatibility

Use [named columns](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/user-guide.md#five-minute-hillslope-peaks). Eligible daily, element and outlet CSVs append `peak_5min_mm_h`. Boundary CSVs append `peak_5min_m3_s`. The new `H.peak.parquet` also gives the earliest window start in seconds after midnight. Join on `wepp_id` and `sim_day_index`. Keep TOML v1, HBP 2.2 and the six existing hillslope schemas. Positional readers and strict table counts need review.

## Legacy parity and rollback

Keep the [1.1.1 bundle](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) at `995f11f9765b94e21a9133ca19d907532b3684c9` with its inputs, passes and outputs. To roll back, restore that pair and its original files. Rerun from day one in a clean location whenever switching producers or replaying older histories.

## Known limitations and follow-up work

The estimator starts each day empty, omits further infiltration and cannot follow a wave across midnight. The estimate can fall below the hourly rate. A zero indicates no estimated direct peak. Blank or null values indicate unavailable estimates. Unsupported runs omit the CSV column. High severity supplies 89.9% of ordinary comparison days. Check lower severities and delayed return against concurrent measurements of rain, discharge and sediment before using these results to revise erosion.

## Operational guidance

Extract both roles and their JSON files together and verify hashes before use. Run the [connected example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/f6724597f9b819397e547bc5b5dbc696094f56ca/docs/run-files/v1/README.md) in a fresh directory and check the companion table. Linux uses glibc through 2.35, Windows requires the x64 MSVC runtime and Apple Silicon uses libSystem. Evaluate the new output alongside existing results before changing downstream analyses. Deployment and registry publication are separate actions.

## Provenance and references

Rust 1.92.0 built version 1.2.0 from `build/1.2.0` at [f6724597f9b819397e547bc5b5dbc696094f56ca](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/f6724597f9b819397e547bc5b5dbc696094f56ca). The dated identifier 261217 already belonged to 1.1.1, so this build uses the next available code, 261218. Consult `built_utc` in the sidecars for timestamps. No DOI is recorded. Both roles on a platform share the executable hash.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `ede0296559cf044ed9a58c89e9d0044a38795723a644b379501a4dafa3c572a8` |
| Apple Silicon | `aarch64-apple-darwin` | `b6f6512877d9febefa5daeaf5c4575a6decf064d1534d0705aa13c492b7e6102` |
