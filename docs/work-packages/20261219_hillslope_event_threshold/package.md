# Hillslope event tracking threshold

Compare exact source routing with 10 kg and 100 kg on the 1980–2025 archive. An event is one hill's five-class dry mass entering the channel on one date. Include equality. Filter only new source labels at entry. Keep physical routing, annual denominators, pollutants and previously tagged suspended and deposited mass intact. Record the effective threshold in annual report metadata. Old readers can continue reading the same fields. Zero recovers the original exact results. Verify physical artifact parity, delivered mass and individual hill-year errors against exact routing before considering a change to the exact-tracking default.

## Measured outcome

The exact run delivered 446,541,206.5 kg of attributed hillslope sediment over the 46 years. Event counts include the 75,921 hill-days with positive export. Local error counts use the 51,141 hill-years with positive exact delivery.

| Cutoff | Wall time | Wall reduction | CPU reduction | Events excluded | Input mass excluded | Outlet delivery omitted | Positive hill-years now zero |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 kg | 2,084.26 s | — | — | 0 | 0 | 0 | 0 |
| 10 kg | 2,041.20 s | 43.06 s (2.07%) | 2.11% | 12,362 (16.28%) | 29,426 kg (0.00295%) | 18,199 kg (0.00408%) | 3,055 (5.97%) |
| 100 kg | 1,918.59 s | 165.67 s (7.95%) | 8.18% | 25,223 (33.22%) | 584,641 kg (0.05861%) | 369,337 kg (0.08271%) | 9,377 (18.34%) |

For the 15,016 hill-years that delivered at least 100 kg under exact tracking, the 95th percentile underestimate was 0.73% at 10 kg and 17.85% at 100 kg. The largest absolute error in a single hill-year was 20.76 kg and 367.53 kg respectively. Peak process RSS was 1,335, 1,311 and 1,260 MiB for 0, 10 and 100 kg. A hill with any qualifying event can still seed long-lived downstream stocks. The fraction of events skipped therefore overstates the measured time savings.

Each threshold was timed once, concurrently on separate physical cores of the same shared Forest host. The 2% elapsed difference is small enough that a repeated timing could move it materially. The CPU differences are consistent with the elapsed results. The earlier 16-worker trials used a different CPU allocation. Results here compare like allocations within this campaign.

Full readback passed for 80,040 annual rows at each threshold. The zero-threshold annual values reproduced the prior exact build. All physical interchange files and terminal stock diagnostics matched it byte for byte at both positive thresholds. Both ratio denominators and the null rules matched exact tracking. [Raw timings](timings.csv) · [Hillslope event distribution](event-distribution.csv) · [Detailed delivery comparisons](readback.txt).

The native run-file default remains 0 kg pending user evaluation. The timed executable SHA-256 is `32c8345b115c315379112eeace7e13c59dc2b3dc63d947a2342dec9089d8dd25`. The final source shares the whole-event comparison between routing modes. The release and timing builds both passed the independent carryover check below.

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

## Verification

The connected hourly test compares pollutant and daily sediment files before and after a cutoff above all source events. The daily and runoff tests retain their original physical channel rows and LOSS denominators while every reported hillslope delivery falls to zero at that cutoff. The five-class test preserves equality at 10 kg. Negative, infinite and NaN settings fail run-file validation.

The [controlled two-year storm](../20261219_watershed_sediment_outputs/rollover.py) at each of 0, 10 and 100 kg exported 13,666.322995 kg in year one and zero new kg in year two. All three runs retained 0.0045111793 kg of outlet delivery in year two. The cutoff applies once, to the entering event. The final release and timing build agreed on both years in all three cases.
