# Watershed routing on extensional-deepness

The Forest dashboard attempt `509606a7-2cbd-49bd-98d1-c79cdf94a415`
ran watershed job `18401238-2ca2-4638-8c79-ab3578eea664` in 2,666.319 s.
It used 16 workers. The archive contains 1,740 hillslopes, 723 channels,
46 years and HBP 2.2. The 12,147,846 channel-days represent 1,749,289,824
600-second intervals. Positive-flow intervals perform two stateful sediment
exchanges over five particle classes.

## Progress

- [x] Create a worktree at main f5817d8. Profile the released 1.3.0 executable on the production input and output filesystem.
- [x] Reproduce the first year with the original inputs and the released hillslope binary. Compare terminal stocks and every routed product at each optimization.
- [x] Implement dependency-based reach scheduling, parallel calculation of hydraulic coefficients, borrowed timing data and caller-owned exchange rows.
- [ ] Check the 46-year output against the original generation. Evaluate the shorter-block pipeline, native SIMD, unsafe memory techniques and model alternatives.

## Reproduction

Run [pilot.py](pilot.py) with the original wepp directory, a new local
directory and the released executable. It copies the TOML controls, limits
them to 1980, links sidecars and rebuilds all 1,740 HBP files. Run from
the new runs directory. Choose a different existing, empty output
directory for each Parquet invocation.

    cargo build --release --locked
    /usr/bin/time -v -o TIME BINARY watershed pw0.run.toml OUTPUT --threads 16 >stdout 2>stderr
    diff -qr PARENT/interchange CANDIDATE/interchange
    cmp PARENT_STDERR CANDIDATE_STDERR

For the full replay run the same command from
`/wc1/runs/ex/extensional-deepness/wepp/runs`, using a fresh output on
`/wc1/benchmarks/`. Compare SHA-256 of every routed table to the
saved `routed` entries in the original generation and compare the manifest.
The run directory already has production results. Supply a private output
path. Local trial binaries, perf samples and time logs are under
`/workdir/extensional-routing-profile.jquSJU`; the full replay is under
`/wc1/benchmarks/extensional-routing.uFjCNZ/candidate`.

## Surprises and discoveries

The [December 14 routing benchmark](../20261214_watershed_scale/package.md)
used HBP 1.0 and predates interval sediment and persistent bed storage.
On the current deck, the first year of water balance, channel and soil
tables reproduces the archived 1980 rows field for field. Holding network,
weather and executable fixed, explicit daily sediment took 9.30 s and
delivered 2,561.54 tonnes at the outlet. The production interval model
took 55.95 s and delivered 231.52 tonnes. The daily and interval water
and soil tables matched. The change of sediment model dominates comparisons
to the old speed result.

The 723 reaches have 97 upstream depths, including 74 singleton depths.
The December 14 real network had 61 depths, including 25 singletons.
A 90-day instrumented release replay measured 81.48 s summed across reach
jobs and 10.13 s summed over each day's longest dependent path. The
resulting work/span ratio of about eight is an estimate for whole-reach
jobs. The original level loop used 14.27 s elapsed in those jobs. These
timers include host scheduling and omit ordered report writing.

A 12 s user-cycle sample of the full released run placed 15.1% in
`History::route`, 11.2% in pow, 11.1% in memmove, 8.1% in log1p and 6.7%
in the parabolic normal-depth solve. A separate stack sample placed
10.2 percentage points of 11.0% in memmove underneath interval sediment
history. The candidate sample placed 3.3% in memmove overall and 1.5
points under history. Samples describe CPU cycles, not shares of wall time.
The first 90 days contained 3,403,350 adjacent equal discharge pairs
among 9,305,010 comparisons. Exact reuse is possible without rounding
or interpolation.

## Decision log

Schedule a reach when its last tributary completes. A OnceLock publishes
the complete result to downstream readers. Forest weather, baseflow and
report scans retain their deck order. The calculations for fixed discharge
depend on reach geometry, particles and parameters. Compute those across
changes of discharge within the existing pool. Reuse them for adjacent
identical discharges and for both 300-second exchanges. Allocate, mix and
advance the bed and suspended stocks in the original order.

Share the immutable arrivals and timing arrays by day-scoped references.
Only scalar baseflow needs modification at admission. Fill a caller-owned
five-class exchange buffer and validate it by reference before committing
bed state. The daily reporting ledger carries a different set of fields.
The existing spill-window test now checks the identity of the borrowed
interval array.

## Outcomes and retrospective

One-year measurements on shared Forest, 16 workers unless specified.
Elapsed times and CPU ratios may move with host load. The incremental
trials measured complete native processes with local output. The first
released run averaged 5.78 cores; the candidate averaged 7.67.

| Implementation | Elapsed s | User + system s | Peak RSS KiB |
| --- | ---: | ---: | ---: |
| Released binary | 55.95 | 323.61 | 335552 |
| Dependency scheduling only | 50.07 | 309.23 | 376348 |
| Also reuse shear-dependent transport capacity in the second substep | 48.79 | 313.08 | 376076 |
| Also prepare coefficients for independent flow values in parallel | 39.35 | 287.87 | 384324 |
| Also fill the sediment exchange ledger by reference | 33.58 | 249.90 | 386192 |
| Also borrow the hillslope timing arrays | 34.01 | 260.95 | 385556 |

The combined candidate matched every first-year table, the manifest and
577,883 bytes of terminal diagnostics. Borrowing removes payload allocations
by construction. Its incremental wall-time benefit was below run-to-run
variation. The full replay and option comparisons are in progress.
