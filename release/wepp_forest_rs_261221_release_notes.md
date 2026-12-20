# WEPP-Forest 1.3.2 release notes

**December 20, 2026 UTC · Release 261221** · [Downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221) · [Corresponding Source with locked dependencies](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261221/wepp_forest_rs_261221_source.tar.gz) · [Cite version 1.3.2](https://doi.org/10.5281/zenodo.25455425)

Source archive SHA-256 `a0e541849a156c8de065d3634d30d095c199cd8469128b7a1f8ab4d93ab3ec93`.

**Approved revision 1.1 · December 20, 2026 UTC.** This edition adds guidance on attribution, runtime and memory. The [as-issued notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261221/wepp_forest_rs_261221_release_notes.md), programs and checksums remain unchanged.

## Executive summary

This minor update adds two sediment outputs. Watershed Parquet runs now show how much sediment leaves each channel and how its bed changes every day. To identify how much sediment each hillslope delivers to the watershed outlet each year, enable `trace_hillslope_sediment` in the watershed run file. Existing runs receive the daily table automatically.

## Highlights

- [Daily channel sediment](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/requirements/watershed-sediment-outputs.md#daily-channel-sediment) includes every reach, even on days without flow. In R3, a dry bed can retain deposits from earlier storms.
- [Annual delivery](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/requirements/watershed-sediment-outputs.md#annual-hillslope-delivery-at-the-outlet) follows hillslope sediment through storage and pickup across years. The delivery ratios answer different questions depending on whether the denominator is gross detachment or export at the foot of the hill.
- [The event threshold](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/adrs/0001-hillslope-event-attribution-threshold.md) limits which new source events are traced. The default of zero includes every event when tracing is on.
- This is the first release with a Zenodo version DOI and a [vendored source archive](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/source-distribution.md). Use the source link above for offline reconstruction. The Zenodo ZIP preserves the tagged project tree.

### When to trace hillslope sediment

Leave tracing off for channel budgets. Every watershed Parquet run writes the daily channel table. Turn tracing on to ask which hillslopes supplied sediment that reached the outlet in a given year. The model labels sediment as it enters the network and follows each source through transport, deposition and later pickup. A storm can deliver material deposited years earlier. The annual table attributes that mass to the original hill in the year it leaves the outlet. It excludes material originating in channels.

Keep the threshold at zero for complete attribution. A positive cutoff labels only new hill-days whose combined dry mass over five particle classes meets or exceeds the cutoff. Previously labeled sediment keeps moving. Physical routing and both ratio denominators stay the same, so filtered delivery and ratios are lower bounds. A zero can mean the event was filtered out.

### What to expect from routing time and memory

With tracing off, the [eight-worker study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261220_optional_hillslope_tracing/results.md) measured median elapsed increases of 0.63% to 3.36% over optimized routing across three cases. The 46-year hourly case took 835 s before these additions, 840 s with just the daily writer and 845 s with tracing disabled. Each build ran three times per case. All 27 runs passed physical output comparisons.

With exact tracing, the main cost is carrying many source labels downstream, especially where deposits persist between years. Writing the annual file costs comparatively little. The [earlier development study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_watershed_sediment_outputs/comparison.md) compared optimized routing with **both** additions enabled.

| Hourly watershed | Elapsed time | Peak process memory |
| --- | ---: | ---: |
| 1,000 hills, 400 reaches, 3 years | 16.50 → 17.40 s (+5.5%) | 161 → 181 MiB |
| 50,000 hills, 20,000 reaches, 3 years | 628 → 725 s (+15.4%) | 4,729 → 6,047 MiB |
| 1,740 hills, 723 reaches, 46 years | 625 → 1,167 s (+86.8%) | 1,194 → 1,286 MiB |

The first row uses three-run medians. The two larger cases had one run per build. Worker allocations differed between studies. Compare within each row only. These are development measurements. Deployment performance depends on workload and hardware. Time a representative history with and without tracing and measure peak memory before scheduling concurrent jobs. Pass memory is only part of process memory.

In a [separate 46-year trial](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_hillslope_event_threshold/package.md), 10 and 100 kg cutoffs reduced elapsed time by 2.07% and 7.95% against exact tracing. They omitted just 0.00408% and 0.08271% of attributed outlet mass but turned 3,055 and 9,377 of 51,141 positive hill-years into zeros (5.97% and 18.34%). Each setting ran once on shared hardware. Check local errors before trading attribution for speed.

## Validation

The [native builds](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641056058) ran `cargo test --workspace --locked --no-fail-fast`, optimized builds and both extracted roles on Linux, Windows and Apple Silicon. Each target passed 612 Rust tests and skipped four tests requiring external agricultural or tile histories. The hosted Linux run skipped two of 57 Python checks. All 57 passed locally with the downloaded Linux executable. Formatting, `cargo package --workspace --locked` and the Cargo publish dry run passed.

All four compared datasets matched across platforms. The [three-year hillslope and connected storm](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/run-files/v1/README.md) supplied 1,095 daily hillslope records and 365 connected days. The connected example produced 22 Parquet tables by default. The first-day water residual was +0.0001874 m³. The maximum absolute daily sediment residual was below 10⁻¹¹ kg.

On Linux the synthetic storm exported 4,816.487 kg through the outlet, including 4,816.457 kg traced to the hill. Across all 365 channel days the maximum absolute error in opening bed plus deposition minus remobilization minus closing bed was 9.10 × 10⁻¹² kg or less. Tracking at 0 and 100 kg gave the same annual delivery. A 20,000 kg threshold excluded the source event and gave zero traced delivery. All 14 physical watershed tables were byte-identical across those settings and the default. A negative threshold stopped the run before output.

The [offline rebuilds](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641816957) used Rust 1.92.0 with empty Cargo caches. On Linux the extracted source built and passed its workspace tests with networking disabled. The pinned [container](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/Dockerfile) produced the same three-year CSV. The [development studies](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_hillslope_event_threshold/package.md) document larger histories and the cost of tracing. This release check used the bundled examples.

## Output schema and downstream compatibility

Read `sediment.channel.daily.parquet` by `year`, `julian` and `wepp_id`. Export, deposition, remobilization and closing stock use dry kg. Daily routing leaves remobilization and closing stock null because that solver has no persistent loose bed. Sum daily transfers and take the last stock. Summing exports across connected reaches can count material more than once.

Read `sediment_delivery.hill.parquet` by delivery year and hillslope `wepp_id`. Both tables use schema version 1. Ratios are dimensionless and null for a zero denominator. Earlier deposits can make a ratio exceed one. Use field names and allow the additional files. Text output and the HBP pass format are unchanged. WEPPpy integration is separate.

## Legacy parity and rollback

All 12 candidate CSVs matched the [1.3.1 native run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50568867412) byte for byte across the same three platforms. On Linux, all 21 existing Parquet tables, the interchange manifest and the reporting receipt were unchanged in the connected example. The default added only the daily channel table. These comparisons cover the bundled cases.

Keep the [1.3.1 source](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b), corresponding 261220 roles and sidecars, original run files, passes and results together. To roll back, restore both roles and remove the two new routing keys. Regenerate passes with a matching producer when changing versions and route into an empty directory. The earlier version predates Zenodo and lacks the two reports.

## Known limitations and follow-up work

Source attribution can increase memory and routing time on large networks. Positive thresholds give lower bounds for hillslope delivery and both ratios. Previously tagged material continues to move. The synthetic storm checks accounting and portability. It cannot establish field accuracy.

## Operational guidance

Use the two roles `wepp_forest_rs_261221_hill` and `wepp_forest_rs_261221` together. Keep their JSON sidecars, shared `wepp_forest_rs_261221_SOURCE.txt`, these notes, citation and license files. Verify `SHA256SUMS` and `--version` before use. Windows uses the x64 MSVC build with the `.exe` suffix. Use the native Apple Silicon build on macOS. Linux requires x86-64 glibc through GLIBC_2.35.

To request annual delivery, set `trace_hillslope_sediment = true` under `[routing]` in the watershed TOML. Leave `hillslope_event_threshold_kg` at zero for exact tracking. Monitor memory and elapsed time on a representative run. Check the threshold in the annual file metadata. The [watershed guide](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/run-files/v1/watershed.md) covers routing and pass memory.

## Provenance and references

Rust 1.92.0 built both roles from `build/release-1.3.2` at [68f562e33b2a3d85806628cc7fb056eae4a0d7b7](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/68f562e33b2a3d85806628cc7fb056eae4a0d7b7), tagged `wepp_forest_rs_261221`. The digest below covers each executable in its target pair. Preserve the [previous release notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/wepp_forest_rs_261220_release_notes.md) when comparing versions.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `a91be388edbbba1c7a13573a3975da9a6392a6e904f6d6b1e66bbe74e98a6149` |
| Windows x64 | `x86_64-pc-windows-msvc` | `ddebaa17f728a379286e45fc432297fe6761a112057c0e4307e047aa677564b0` |
| macOS Apple Silicon | `aarch64-apple-darwin` | `4c58d3cd9b331e44c45ccc4790c2795bed2546b9c7dd43b0400f06e94f5c59f0` |
