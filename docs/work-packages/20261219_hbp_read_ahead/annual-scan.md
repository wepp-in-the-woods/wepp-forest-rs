# Annual validation and independent scale decks

**19 December 2026 · Stage 01b · Forest, x86-64 Linux**

The [parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs)
now offers `scan_hbp_years`. It checks a raw block, validates its days and
drops the raw bytes before handing off the year's records. Keep all results
private until the scan succeeds. A later block error takes precedence over
an earlier day error. A dry first year may precede the first EVENT that
establishes the profile. The original day visitor continues to check every
block before the first callback.

The scan still takes one complete input file and builds its directory.
The [watershed caller](../../../src/pass_boundary.rs) still uses the day
visitor and the existing scratch store. The new path is exercised by the
tests and measurement programs. Neither probe implements the complete
[admission rule](../../requirements/hbp-read-ahead.md#admission-before-routing).

## Archived history

With eight workers, the [packing probe](sparse.rs) used the same 1,740 HBP
2.2 files on NFS and the same [sparse layout](feasibility.md) in each run.
Both paths checked all 92 rows in [the annual inventory](sparse.csv). The
reference uses the parser from `0048e1c` and packs the entire history in
one call. The annual path packs one year at a time. Both validate all 366
slots before excluding common-year padding from routing.

| Parser | Years held across hills | Peak RSS KiB |
| --- | --- | ---: |
| Reference | None | 582,984 |
| Annual | None | 45,860 |
| Annual | 2017 | 329,952 |
| Annual | 1996–1997 | 529,408 |

Peak RSS with the largest adjacent pair reached 517 MiB in this run and
508 MiB in an earlier development build. Use reservations to decide
overlap. RSS includes allocator effects and temporary comparison records.
It excludes the live routing network and report writers.

All four runs returned the same SHA-256 digest over packed data,
`3530cc8ee299f5f2dda18ebe2a9c50187eb46680de896adf7c5deb77be9a0e97`.
Each hill contributes its ID, daily records, hourly weights, event offsets
within the year, interval rows and area. The probe hashes the resulting
hill digests in ID order. Coverage was 29,235,480 hill-days and 297,671
events. The probe asserts the archive's hourly profile after scanning.

Hill 1127 had the largest file buffer (3,942,311 bytes) and the largest
annual block (1,260,542 raw bytes, 92 events in 1982). In a serial run
of that hill with no retained years, glibc `libmemusage` reported a peak
heap of 127,834,201 bytes for the reference and 7,814,657 bytes for the
annual scan. This is an observed working set for this input. It cannot
bound arbitrary files. The public directory alone uses 40 bytes per
entry, or 673,440 bytes per hill for 46 years. Keeping those directories
across 1,740 hills would consume over 1 GiB. Keep annual descriptors
instead and verify each reread against evidence from the original scan.

## Three-year scale decks

[The generator](scale.py) uses eight variants of Grand Lake climate and
the production HBP 2.2 writer. [The verifier](scale.rs) assigns copies of
the eight passes round-robin, changing the hill ID and recomputing the file
CRC. It verifies the resulting files from disk. These synthetic scenarios
exercise size, synchronization and a late peak. The eight weather zones
do not represent 50,000 independent hillslope histories.

Both networks have left and right hills on every reach and a top hill
on every headwater. The verifier checks all hill assignments, ordered
channel links, a single outlet, calendar slots, event dates and routed
class sums against daily volume times concentration. The latter comparison
allows 1e-6 relative error for rounded daily volume. The parser keeps
its own interval consistency checks. All eight zones differed in storm
dates, lateral totals and sediment totals. Every hill supplied runoff on
days 188 and 189 of year three and one additional day.

| Hills | Channels | Channel links | Peak year | Events | Compressed bytes | Compressed plus sparse bytes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 400 | 399 | 3 | 3,000 | 22,671,125 | 67,823,125 |
| 50,000 | 20,000 | 19,999 | 3 | 150,000 | 1,133,556,250 | 3,391,156,250 |

[All six measurements](scale.csv) include two years without surface events.
The smaller deck passes a 512 MiB storage screen. The larger deck needs
**at least 3,235 MiB** for year three before vector headers, metadata and
workspace. The screen rejects 1,024 MiB before routing. It validates in
batches without materializing the watershed year. A successful retry amount
requires full allocation accounting and a run at that limit.

The rebuilt CLI and the saved `3f19217` control both routed the smaller
deck with eight workers. All 14 Parquet files, the manifest and 327,678
bytes of terminal diagnostics matched byte for byte. The [control hashes](nominal.sha256)
include the timing table requested by this deck. This checks for regressions
in the existing caller. The 50,000-hill exercise covers input validation
and sizing only.

## Reproduce

Run from the Rust checkout. Keep the prior parser's dependency artifacts
separate. Source under `src` and `third_party` at `0048e1c` matches
`3f19217`. Use the current probe source with both dependency sets.

    set -euo pipefail
    pkg=docs/work-packages/20261219_hbp_read_ahead
    work=$(mktemp -d)
    mkdir "$work/control"
    git archive 0048e1c | tar -x -C "$work/control"
    (cd "$work/control" && cargo build --locked --release --bin wepp-forest-rs)
    cargo build --locked --release --bin wepp-forest-rs
    deps=target/release/deps
    bash "$pkg/probe.sh" "$work/control/$deps" "$work/eager" eager
    bash "$pkg/probe.sh" "$deps" "$work/annual" annual
    input=/wc1/runs/ex/extensional-deepness/wepp/output
    for trial in "eager 1980 1980" "annual 1980 1980" "annual 2017 2018" "annual 1996 1998"; do
        read -r mode first end <<< "$trial"
        out="$work/$mode-$first"
        /usr/bin/time -v -o "$out.time" "$work/$mode" "$input" 8 "$first" "$end" > "$out.csv" 2> "$out.log"
        cmp "$pkg/sparse.csv" "$out.csv"
        diff <(tail -1 "$work/eager-1980.log") <(tail -1 "$out.log")
    done
    for mode in eager annual; do
        LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libmemusage.so "$work/$mode" "$input" 1 1980 1980 1127
    done

Allow 5 GiB for the large deck alone. Use a fresh directory for generation.
Omit `--generate` to repeat the scan against the same files.

    bash "$pkg/probe.sh" "$deps" "$work/scale" scale
    python3 -B "$pkg/scale.py" "$work/small" 1000
    python3 -B "$pkg/scale.py" "$work/large" 50000
    "$work/scale" "$work/small" 512 --generate > "$work/small.csv"
    status=0
    "$work/scale" "$work/large" 1024 --generate > "$work/large.csv" || status=$?
    test "$status" = 2
    { cat "$work/small.csv"; tail -n +2 "$work/large.csv"; } | cmp "$pkg/scale.csv" -
    for mode in control rebuilt; do
        bin=target/release/wepp-forest-rs
        if test "$mode" = control; then bin="$work/control/$bin"; fi
        dest="$work/route-$mode"
        mkdir "$dest"
        "$bin" watershed "$work/small/runs/pw0.run.toml" "$dest" --threads 8 2> "$dest/terminal.err"
        (cd "$dest" && sha256sum -c -) < "$pkg/nominal.sha256"
    done

## Largest local watershed

The [local audit](local_case.py) read the completed Peridot and climate
artifacts for `unprofitable-hotdog` under `/wc1/runs/un` while soils were
still being prepared. It checked the TOPAZ and WEPP ID mapping, every hill
assignment, channel connections in both `structure.json` and `network.txt`,
and all recorded Strahler orders. The 24,218 hills feed 10,255 channels.
There are 5,169 headwaters, 10,254 links and one order-seven outlet
(TOPAZ 24). The longest path spans **403 reaches**. Keep this case for
scheduler qualification alongside the 15-reach maximum depth of the
balanced 20,000-channel fixture.

The 3,652 consecutive records in `climate/wepp.cli` cover 2001–2010, or
88,444,136 hill-days. The header advertises 100 years. Size from actual
records and confirm the requested range with the final watershed deck.
For the stage 01 interval layout, 366 daily rows per hill take 567,282,432
bytes (541.00 MiB). Each date with an event on every hill would add
167.77 MiB. These are conditional storage calculations. The 512 MiB
floor cannot hold even the base rows. At 1,024 MiB at most 483 MiB
remain for compressed input, events, descriptors and working space.
The full ten-year directory at 40 bytes per entry would take 3.30 GiB.

At inspection the output directory was empty and the saved executable was
`wepp_261210`. No live run settings were changed. Inventory a completed
HBP 2.2 generation separately. The inventory checks the expected profile,
hill IDs and contiguous years before printing any CSV rows. Check the
generation identity separately before qualification.

    run=/wc1/runs/un/unprofitable-hotdog
    uv run --locked --group analysis python -B "$pkg/local_case.py" "$run"
    # Build the inventory executable as shown in package.md.
    "$work/annual" "$run/wepp/output" 24218 2001 10 > "$work/local.csv"

## Verification

The full Rust workspace passed 604 tests with four ignored, and 44 Python
tests passed against the debug CLI. The input-contract crate passed Clippy
with warnings denied. Focused checks cover overlong and short inflation,
invalid directory ranges, dry-to-wet histories, common-year padding and
late raw CRC errors combined with earlier day or identity failures.
The 50,000-hill screen returned exit code 2 at 1,024 MiB after checking
all files. Peak RSS was 109,056 KiB during this inventory, which discards
validated records after counting them.
