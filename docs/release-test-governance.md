# Release test governance

Keep the routine path small enough to run for every candidate. A test
belongs there when it catches a specific shipping failure, runs with
bundled or generated inputs and gives a deterministic result. Use focused
studies to support scientific and performance claims.

## Routine checks

| Stage | Coverage to preserve | Target wall time |
| --- | --- | ---: |
| [PR and main CI](../.github/workflows/ci.yml) | Rust formatting, locked workspace tests and standard-library Python discovery against the built CLI | 2 min |
| [Native qualification](../.github/workflows/build.yml) | Locked tests and optimized builds on Linux, Windows and Apple Silicon, Linux CLI and loader checks, Cargo packaging and publish dry run, extracted examples and numerical comparison | 5 min |
| [Final archives](../release/README.md#preparing-a-release) | Re-extract each target, verify the original binary hashes, roles, permissions, capabilities and notes, then run both roles on their native host | 1 min |

Aim for **under ten minutes of automated release checks**. Measure parallel
jobs by elapsed workflow time. Inspect step timings when a stage repeatedly
exceeds its target. Separate queue delays, cold compilation and model
execution. Use the targets to guide investigation. Keep timing assertions
out of correctness tests and retain enough runner time for a cold build.

The [candidate harness](../tools/release_candidate.py) runs a three-year
hillslope and a connected one-year storm. Together they exercise daily
keys, pass transfer, reporting, sediment conservation and text versus
Parquet output. The [platform comparison](../tools/compare_candidates.py)
checks the four numerical datasets against Linux. Investigate any
difference before finalizing a candidate. Shared platform results alone
cannot establish the physical correctness of a model change.

## Decide what a change needs

| Change or claim | Additional evidence to select |
| --- | --- |
| Run-file, CLI, schema or publication behavior | A bounded success and failure case on the affected interface. Check the matching downstream reader separately when its contract changes. |
| Clock, breakpoint handling, subhourly erosion timing or diagnostic code | Run the [clock and harness checks](subhourly.md#maintain-and-verify-the-harness) explicitly. The five model replays build a separate patched model. |
| Physical equations, state updates or numerical thresholds | Check the affected quantity and budget independently. Replay the affected history from its initial state. Select a watershed, agricultural, drainage or Forest comparison that exposes the change. |
| Throughput, memory, ordering or long-history claims | Keep a small regression in CI. Use the [long batch procedure](work-packages/20261218_hillslope_batch_performance/methods.md) for the claims that need realistic duration, storage and worker counts. |
| Packaging or release metadata | Verify the exact changed artifacts. Requalify rebuilt executables. Recheck finalized bundles after a notes or sidecar change. |
| Launcher or production integration | Verify the [supervisor contract](run-files/v1/batch.md) and recovery in the intended environment before deployment. |

Keep full watershed and calibration studies, private decks and extensive
replay matrices out of routine CI. The [240-control campaign](work-packages/20261217_peakflow_suite/package.md)
requires a specific request. Where prior evidence still applies, cite the
tested revision and explain what stayed unchanged. Repeat the affected
study if its assumptions or inputs changed or a new claim depends on it.

## Review additions to the gate

1. Name the defect that could escape and the observable result that catches
   it. Check whether an existing test already covers that boundary.
2. Minimize the input while preserving the failure. For example, the
   [ordered writer regression](../src/continuous/parquet/batch/tests.rs)
   holds back one hill, fills six later buffers and compares the final
   bytes with direct output. It exercises the wait condition without a
   century of simulation.
3. Report the cost on the affected workflow. Reuse the built CLI through
   `WEPP_FOREST_TEST_BIN`. Keep optional [Python groups](python.md) and
   secondary model builds out of default discovery. Give expensive checks
   an explicit command and a work package with their selection criteria.
4. Record commands, revisions, inputs, units, expected results and skips.
   Distinguish unavailable external evidence from passing tests. Investigate
   unexpected failures against the parent before attributing them to the
   change. Resolve differences that affect a release claim or narrow the
   claim before publication.

Follow the [release checklist](release-checklist.md) for the release record,
report review and separate publication and deployment decisions.
