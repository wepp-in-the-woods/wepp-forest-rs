# Revision 5 verification

Linux x86_64, Rust 1.92.0, locked release builds, Python 3.12, PyArrow 16.1.0,
DuckDB 1.1.1. Binary hashes identify these local runs. Rebuilds in other
paths or toolchains may differ. The saved parent was outside the candidate
build tree throughout.

| Build | Git src tree | Executable SHA-256 |
| --- | --- | --- |
| PR 18 merge | `069bf5d2b8c01c620123140654ec9bdbee549732` | `36e9fa364ea72dc94490f32aae3f1e3169ac60f2b850407e745f664ea6505903` |
| [Revision 5](package.md) | `60016f1042513dc61630ea73f5207573ffb9bc0b` | `fcb0375e8d2628e4f5c18d3904d2072927587b9e784cd29c1f05c37f4b28c090` |

## Automated checks

All passed. The workspace had 587 passes and four ignored tests. The focused
runs had 19 and two passes respectively. Python tools had 46 passes. The
[documented commands](../../run-files/v1/reporting.md) also ran and produced
identical full, inline and one-ID outlet summaries.

```bash
cargo fmt --all -- --check
cargo test --locked --test run_files --test parquet
cargo test --locked --test reporting
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
python3 -B -m unittest discover -s tools
target/release/wepp-forest-rs capabilities --json
target/release/wepp-forest-rs --help
```

## Independent checks

From the repository root in Bash with a fresh scratch directory, a release
parent in `$base` and a Python environment with the packages above plus NumPy.
Use the pinned plan checkout and extension for consumer checks. Omit `--pin`
to run the independent calculations without the extension.

```bash
s=$(mktemp -d)
bin=$PWD/target/release/wepp-forest-rs
p=$PWD/docs/work-packages/20261218_native_reporting
py=/home/workdir/wepppy/.venv/bin/python
plan=/home/workdir/wepppy-forest-rs-plan
git -C ../wepppyo3 archive fd01cc0c642a5c0e2703837d7708961edc458782 release/linux/py312/wepppyo3 | tar -xC "$s"
export PYTHONPATH="$s/release/linux/py312:$plan"
"$py" -B "$p/process.py" "$bin" "$s/cases"
grand=$s/cases/route-first/examples/run-files
multi=$s/cases/subsets
mkdir -p "$s/ref/examples" "$s/ref/tests/fixtures" "$s/p11" "$s/dry"
cp -R examples/{run-files,delicate-game} "$s/ref/examples/"
cp -R tests/fixtures/channel-runon "$s/ref/tests/fixtures/"
ref=$s/ref/examples/run-files
(cd "$ref" && "$base" hillslopes output p1.run.toml --threads 1 &&
 "$base" watershed pw0.run.toml output --threads 1 &&
 sha256sum -c "$p/grand-parent.sha256")
cp -R "$multi/runs" "$s/p11/"
(cd "$s/p11" && rm runs/{2,3}.wq.csv &&
 printf '200\n0.04\n0.01\n1\n' >runs/gwcoeff.txt &&
 "$base" hillslopes output runs/{1,2,3,4}.toml --threads 1)
"$bin" hillslopes "$s/dry/output" examples/delicate-game/p1.run.toml --threads 1
"$bin" totalwatsed3 "$s/dry/output"
"$py" -B "$p/audit.py" "$grand/output" --parent "$ref/output" --pin
"$py" -B "$p/audit.py" "$s/dry/output" --pin
"$py" -B "$p/audit.py" "$multi/output" --parent "$s/p11/output" --gw 200 .04 .01 --pin
i=0
for ids in "1" "1 2" "4 3" "2 3" "4 3 1 2"; do
    "$py" -B "$p/audit.py" "$multi/output" --gw 200 .04 .01 --pin --subset "$multi/$i.parquet" --ids $ids
    i=$((i+1))
done
```

Compare original typed arrays, schema order, types and nulls exactly, skipping
only metadata for the parent. Check all non-Parquet bytes by SHA-256. For the
same generation require byte identity across interfaces, including metadata.
Compare unrounded Float64 values with independent DuckDB reductions on original
files. The script uses full-history topology on these complete fixtures.
Separate unit tests supply the known topology for missing observations.

