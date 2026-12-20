# Read watershed passes with a nominal memory target

## Purpose and scope

Run watersheds from the original hillslope binary pass (HBP) files on
local disk or NFS, with no temporary pass files. A larger allowance should
let the reader retain several years of original compressed data per read.
Decode one year at a time on the routing pool. All admitted budgets must
produce identical scientific output. Remain on
`investigate/extensional-routing` in the Rust repository.

This is the active execution plan for the [work package](../../package.md).
The [reader specification](../../../../requirements/hbp-read-ahead.md)
defines the contract. Completion requires
the rebuilt production executable and generated-output evidence in stage 04.

## Progress

- [x] 2026-12-19 — 00. Document the contract and verify all 46 years of the manual inventory against the archive.
- [x] 2026-12-19 — Review 00. Record decisions for [R1–R10](../../review.md) in the contract and qualification plan. Runtime evidence remains pending.
- [x] 2026-12-19 — 01a. [Verify sparse record parity and capacity](../../feasibility.md) across the real 46-year history.
- [x] 2026-12-19 — 01b. [Measure one-block validation](../../annual-scan.md), verify the three-year decks and reject the extreme case on its storage lower bound.
- [x] 2026-12-19 — 01c. [Measure retained metadata, compressed batches and retry](../../admission.md) on inventoried fixtures including a 46-year 1,000-hill subset.
- [x] 2026-12-19 — [Local sizing](../../local-replay.md). Generate a private ten-year 2.2 set, check the prepared structure and validate all 24,218 hills.
- [x] 2026-12-19 — 01d. Use the nominal annual estimate. Verify pre-routing refusal on both large decks.
- [x] 2026-12-19 — 02a. Verify reread ranges against the original scan and compare decoded records and the packed archive.
- [x] 2026-12-19 — 02b. [Test 4 GiB batches](../../local-replay.md#four-gib-on-local-storage) and [decoded year lifetimes](../../admission.md#keeping-the-current-year-available) with a synchronous probe.
- [x] 2026-12-19 — 02. Read original batches through the verified replay index. Check single-worker progress and changed bytes.
- [x] 2026-12-19 — 03. Replace scratch in the watershed CLI and document the pass option. Verify 512, default and explicit 1,024 MiB on the connected 1,000-hill deck.
- [x] 2026-12-19 — 04a. Verify exact 46-year NFS archive and stderr hashes in 498.49 s. Replay all local years at 4 GiB and the 50,000-hill case at the suggested minimum.
- [x] 2026-12-19 — 04b. Exercise an actual two-year batch followed by a failed refill. Restore the passes and verify retry at one and 16 workers.
- [x] 2026-12-19 — 04c. [Compare complete reports](../../routed-trials.md) for the 46-year nominal network and both large decks. Check Parquet and text after late I/O failure.
- [x] 2026-12-19 — 04d. Run the independent 30-year Mallorca deck in alternating order on local storage and NFS. Repeat with separate cores.
- [x] 2026-12-19 — 04e. [Compare native Windows](../../windows.md) on local NTFS. Record nominal timings, process memory, report parity and the operator's timing decision.
- [x] 2026-12-19 — 04f. [Compare native macOS](../../macos.md) with Windows on the same three-year inputs and verify the refill boundary.
- [ ] 04g. Qualify cold storage, constrained local hosts and a representative openWEPP worker. Measure total process and container headroom before rollout.
- [x] 2026-12-20 UTC — 05. [Qualify 1.3.1 on hosted runners](../../tracker.md#release-131), verify the final bundles and record the release artifacts.

## Surprises and discoveries

On Apple Silicon the 1,000-hill default took 7.837 s against 25.899 s on
Windows. The control showed a similar difference between hosts. The Mac
and Windows controls already differ in low-order sediment values and one
time of concentration.

On Windows the default reached report staging about 0.9 s sooner and
finished 1.175 s later by median on 1,000 hills. Both budgets retained
all three compressed years. The old Windows control already differs from
Linux in low-order sediment values. Compare each candidate to a native
control. Use a shared read handle to inspect the staged file size because
NTFS directory listings sometimes reported zero during writes.

Both large cases completed at 4 GiB, but process RSS exceeded that
target. The ten-year case peaked at 4.95 GiB. In the 30-year Mallorca
trials, shared cores made local control times vary by more than a factor
of two. Separate cores narrowed the range to 17.27–18.47 seconds.
The long 1,000-hill case took 695.03 s against 595.38 s for the control
under varying CPU contention. A repeat on disjoint six-core sets took
419.33 s against 456.72 s. Both comparisons matched every output.

A failed refill at the third year advanced the batch range even though
the date cursor stayed at year two. In a same-process retry, a hill could
then reserve additional capacity on an already filled buffer. The CLI
exits on failure. The regression exercises the reader directly.

With the integrated reader the 2002 peak on 24,218 hills still costs
more than the synthetic peak on 50,000 hills. The two retry estimates
are now 3,394 and 3,238 MiB. Indexes and decoder workspace no longer
enter the estimate. Measure their effect through process RSS.

The warm archive required 80,040 replay opens at depth one and 8,700
when reading up to ten years together at 1,024 MiB. Reading all 46 years
at once reduced opens further, but the measured read phase took longer.
Validation dominated startup.

At 4 GiB the real deck allowed eight decoders each year in batch mode.
Holding 2002 through the 2003 decode left room for only three decoders
and process RSS exceeded the pass allowance. The 50,000-hill fixture
needed to release its second year before decoding the third.

The 24,218-hill local network has a 403-reach longest path. The balanced
20,000-channel fixture spans only 15. Include both shapes. During the
local audit the CLIGEN header overstated the length of the actual series.
The prepared ten-year deck matched the observations. The 2002 peak required
more pass memory than the larger synthetic network because of event count
and compressed size. Use both cases for qualification.

The 2.x annual compression boundary is per hillslope. A year of all hills
can exceed available RAM even before decoding. The day directory itself
scales with hills times years. In a wet extreme case, two dates of interval
arrays alone require about 659 MiB. Idle prefetch capacity must be available
to the current date. The old 50,000-hill test used daily passes.

## Decision log

On 19 December use the Forest replays as the operator-approved production
proxy for the GitHub release. Keep the platform-specific sizing work in
04g separate from publication. Qualify the paired builds on hosted CI.

On 19 December compare macOS with the saved Windows timings using
identical inputs and eight workers. Compare artifacts against each
platform's native control. Temporarily rename one private pass on macOS
to test a missing reread because a Windows exclusive lock has different
semantics.

On 19 December the operator accepted the 4.8% median Windows slowdown
on the nominal fixture under the [timing rule](../../review.md#decisions-for-qualification).
Keep the default, record the memory reduction and defer additional
profiling. The decision covers this comparison only.

Retain synchronous batches and one decoded year after the [connected
trials](../../routed-trials.md). Exact outputs and the absence of a
repeatable Mallorca regression support continuing platform qualification.
Keep scheduling experiments and RQ policy outside this change.

On 19 December 2026 defer updating the batch until the parallel load
succeeds. Use the routing pool's ordered first error search to avoid
allocating one result per hill at every rollover. A later failure must
never hide a lower failing hill ID. Keep retries explicit at the CLI.

On 19 December the operator simplified `--pass-memory-mib` to a nominal
target. The revised [admission rule](../../../../requirements/hbp-read-ahead.md#admission-before-routing)
supersedes hard accounting and the experimental per-worker allowance.
Use the existing pool and one decoded year. Defer overlap, queues and
cancellation machinery until measured routing stalls justify them.
Keep complete validation and the single-year rejection.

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

On 19 December 2026 the operator requested a 4 GiB trial on the
24,218-hill deck. Keep the 1,024 MiB default. Compare coalesced reads
with keeping the decoded current year available during the next decode.
Measure the latter with separate annual reads so that consumed compressed
bytes can be released independently.

Review of `ade1153` identified the cost of keeping one live inflater per
hill and the risk of optional work starving the next mandatory read.
Measure a compact routing year first. Preserve the one-year admission rule
and use spare capacity for overlap. Keep text output semantics unchanged.
The native CLI can offer an explicit larger retry once integrated.
Operator selection in WEPPpy is a separate integration decision.

On 19 December 2026 the operator accepted the review recommendations.
Use the sparse annual trial, full validation and verified rereads, a 512 MiB
floor and a 1,024 MiB default. Defer the RQ ceiling until total container
headroom is measured.

The annual scan stages records privately. This preserves error precedence
without retaining every raw block. Keep the original day visitor for
callers that require all block CRCs to pass before any callback.

Retain the validated event profile and particle diameters. Digest each
original annual payload. Since validated day slices are contiguous and
snapshot lengths are embedded, replay needs no directory reads. Keep the
16 MiB worker estimate confined to the manual study.

## Context and interfaces

Start at repository root. Check `git status -sb` and read `AGENTS.md`.
Use commit `3f19217` as the control. The [control study](../../../20261219_extensional_routing/package.md)
identifies the original deck, native outputs and worker counts. Inspect
the pinned openWEPP parser under
`third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/`
before extending it. The 2.x writer in `src/continuous/hbp.rs` emits a
directory, annual zlib blocks and checksums. `Network::index` in
`src/pass_boundary.rs` validates one full input per worker and returns an
annual index. `PassStore::open` in `src/pass_store.rs` checks the calendar,
resolves timing and estimates the largest year before report creation.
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
The existing generator forces one daily year and two hills per reach.
Use the production 2.2 writer with varied multi-year forcing. For a balanced
20,000-reach binary tree, place left and right hills on every reach and
a top hill on each of the 10,000 headwaters. Check exactly 50,000 distinct
hill assignments, 19,999 channel links and one outlet. Include a 46-year
1,000-hill case to expose retained metadata costs.

Estimate the largest stored and decoded year
using the [admission rule](../../../../requirements/hbp-read-ahead.md#admission-before-routing).
Test a deck where the largest year comes last. For a requirement above
512 MiB, verify rejection one MiB below it before any date or report,
then success at the stated requirement. Run the 50,000-hill case on a
suitably provisioned host. Record the required pass allowance and actual
peak RSS. Use [the sizing cross-check](../../review.md#sizing-cross-check)
to compare current row sizes and a sparse annual representation with
measured allocations. Store only annual descriptors across the history.
Measure one year resident, several years and the whole history where
practical. Count opens, bytes read, decompressed blocks, NFS waits and
time to first usable day. Split validation from routing and count rereads.

### 02. Implement the reader in isolation

Extend the shared parser to process bounded ranges. Check offsets, counts,
remaining bytes and reservations before allocating. Cap inflation at the
declared raw length and detect overrun without retaining excess bytes.
Exercise impossible counts, short output, excess output and truncation.
Keep the existing version, producer, checksum, calendar and payload rules.
Test a bad early day paired with a bad later block in one hill, and two
bad hills at 1 and 16 workers. Preserve the existing first error.

Retain validated offsets, lengths and evidence for bytes needed again.
Use the existing `sha2` dependency over each original annual range.
The replay index avoids refetching the day directory. Include any refetched
metadata and legacy records. Verify the buffer that will actually be used.
Swap in another valid pass between reads and test a changed directory,
truncation and a same-size replacement. Confirm rejection before use.

Compare legacy, paired hourly and Forest SRC3 profiles, first event in year
two, dry baseflow, mixed modes, common-year slot 366, leap years, pollutant
panels and the retired 2.3 prototype against the current reader. Compare
the actual inlet bits. Preserve separate f32 conversions before lateral and
tile addition, f64 LOSS addition, class sums from intervals, concentration
times runoff for LOSS and explicit runoff redistribution. Preserve hourly
source checks even when interval data takes precedence.

Read adjacent years per hill within the nominal target. Use one file
cursor per reader. Extract each hill-year once per routing pass, release
raw snapshots and lend immutable dates through reporting. Release all
decoded data before the next year. Test one worker, a wet rollover at
exact fit and clean handle release on retry. Join workers before returning
an error or publishing output. Inject a late read error in text mode and
retry in a new destination. Include a Windows handle check.

### 03. Wire the production watershed command

Parse the operational budget beside `--threads` in `src/main.rs`. Test
omission versus explicit 1,024 MiB, 511/512/513 MiB, invalid or duplicate
values, overflow, inherited environment and unsupported commands. Pass the
budget into the reader at `PassStore::open`. Keep the day boundary and
the channel scheduler unchanged. Remove production pass scratch once the
new path is exercised. Update CLI help, current callers, migration notes
and `docs/user-guide.md` together. Check existing invocations without
the new flag and with both flag orders. Keep optional timing output separate
from stock diagnostics. Put the rejection and budget guidance at the end
of stderr. Exercise fresh destinations and a destination with existing hill
products. Preserve all previously published files on failed admission.
Follow the [launcher handoff](../../package.md#launcher-handoff) separately.

### 04. Validate and decide

Run the [matrix](../../package.md#qualification-matrix) manually. Use a
fresh release build for each revision. Keep deck, output filesystem,
worker count and report options matched within a pair. Alternate control
and candidate order for at least three pairs of nominal runs on each
target storage class. Include validation and publication. Compare paired
differences, medians and ranges. Repeat noisy trials. Hold rollout for
review if nominal runs repeatedly slow down beyond control variation.
Include an independent real watershed and record cache conditions.
Measure cold startup, steady routing, time blocked on data, total CPU,
peak pass allocation, peak RSS and available container headroom. Inspect
file activity for temporary writes, including anonymous files. Separate
logical read volumes from NFS counters. Keep long runs out of routine CI.

## Concrete steps and acceptance

From the repository root, build the control from a pinned source archive.
Keep the optimization branch checked out. Run these commands in Bash on
Forest and retain the same shell for the candidate.

    set -euo pipefail
    work=$(mktemp -d)
    ref=3f1921734ce6b0729f9390a59ecd76edda76bd28
    mkdir "$work/source"
    git archive "$ref" | tar -x -C "$work/source"
    cargo build --manifest-path "$work/source/Cargo.toml" --target-dir "$work/base" --release --locked --bin wepp-forest-rs
    control="$work/base/release/wepp-forest-rs"

After integration build the candidate from a clean checkout. Record both
revisions and executable hashes. Keep build and replay logs outside the
source tree.

    cargo fmt --all -- --check
    cargo test --workspace --locked
    WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" uv run --locked python -B -m unittest discover -s tools
    cargo build --release --locked --bin wepp-forest-rs
    candidate="$PWD/target/release/wepp-forest-rs"
    git rev-parse "$ref" HEAD > "$work/revisions"
    sha256sum "$control" "$candidate" > "$work/binaries.sha256"
    hashes="$PWD/docs/work-packages/20261219_extensional_routing/full-archive.sha256"

For the Forest replay, use the original read-only inputs and new private
destinations. After stage 03 omit the flag for the default run. If preflight reports a
larger requirement, retain the rejection and repeat in a fresh destination
with the indicated pass budget for the output comparison. Run the replay
in a subshell so an expected admission failure leaves the parent shell intact.

    out=$(mktemp -d /wc1/benchmarks/hbp-read-ahead.XXXXXXXX)
    cd /wc1/runs/ex/extensional-deepness/wepp/runs
    /usr/bin/time -v -o "$out/control.time" "$control" watershed pw0.run.toml "$out/control" --threads 16 2>"$out/control.err"
    /usr/bin/time -v -o "$out/test.time" "$candidate" watershed pw0.run.toml "$out/test" --threads 16 2>"$out/test.err"
    diff -qr "$out/control/interchange" "$out/test/interchange"
    cmp "$out/control.err" "$out/test.err"
    test "$(wc -c < "$out/test.err")" -eq 716694
    echo "33932fc41c09ef6284247dc33c8b8a8c27088a88c993bcb66f5cbb2d25938781  $out/test.err" | sha256sum -c -
    (cd "$out/test/interchange" && sha256sum -c "$hashes")

Both admitted runs must exit successfully, both comparisons must be silent,
and all 13 Parquet files and the manifest must pass. Compare inlet operands
bitwise and inspect source and class balances, remaining substrate and
storm carryover on focused cases. Repeat with one and multiple workers
and with budgets spanning each read strategy. Check for unchanged text
reports and pollutant outputs on applicable decks. Require no pass scratch,
batches within the nominal target and explicit failure before publication for invalid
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

The [261220 pair](../../tracker.md#release-131) passed native build and
final archive checks. The Linux binary matched the published 1.3.0 pair
on the three-year nominal watershed. Keep the dated performance studies
tied to their actual revisions.

The [macOS trial](../../macos.md) passed all 208 artifact checks and
the 5,000-hill failure and retry. The nominal reader used 212 MiB
median peak RSS against 542 MiB for the Mac control and took 2.4%
longer by median. Each successful wide trial took about 39 s. Leave
the single wide series separate from nominal performance acceptance.

The [Windows series](../../windows.md) matched the native control in all
ten nominal runs. Median peak working set fell from 493.8 to 171.8 MiB.
The 5,000-hill case separates the two budgets. A sharing violation after
two years at 512 MiB identified hill 1 and year 3 without publishing any
reports. The unlocked retry and locked 1,024 MiB run matched all control
artifacts. Both took longer than the control in a single series. Larger
Windows workloads need separate paired trials for performance claims.

The [connected trials](../../routed-trials.md) matched the control at
each tested size, including 37,451,260 channel-days in the private
ten-year case and 21,900,000 in the synthetic extreme case. Both kinds
of late output failure identified the same hill and year. The original
control used less RAM on the two largest cases and required disk scratch.

The new rollover test reproduced the premature advance at `c2b01ad`.
With the fix, it consumes year two from RAM despite a truncated file,
reports both bad hills in order as each is repaired, then loads year three.
The eight focused tests took 1.64 s together. Workspace tests passed 608
with four ignored, Python passed 44, and Clippy added no warnings.

The [integrated reader checks](../../nominal-target.md) cover actual
watershed products, traced writes and the private ten-year 4 GiB replay.
The 16-worker NFS replay met the ten-minute target at 498.49 s with
1,234,140 KiB peak RSS. Keep the earlier probe results below as historical
measurements.

The first manual trial confirmed 64 bytes per date and 7,264 additional
bytes per interval event. Repacking recovered the original bytes for
29,235,480 hill-days. Across eight workers, annual validation and packing
reduced peak RSS from 582,984 to 45,860 KiB with no retained years.
The largest adjacent pair peaked at 529,408 KiB. Treat overlap as
optional. The 50,000-hill screen rejected 1,024 MiB. The 1,000-hill
control and rebuilt CLI produced identical outputs through the original
pass store.
At the estimated minimum the extreme trial reduced decoding to one lane
in the final year. Its initial 3,478 MiB peak RSS exceeded the 3,274 MiB pass
allowance even without routing. The repeat reached 3,536 MiB.
The private 24,218-hill run rejected the default and matched all ten
years at 3,432, 4,096 and 8,192 MiB. The 4 GiB batch run saved 20% of
replay opens. Defer overlap until tests measure routing stalls and total process memory. Update this plan and the
[tracker](../../tracker.md) together.

Initial plan, 19 December 2026. Created to distinguish a measured design
from an integrated reader and to carry the constrained-memory case through
qualification.

Revision, 19 December 2026. Set the 512 MiB floor and replace sub-year
streaming experiments with early rejection and larger-budget retry tests.

Revision, 19 December 2026. Set the default to 1,024 MiB and add a native
Windows comparison for the planned bootstrap integration.

Revision, 19 December 2026. Incorporate the four design reviews, pin the
reference build, and distinguish reader qualification from RQ integration.

Revision, 19 December 2026. Record operator acceptance and the first
storage trial. Separate layout parity from full reader qualification.

Revision, 19 December 2026. Record annual parser parity, both scale
fixtures and local network evidence. Track full admission separately
from the initial storage screen.

Revision, 19 December 2026. Record the replay index, synchronous batches
and estimated admission trial. Track hard allocation bounds separately.

Revision, 19 December 2026. Record the 4 GiB local replay and a separate
test of holding decoded records through the next annual read.

Revision, 19 December 2026. Adopt a nominal target, integrate annual reads
and record the first CLI checks. Retire the proposed allocation ledger and
background pipeline from the implementation plan.

Revision, 19 December 2026. Record the failed refill, the ordering fix and
the connected routing checks for stage 04.

Revision, 19 December 2026. Retain report hashes, paired measurements and
late failure evidence. Separate completed Forest trials from outstanding
platform and operator qualification.

Revision, 19 December 2026. Record native Windows evidence and the
operator's disposition. Keep cold storage and worker sizing open.

Revision, 19 December 2026. Record Apple Silicon qualification and
elapsed comparisons against the Windows trials.

Revision, 20 December 2026 UTC. Record the release gates and retain 04g
as deployment follow-up.
