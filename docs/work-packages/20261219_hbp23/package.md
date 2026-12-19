# HBP 2.3 interval passes in WEPP-Forest, wepppyo3 and WEPPpy

**Reviewed · Ready for HBP-01 · 19 December 2026**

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

## Review dispositions

Three independent reviews covered Rust routing, the native Python reader
and WEPPpy. The format proposal stands. Implementation and qualification
remain open. These dispositions refer to the scaffold at `69bb536`.

| Priority | Finding | Disposition |
| --- | --- | --- |
| High | A 2.2 file could pass the candidate probe. All three paths shared a decoder. | Fixed the [probe](#reproduce-the-baseline) to require the expected profile, fixed day 59–60 values and a matched control. HBP-05 still requires the Rust comparison. |
| High | The Python reader can assign an ID from a renamed file. The reporting receipt does not bind HBP bytes. | HBP-03 checks embedded identity. HBP-04 independently binds each shard to its expected digest. |
| High | Rescaling class kg by rounded water and using a bed-only balance would change the interval model. | HBP-02 must preserve delivered kg, both R3 updates, source position and suspended carryover. |
| High | The prototype lacks the current CLI and publication contract. Production 2.3 selection conflicts with the P-06 hold. | HBP-02 adopts the interval release baseline. HBP-04 qualifies conversion and scratch routing separately from ordinary runner regression. Production selection stays deferred. |
| Medium | The older fixture script and the live checkout use different interfaces. A digest alone does not identify the installed sources. | Pinned the baseline imports. HBP-01 uses the original fixture generator. HBP-04 checks image source references and the packaged extension together. |
| Medium | Dry histories and routing overrides could bypass interval guarantees. | Require explicit dry-file validation in both readers and preserve measured class arrivals for 2.3. |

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

- Validate the file version and producer together, even without an EVENT.
  Map each accepted profile to its required day minor. Only the proposed
  2.3 may differ from its day minor. Reject the prototype, misplaced tags
  and unknown layouts. Retain historical profile detection for older files.
- Require five classes and `wepp-gregorian-v1` on 2.3. Validate the entire
  common-year slot 366 before omitting it. Require NO EVENT, zero baseflow
  and zero seepage. Preserve real leap day and leap-year day 366.
- After particle diameters replace the legacy four doubles only in 2.3.
  Require a positive u32 count, unique nonblank UTF-8 IDs in ascending
  byte order, nonblank names and four finite nonnegative binary64 coefficients
  per entry. Bound lengths by available bytes before allocation. Check the
  whole-file CRC. Never coerce a panel into legacy phosphorus fields.
- At Rust watershed intake reject mixed configured and unconfigured hills,
  mismatched ID sets or names and missing panels before publishing output.
  Coefficients may vary by hill. Reporting readers validate individual files.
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
| HBP-04 | HBP-02 and HBP-03 | Verify conversion and unchanged handoff to Rust in scratch. Test the installed runner and qualify the staged extension separately. |
| HBP-05 | HBP-04 | Replay the same immutable files across all three repositories. Record revisions, module paths, hashes, commands, row counts and first differences here. Close only the HBP work. |

### Fixture preparation

Generate the [historical controls](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_wepppyo3_hbp22/package.md#verified-reader)
in scratch at `e8d59ca6e855082a7eea9e98eb5ebba8a0a2c6c6`. Its
`prepare.sh` calls `write-pass DECK ID`. The interval release uses
`write-pass DECK`. Check the ten files against
[fixtures.sha256](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_wepppyo3_hbp22/fixtures.sha256).

Before changing either reader, create independent 2.3 controls from valid
2.2 files. In a fixture tool change the version, producer, header length
and panel, then recompute absolute block offsets and the affected CRCs.
Copy all compressed blocks verbatim. Record the source file and result
digests. Include the groundwater case for the probe, a dry shard, a real
H11 and panels differing only in coefficients. Later compare fresh writer
output against these controls. Keep the prototype for rejection tests only.

### Rust producer and router

Use `09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc` as the interval reference
and `8c456a20d9bd156151ad01d0e756d6a3ab8d5fa3` as the prototype.
Retain this worktree and preserve unrelated edits. Compare the vendored
[HBP parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/mod.rs),
[pass store](../../../src/pass_store.rs), [interval routing](../../../src/channel_interval.rs)
and [pollutant router](../../../src/channel_pollutants.rs) together.

1. **Establish the baseline first.** Preserve the [interval CLI](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/main.rs#L23-L96),
   threaded batch and progress behavior, annual and peak products, and
   `H.reporting.json`. Compare ordinary output with a release build of
   `09e1354` before comparing panels on and off in the same solver.
2. **Preserve delivered kg.** The [prototype](../../../src/continuous/parquet.rs#L408-L419)
   multiplies sediment kg by stored/raw runoff. Applying this to a retained
   0.6 × 10⁻⁹ m³ event rounded to 10⁻⁹ m³ would inflate kg by about 67%.
   The [interval writer](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/continuous/hbp.rs#L217-L318)
   preserves each retained class mass. Use those delivered kg for both hill
   supply and tracer routing. Omit only the suppressed surface export.
   Retain delivered lateral, tile and baseflow volumes on the same date.
   Check below, at and above half the 10⁻⁹ m³ quantum and below the old 1 mm cutoff.
3. **Keep actual arrivals.** For 2.3 use standard interval passes with
   automatic or hourly sediment routing. Reject daily, SRC3 and the
   [runoff-weighted trial](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/pass_store.rs#L370-L380)
   that replaces class arrivals. Preserve existing choices for older files.
   Test equal hourly totals with different pulse order, class sorting, a
   dry gap, confluences, scratch spill and midnight.
4. **Follow [R3 exchange](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/channel_r3.rs#L192-L267).**
   Follow the accepted splits for head and side inputs, suspended sediment,
   both exchange updates and capacity rejection. Test simultaneous equal masses
   with different tracer concentrations at the head and side, held material
   released without new supply, and nonzero suspension at year-end.
   Keep local channel chemical inputs zero. Extend the [prototype replay](../20261219_pollutants/replay.py#L201-L210)
   to close incoming minus exported particulate kg against the combined
   changes in bed and suspension by class and tracer. Public annual bed
   change still excludes suspension. Replay all preceding days.

### wepppyo3 reader

Start from the [2.2 reader](https://github.com/wepp-in-the-woods/wepppyo3/blob/3a8cd83dad2941ed29f6b175832a7bbd2c74e8be/wepp_interchange/src/hill_hbp.rs)
and its sibling `hill_hbp_routing.rs`. The local sibling checkout has older
source and unrelated reader edits. Use the verified upstream source for
implementation and preserve those edits.

- **Check identity at decode.** The [parent reader](https://github.com/wepp-in-the-woods/wepppyo3/blob/3a8cd83dad2941ed29f6b175832a7bbd2c74e8be/wepp_interchange/src/hill_hbp.rs#L1525-L1551)
  derives IDs from the filename. In review, the same intact 2.2 control
  with embedded ID 1 returned 365 rows with ID 11 when copied to `H11.hbp`.
  For 2.3 require the embedded ID to match the canonical `H{id}.hbp` name
  and the expected Rust input ID. Test genuine H11, renamed H1 and swapped
  same-calendar files. Preserve legacy filename behavior where required.
- Parse the panel in the shared reader. Reuse the 2.2 interval checks.
  Validate water and class sums, peak, dry bins, groundwater alignment,
  padding and states. Test wrong producer and minor, truncated or duplicate
  entries, invalid values and inconsistent intervals with intact daily totals.
  Include dry-only wrong tags, bad padding, empty panels and malformed
  interval counts. Repair fixture checksums when testing deeper validation.
- Preserve schema 1, ASCII and existing 2.x inputs. Compare
  `hillslope_pass_to_columns` and `hillslope_pass_files_to_parquet` in
  `auto` and `hbp` modes. Keep the daily fields, types and units unchanged.
  The Python version arguments describe the output interchange.
- Both `ag_fields_hbp_header` and `combine_weighted_hillslope_pass_files`
  must reject interval shards before output, even when dry. The weighted
  writer cannot preserve the intervals or panel.

### WEPPpy pass handling

Use [WEPPpy ce8d3cc3d](https://github.com/rogerlew/wepppy/blob/ce8d3cc3d80f6d75fcb1b9a5c68ef2ad34ece978/wepp_runner/wepp_rs_runner.py#L120-L166)
for runner review. Record the actual revision before editing. The historical
baseline below uses `f08d09da6`, whose runner passed a hill ID in the
interchange version slot. The newer runner removed that per-hill decode.
Keep native readback in the qualification tests and use the interchange
version arguments there.

- **Pass conversion and routing.** In scratch, read the matched 2.3 passes
  through `run_wepp_hillslope_pass_interchange`. Pass the original bytes to
  the compatible Rust watershed CLI. Verify expected layout, ID, calendar
  and per-file SHA-256 before and after. The [reporting receipt](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/src/interchange/reporting/mod.rs#L16-L24)
  covers five Parquet sources. Bind HBP digests independently. Detect a
  substituted panel even when the daily columns agree. Test ambiguous
  families, an old reader and a corrupt second shard after a valid first
  one. Preserve existing output and leave no partial files or ASCII fallback.
- **Installed runner.** Keep `forest_controls.py` and `forest_release.py`
  admission intact. Verify ordinary 2.0 and 2.2 generation, receipt and
  input identity checks. Reject unexpected 2.3 in `_published`. Exercise
  [Omni contrast](https://github.com/rogerlew/wepppy/blob/ce8d3cc3d80f6d75fcb1b9a5c68ef2ad34ece978/wepp_runner/wepp_rs_runner.py#L212-L226)
  separately because it routes external files. Require unchanged 2.2 inputs
  to work and unsupported 2.3 inputs to fail without publication. Defer
  positive production launch with a panel to P-06.
- **Staged extension.** Follow the [paired image contract](https://github.com/rogerlew/wepppy/blob/ce8d3cc3d80f6d75fcb1b9a5c68ef2ad34ece978/docker/README.md#L326-L345).
  In isolation check that `WEPPPYO3_REF` agrees in `docker/Dockerfile`,
  `docker/Dockerfile.test` and `.github/workflows/publish-weppcloud-image.yml`.
  Verify the corresponding extension SHA-256 in
  `docker/wepppyo3-interchange-preflight.py` and its startup test. Test
  wrong origins and stale hashes. Preserve the independent Forest binary
  pins. Record the image digest handoff for release without publishing.

## Reproduce the baseline

On Linux with sibling repositories and WEPPpy's CPython 3.12 environment,
run from the Rust root with the release executable built at `8c456a2`.
[baseline.sh](baseline.sh) extracts the pinned wepppyo3 package and WEPPpy
sources into scratch, checks the extension and both fixture hashes and
calls [probe.py](probe.py) in fresh processes. Pass the archived executable path as argument one when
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

The review rerun passed with both pinned imports. The probe rejected 2.2
as a candidate, a wrong producer tag, a missing paired control, an
unexpected import root and disabled assertions. It verifies the WEPPpy schema and
metadata, physical dates and the fixed day 59–60 volume, baseflow and
seepage values. It does not qualify a launcher.

For HBP-03, set `stage` to the candidate root containing `wepppyo3/` and
`consumer` to the WEPPpy checkout. Supply the matched groundwater files
and the original prototype. The new reader must direct prototype users
to regenerate their passes.

```bash
probe=docs/work-packages/20261219_hbp23/probe.py
py=../wepppy/.venv/bin/python
export PYTHONPATH="$stage:$consumer"
"$py" -B "$probe" "$stage" "$consumer" "$candidate" --case candidate --control "$interval"
"$py" -B "$probe" "$stage" "$consumer" "$prototype" --case prototype
```

## Acceptance evidence to add

- Run `cargo test --workspace --locked` and a rebuilt Rust release replay.
  Reuse the [ten-file 2.2 comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261216_wepppyo3_hbp22)
  covering 10,590 physical rows. Compare decoded values to the Rust decoder
  on the same bytes, including dates, all class fields and groundwater.
  Extend that comparison to the matched 2.3 files. Check the five class
  concentrations and fractions as well as the interval masses. Use the
  binary decoder for the expected values because the direct hillslope
  report can include internal erosion absent from an HBP slot.
- In wepppyo3 run `cargo test -p wepp_interchange_rust` and
  `python -m pytest -q tests/wepp_interchange` against the staged build.
- In WEPPpy cover `tests/wepp_runner/test_forest_runner.py`,
  `tests/wepp_runner/test_pass_family_selection.py`, the hillslope and
  watershed interchange suites and
  `tests/docker/unit/test_wepppyo3_interchange_startup_contract.py`.
  Record source and packaged results separately. No staged result by
  itself qualifies a deployment.
