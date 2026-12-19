# Stream watershed passes within an explicit memory budget

## Purpose and scope

Run watersheds from the original hillslope binary pass (HBP) files on
local disk or NFS, with no temporary pass files. A larger allowance should
let the reader retain several years of original compressed data and overlap
future reads with today's routing. All admitted budgets must
produce identical scientific output. Remain on
`investigate/extensional-routing` in the Rust repository.

This is the active execution plan for the [work package](../../package.md).
The [reader specification](../../../../requirements/hbp-read-ahead.md)
defines the contract. The scaffold ends at stage 00. Completion requires
the rebuilt production executable and generated-output evidence in stage 04.

## Progress

- [x] 2026-12-19 — 00. Document the contract and verify all 46 years of the manual inventory against the archive.
- [ ] 01. Size one full compressed year plus working space and test admission.
- [ ] 02. Build and test a bounded reader using the existing input contract.
- [ ] 03. Connect the reader to watershed routing and expose the operational budget.
- [ ] 04. Qualify generated products, memory use and storage performance.

## Surprises and discoveries

The 2.x annual compression boundary is per hillslope. A year of all hills
can exceed available RAM even before decoding. The day directory itself
scales with hills times years. In a wet extreme case, two dates of interval
arrays alone require about 659 MiB. Idle prefetch capacity must be available
to the current date. The old 50,000-hill test used daily passes.

## Decision log

On 19 December 2026 the operator selected original compressed annual blocks
with variable look-ahead and a second buffer for asynchronous extraction.
Local cache management and temporary NFS traffic ruled out a second disk
representation. Keep the original reader's acceptance criteria and routing
arithmetic.

On 19 December 2026 the operator set 512 MiB as the minimum pass budget.
Reject workloads that cannot fit one complete compressed year and working
space. This avoids a separate sub-year reader for undersized machines.
The operator subsequently chose 1,024 MiB as the default to allow more
read-ahead on desktop systems, including a future Windows bundle. Measure
the performance impact separately from verifying the default.

## Context and interfaces

Start at repository root. Check `git status -sb` and read `AGENTS.md`.
Use commit `3f19217` as the control. The [control study](../../../20261219_extensional_routing/package.md)
identifies the original deck, native outputs and worker counts. Inspect
the pinned openWEPP parser under
`third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/`
before extending it. The 2.x writer in `src/continuous/hbp.rs` emits a
directory, annual zlib blocks and checksums. The current `Network::shard`
in `src/pass_boundary.rs` reads a complete file into memory. The parser
materializes the raw blocks. `PassStore::open` in `src/pass_store.rs`
packs validated days and spills records, hourly weights and event arrays.
`src/channel.rs` calls `start_day` before routing and reporting. Preserve
the lifetime of `HillView` in `src/pass_day.rs` through the last daily reader.

## Plan of work

### 01. Size the reader and check admission

