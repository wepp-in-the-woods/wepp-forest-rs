# Watershed HBP read-ahead without scratch files

**Proposed · 19 December 2026** · [Work package and sizing data](../work-packages/20261219_hbp_read_ahead/package.md)

A watershed run should read the original hillslope binary pass (HBP) files,
route the same water and sediment, and write the same reports without a
second on-disk copy of the passes. A larger memory allowance should buy
more consecutive years per read. The current [pass store](../../src/pass_store.rs)
still writes temporary files. This document specifies its replacement.

## Workloads and boundaries

- Optimize first for watersheds with **1–1,000 hillslopes**. Include short
  runs where starting a reader thread may cost more than it saves.
- Keep the 1,740-hillslope, 723-channel, 46-year NFS replay as a comparison.
  Qualify the extreme case separately at **50,000 hillslopes and 20,000
  channels**, including multiple years and simultaneous storms.
- Support local input and output, and NFS input and output, including hosts
  with abundant RAM and slow storage. Require neither local writable space
  nor a cleanup service for pass handling. Preserve existing report staging,
  verification and publication. A failed run must leave inputs and previously
  published products intact.
- Keep the file format, producers, scientific settings, routing graph,
  interval calculations and report schemas unchanged. Preserve every accepted
  profile, including direct legacy payloads, both 2.1 layouts, interval 2.2
  and [2.3 pollutant panels](pollutants.md#pass-boundary).

## Two independent buffers

    Original HBP files on NFS or local storage
                  |
       Read consecutive annual blocks per hill
                  v
    A. Original compressed bytes in RAM
                  |
       Inflate, validate and extract routing fields
                  v
    B. Immutable views for current and upcoming dates
                  |
       Route in calendar order and write existing reports

**A. Compressed read-ahead.** The [writer](../../src/continuous/hbp.rs)
stores one zlib block of 366 slots per simulation year per hillslope in
HBP 2.x. Use validated offsets and actual stored lengths. Select the
longest consecutive run of complete watershed years that fits after
reserving working space. Coalesce adjacent byte ranges within each file.
Keep all years when they fit. Otherwise release consumed blocks and refill
ahead of demand. A year defines the read unit, independent of the number of
days kept decoded. Never recompress, spill, or build a persistent index.

**B. Decoded views.** Overlap decompression and extraction with routing.
Publish a date only when every required hill contribution is ready and
validated. The routing pool borrows immutable views. Reuse storage after
the last water, sediment, pollutant and reporting consumer releases it.
Keep slow flow and the source profile on dates without surface events.
Allocate the 144 water and five-class samples only for events that carry
them. Preserve the original order of conversions and sums, including the
different precision used for routing and LOSS reporting.

A slow reader may stall routing. A slow consumer must stop speculative
work before the budget is exhausted. Give the next required date priority
over later reads. Bound outstanding work, open files and CPU concurrency
independently of hill count. Respect the configured worker allocation for
CPU work and support progress with one worker. On failure or cancellation,
wake blocked producers and consumers, join workers and release reservations.

## Memory contract

**Default 1,024 MiB (1 GiB) · Minimum 512 MiB.** Omitting the proposed
watershed option `--pass-memory-mib N` must behave exactly like passing
`--pass-memory-mib 1024` on every platform. Accept one integer of at least
512. Reject smaller values, duplicates, invalid syntax and byte conversion
overflow before opening passes. One MiB is 1,048,576 bytes.

Allocate on demand up to the limit. The larger default gives local runs,
including a future Windows bundle, room to read more years together.
Measure the effect on startup, elapsed time and memory in the
[qualification matrix](../work-packages/20261219_hbp_read_ahead/package.md#qualification-matrix).
Launchers should omit the flag unless the operator requests an override.
Keep scientific TOML and the environment free of alternative settings.
Record effective budget and peak use in opt-in diagnostics.

Charge live allocation capacities to one per-process pass budget. Include
retained metadata and indices, queued and in-flight reads, compressed bytes,
decoder state and temporary payloads, decoded records and borrowed storage
awaiting reuse. Reserve before allocating and release only when reclaimable.
A logical year may span many allocations. Never rely on mean compression
or event frequency to bound them. Track whole-process peak RSS separately
because channel state, climate, report writers, stacks and allocator overhead
also consume memory.

### Admission before routing

For HBP 2.x, require room for **one complete compressed watershed year**
plus the working space needed to decode and route its dates. Check every
year during input validation, including a largest year late in the run.
Use validated block sizes and the required concurrent allocations for
each year. Account for peak validation memory separately. Use the greater
of the validation peak and the largest annual requirement, rounded up to
whole MiB with a floor of 512 MiB. Apply the same budget floor to legacy
inputs using their own record layout.

If the budget fits, use spare capacity for extra years and decoded dates.
If it falls short, stop before routing or creating reports. Identify the
configured and required pass MiB, the limiting year or validation stage,
and the flag to use on a machine with sufficient memory. Label a conservative
estimate as such. Allow a retry with a larger budget. Never silently
raise the limit or spill to disk.

A 50,000-hillslope run can legitimately require several GiB. Use the
input sizes to decide admission. Avoid a separate low-memory algorithm
that repeatedly inflates annual prefixes or stitches a year together from
subsets of hillslopes. Those paths add I/O and validation complexity to
support a machine that cannot hold the chosen read unit.

## Integrity and reproducibility

Preserve the [input parser](../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs)
as the authority for validation. Preserve complete pre-routing acceptance,
including file, directory, table, stored block, raw block and day checksums
where applicable, payload bounds, identities, calendar, common-year padding,
event profiles, class totals and panel consistency. Preserve deterministic
error selection in hill and date order. A small budget may require an
initial validation pass and later reads. Measure both. Bind later reads to
the validated bytes and reject replacement, mutation or truncation before
consuming changed data. Do not assume input immutability across opens.

For identical inputs on the same build platform, memory budget, storage,
read-ahead depth and worker count must leave routed values, files, manifest
and terminal stock diagnostics byte-identical to the control. Compare
per-date inlet operands and per-class balances as well as final outputs.
Exercise dry-to-wet transitions, consecutive storms, leap years, year
boundaries, short final windows and errors discovered during read-ahead.
