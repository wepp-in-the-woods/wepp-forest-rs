# HBP read-ahead design review

**19 December 2026 · Reviewed revision `ade1153` · [Specification](../../requirements/hbp-read-ahead.md)**

Four independent reviews covered memory, parser integrity, asynchronous
execution and qualification. The dispositions below apply to the design.
Implementation and runtime checks remain open in the [tracker](tracker.md).

## Findings and dispositions

| ID | Priority | Finding and evidence at the reviewed revision | Disposition |
| --- | --- | --- | --- |
| R1 | High | An annual zlib stream cannot resume at a day boundary without decoder state. See [writer](../../../src/continuous/hbp.rs#L373). | Trial one compact routing year. Release raw snapshots after extracting each hill-year. Charge the packed year in [admission](../../requirements/hbp-read-ahead.md#admission-before-routing). |
| R2 | High | Reserving only the next date lets read-ahead consume the space needed by a storm or rollover. Coalesced slices can pin a much larger allocation. | Reserve mandatory peak live bytes first. Drain optional work and reuse buffers at the year boundary. Test exact fit, delayed earliest result and cancellation with a full queue. |
| R3 | High | [Metadata counts](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs#L279) drive allocation. The [decoder](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/helpers.rs#L74) checks length after inflation. | Require extent checks, bounded expansion and reservations from the first read. Test invalid counts, truncation and excess decoder output separately from budget failure. |
| R4 | High | A changed file can pass a fresh [file CRC check](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs#L841). | Bind each refetched range to its preflight evidence before decoding. Include valid replacements and changed directory slices in negative tests. Keep WEPPpy generation verification. |
| R5 | High | Blocking on a producer in the same [routing pool](../../../src/channel_pipeline.rs#L76) can prevent progress. An outstanding producer can fail after output begins. | Require a serial path, exclusive cursors, successful join before publication, and error and retry tests. Preserve [direct text output](../../../src/channel.rs#L1341) with explicit partial-output handling. |
| R6 | High | WEPPpy `9651eb9a6`, `wepp_runner/wepp_rs_runner.py` lines 212–275, passes only threads for ordinary watershed and Omni contrast. | CLI retry is the initial scope. Track a separate launcher task before offering larger-budget retries through RQ. Never escalate automatically. |
| R7 | Medium | A 46-year daily index alone is 465.6 MiB for 1,000 hills. One open per hill-year means 2.3 million payload opens at 50,000 hills. | Keep annual descriptors, recover required directory slices, and coalesce multi-year reads. Record validation and routing traffic separately on a long nominal deck. |
| R8 | Medium | [Layout validation](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs#L112) precedes hill ID and day checks. [Routing](../../../src/pass_day.rs#L65) and [LOSS](../../../src/interchange/loss.rs#L146) use distinct operands. | Preserve stage precedence, whole-history profiles, source weights and separate numerical operands. Add paired rejection and inlet comparisons in stage 02. |
| R9 | Medium | The old replay built the current checkout twice if resumed after edits. The [generator](../../../tools/watershed_scale.py#L49) fixes one daily year and two hills per channel. | Pin the control source independently and check archived products and diagnostics. Specify a multi-year interval generator and verify every hill assignment. |
| R10 | Medium | End-to-end timings can hide extra validation, file opens and decompression. Windows bundling is still future work. | Separate timing by phase and qualify native Windows and NFS independently. Keep platform claims conditional on measured results. |

## Sizing cross-check

Using the [annual inventory](annual.csv), 2017 has the largest compressed
payload and the most event hill-days. The peak simultaneous event count
occurs in 2019. Test both. The following arithmetic estimates one compressed
year plus one packed year on the 1,740-hill control.

| Assumed layout | 2017 calculation in bytes | MiB |
| --- | --- | ---: |
| Existing rows | 85,215,284 + 1,740 × 365 × 416 + 21,850 × 6,912 | 477.26 |
| Illustrative sparse rows | 85,215,284 + 1,740 × 365 × 64 + 21,850 × (352 + 6,912) | 271.40 |

The illustration moves 352 of the existing 416 bytes to event rows.
Verify actual field placement, padding and capacities in stage 01.
Neither estimate includes descriptors, validation, temporary space or
other model memory. With the illustrative layout the largest adjacent pair
is 463.89 MiB before overhead. A second decoded year is optional.

At 20,000 channels the multithreaded R3 [export blocks](../../../src/channel_pipeline.rs#L137)
alone hold 20,000 × 144 × 240 bytes, about 659 MiB, at full publication.
Each row has five binary64 masses and five [loads](../../../src/channel_storage.rs#L16)
of five binary64 values. This is outside the pass budget. A passing
budget check cannot establish that a whole run fits a worker container.

The review also checked the pinned control archive against the current
Rust sources and reverified the saved 13 Parquet files, manifest and
716,694 bytes of stock diagnostics against their archived hashes.
These are historical control checks. No candidate reader has run.

## Decisions for qualification

**Accepted by the operator on 19 December 2026.** Use the sparse prototype,
paired timing rule and worker policy below. Retain complete validation
before routing and bind any reread to the original validated content.
Measure the cost before considering any change to that guarantee.

1. **Decoded layout.** Prototype the sparse annual representation first.
   Keep it if operand parity holds and its measured footprint leaves useful
   read-ahead room. Revisit the layout if nominal decks exceed the default.
2. **Performance acceptance.** Run at least three alternating pairs
   on each target storage class. Include validation and publication. Compare
   median, range and paired differences. Hold rollout on a repeatable nominal
   slowdown outside control variation pending explicit disposition. Repeat
   noisy comparisons before making a speed claim.
3. **Worker policy.** Keep the 1,024 MiB default and 512 MiB floor. Decide
   where an operator can raise the RQ budget and its ceiling after measuring
   container headroom. Test both launch paths and the 64 KiB stderr tail.
   An oversized deck should fail clearly until a suitable worker is selected.
