# wepppyo3 · Read HBP 2.2 reports

**Ready · 16 December 2026** · [Required before campaign merge](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure) · [MR-14 reports](../20261216_mr14_reporting/package.md#verified-reports) · [Pass layouts](../../run-files/v1/watershed.md#source-timing)

**Next action** — Reproduce the rejection below. Implement and test the
reader in [wepppyo3](https://github.com/wepp-in-the-woods/wepppyo3).
Keep the fixture generator, Rust reference and cross-repository evidence
on `midnight-rollover` here. Clear this gate only after the downstream
change lands and a build from that revision passes both Python APIs.

## Confirmed parent failure

Rust `7919e9bf8f003949c41b85cf6d3bd6b580410065` generated the new passes.
At wepppyo3 [fd01cc0](https://github.com/wepp-in-the-woods/wepppyo3/blob/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/src/hill_hbp.rs#L383-L397)
the header reader stops at 2.1. On CPython 3.12.3 the committed Linux
extension (SHA-256 `0803db0fbea346792760eff535a1912010027d3f17c4739f41598874c49133ba`)
and a scratch release build both gave `ValueError: unsupported schema minor`
before the first date of all seven 2.2 passes. This affected both
`hillslope_pass_to_columns` and `hillslope_pass_files_to_parquet`.
The three older passes matched Rust through both APIs.

From the Rust branch root, use Bash and Python with PyArrow. The pinned
objects come from the local clones. [Preparation](prepare.sh) writes
generated decks, binaries and fixtures under a new scratch directory.

```bash
work=$(mktemp -d)
pkg="$PWD/docs/work-packages/20261216_wepppyo3_hbp22"
py=/workdir/wepppy/.venv/bin/python
fixtures="$work/fixtures"
PYTHON="$py" bash "$pkg/prepare.sh" "$fixtures"
"$py" -B "$pkg/compare.py" "$fixtures" "$fixtures/release/linux/py312" --expect-rejection
```

Run the same command without `--expect-rejection` to see the first
failure on `routed/midnight/output/H1.hbp` (SHA-256
`a1dd26b7eb2a26ad86fae498107dfdf18dee08d474e90c1dd65528910d03697f`).
The two version arguments `1, 0` describe the output interchange.
The reader must select the input layout from the shard.

| Inputs | HBP | Physical rows | Check |
| --- | --- | ---: | --- |
| [Grand Lake midnight](../20261216_mr10_mr12_channel/grand_lake.py) | 2.2 | 365 | Late water and five-class export on days 59–60 |
| [Harvest and late application](../20261216_mr13_operations/replay.py) | 2.2 | 1,095 + 1,096 | H1 and H11 identity, multiple OFEs, groundwater and dry arrivals |
| [Stopped and full histories](../20261216_mr14_reporting/replay.py) | 2.2 | 731 + 1,096 | Keep 2020/366, omit common-year padding, preserve the shared prefix |
| [P2 tile inputs](../20261216_mr05_mr06_pass/tile.sh) | 2.0 and 2.2 | 1,826 each | Separate tile and lateral volumes on the same deck in both modes |
| Synthetic Grand Lake reservoir | 2.2 | 365 | Day 59 baseflow 20.772708893 m³ and seepage 10.386354446 m³ immediately after the arrays |
| [Forest hourly and SRC3](https://github.com/wepp-in-the-woods/wepppyo3/tree/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/tests/fixtures/hourly-reporting) | 2.1 | 1,095 each | Preserve both reporting profiles and distinct routing capabilities |

[compare.py](compare.py) prints the extension path, hashes and physical
row counts. It checks the two Python outputs against each other and
compares 23 fields to the [Rust contract decoder](reference.rs) and
Gregorian dates on the same bytes. Require exact equality for decoded
scalars, IDs, event kinds and dates. Check all 10,590 rows across the
ten files, including the overlapping histories. The 6,574 rows from
2.2 currently fail admission. Use binary detachment at deposition or
export for this comparison. Direct [physical Parquet](../../user-guide.md#reading-a-storm-across-midnight)
can include internal deposition that a zero-outlet pass slot cannot encode.

## Downstream assignment

Read both repositories' AGENTS.md. At scaffolding, the local wepppyo3
checkout was behind the remote and had edits to the reader, calendar
and registry. Preserve those files. Use a clean clone of the remote
default branch and verify its revision before editing. The workspace
expects a sibling Peridot checkout. Keep the same Bash session.

```bash
reader="$work/wepppyo3"
ln -s /workdir/peridot "$work/peridot"
git clone --single-branch "$(git -C /workdir/wepppyo3 remote get-url origin)" "$reader"
git -C "$reader" rev-parse HEAD
```

1. In [hill_hbp.rs](https://github.com/wepp-in-the-woods/wepppyo3/blob/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/src/hill_hbp.rs#L1246-L1282)
   require schema 2.2 and producer `wepp-forest-rs/interval-v1` together,
   including shards without EVENTs. Match payload and header minors.
   Preserve schema 1, 2.0, both 2.1 layouts, historical producer
   disambiguation and existing ASCII and public Python behavior.
2. Follow the [writer](../../../src/continuous/hbp.rs#L295-L319).
   After the class concentrations and fractions, read counted arrays
   of 24 hourly volumes (m³), 24 hourly masses (kg) and **864 f64 values**.
   Each of 144 consecutive 600 s rows holds water followed by five class
   masses. Then read baseflow, seepage and states. Preserve NO EVENT and
   SUBEVENT layouts. Validate padding before omission. Keep existing
   checks on compressed blocks, checksums, directory keys and states.
3. Match the [interval validator](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/payload_validator.rs#L475-L513)
   and [daily checks](../../../src/pass_store.rs#L310-L346). Validate
   finite nonnegative amounts, positive EVENT water, no sediment without
   water, six-step hourly sums, daily class mass from concentrations
   and unrounded volume, total runoff, hourly peak and completed mass
   balance. Derive bounds from the 10⁻⁹ scalar quantum and arithmetic
   precision. Preserve valid low-flow records.
4. Add permanent positive and negative tests in wepppyo3. Mutate counts,
   producer, payload minor, nonfinite and negative values, truncation,
   trailing bytes, dry-bin mass, hour order and class allocation with
   unchanged daily totals. Recompute framing checksums or exercise the
   payload routine directly so each test reaches the intended check.
   Include a valid dry-only shard, a real leap year and invalid padding.
   Confirm explicit and automatic HBP selection and unchanged column
   names, types and units with both public APIs.
5. Keep [weighted routing](https://github.com/wepp-in-the-woods/wepppyo3/blob/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/src/hill_hbp_routing.rs#L80-L89)
   from silently rewriting 2.2 as daily or SRC3. Test rejection before
   output, including a shard with no EVENT to set the hourly flag.
   Keep valid daily and source-component combinations working. Reporting
   consumes the intervals for validation and retains the daily schema.

## Verify the candidate and hand off

Build in the clean clone. Stage the extension with its wrappers under
scratch so Python cannot silently select an older installed library.
Run the following after editing and repeat the comparison on the landed
revision. Use the same fixtures and omit the rejection flag.

```bash
export PYO3_PYTHON="$py"
stage="$work/stage"
(
    set -eu
    cd "$reader"
    rustfmt --edition 2021 --check wepp_interchange/src/{hill_hbp,hill_hbp_routing}.rs
    cargo test -p wepp_interchange_rust
    cargo build --release -p wepp_interchange_rust
    base=release/linux/py312/wepppyo3
    mkdir -p "$stage/wepppyo3/wepp_interchange"
    cp "$base/__init__.py" "$stage/wepppyo3/"
    cp "$base/wepp_interchange/__init__.py" "$stage/wepppyo3/wepp_interchange/"
    cp target/release/libwepp_interchange_rust.so "$stage/wepppyo3/wepp_interchange/wepp_interchange_rust.so"
    PYTHONPATH="$stage" "$py" -B -m pytest -q tests/wepp_interchange/{test_native_parquet_writers,test_ag_fields_native_writers,test_weighted_hillslope_pass}.py
    "$py" -B "$pkg/compare.py" "$fixtures" "$stage"
)
```

The unmodified downstream parent passed 141 Rust tests and 31 focused
Python tests. Its crate-wide `cargo fmt -p wepp_interchange_rust -- --check`
reported existing differences in ashpost.rs, hillslope_watbal.rs, lib.rs
and parquet.rs. The two reader files passed the focused check above.
Rust producer tests passed 534 with four ignored.

Run new tests as well. Investigate unexpected failures against the
unchanged parent. Update the downstream module registry and record
the tested extension hash, source commits, commands, fixture counts,
first differences and remaining limits here. Follow downstream push
rules and verify the remote default branch contains the fix. Then update
the [index](../README.md), campaign, requirements and [board](../../../ROADMAP.md),
commit and push the Rust evidence and verify its remote revision.
Keep the gate open if downstream landing or parity remains outstanding.

Leave native Forest, the Rust pass format, packaged shared objects and
deployment unchanged. Final MR-15–18 checks and the 1.0.0 baseline review
remain separate. Qualify 1.1.0 after campaign merge.
