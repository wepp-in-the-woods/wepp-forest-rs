# Replaying validated annual ranges

**19 December 2026 · Stage 01c and early 02 · Forest, x86-64 Linux**

The [replay index](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/replay.rs)
keeps one 64-byte descriptor per hill-year and shares the particle
diameters across years. Build it only after the [annual scan](annual-scan.md)
succeeds. Keep the validated profile even if the first EVENT arrives late.
The validated directory already proves the records cover the payload in
order. Each snapshot envelope contains its length. Replay can therefore
walk the records without saving or reading the directory again.

Each descriptor binds its original byte range to a SHA-256 digest. Check
the supplied buffer before decoding. Use the original in-memory metadata.
This detects altered payloads, including a different valid same-length
legacy record. It cannot detect a metadata-only change elsewhere in a
file that is never read again. Keep launcher generation checks separate.
For direct files, the range spans the year's original daily payloads.

The [replay probe](sparse.rs) returned the [reference digest](annual-scan.md#archived-history)
and matched all [92 inventory rows](sparse.csv) across 29,235,480 hill-days
and 297,671 interval events. Tests also compare decoded records for direct,
daily, Forest source, interval and pollutant inputs and reject truncated
or changed bytes. The Rust workspace passed 606 tests with four ignored, and the Python
suite passed 44. The input-contract crate passed Clippy with warnings
denied. The stock watershed command still uses its scratch store.

## Memory and retry

In batch mode the [admission probe](admission.rs) keeps the entire
compressed batch and one decoded watershed year. Each hill-year also
costs 32 bytes for an independent reference hash in this experiment.
Once all hills are resident, the probe reconstructs daily rows, hourly
weights, event presence and interval arrays and compares their hashes
with those from validation. Every year must match its predicted allocation capacities.
Drop the decoded rows before starting the next year. Retain the entire
compressed allocation until the last year in the batch is consumed.

| Input | Years | Index including reference hashes, bytes | Peak single-year buffers, bytes | Limiting year | Estimated minimum MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic 1,000 | 3 | 416,000 | 67,895,125 | 3 | 512 |
| First 1,000 archive hills | 46 | 4,544,000 | 166,413,055 | 2017 | 512 |
| All 1,740 archive hills | 46 | 7,906,560 | 284,705,364 | 2017 | 512 |
| [Local 24,218](local-replay.md) | 10 | 26,349,184 | 3,554,772,983 | 2002 | 3,432 |
| Synthetic 50,000 | 3 | 20,800,000 | 3,394,756,250 | 3 | 3,274 |

The long 1,000-hill subset measures reader memory only. It does not
provide a separate connected routing network. The first three trials
verified every year at 512 MiB. The [extreme fixture](annual-scan.md#three-year-scale-decks)
exited with status 2 at 3,273 MiB before replay. At 3,274 MiB all three
years matched. The first two years used eight decoders. The third used
one and charged 3,432,333,466 bytes. Whole-process peak RSS reached
3,561,200 KiB in the initial trial and 3,620,692 KiB in the repeat with
the batch reader, before adding routing and reports.

The estimates include **16 MiB per active lane** for these inventoried
five-particle HBP 2.2 fixtures. The largest archived file, H1127, showed
7,814,657 bytes of serial heap peak under glibc libmemusage. Validation
uses eight lanes. The allowance covers this observation with margin.
It is provisional. The probe restricts input size to 4 MiB and checks
raw blocks against 2 MiB after inflation. A full-file read, temporary
directory, decompression and packing still need bounded, fallible
reservations before the reader can enforce a general limit. Do not
transfer these fixture restrictions or lane estimates to the CLI.

## Compressed read depth

The experiment coalesces consecutive blocks within each file. For each
batch, keep the longest run that can hold all its compressed bytes and
the largest decoded year in the run, including the index and eight worker
allowances. When a single year needs fewer workers to fit, use that year
alone. Depth one gives the control for this comparison.

| Pass MiB | Years per read | Replay opens | Peak RSS KiB | Validation s | First year ready s | Replay read phase s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512, depth one | 1 | 80,040 | 296,696 | 44.80 | 45.12 | 0.65 |
| 512 | 2–4 | 27,840 | 412,512 | 44.76 | 45.08 | 0.40 |
| 1,024 | 8–10 | 8,700 | 919,004 | 42.18 | 42.57 | 0.33 |
| 4,096 | 46 | 1,740 | 3,670,280 | 47.12 | 48.27 | 0.76 |

Validation opens 1,740 files and reads 4,394,280,791 bytes once. Every
replay reads another 3,538,277,825 bytes. Both phases inflate 80,040
blocks each. The 1,024 MiB setting cuts replay opens by 89% compared with
one year per read. Each row is one run with warm NFS caches under shared
development load. The read phase measures wall time for allocating and
filling the compressed buffers, including open, seek and close. It does
not measure NFS traffic. First-ready time includes validation, packing
and reference hashing. The trials are synchronous and exclude routing.

The largest reduction in opens did not give the shortest wait. Measure
cold NFS and overlap with routing before tuning the batch policy. With
warm files, the much larger cost is validating and then decoding again.
Keep the required validation. Measure retaining the first decoded year
when space permits before adding more concurrency.

## Keeping the current year available

The optional `rolling` trial reads one year per hill. Once the decoded
year is complete, release its compressed buffers. Keep the immutable
decoded rows through the next read and decode when the budget permits.
Compare their hashes only after the next year is resident, then release
them. Always verify the final year. This exercises the lifetimes needed
for asynchronous read-ahead with a synchronous driver.

For each transition, count the index once, both decoded years including
their headers, and the incoming compressed year. Use up to eight decoder
allowances from the remaining space. If even one cannot fit, finish
checking the previous year and free it before reading. A coalesced
multi-year read cannot release its backing allocation this way while
any of its slices are still in use.

The 1,000-hill fixture verified both transitions at 512 MiB. The original
three-year batch still matched its earlier capacity totals. At 4,096 MiB,
the 50,000-hill fixture held years one and two together. Keeping year two
through the wet final year would have needed 4,587,156,250 bytes even
before decoder workspace. The probe released it first, verified all three
years with eight decoders and peaked at 3,587,080 KiB RSS. See the
[ten-year comparison](local-replay.md#verified-replay) for a real deck.

## Reproduce

Use the fresh release dependencies from [the inventory build](package.md#reproduce-the-measurements)
and [generate both synthetic decks](annual-scan.md#reproduce) first.
A numeric last argument caps the number of compressed years per hill
read. It defaults to one. Use `rolling` instead to test two decoded years.
The named fixtures select the expected ID range, calendar and profile.
All commands are manual.

    bash "$pkg/probe.sh" "$deps" "$work/replay" replay
    bash "$pkg/probe.sh" "$deps" "$work/admit" admission
    input=/wc1/runs/ex/extensional-deepness/wepp/output
    "$work/replay" "$input" 8 1980 1980 > "$work/replay.csv"
    cmp "$work/replay.csv" "$pkg/sparse.csv"
    "$work/admit" "$input" archive-1000 512
    "$work/admit" "$input" 1740 512
    for budget in 512 1024 4096; do
        /usr/bin/time -v "$work/admit" "$input" 1740 "$budget" 46
    done
    "$work/admit" "$work/small/output" 1000 512
    status=0
    "$work/admit" "$work/large/output" 50000 3273 || status=$?
    test "$status" = 2
    /usr/bin/time -v "$work/admit" "$work/large/output" 50000 3274
    "$work/admit" "$work/small/output" 1000 512 rolling
    /usr/bin/time -v "$work/admit" "$work/large/output" 50000 4096 rolling
