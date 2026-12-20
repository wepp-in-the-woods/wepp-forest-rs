# Faster TotalWatSed3 reporting

**Verified locally · 20 December 2026 · perf/totalwatsed3**

Parent `ad09aa34e09f3df5c6c1cb675f0bd583e4100a53`. Candidate production code `0e83076`. See the [reporting contract](../../run-files/v1/reporting.md#source-binding-and-recovery), [replay procedure](replay.md) and [measurements](timings.jsonl).

## Goal and acceptance

Reduce elapsed time and repeated reads on southernmost-transponder, then check scaling on extensional-deepness and unprofitable-hotdog. Use isolated copies of completed generations. Require identical Parquet bytes against the locked parent on each full replay. Preserve full, inline and subset numerical order, groundwater history, schema, metadata, cancellation and exclusive publication. Validate all five bound sources and reject changes during reporting. No scientific settings, RQ wiring or installed executables change.

## Small watershed decisions

Three interleaved rounds on one CPU, 36 hills and 36,524 days. Median elapsed seconds include startup and publication. Each phase column has its own median.

| Revision | Change | Total | Admission | Aggregation | Final source check |
| --- | --- | ---: | ---: | ---: | ---: |
| ad09aa3 | Parent | 5.5974 | 0.8078 | 3.9855 | 0.7993 |
| e7e9c2f | Project columns and bind typed arrays per batch | 2.8560 | 0.8045 | 1.2392 | 0.7976 |
| e3313c6 | Pin sources and check stable Unix file identities | 2.0587 | 0.8048 | 1.2249 | 0.0001 |
| 0e83076 | Reuse calendar and group adjacent rows by hill | 1.8085 | 0.8019 | 0.9947 | 0.0001 |

The extra hash pass cost about 0.80 seconds. Most of the savings came from the scan. Keep the one-CPU interface and the original order of every addition. This avoids parallel partial sums, worker memory and contention with simultaneous watershed routing. The remaining SHA-256 pass catches mixed source bytes even when lengths and timestamps agree. An old receipt alone cannot establish that the selected files still belong together.

Use the same open files for hashing and decoding. On stable Unix inputs the final name and metadata checks detect replacement and rewrites, including a restored mtime. The guard relies on the filesystem exposing reliable change times. It does not lock out writers. New or ambiguous timestamps and other platforms still require the second full byte check. A separate trial touched the annual source immediately before launch. Both progress counters reached 148,548,938 bytes and the report matched the parent in 2.764 s. Fresh RQ generations can take this path.

## Scale and artifacts

| Watershed | Hills | Hill-days | Parent | Candidate | Speedup | Peak MiB, parent → candidate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| southernmost-transponder | 36 | 1,314,864 | 5.60 s | 1.81 s | 3.10× | 61.0 → 61.1 |
| extensional-deepness | 1,740 | 29,235,480 | 124.92 s | 41.78 s | 2.99× | 56.1 → 53.1 |
| unprofitable-hotdog | 24,218 | 88,444,136 | 388.85 s | 104.60 s | 3.72× | 109.2 → 110.9 |

Each report matched both the parent and the original published summary byte for byte, including metadata. The small case uses the median of three rounds. The two larger cases are one local run per revision and use 46 and 10 years respectively. Peak RSS is the maximum observed per build. The large case saved 284.25 seconds for an additional 1.6 MiB of peak RSS. Its 8.60 GB of inputs took 46.97 seconds to fingerprint once and 57.57 seconds to aggregate. One CPU handled 88.44 million hill-days without a pool or per-hill partial sums. Host contention and cache warmth limit timing precision.

## Verification

- `cargo fmt --all -- --check` and `cargo test --workspace --locked --no-fail-fast` passed locally. 614 Rust tests passed and four external-history cases remained ignored. All 59 standard-library Python tests passed with the debug binary.
- The calendar regression checks leap day, a sparse event, incorrect dense dates and a gap. The publication regression writes a bound annual file after finalization while retaining size and mtime. Failed publication leaves no summary or stage. The three reporting integration tests ran in 2.22 s together. Timing remains outside CI assertions.
- The [controlled change replay](check_changes.py) also replaced the annual file with a new inode containing identical bytes during aggregation. Both changes blocked publication on stable Linux copies. Each clean retry matched the parent. The [existing process study](../20261218_native_reporting/process.py) passed both routing orders, both cancellation cases, concurrent selections, retry and inline comparisons.
- The [independent audit](../20261218_native_reporting/audit.py) passed on the small generation with groundwater `0 0.04 0`. It checked 36,524 daily rows with 79 fields and 3,636 annual rows. Maximum annual difference was 5.68 × 10⁻¹⁴ mm ET on hill 36 in water year 86.

## Next action

Review locally measured results before release. Production deployment, cold network storage and cross-platform timing remain outside this study. Revert the reporting changes and rebuild to restore the parent. No data migration or model rerun is needed.
