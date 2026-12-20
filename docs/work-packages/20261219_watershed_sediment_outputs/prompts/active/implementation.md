# Execute default watershed sediment reporting

Users can map daily reach deposits and identify individual hillslope contributions at the outlet. Build the two Parquet outputs from the accepted watershed sediment solution and read back the generated rows before qualifying the default.

## Progress

- [x] Locate the archived 46-year project and 50,000-hillslope fixture and build the 1.3.1 routing control.
- [x] Wire the daily reach writer and both source attribution paths.
- [x] Verify per-source results, transfer and stock balances, and report schemas across routing modes.
- [ ] Measure the four build variants, verify large-run outputs, and record the default-on resource assessment.

## Execution

Run from the repository root. Use the [package](../../package.md) for the A–D comparisons and the [requirements](../../../../requirements/watershed-sediment-outputs.md) for keys, units, nulls and closure checks. Build with `cargo build --locked --release`. Start with `cargo test --locked --test parquet pollutant_confluence`, then run `cargo test --workspace --locked`. Compare a clean output directory from each invocation. Existing reported physical quantities and terminal stocks must agree. Compare source-specific fluxes with the configured tracer oracle and the total with the independent physical sediment budget.

## Surprises and discoveries

The optimized scheduler publishes eight sediment blocks per reach-day. The single-worker route completes the whole day before downstream routing. Both paths can use the same accepted split and source transfer. On the archived watershed, the first implementation revisited stocks nearly five billion times in four simulated years. The [profile and paired first-year trial](../../optimization.md) document the move to block processing.

## Decision log

Daily routing has no persistent mixed bed or suspension. Propagate per-class head and lateral passage factors backward from the terminal reach once per day. This computes the linear export contribution for all hills without maintaining a source vector in each daily reach. Account for the daily solver's separate FLOAT concentration and reported outlet mass conversions. R3 requires persistent source stocks through both updates. Merge the sorted source hydrographs once per 18-interval scheduler block, preserve interval timing inside the block and release each buffer at its last downstream consumer. This reduces repeated source lookup without dropping small stocks.

## Outcomes and retrospective

The confluence, year-boundary, ordinary daily, historical hourly and SRC3 checks pass. Large-run qualification in progress. Record the candidate and baseline timings with the generated output comparisons in this package.
