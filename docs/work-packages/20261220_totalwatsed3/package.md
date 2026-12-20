# Faster TotalWatSed3 reporting

**Active · 20 December 2026 · perf/totalwatsed3**  
Parent `ad09aa34e09f3df5c6c1cb675f0bd583e4100a53`. Follow the [native reporting contract](../../run-files/v1/reporting.md).

## Goal and acceptance

Reduce elapsed time and repeated reads on southernmost-transponder (36 hills, 100 years). Check scaling on extensional-deepness and unprofitable-hotdog. Run only on isolated copies of completed generations. Preserve full, inline and subset numerical order, groundwater history, schema, metadata, cancellation and exclusive publication. Require identical Parquet bytes against the locked parent on each full replay. Retain content validation of all five sources and reject changes during reporting. Measure CPU, elapsed time, peak RSS and source checks separately. No change to scientific options, RQ, production runs or releases.

## Progress and next action

1. Establish parent timings and artifacts. Inspect both source fingerprint passes.
2. Optimize the 36-hill case and test stale files, in-flight changes and publication.
3. Repeat on larger generations. Audit results, run workspace checks and record limitations.

## Decisions

Keep measurement outside routine CI. Use the parent built in the same checkout with the same toolchain for timing. Keep the model and previously published releases unchanged.
