# HBP 2.3 interval passes in WEPP-Forest, wepppyo3 and WEPPpy

**Scaffolded · Parent behavior reproduced · 19 December 2026**

**Next action** — Start HBP-01 in the existing `feature/pollutants-v1`
worktree. Freeze a paired 2.2 and 2.3 fixture from the same interval history
before changing either reader. Keep the current prototype as a rejection case.

## Scope

Preserve the water and five sediment classes that cross each hillslope
boundary every 600 seconds. Carry the [constituent panel](../../requirements/pollutants.md#pass-boundary)
once per hillslope. WEPPpy should be able to pass the original file to a
compatible watershed executable and recover the usual daily `H.pass.parquet`
through wepppyo3.

**Hold WEPPpy pollutant integration for a separate work package.** This
assignment ends at the HBP boundary. Defer panel authoring, pollutant
feature selection, legacy phosphorus dispatch, pollutant tables, maps and
UI. Keep [P-06](../20261219_pollutants/package.md#wepppy-handoff) on hold.
Release publication and deployment are separate decisions.

## Proposed format

The [interval writer](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/continuous/hbp.rs#L294-L326)
and this [branch writer](../../../src/continuous/hbp.rs) diverged. A file
version alone cannot distinguish the proposed format from the prototype.

| File | Day payload minor | Producer or profile | Disposition |
| --- | ---: | --- | --- |
| 2.0 | 0 | Daily | Preserve |
| 2.1 | 1 | Paired hourly or Forest SRC3 | Preserve both profiles and their routing limits |
| 2.2 | 2 | `wepp-forest-rs/interval-v1` | Default hourly output without a panel after reconciliation |
| 2.3 prototype at `8c456a2` | 1 | `wepp-forest-rs/pollutants-v1` | Reject with instructions to regenerate from the original deck |
| 2.3 proposed | 2 | `wepp-forest-rs/interval-pollutants-v1` | Interval output with a panel |

- Require the exact file version, producer and payload combination, including
  dry histories. Keep the existing rules for historical files. Reject unknown
  layouts. Do not synthesize 600 s arrivals from the prototype's hourly totals.
- After particle diameters, replace the four legacy doubles only in 2.3.
  Keep the counted, ID-sorted table of UTF-8 IDs, names and four binary64
  coefficients. Check lengths before allocation, unique nonblank IDs,
  nonblank names, finite nonnegative coefficients and the whole-file CRC.
  The Rust watershed owns matching ID sets and names across hills.
- Copy the 2.2 day encoding unchanged. EVENT has 24 hourly water volumes,
  24 hourly sediment masses and 864 interval amounts, each array counted.
  The last array contains 144 rows of water in m³ followed by classes 1–5
  in kg. Baseflow, seepage and state follow. Preserve SUBEVENT, NO EVENT,
  Gregorian padding, rounding and omitted flux accounting.
- With identical physical inputs, compare day directory entries, raw day
  bytes and compressed blocks exactly across 2.2 and 2.3. Metadata, block
  offsets and affected checksums can differ. This makes pass growth depend
  on the panel size alone. Keep the ordinary HBP sidecar version separate
  from the configured pass version. Leave issued sidecars untouched.

## Assignments

| ID | Dependency | Deliverable |
| --- | --- | --- |
| HBP-01 | Start here | Pin the contract and fixtures. Reproduce the parent results below. Capture the 2.2 midnight, groundwater, dry, leap and tile controls. Add a prototype and matched interval passes with 1, 2 and 100 IDs. |
| HBP-02 | HBP-01 | Reconcile Rust writer, reader, routing and release declarations in this worktree. Verify carrier and stock invariants below. Update the run-file and pass specifications when the code changes. |
| HBP-03 | HBP-01 | Extend the wepppyo3 reader and regression fixtures. Check both reporting APIs and both routing refusals in a source build and staged Linux CPython 3.12 package. |
| HBP-04 | HBP-02 and HBP-03 | Exercise the WEPPpy pass converter and Forest publication checks with the staged reader. Test compatible and incompatible pairs. Record the candidate extension digest and startup check result. |
| HBP-05 | HBP-04 | Replay the same immutable files across all three repositories. Record revisions, module paths, hashes, commands, row counts and first differences here. Close only the HBP work. |

### Rust producer and router

Use `09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc` as the interval reference
and `8c456a20d9bd156151ad01d0e756d6a3ab8d5fa3` as the prototype.
Retain this worktree and preserve unrelated edits. Compare the vendored
[HBP parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs),
[pass store](../../../src/pass_store.rs), [interval routing](../../../src/channel_interval.rs)
and [pollutant router](../../../src/channel_pollutants.rs) together.

The prototype spreads each hourly mass across six steps. The interval
reference has direct class arrivals, suspended storage and [R3 exchange](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261217_default_r3/package.md).
Use the actual arrivals and accepted exchanges for the tracer. Check equal
hourly totals with different pulse order, class sorting, a dry gap,
confluences, spill windows and midnight carryover. Close each source and
class across export, bed and suspension. Annual bed change excludes suspended
mass. Keep local channel chemical inputs at zero. Compare panel on and off
against the same interval solver, including the complete preceding history.

### wepppyo3 reader

Start from the [2.2 reader](https://github.com/wepp-in-the-woods/wepppyo3/blob/3a8cd83dad2941ed29f6b175832a7bbd2c74e8be/wepp_interchange/src/hill_hbp.rs)
and its sibling `hill_hbp_routing.rs`. The local sibling checkout has older
source and unrelated reader edits. Use the verified upstream source for
implementation and preserve those edits.

- Parse the panel in the shared reader. Reuse the 2.2 interval checks.
  Validate water and class sums, peak, dry bins, groundwater alignment,
  padding and states. Test wrong producer and minor, truncated or duplicate
  entries, invalid values and inconsistent intervals with intact daily totals.
  Repair fixture checksums when testing deeper validation.
- Preserve schema 1, ASCII and existing 2.x inputs. Compare
  `hillslope_pass_to_columns` and `hillslope_pass_files_to_parquet` in
  `auto` and `hbp` modes. Keep the daily fields, types and units unchanged.
  The Python version arguments describe the output interchange.
- Both `ag_fields_hbp_header` and `combine_weighted_hillslope_pass_files`
  must reject interval shards before output, even when dry. The weighted
  writer cannot preserve the intervals or panel.

### WEPPpy pass handling

At [WEPPpy f08d09da6](https://github.com/rogerlew/wepppy/tree/f08d09da61199510fd394714399fe89d61f6df9d),
`wepp_runner/wepp_rs_runner.py::_published` expects minor 2 for every
hourly pass and 0 for daily. Bind the expected layout to a verified
producer and explicit run expectation. Retain rejection of an unexpected
2.3 shard on an ordinary run. Preserve receipt, hash, ID, calendar and
generation checks. Use the native reader for binary validation. Do not
add a Python binary parser or auto-enable pollutants.

Test `run_wepp_hillslope_pass_interchange` on copies in an empty output
directory. Preserve the original HBP bytes for routing. Check ambiguous
families, unsupported readers and failed conversions without fallback to
ASCII or partial publication. Exercise the actual Forest runner with an
interval-line receipt. A prototype pass alone cannot establish launcher
compatibility. Verify `docker/wepppyo3-interchange-preflight.py` against
the qualified extension and test stale digest rejection. Retain executable
trust checks and keep the extension pin distinct from Forest binary pins.

## Reproduce the baseline

On Linux with sibling repositories and WEPPpy's CPython 3.12 environment,
run from the Rust root with the release executable built at `8c456a2`.
[baseline.sh](baseline.sh) extracts the pinned wepppyo3 package into
scratch, checks both fixture hashes and calls [probe.py](probe.py) in
fresh processes. Pass the archived executable path as argument one when
the working build has moved on.

```bash
cargo build --release --locked
bash docs/work-packages/20261219_hbp23/baseline.sh
```

**Observed on 19 December 2026** with wepppyo3 `3a8cd83dad2941ed29f6b175832a7bbd2c74e8be`,
WEPPpy `f08d09da61199510fd394714399fe89d61f6df9d` and CPython 3.12.3.
The loaded extension SHA-256 was
`6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023`.

| Input | Both native daily APIs and WEPPpy conversion | AgFields header and weighted composition |
| --- | --- | --- |
| 2.2 Grand Lake groundwater fixture | 365 matching physical rows in both selection modes | Expected routing refusal |
| 2.3 prototype, two IDs | `unsupported schema minor` in both modes | Same unsupported minor |

The probe checks reader behavior only. For the candidate, repeat it on a
one-year H1 interval file with a panel and the staged extension, without
`--expect-unsupported`. Require the same reporting success and routing
refusal as 2.2. Keep the prototype as a separate negative test.

## Acceptance evidence to add

- Run `cargo test --workspace --locked` and a rebuilt Rust release replay.
  Reuse the [ten-file 2.2 comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_wepppyo3_hbp22)
  covering 10,590 physical rows. Compare decoded values to the Rust decoder
  on the same bytes, including dates, all class fields and groundwater.
- In wepppyo3 run `cargo test -p wepp_interchange_rust` and
  `python -m pytest -q tests/wepp_interchange` against the staged build.
- In WEPPpy cover `tests/wepp_runner/test_forest_runner.py`,
  `tests/wepp_runner/test_pass_family_selection.py`, the hillslope and
  watershed interchange suites and
  `tests/docker/unit/test_wepppyo3_interchange_startup_contract.py`.
  Record source and packaged results separately. No staged result by
  itself qualifies a deployment.