The allowance for floating-point order scales with binary64 epsilon and the
number of terms. For `n` selected planes allow `366 + 2n + 8` epsilons
relative for annual sums, covering a leap year, area products and conversions.
For day `d` allow `2n + 8d` epsilons relative including the recurrence, with
no absolute floor. The pinned comparison uses the full history bound for the
vector. Require identical null locations and exact zeros. Inputs include
single-precision simulation quantities promoted to doubles. Do not round
reports to historical text precision for acceptance.

[comparisons.txt](comparisons.txt) captures each run. Annual tuples give
maximum absolute difference, hill, water year, field, independent and native
values. Daily totals use compensated summation. Lines beginning `pin` give
field, calendar year, Julian day, reference, native, maximum absolute difference
and both period sums. Field units follow the [schema](../../run-files/v1/reporting.md#totalwatsed3-fields).
Sums of stocks and ratios are checksums. Fields without a difference are
omitted. The pinned implementation combines parallel partial sums. Last bits
and tied maxima can vary with reduction order. Only the disabled reservoir
difference in the [decision record](package.md) exceeds roundoff.

### Fixtures and publication

Small input hashes use SHA-256 of concatenated lines consisting of lowercase
SHA-256, two spaces, relative path and LF in Python sorted Path order. Exclude
output trees and generated `*.wq.csv`. Use the admitted groundwater file
before the deliberate mutation.

| Input root | Files | SHA-256 |
| --- | ---: | --- |
| cases/route-first | 23 | `0ae0294edfc0c165dc366c0a7b3712309e74d309584007d87eaaec109010e8ae` |
| cases/subsets/runs | 30 | `20ecffd54cfb05f35d9929bfa871e3055272b843213fb7af3a0b0176ecdb9b7d` |
| cases/inline/runs | 30 | `76939f2a34812326ee673e6d1c5165525edfc2d932ad7c8f97b3624d6043eebb` |

Grand Lake used hourly mode, soil 9003, no groundwater or WQ. The parent
had 20 Parquets and 315 fields with 173 descriptions, 191 unit keys and
189 nonempty units. [parent.json](parent.json) includes capabilities, row
and field counts and SHA-256 of each serialized PyArrow schema. At 92690.36 m²,
the two partial water years match the historical reference at printed precision.

| Days | P mm | Dp mm | Q mm | latqcc mm | ET mm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 273 | 361.5999977365136 | 1.0526400059461594 | 36.666465759277344 | 55.88714139908552 | 325.84817865390414 |
| 92 | 59.799999974668026 | 0 | 0 | 0 | 52.17976154570351 |

[process.py](process.py) stops the real standalone process after its first
fingerprint message. Routing starts and finishes while that process is stopped.
The reverse experiment stops routing after staging begins. SIGTERM in each
order leaves all published sibling hashes intact. The route retry follows
quarantine of its abandoned stage. Cooperative report cancellation left no
stage. Both retries, both orders and optional timing gave summary SHA-256
`9eff2916491ab7a0fcd7440a624c0e1b650c5b2fa121cd9775c44a7aff4fc5c1`.
Eleven initial files became 28, or 29 with outlet timing. Both collisions
failed without changing any output. The dry case has 1095 dates, an empty
H.ebe, zero delivery and 1023 null QRain values.

P11 uses soil 9002 and three planes of lengths 7.2, 3.6 and 3.6 m at
33.8 m width. Hill 1 uses daily mode and 2–4 hourly. Hill 2 uses default WQ,
hill 3 selects vertical N and mobile P with layer and OFE detail, 1 and 4 omit
WQ. The leap year produced 4392 WAT and SOIL rows each, 354 ELEMENT, 1464
PASS and 7320 WQ rows. After simulation the test invalidates the sidecar.
The report retains 200 mm, 0.04 and 0.01 per day. The fourth record is 1 ha.
One worker plus standalone and four reversed inline workers produced identical
output trees. The full report and five subsets ran concurrently.
The explicit outlet repeated ID 1 and matched the full report SHA-256
`68e0861a2aa84b1a492cfed0b96ec33d0d55af3349122204bef84149db45e56c`.
Existing, forbidden and missing-parent destinations failed. A fresh retry
reproduced the single-hill report. [Rust subprocess tests](../../../tests/reporting.rs)
also cover links, stale files, incomplete settings and inline failure.

| Audit index | IDs | Area m² | Runoff mm | Baseflow mm |
| --- | --- | ---: | ---: | ---: |
| 0 | 1 | 486.72 | 69.178452 | 247.330817 |
| 1 | 1, 2 | 973.44 | 39.943506 | 225.050726 |
| 2 | 4, 3 | 973.44 | 10.708560 | 202.770634 |
| 3 | 2, 3 | 973.44 | 10.708560 | 202.770634 |
| 4 | 4, 3, 1, 2, 1 | 1946.88 | 25.326033 | 213.910680 |

## Blackwood

Manual only. Follow the [revision 4 archive verification](../20261218_native_execution/methods.md#manual-blackwood).
SHA256SUMS hashed to
`9cb5aebe2517058ed55430944ea21481ec51fd033d18a8171ece2a1aad94c3d9`.
Every listed entry passed. The runs tree including the `./` prefix hashed to
`6157316233376f02cb191826f016b75763dcd13dbfc7637b6a7480fd2f7e14aa`.
Copy only runs. Use ascending lexical controls for the parent and reverse
lexical for the candidate. With `$archive` from that procedure, continue
from the independent check environment above.

```bash
for n in b0 b3; do
    mkdir "$s/$n"
    cp -R "$archive/runs" "$s/$n/"
done
(cd "$s/b0" && /usr/bin/time -v -o time "$base" hillslopes output runs/p[0-9]*.run.toml --threads 8)
(cd "$s/b3"
mapfile -t files < <(printf '%s\n' runs/p[0-9]*.run.toml|sort -r)
/usr/bin/time -v -o time "$bin" hillslopes output "${files[@]}" --threads 8 --progress-json >log 2>err
/usr/bin/time -v -o sumtime "$bin" totalwatsed3 output --progress-json >ag 2>agerr
python3 - <<'PY'
from pathlib import Path
for n,ids in [('all',range(625,0,-1)),('trib',[1,4,7,9,23,46,100,445,574]),('huge', list(range(1,626))*80)]:
 Path(f'{n}.toml').write_text(f"schema='wepp-forest-totalwatsed3-subset-v1'\nwepp_ids={list(ids)}")
PY
for n in all trib huge; do /usr/bin/time -v -o $n.time "$bin" totalwatsed3 output $n.toml $n.parquet; done
cmp all.parquet output/interchange/totalwatsed3.parquet
cmp huge.parquet all.parquet)
"$py" -B "$p/audit.py" "$s/b3/output" --parent "$s/b0/output" --gw 0 .04 0 --pin
"$py" -B "$p/audit.py" "$s/b3/output" --gw 0 .04 0 --pin \
    --subset "$s/b3/trib.parquet" --ids 1 4 7 9 23 46 100 445 574
```

Hourly soil 9002 inputs with initial 0 mm, baseflow 0.04/day and seepage 0
cover 1980–1986. There were 625 hills over 26543961.85 m², 1598125 rows
each for WAT, SOIL, PASS and PEAK, 140809 ELEMENT, 38284 EBE, 3125 LOSS,
5000 annual and 2557 summary rows. Generation digest
`71944198664351576f55c498ba2037bc3fb3fb8ac48e23d30cf58068b7293379`.
Using the small-fixture hash convention relative to output, the 633 parent
files hashed to `3b4d0e49e7ad9527c55315638ad2a44e4b8e41a849c2eedb6513c6b85da8ec61`
and 636 candidate files to `221f1ae9cdeef1fb5608743968e9c3c2ccc3d03e8fd41ce2561fb0bba5f5de92`.

Maximum annual difference on this run was hill 418, water year 1982, ET
1075.4111098373373 vs 1075.4111098373376 mm. Another reduction tied at hill
270 in 1984, 1053.170454345812 vs 1053.1704543458122 mm. Maximum daily named
runoff difference from the pin was 7.11 × 10⁻¹⁵ mm on 1982 day 179.
The nine-hill selection over 378895.37 m² independently yielded 138.363115 mm
runoff, 79.527958 mm baseflow and 3002.189945 kg delivered. All pinned
fields matched exactly on this selection.

| Command | Workers | Wall seconds | Peak RSS KiB | Output bytes |
| --- | ---: | ---: | ---: | ---: |
| Parent hillslopes | 8 | 15.75 | 198516 | 406930625 |
| Candidate hillslopes with progress | 8 | 16.58 | 196472 | 407197241 |
| Standalone full with progress | 1 | 6.84 | 18976 | 611452 |
| Explicit outlet reversed | 1 | 6.53 | 18800 | 611452 |
| 50000 entries, 241413 byte TOML | 1 | 6.70 | 20544 | 611452 |
| Nine hills | 1 | 2.67 | 19348 | 445114 |

Output bytes are logical file sizes. The staged products become the published
files by links. Standalone scratch held one report and no copied sources.
No staging tree remained on normal completion. The large selection repeated
all 625 IDs 80 times. Both outlet files matched the canonical bytes.
Hillslopes emitted 16799 lines in 875277 bytes, standalone 1520 in 102491.
Six alternating explicit outlet calls with fresh paths and drained stdout
gave medians 6.424 s quiet and 6.438 s with progress, about 0.23% more.
The longest interval through a progress record was under 0.0132 s.
These are local observations with warm files, without a throughput guarantee.

## Consumer qualification and minimal reproducer

The shared extension SHA-256 was
`0803db0fbea346792760eff535a1912010027d3f17c4739f41598874c49133ba`.
Run with the environment above. Both commands fail on the pin. The first
checks every file before returning nonzero. The second isolates one field list.

```bash
"$py" -B "$p/consumers.py" "$s/cases/timing/examples/run-files" "$multi" "$s/cases/inline" "$s/dry"
"$py" -B - "$grand/output/interchange" <<'PY'
import sys
import wepppyo3.wepp_interchange as w
x = next(x for x in w.catalog_scan(sys.argv[1]) if x["path"] == "H.wat.parquet")
print(x)
assert len(x["schema"]["fields"]) == 32
PY
```

| Original files | Files | Fields | Unit tags | Full matched | Refresh matched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Connected including tc_out | 23 | 409 | 284 | 0 | 23 |
| P11 with concurrent exports and retry | 16 | 729 | 632 | 0 | 16 |
| P11 inline | 10 | 255 | 194 | 0 | 10 |
| Dry | 9 | 240 | 184 | 0 | 9 |

Untouched files passed PyArrow inspection, nonempty descriptions, applicable
units, version markers and DuckDB row counts. The [field fingerprints](../../../tools/native_fields.json)
cover ordered types and annotations for fixed reports. WQ uses dynamic
measure fields and its own v2 schema. Directory refresh via
`_build_catalog_subset` preserved the exact ordered fields. Full
`_build_catalog` returned paths without schemas. The same failure preceded
revision 5. The pinned TotalWatSed3 reader on originals failed with
`Parquet error: Parquet error: Could not parse metadata: bad data`.
For the calculation comparison alone `audit.py --pin` rewrites each input in
a temporary directory, checks typed equality and runs the pinned calculation
with two workers. These copies do not qualify the reader.

A minimal Rust binary depending on `parquet = "=53.4.1"` exposes the error
that `wepp_interchange/src/catalog.rs::read_parquet_schema` suppresses via
`.ok()?`. Pass the original H.wat.parquet path as its first argument.

```rust
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
fn main() {
    let file = std::fs::File::open(std::env::args_os().nth(1).unwrap()).unwrap();
    println!("{:?}", ParquetRecordBatchReaderBuilder::try_new(file)
        .map(|b| b.schema().fields().len()));
}
```

In an isolated diagnostic copy of 53.4.1, printing the protocol error with
Debug in `src/file/metadata/reader.rs:613` and labeling the unknown union
arm in `src/format.rs:4482` identified `unknown ColumnOrder variant` on
all 23 connected files. The old reader recognizes only Thrift tag 1
(TYPEORDER). Forest's locked Parquet 60.2.0 writer calls
`ColumnOrder::column_order_for_type` in `src/file/metadata/writer.rs`.
Floating-point columns use tag 2 (IEEE_754_TOTAL_ORDER) in `src/basic.rs`.
The shared reader owner should update decoding, propagate failures and
compare Date32 formatting against PyArrow's `date32[day]` on full scan.

WaTAR's `load_hill_wat_dataframe` accepted hill 1 on fresh daily data with
365, 366 and 1095 rows and 32 columns. Each provenance proof matched the
WAT hash and the summary hash remained unchanged. Local NoDb logged a refused
Redis connection. No queue, AshPost or ash recalculation was exercised.
