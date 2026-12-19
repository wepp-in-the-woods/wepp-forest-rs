# Supervising continuous hillslopes

Launch one process for the entire selection, even for one hill. Check the actual executable with `capabilities --json`. Require `hillslopes_attempt_all` true, `hillslopes_progress` equal to `"jsonl-v1"` and a sufficient `hillslopes_threads_max` (currently 16). Check the [run-file declarations](README.md#release-metadata-and-wepppy), HBP version and [WQ schema](water-quality.md) as appropriate. Older 1.2.0 builds can lack these capabilities.

```sh
wepp-forest-rs hillslopes wepp/output wepp/runs/p2.run.toml wepp/runs/p1.run.toml --threads 4 --progress-json
```

Pass an argument vector. Keep both optional flags after all controls, each at most once. Give the CPU allocation explicitly as a decimal integer from 1 through 16. One means sequential execution with the same error collection. Omission uses available parallelism capped at eight, falling back to one. Fewer selected hills can use fewer workers. Each invocation has its own pool. Rayon environment settings have no effect on this command. Paths starting with dashes need a directory prefix. Check the worker's argument and environment size limits before launch. Splitting the list across invocations into this destination would collide.

Keep all model choices, IDs, optional passes and reports in [the controls](hillslope.md) and their manifests. Existing argument lists still work. With progress omitted stdout stays empty. Human diagnostics go to stderr and can interleave across hills.

## Stream and counting

Drain both pipes continuously through process exit. With `--progress-json`, stdout contains UTF-8 JSON objects, one per LF, flushed after each record. Every object has integer `v=1` and string `event`. Preserve control order for matching the zero-based `index`. Hill IDs are numeric, or null if unavailable. A control with invalid syntax may have no reliable identity. Retain the original path. A hill cause is limited to 4,096 UTF-8 bytes plus a possible ellipsis.

| Event | Interpretation |
| --- | --- |
| batch | `selected` and requested or default `threads` |
| validation | `read` after first control and every 64, `checked` at preflight checkpoints, `validated` after the path and selection checks. Includes rejected controls. |
| start | `id` and `index` dispatched for input loading |
| simulation | `id` and completed `days`. Zero marks entry to the loop. Day one, multiples of 128 and the final day follow. |
| pass | `id` and cumulative `bytes` written to the staged HBP, in chunks up to 1 MiB |
| waiting | `id` blocked behind an earlier hill at the shared writer |
| consolidate | `id` and cumulative `rows` accepted by the combined writer across tables, after each full 16,384 observations and any remainder |
| finalize | `table` closed successfully |
| fingerprint | Cumulative `bytes` read per source `table` for the [reporting receipt](reporting.md), after each read of up to 1 MiB |
| aggregate | For inline TotalWatSed3, cumulative `rows` per input or output `table`, after each Arrow batch |
| publish | Cumulative `entries` linked or renamed, sampled at the first, every 32 and each interchange addition. A directory rename counts once. |
| terminal | One per selected control. `status` is succeeded, failed or unattempted. Includes `index`, `control`, `id`, `stage` and nullable `cause`. |
| failure | Repeat each failed terminal's identifying fields, stage and cause in numeric ID order, ties by index, then unknown IDs by index. Do not count twice. |
| summary | Final counts, boolean `published` and nullable batch `error`. |

Track the maximum of each counter separately by stage and hill. Count a new finalized table once. Repeated counters, waits, stderr and another hill's activity give no evidence of this hill advancing. A later hill can keep simulating while its full buffers wait on disk. Consolidation counts advance only when the ordered writer accepts those rows. A hill can wait at its last flush or at the spill limit. Monitor the blocking predecessor during ordered writes. Allow for input loading, long individual days, encoding, filesystem calls and finalization. There is no elapsed-time limit or automatic restart. Slow readers apply backpressure. A broken progress pipe fails the command. Invalid arguments can fail before framing begins.

Examples below are excerpts. A successful hill can still belong to a failed generation.

```jsonl
{"v":1,"event":"simulation","id":2,"days":128}
{"v":1,"event":"terminal","id":2,"index":0,"control":"p2.run.toml","stage":"simulation","status":"succeeded","cause":null}
{"v":1,"event":"summary","selected":1,"attempted":1,"succeeded":1,"failed":0,"unattempted":0,"published":true,"error":null}
```

```jsonl
{"v":1,"event":"terminal","id":null,"index":0,"control":"missing","stage":"control","status":"failed","cause":"missing: No such file or directory (os error 2)"}
{"v":1,"event":"failure","id":null,"index":0,"control":"missing","stage":"control","cause":"missing: No such file or directory (os error 2)"}
{"v":1,"event":"summary","selected":1,"attempted":1,"succeeded":0,"failed":1,"unattempted":0,"published":false,"error":"hill failures"}
```

```jsonl
{"v":1,"event":"terminal","id":1,"index":0,"control":"p1.run.toml","stage":"simulation","status":"failed","cause":"cancelled"}
{"v":1,"event":"terminal","id":2,"index":1,"control":"p2.run.toml","stage":"batch","status":"unattempted","cause":"batch stopped before dispatch"}
{"v":1,"event":"failure","id":1,"index":0,"control":"p1.run.toml","stage":"simulation","cause":"cancelled"}
{"v":1,"event":"summary","selected":2,"attempted":1,"succeeded":0,"failed":1,"unattempted":1,"published":false,"error":"cancelled"}
```

A rejected control counts as attempted. A valid control awaiting dispatch at interruption counts as unattempted. Dispatched work that stops early fails. A succeeded hill completed simulation and handed off all rows. Shared initialization, consolidation, closing or publication can still fail. See the [process probe](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_native_execution/consumer.py).

## Admission and retry

1. Serialize input preparation and hillslope generations. After admission, routing and independent reporting may run concurrently. Keep inputs stable in `wepp/runs/`. Before launch record the requested IDs, pass set, diagnostic paths, expected tables and calendar coverage. Require those products to be absent. Use a real output directory on a filesystem supporting hard links and same-filesystem rename. An existing interchange directory may contain disjoint files with the original compatible 1.2 manifest. Preserve it.
2. Forest creates diagnostics exclusively, including the implicit budget beside the manifest with extension `.wq.csv`, explicit budget, layers, carbon and surface CSVs. Give them unique destinations under runs. They can survive even an unsuccessful run, possibly truncated. Forest stages passes and tables in a temporary `.interchange-…` directory inside output. Long parallel runs can also use a private spill subdirectory there. Budget space for [bounded spill files](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_hillslope_batch_performance/package.md#resource-bounds) alongside the staged products. It links passes, then renames a fresh interchange or links individual additions to an existing dataset. It attempts rollback of its additions on ordinary publication failure.
3. Require exit zero, complete framing, one matching succeeded terminal per selection, exactly one final summary with `published=true`, no error or failures, selected = attempted = succeeded and zero unattempted. Require fresh nonempty files, no staging residue and exactly the requested numeric `H<ID>.hbp` set. Decode IDs, layouts and coverage. Verify the manifest and the [reporting receipt](reporting.md#source-binding-and-recovery) and eight ordered tables `H.{wat,soil,element,ebe,pass,peak,loss,wat.annual}.parquet` under interchange. Require `H.wq.daily.parquet` exactly when chemistry was enabled, with the expected union, dates and levels. Verify requested CSVs and any inline `totalwatsed3.parquet`. Only then release routing and downstream reports. Watershed adds disjoint tables. A hill without a requested pass cannot supply routing.
4. On Unix send SIGINT or SIGTERM for cooperative cancellation or the enclosing deadline. Keep reading both pipes. Workers check between days, at writer waits and during output. An in-flight calculation or blocking system call can delay shutdown. An accepted success summary is the commit point. Signals after it may arrive too late. Forced termination, non-Unix termination or lost streams can leave incomplete accounting and partial or apparently complete files. Several filesystem operations are involved, without crash atomicity or durability guarantees. Reject ambiguous generations even if every filename exists.
5. Keep failures available for inspection and preserve job logs. On an authorized rerun, after confirming the process has stopped, the caller may retire only the exact owned diagnostic and result paths from that generation and verified abandoned staging. Check for aliases and unexpected ownership first. Never infer ownership from a glob. Preserve prepared inputs on no-prep retries, unrelated files, shared manifests and downstream results. Forest never automatically cleans an old generation or manages the caller's error logs. Unresolved residue requires inspection. Retry the complete selection in the same layout and repeat admission.