Reproduce the [annual inventory](../../package.md#reproduce-the-measurements).
Measure peak decoded bytes per day, metadata, retained decoder state and
transient input allocations separately. Start from `tools/watershed_scale.py`
for topology. Generate a valid 1,000-hill multi-year interval deck, then
a connected 50,000-hill, 20,000-channel deck. Vary storm timing, lateral
flow, particle loads and channel depths. Include two consecutive dates
when all hills supply runoff. Verify the generator's calendar, receiving
slots and daily class totals independently before timing the reader.

Compute the maximum simultaneous demand across validation and routing
using the [admission rule](../../../../requirements/hbp-read-ahead.md#admission-before-routing).
Test a deck where the largest year comes last. For a requirement above
512 MiB, verify rejection one MiB below it before any date or report,
then success at the stated requirement. Run the 50,000-hill case on a
suitably provisioned host. Record the required pass allowance and actual
peak RSS. Compare one year resident, several years and the whole history
where practical. Count opens, bytes read, decompression time, NFS waits
and time to first usable day.

### 02. Implement the reader in isolation

Extend the shared parser to validate bounded ranges with checked offsets
and lengths. Retain one authority for version, producer, checksum, calendar
and payload validation. Compare accepted records and rejected inputs with
the existing parser, including the same first failure when multiple hills
are damaged. Keep enough evidence from validation to detect changed bytes
on reread. Include legacy direct records and the two distinct 2.1 profiles.

Give the pass store one byte allowance and a bounded set of input handles.
Reserve space for the next complete date, then schedule consecutive original
blocks as space permits. A pending read or decode owns its reservation until
its allocation is released. Transfer ready dates in calendar order and lend
their data until the report loop finishes. Use the existing Rust libraries
and worker allocation. Prove progress with one worker, out-of-order task
completion, slow storage and a full queue during cancellation. Instrument
peak reservations, read ranges and outstanding views in the manual probe.

### 03. Wire the production watershed command

Parse the operational budget beside `--threads` in `src/main.rs`. Test
omission versus explicit 1,024 MiB, 511/512/513 MiB, invalid or duplicate
values, overflow, inherited environment and unsupported commands. Pass the
budget into the reader at `PassStore::open`. Keep the day boundary and
the channel scheduler unchanged. Remove production pass scratch once the
new path is exercised. Update CLI help, current callers, migration notes
and `docs/user-guide.md` together. Check existing invocations without
the new flag. Keep optional timing output separate from stock diagnostics.

### 04. Validate and decide

Run the [matrix](../../package.md#qualification-matrix) manually. Use a
fresh release build for each revision. Keep deck, output filesystem,
worker count and report options matched within a pair. Alternate control
and candidate order for repeated nominal runs. Include at least one
independent real watershed. Record cache conditions, median and range.
Measure cold startup, steady routing, time blocked on data, total CPU,
peak pass allocation, peak RSS and available container headroom. Inspect
file activity for temporary writes, including anonymous files. Separate
logical read volumes from NFS counters. Keep long runs out of routine CI.

## Concrete steps and acceptance

From the repository root, build and retain a control executable before
editing the reader. Use the control revision for this first build. Choose
a fresh writable output parent on the filesystem under test.

    cargo build --release --locked --bin wepp-forest-rs
    work=$(mktemp -d)
    cp target/release/wepp-forest-rs "$work/control"

After integration run the following from the same checkout.

    cargo fmt --all -- --check
    cargo test --workspace --locked
    WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" uv run --locked python -B -m unittest discover -s tools
    cargo build --release --locked --bin wepp-forest-rs
    candidate="$PWD/target/release/wepp-forest-rs"
    hashes="$PWD/docs/work-packages/20261219_extensional_routing/full-archive.sha256"

For the Forest replay, use the original read-only inputs and new private
destinations. After stage 03 omit the flag for the default run. If preflight reports a
larger requirement, retain the rejection and repeat in a fresh destination
with the indicated pass budget for the output comparison.

    out=$(mktemp -d /wc1/benchmarks/hbp-read-ahead.XXXXXXXX)
    cd /wc1/runs/ex/extensional-deepness/wepp/runs
    /usr/bin/time -v -o "$out/control.time" "$work/control" watershed pw0.run.toml "$out/control" --threads 16 2>"$out/control.err"
    /usr/bin/time -v -o "$out/test.time" "$candidate" watershed pw0.run.toml "$out/test" --threads 16 2>"$out/test.err"
    diff -qr "$out/control/interchange" "$out/test/interchange"
    cmp "$out/control.err" "$out/test.err"
    (cd "$out/test/interchange" && sha256sum -c "$hashes")

Both admitted runs must exit successfully, both comparisons must be silent,
and all 13 Parquet files and the manifest must pass. Compare inlet operands
bitwise and inspect source and class balances, remaining substrate and
storm carryover on focused cases. Repeat with one and multiple workers
and with budgets spanning each read strategy. Check for unchanged text
reports and pollutant outputs on applicable decks. Require no pass scratch,
no exceeded budget, and explicit failure before publication for invalid
input. Repeat with explicit `--pass-memory-mib 1024` and compare with
omission. Benchmark against `--pass-memory-mib 512` on admitted decks,
including native Windows on local storage.
Record any regression or unsupported configuration in the tracker.

## Idempotence and recovery

Keep original passes read-only. Use a new output parent on retry. On a
failure retain the input identity, first hill and date, competing values,
budget and diagnostic. Cancel pending work and confirm workers and file
handles are released. Revert the reader change on the task branch if its
contract fails. The saved control remains available for comparison.

## Outcomes and retrospective

The sizing study establishes the block granularity and storm risk.
Deck-specific requirements, whole-process memory at scale and
runtime benefits remain open. Keep this plan and the [tracker](../../tracker.md)
current as measurements arrive.

Initial plan, 19 December 2026. Created to distinguish a measured design
from an integrated reader and to carry the constrained-memory case through
qualification.

Revision, 19 December 2026. Set the 512 MiB floor and replace sub-year
streaming experiments with early rejection and larger-budget retry tests.

Revision, 19 December 2026. Set the default to 1,024 MiB and add a native
Windows comparison for the planned bootstrap integration.
