# Sparse annual HBP storage trial

**Stage 01a · 19 December 2026 · Rust control `267e1fd`**

The [follow-up trial](annual-scan.md) covers annual validation and independent decks.

The [review](review.md#sizing-cross-check) proposed moving event-only
fields out of daily rows. The [manual probe](sparse.rs) tested the layout
using all 1,740 HBP 2.2 files from `extensional-deepness`. It also recorded
the first 1,000 hill IDs as a nominal-size sample from the same watershed.
That sample measures storage only. It has no independent channel network.

## Record parity and capacity

The probe calls the current HBP parser and the private `pass_store::pack`
routine in hourly mode, before any scratch writes. It transposes each
hill's packed records into annual vectors. Each daily row retains the
LOSS totals, separately rounded lateral flow, timing kind and optional
event index. Only surface events carry the class masses, storm fields,
timing values, 24 hourly weights and 144 rows of water and five classes.

Reading the sparse vectors back reproduced every original daily record,
weight array, event position and interval array byte for byte. The test
covered 29,235,480 hill-days and 297,671 events. It tests representation
after packing. It leaves the streaming parser, end-to-end routing and
other HBP profiles for later checks.

| Scope | Largest year | Dense MiB | Sparse MiB | Saving | Largest adjacent sparse pair |
| --- | --- | ---: | ---: | ---: | ---: |
| First 1,000 hills | 2017 | 276.85 | 158.64 | 42.7% | 278.16 MiB |
| All 1,740 hills | 2017 | 477.26 | 271.40 | 43.1% | 463.89 MiB |

Both pairs cover 1996–1997. The [92 rows](sparse.csv) include original
compressed bytes in both totals. Dense bytes use current record sizes
(416 per date plus 6,912 per event). Sparse bytes use actual vector
capacities (64 per date plus 7,264 per event on Forest). The separate
72-byte vector headers per hill-year, metadata, decoder workspace and
allocator overhead are outside these totals. No admission threshold can
be inferred from the two columns alone.

## Working memory

Each trial runs the same full validation, packing and parity checks. The
retained years keep both compressed blocks and sparse rows live across
hills. With an empty range the probe drops each year after checking it.
Peak RSS includes the current parser's full histories, temporary dense
reference rows and the probe itself. Production channel and report state
are absent. These measurements cover storage and memory only.

| Parser workers | Retained years | Peak RSS KiB |
| ---: | --- | ---: |
| 8 | None | 577,564 |
| 8 | 2017 | 781,508 |
| 8 | 1996–1997 | 979,884 |
| 2 | 2017 | 411,768 |

At eight workers the probe exceeds 512 MiB even with no years held across
hills. Limit simultaneous validation work separately from routing workers.
Measure bounded single-block decoding before selecting how many years to
retain. Whole-process RSS and pass allocation limits are different measures.

At 50,000 hills the daily rows alone require 1,113.89 MiB for a 365-day
year with this layout. Two synchronized event days raise that lower bound
to 1,806.64 MiB before compressed input or workspace. The default cannot
admit this case. The qualified retry amount requires the actual deck and
a complete validation and routing memory measurement.

## Reproduce

Run from the Rust checkout containing the probe and the original packer.
The [build script](probe.sh) compiles a temporary copy of the two modules
to use their private interfaces. It leaves production sources unchanged.
Use a fresh release target to avoid ambiguous dependency filenames.

    set -euo pipefail
    pkg=docs/work-packages/20261219_hbp_read_ahead
    work=$(mktemp -d)
    cargo build --release --locked --target-dir "$work/target" --bin wepp-forest-rs
    bash "$pkg/probe.sh" "$work/target/release/deps" "$work/probe"
    input=/wc1/runs/ex/extensional-deepness/wepp/output
    for trial in "8 1980 1980" "8 2017 2018" "8 1996 1998" "2 2017 2018"; do
        read -r workers first end <<< "$trial"
        out="$work/$workers-$first-$end"
        /usr/bin/time -v -o "$out.time" "$work/probe" "$input" "$workers" "$first" "$end" > "$out.csv" 2> "$out.log"
        cmp "$pkg/sparse.csv" "$out.csv"
    done

The final year argument is exclusive. All four inventories must agree.
Compare the 1,740-hill event counts and compressed bytes by year with
[the independent inventory](annual.csv). RSS varies with allocator and
host conditions. Keep this archive-dependent test out of routine CI.
