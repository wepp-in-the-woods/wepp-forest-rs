# wepppyo3 · Read HBP 2.2 reports

**Verified on wepppyo3 main · 16 December 2026** · [Campaign requirement met](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure) · [MR-14 reports](../20261216_mr14_reporting/package.md#verified-reports) · [Pass layouts](../../run-files/v1/watershed.md#source-timing)

**Handoff** — Preserve the [ten-file comparison](#verified-reader)
when changing pass layouts or reporting. The source requirement is
complete. The packaged py312 extension still rejects 2.2.
The original controls and assignment follow.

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
2.2 failed admission on the parent. Use binary detachment at deposition or
export for this comparison. Direct [physical Parquet](../../user-guide.md#reading-a-storm-across-midnight)
can include internal deposition that a zero-outlet pass slot cannot encode.

## Original downstream assignment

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

## Verified reader

On 16 December 2026 the remote default branch of wepppyo3 was `main`.
A clean single-branch clone started at `fd01cc0c642a5c0e2703837d7708961edc458782`.
After pushing [the reader and regressions](https://github.com/wepp-in-the-woods/wepppyo3/commit/4a38afac97ee30eb520f355d636bd4a6e5840442),
`git ls-remote --symref origin HEAD refs/heads/main` returned
`4a38afac97ee30eb520f355d636bd4a6e5840442` for both HEAD and main.
The existing local checkout with three edits was left alone.

Rust `e8d59ca6e855082a7eea9e98eb5ebba8a0a2c6c6` generated the controls
using the commands above. The tile deck comes from Forest `b96bfced`,
the operations inputs from `4c46152c` and the two Forest 2.1 shards
from wepppyo3 `fd01cc0`. The [fixture hashes](fixtures.sha256) identify
the exact bytes. On Linux x86-64 with Rust 1.92.0, CPython 3.12.3 and
PyArrow 16.1.0 the staged release builds had these SHA-256 values.

| wepp_interchange_rust.so | SHA-256 | Result through both APIs |
| --- | --- | --- |
| Rebuilt parent | `04253999a2020ef2e7b4bf7547e91609be57b8a985c5118613ae82aa1d86b53e` | First rejection at the Grand Lake header, then the same failure for the other six 2.2 files. All 4,016 older rows matched. |
| Candidate and rebuild after remote verification | `175fd507126419862ee315aebce165ec0edfbe04321de69e808aff22503a1755` | All ten files matched. No first differing row. |

The comparison ran with both `pass_family="auto"` and `"hbp"` for
**each** API. The 23 independently checked fields matched exactly
on 10,590 physical dates, including repeated histories. Maximum daily
and full-period differences were zero for every compared amount.
The two Python outputs agreed on all 32 columns. Arrow names, types,
units and other metadata matched the daily 2.0 schema. The 731-day
stopped table equaled the full table's prefix, including 2020/366 and
excluding 2021 padding. In the 6,574 interval rows there were 83 EVENT,
2,303 SUBEVENT and 4,188 NO EVENT records. Day 59 in the reservoir
case retained 20.772708893 m³ of baseflow and 10.386354446 m³ of seepage.
The P2 daily and hourly histories reported 34,513.570104533 and
23,491.497051050 m³ of tile drainage, respectively. Their separate
lateral volumes were 25.633364344 and 0 m³.

The [reader](https://github.com/wepp-in-the-woods/wepppyo3/blob/4a38afac97ee30eb520f355d636bd4a6e5840442/wepp_interchange/src/hill_hbp.rs)
checks the producer and version before interpreting any day. It reads
the two hourly series and sums the six steps per hour directly from
the cursor. It bounds regrouping error by 864 binary64 epsilons times
the larger amount. Class kg use the unrounded hourly volume. Daily
checks retain the producer's REAL conversion bounds and half a
10⁻⁹ quantum per serialized m³ or kg scalar. A low-flow test retains
the binary32 value of 0.001 m³ and rejects a one-quantum error in the
rounded volume. The malformed-day tests recompute the slice CRC.
Moving mass between dry and wet steps within hour 24 of day 59 or
swapping classes on day 60 fails even when daily totals agree.

The [weighted writer](https://github.com/wepp-in-the-woods/wepppyo3/blob/4a38afac97ee30eb520f355d636bd4a6e5840442/wepp_interchange/src/hill_hbp_routing.rs)
cannot preserve 2.2 timing. Both wet and dry-only inputs fail before
output. Schema 1, daily, paired hourly, SRC3, historical length
disambiguation, ASCII and weighted daily/SRC3 controls passed.
The reporting APIs expose daily rows only. Internal settlement on a
zero-outlet day still requires the direct physical report.

### Verification record

Run the preparation and verification blocks above with the indicated
revisions. For a repeat, use a fresh staging directory and run these
additional checks from the Rust branch root.

```bash
cargo test --workspace --locked
(cd "$fixtures" && sha256sum -c "$pkg/fixtures.sha256")
(cd "$reader" && PYTHONPATH="$stage" "$py" -B -m pytest -q tests/wepp_interchange)
git -C "$reader" ls-remote --symref origin HEAD refs/heads/main
git -C "$reader" diff --exit-code fd01cc0 -- release
```

- Rust producer passed 534 tests with four external agricultural and
  tile replay tests ignored. Preparation rebuilt the release executable
  and contract decoder and ran the full histories.
- The candidate and landed build each passed 146 Rust tests, the 33
  focused Python tests and all 191 Python interchange tests. The
  comparison output agreed across the two builds.
- Focused rustfmt, downstream Markdown links and both Git whitespace
  checks passed. Crate-wide formatting output was byte-identical to
  the parent differences listed above. Ruff passed on `compare.py`.
  Its import-order and string-join findings in the downstream Python
  test file were identical on the parent. The spelling check flagged
  only unchanged release provenance text.
- No producer format, native Forest, packaged library or deployment
  changed. Users need a build containing the reader fix. Keep the
  [remaining campaign checks](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure)
  separate from qualification and publication.
