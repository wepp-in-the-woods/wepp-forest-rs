# Hillslope event tracking threshold

Compare exact source routing with 10 kg and 100 kg on the 1980–2025 archive. An event is one hill's five-class dry mass entering the channel on one date. Include equality. Filter only new source labels at entry. Keep physical routing, annual denominators, pollutants and previously tagged suspended and deposited mass intact. Record the effective threshold in annual report metadata. Old readers can continue reading the same fields. Zero recovers the original exact results. Verify physical artifact parity, delivered mass and individual hill-year errors against exact routing before considering a change to the exact-tracking default.

## Reproduce

Use the [native routing archive and input hashes](../20261219_watershed_sediment_outputs/methods.md). Build release with `cargo build --locked --release --bin wepp-forest-rs` on Forest. From the repository root set `pkg` to this package, `deck` to the archive TOML and `trial` to a fresh directory. The replay pins eight workers to four physical cores on each socket, with disjoint CPUs for all three runs. The comparisons share storage, caches and memory bandwidth. Use the zero-threshold run from the same campaign as the timing denominator.

    python3 "$pkg/replay.py" target/release/wepp-forest-rs "$deck" "$trial"
    rustc --edition 2024 -O -L dependency=target/release/deps \
      --extern wepp_forest_rs=$(ls target/release/deps/libwepp_forest_rs-*.rlib) \
      --extern wepp_forest_input_contract=$(ls target/release/deps/libwepp_forest_input_contract-*.rlib) \
      "$pkg/event_counts.rs" -o "$trial/event_counts"
    "$trial/event_counts" "$(dirname "$deck")/../output" > "$trial/events.csv"
    python "$pkg/readback.py" "$trial" "$previous_exact_run"

The input scan uses the production HBP decoder and sums each hill-day's five class masses. The validation checks byte identity for the physical outputs and terminal diagnostics and compares all annual rows with the prior exact implementation. Percentiles of relative errors refer only to rows with positive exact delivery. Small hills or small delivery years can have large relative errors even when the watershed-wide change is small.
