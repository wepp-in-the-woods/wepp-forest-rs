# GW3 · Reading groundwater recharge

**28 December 2026 · Isolated consumer qualification passed · Production writer disabled**

[Groundwater package](../package.md#gw3) · [GW2 fixture authority](../gw2/README.md) · [Reader contract](../../../requirements/hbp-recharge.md) · [Cross-repository harness](qualify.py)

## Decision

The three consumers agree on the frozen HBP 3.0 reference files. Proceed
next to the separate GW4 storage calculation after review. This result
does not establish that a model writer supplies the correct physical
debits. GW5 must measure those on an unequal-area hillslope, including
downward drainage and lateral exit from the terminal bottom cell.

The production executable still reports run-file version 1, HBP 2.2
and the 2.3 pollutant profile. It declares neither 3.0 read nor write
support. The v2 run files, groundwater stores, coupled routing, installed
WEPPpy services and release artifacts remain untouched.

## What the readers did

| Case | Forest-RS | Installed wepppyo3 |
|---|---|---|
| Four 3.0 histories | Direct, streamed and annual values identical | Path and byte values identical |
| Eight historical files | Accepted only through legacy API | Accepted only through legacy API |
| Obsolete 2.3 prototype | Rejected | Rejected |
| 29 malformed cases with valid checksums | Rejected | Rejected |
| Four CRC and two framing faults | Rejected | Rejected |

Every valid history contributed 731 physical dates in 2023–2024.
Both readers checked 2023 padding before dropping it. They preserved
the 2⁻⁴⁰ m³ recharge on leap day, the real December 31, 2024 recharge
and the five distinct EVENT class masses. The daily projection retained
the same binary64 recharge values across 2,924 rows. The January 2
SUBEVENT separates 0.125 m³ of recharge from 0.300 m³ of lateral exit
and 0.150 m³ of tile flow. The scaled PS02 fields use the historical
integer times 10⁻⁹ conversion. For example 300000000 decodes to
0.30000000000000004 in binary64. The tests compare this conversion
separately from the unscaled recharge bits.

### Forest-RS

The [container parser](../../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs)
requires the requested family before interpreting a day. A 3.0 day minor
of zero still includes the measured interval arrays on an EVENT.
The [recharge reader](../../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/recharge.rs)
returns a separate day type with no baseflow, seepage or reservoir field.
It checks dimensions, exact registry, payload kind, interval closure,
state order and shape, and the repeated common-year closing snapshot.

The [network boundary](../../../../src/pass_boundary.rs) validates
the complete ID set, names, embedded IDs, years and profile before
returning shards in hill order. It retains a digest per validated
compressed year. The [annual reader](../../../../src/pass_store.rs)
rejects a changed block or an out-of-range year. Scanning holds one
inflated year at a time. Stream callbacks are provisional until the
entire generation passes. The manual [Rust suite](../../../../src/pass_store/recharge_tests.rs)
also checks all 144 intervals on each EVENT.

### wepppyo3

The native module exposes separate path and byte readers and reports its
own projection capability. Each reader requires an expected hill ID and
returns column lists. Both validate the independent implementation of
the same wire rules. The path reader also checks the canonical filename.
The installed test module came from a fresh source build. No binary was
copied into the deployable release tree.

One legacy incompatibility surfaced in
`fixtures/legacy/hourly1/H1.hbp` on January 1, 2023. The packaged
extension at `8e83eea` reported `unsupported state representation`.
The parser only consumed paired hourly arrays for major 2. It treated
the tagged major 1 arrays as subsequent fields. The corrected reader
consumes those arrays for recognized hourly producers and returns one
day, 4 m³ runoff, 15 kg net sediment, 0.0625 m³ baseflow and 0.03125 m³
seepage. The historical daily and SRC3 cases still pass.

### WEPPpy

The [six network specifications](../gw2/manifest.json) admit the full
three-hill set and an entirely dry single hill. They reject swapped,
duplicate, missing and mixed final files. Reordering correctly associated
inputs succeeds. A second trial put the wrong embedded ID under the
correct final filename. A third truncated that last pass. Both failures
left the original generation readable.

The consumer reads each source once, retains its bytes, writes the
[typed daily projection](../gw2/interfaces.json) and records input,
pass and projection digests. It replaces one generation pointer only
after completing the set. Reopening failed for changed calendars,
inputs, passes, projections, edited receipts and internally rehashed
receipts with a stale profile or reporting schema. The tests also
reproduced the synthetic hill and receipt key vectors.

The successful capability case uses explicit **synthetic writer,
watershed and sidecar declarations** with the real installed reader.
The negative cases use the rebuilt CLI, missing roles, wrong day minor,
producer aliases and missing reporting support. No hill was launched.
The fixture launch inventory uses the sample run file for each hill
and the checked executable for the writer identity. GW7 must establish
binary trust, sidecar authenticity, resolved deck dependencies, clean
launch staging, retention and rollback in the actual runner. A receipt
binds bytes to the supplied launch identity. It cannot establish the
origin of a loose pass copied into a new launch directory.

## Revisions and checks

| Component | Revision or evidence |
|---|---|
| Forest-RS | GW3 implementation in this document's commit, based on `6dcb3050`. GW2 manifest SHA-256 `d1ca4a34b1b109051cbc63b6c2cf4f016f2d6f49745873beed8071bfd9e8c4f2` |
| wepppyo3 | `7c8887756ff81ffc80f408b4d86dd9e94c8b2898` on `8e83eea`, local detached worktree `/workdir/wepppyo3-gw3` |
| WEPPpy | `3273a30955706f486d951d22be8d8b16640d4777` on `b969e9f33`, local detached worktree `/workdir/wepppy-gw3` |
| Forest-RS checks | Manual GW3 matrix passed. Locked workspace 737 passed, six ignored. Python discovery 59 passed. Formatting clean. |
| wepppyo3 checks | 132 Rust unit tests and 20 integration tests passed. 200 Python interchange tests passed. The first catalog tests used the symlinked temporary path. Using its resolved path fixed the directory containment check. |
| WEPPpy checks | All 131 runner tests passed in the isolated Python profile. Three environment warnings covered pytz, pyparsing and NumPy binary size. The broad preflight stopped before collection because the Node manifest differed, parser binaries with provenance were unavailable and the image lacked comrak. Repeat on a matching image before release. |
| Installed test artifact | CPython 3.12 extension SHA-256 `1b29710a35a14aee9fd415b2d12c9199f9b6815ac0ad82b48832b04d4be7ae63`. Locally generated Cargo lock SHA-256 `bd485cb3f676f040b83321319c9b224150dcf9fbdb0a6c30fce3cbe6441f4d1d` |

## Reproduction

Run from the Forest-RS root with the two worktrees at the commits above.
Use a canonical temporary directory so catalog containment checks see
the same root before and after path resolution. The fixture and release
trees are read-only inputs. The shared harness is manual and uses no
production environment settings.

```sh
set -eu
native=/workdir/wepppyo3-gw3
host=/workdir/wepppy-gw3
export TMPDIR=$(realpath /workdir/scratch)
tmp=$(mktemp -d)
# Prepare the Forest analysis environment in a fresh checkout.
uv sync --locked --group analysis
cargo fmt --all -- --check
cargo test --locked --bin wepp-forest-rs gw3_consumers -- --ignored
cargo test --workspace --locked --no-fail-fast
cargo build --locked --release --bin wepp-forest-rs
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" .venv/bin/python -B -m unittest discover -s tools

python3.12 -m venv --without-pip "$tmp/env"
py="$tmp/env/bin/python"
printf '%s\n' "$PWD/.venv/lib/python3.12/site-packages" > "$tmp/env/lib/python3.12/site-packages/project.pth"
uv pip install --python "$py" redis==8.1.0 pytest==9.2.0
(
  cd "$native"
  export PYO3_PYTHON="$py"
  # The native workspace leaves Cargo.lock untracked. Retain the tested
  # worktree's lock when reproducing the exact dependency set.
  test -e Cargo.lock || cargo generate-lockfile
  cargo fmt -p wepp_interchange_rust -- --check
  cargo test --locked -p wepp_interchange_rust
  cargo build --locked --release -p wepp_interchange_rust
)
pkg="$tmp/env/lib/python3.12/site-packages/wepppyo3"
mkdir -p "$pkg/wepp_interchange"
cp "$native/release/linux/py312/wepppyo3/__init__.py" "$pkg/"
cp "$native/release/linux/py312/wepppyo3/wepp_interchange/__init__.py" "$pkg/wepp_interchange/"
cp "$native/target/release/libwepp_interchange_rust.so" "$pkg/wepp_interchange/wepp_interchange_rust.so"
PYTHONPATH="$host" "$py" -B docs/work-packages/20261228_groundwater/gw3/qualify.py target/release/wepp-forest-rs
(cd "$native" && "$py" -B -m pytest -q tests/wepp_interchange)
(cd "$host" && wctl run-pytest --profile python -- tests/wepp_runner -q)
```

The private environment used NumPy 2.5.5 and PyArrow 26.0.1 from the
Forest analysis environment. No full watershed benchmark or scientific
comparison belongs to this reader checkpoint.
