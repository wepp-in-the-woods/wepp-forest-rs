# Make annual hillslope tracing opt-in

## Progress

- [ ] Gate source tracking, daily attribution and annual publication on a default-false watershed run-file key.
- [ ] Check omitted, false and true with exact and thresholded outputs. Keep daily channel reporting and pollutants independent.
- [ ] Benchmark default routing against optimized main and the daily-writer-only control, including the 46-year archive.

## Decision log

A positive hillslope event cutoff saved only 2–8% on the archive and removed some low-delivery sources. Keep exact attribution available on request. Without it, omit the annual source file and preserve the physical daily channel file. Existing users of the annual file must select tracing explicitly.

## Surprises and discoveries

Pending native verification.

## Outcomes and retrospective

Pending verification.
