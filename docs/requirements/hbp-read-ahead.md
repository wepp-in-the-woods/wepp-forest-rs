# Watershed HBP read-ahead without scratch files

**Optimization branch · 19 December 2026** · [Work package and sizing data](../work-packages/20261219_hbp_read_ahead/package.md)

A watershed run should read the original hillslope binary pass (HBP) files,
route the same water and sediment, and write the same reports without a
second on-disk copy of the passes. A larger memory allowance should buy
more consecutive years per read. The [pass store](../../src/pass_store.rs)
uses the routing pool at year boundaries. No dedicated reader thread is required.

## HBP 3.0 extension · 29 December 2026

The [recharge reader](hbp-recharge.md) uses the same annual planner when
`--pass-read-ahead` is present on `watershed` or `watershed-resume`.
The flag takes no value. HBP 2.x always uses the existing planner.
The memory target and read strategy are operational. Neither changes
a generation receipt, model setting or checkpoint identity.

- By default 3.0 charges the largest decoded year for admission. A decoder
  reads one later block into transient workspace and releases it on decode.
  Increasing the target alone does not enable caching.
- With read-ahead, reserve the largest decoded year in each batch plus the
  original compressed ranges retained for it. The validation pass already
  decoded year one, so its compressed length contributes zero. Start with
  the longest common prefix that fits. As further hills are validated,
  trim previously retained prefixes to the new common end. The final end
  is independent of worker count. Release all old buffers before refilling.
- Each subsequent batch requires one contiguous read per hill. The 3.0
  parser validates block adjacency. Decode only the current year and
  check it against its preflight SHA-256, including on cache hits.
  A failed load leaves the calendar unchanged. Retry the failed year
  with fresh bytes. The diagnostic `pass-boundary` command remains annual.

See [release checks and measured opens](../work-packages/20261228_groundwater/read_ahead/README.md).
The original 2.x design and common requirements follow.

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
longest consecutive run of adjacent complete years that fits with
one decoded year. Coalesce adjacent byte ranges within each file.
Keep all years when they fit. Otherwise release the previous batch and refill
at the next boundary. A year defines the read unit, independent of the number of
days kept decoded. Never recompress, spill, or build a persistent index.

**B. Decoded views.** Keep one year of routing fields. Inflate one hill-year at a time per active decoder, extract
its fields and release the raw snapshots. Count the complete decoded year
even when the consumer borrows only today's records. This avoids retaining
a decoder per hill or restarting an annual stream at each date.
Release the current views before decoding the next year.
Publish a date only when every required hill contribution is ready and
validated. The routing pool borrows immutable views. Reuse storage after
the last water, sediment, pollutant and reporting consumer releases it.
Keep slow flow and the source profile on dates without surface events.
Allocate the 144 water and five-class samples only for events that carry
them. Preserve the original order of conversions and sums, including the
different precision used for routing and LOSS reporting.

### Progress and failure

Use synchronous parallel reads and decoding across hills at a year
boundary, with one cursor per active reader. A single worker follows the
same path. Finish the parallel phase before routing a date or returning an
error. Report the lowest failing hill ID. Advance the batch and calendar
only after all required hills load successfully. A failed refill must leave
the next attempt able to reread the same years from fresh buffers.
The [4 GiB study](../work-packages/20261219_hbp_read_ahead/local-replay.md#four-gib-on-local-storage)
found little time in warm reads and higher RSS when keeping two decoded
years. Defer asynchronous overlap until routing measurements justify it.

Keep existing text-mode behavior. A late I/O failure can leave new partial text reports
in the fresh destination. Treat the run as failed and retry in a fresh
directory. Admission failures must precede all report creation.

## Memory contract

**Default 1,024 MiB (1 GiB) · Minimum 512 MiB.** Omitting the
watershed option `--pass-memory-mib N` must behave exactly like passing
`--pass-memory-mib 1024` on every platform. Accept one integer of at least
512. Reject smaller values, duplicates, invalid syntax and byte conversion
overflow before opening passes. One MiB is 1,048,576 bytes.

Allocate batches on demand. The larger default gives local runs,
including a future Windows bundle, room to read more years together.
Measure the effect on startup, elapsed time and memory in the
[qualification matrix](../work-packages/20261219_hbp_read_ahead/package.md#qualification-matrix).
Launchers should omit the flag unless the operator requests an override.
Keep scientific TOML and the environment free of alternative settings.

### Admission before routing

The operator selected a **nominal target** for the large retained buffers.
Use actual stored lengths and count daily rows and event payloads by year.
For a batch, add all stored bytes to the largest decoded year in the batch.
Count legacy direct payloads at their original length. Use checked arithmetic.
The minimum is the largest single-year estimate rounded up to MiB, with a
512 MiB floor. Reject smaller settings before creating reports. Name the
limiting year, configured value and estimated retry flag. Never silently
increase the target or spill pass data.

Keep the estimate independent of worker count. Exclude indexes, file and
decoder workspace, temporary parser records, allocator overhead and other
model memory. Validation can hold one complete file and directory per
worker. The target does not cap allocations or process RSS. Leave headroom
and measure peak RSS independently. Avoid per-allocation tracking, memory
tokens and separate decoder pools. The annual counts already provide a
simple workload-specific way to control the largest persistent buffers.

## Integrity and reproducibility

Preserve the [input parser](../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs)
as the authority for validation. Preserve complete pre-routing acceptance,
including file, directory, table, stored block, raw block and day checksums
where applicable, payload bounds, identities, calendar, common-year padding,
event profiles, class totals and panel consistency. Preserve deterministic
error selection by hill ID and retain the parser's within-file validation
order. Resolve source layout, panel consistency and routing mode over
complete histories, including hills whose first event occurs in a later year.

Validate counts and offsets against
available bytes before allocating. Bound expansion by the validated raw
length and check for short or excess output. Use fallible reservations for large batch buffers.
Perform these checks at the parser boundary, outside routing loops.

Keep validated metadata in memory or bind each refetched range to its
preflight identity. Compare the exact bytes buffered for use against
retained evidence for that hill, year and range, including directory slices
and legacy records. Never rely solely on checksums supplied by a reopened
file. Reject a changed range, truncation or detected replacement before
exposing its data. Preserve the launcher's separate generation checks.
For [indexed replay](../work-packages/20261219_hbp_read_ahead/admission.md),
keep the validated profile and particle metadata and bind each original
annual payload to its digest. Walk its contiguous records using embedded
snapshot lengths. This avoids retaining or refetching a daily directory.
Measure validation and routing reads separately, including repeated
decompression.

For identical inputs on the same build platform, memory budget, storage,
read-ahead depth and worker count must leave routed values, files, manifest
and terminal stock diagnostics byte-identical to the control. Compare
per-date inlet operands and per-class balances as well as final outputs.
Exercise dry-to-wet transitions, consecutive storms, leap years, year
boundaries, short final windows and errors discovered during read-ahead.
