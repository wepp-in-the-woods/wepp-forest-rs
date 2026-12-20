# Make annual hillslope tracing opt-in

## Progress

- [x] Gate source tracking, daily attribution and annual publication on a default-false watershed run-file key.
- [x] Check omitted, false and true with exact and thresholded outputs. Keep daily channel reporting and pollutants independent.
- [x] Benchmark default routing against optimized main and the daily-writer-only control, including the 46-year archive.

## Decision log

A positive hillslope event cutoff saved only 2–8% on the archive and removed some low-delivery sources. Keep exact attribution available on request. Without it, omit the annual source file and preserve the physical daily channel file. Existing users of the annual file must select tracing explicitly.

## Surprises and discoveries

With tracing disabled, annual accumulation and transfer capture are skipped. On the archive the candidate still measured 0.62% slower than the daily-writer-only control by median elapsed time. The optimization pilots did not show consistent further improvement.

## Outcomes and retrospective

All three decks passed physical file and terminal parity in all CPU rotations. Explicit trace-on reproduced the original annual delivery report. See the [results](../../results.md) for elapsed, CPU and peak RSS.
