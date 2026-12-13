# Sediment supply at the end of deposition

**All eight stops resolved in Rust.** The parent is
`6d7b09e954cbb03712255efffd3294dae494087a`. The correction is
`ba04c1942d8fd45afe2d608bb4fbd05084b603bd`. Forest
`81637c68638853aa1de213e8dcbb41cc07a29b1a` completed every deck.
Its production source is identical to the build at `e5c5790ce`.
No Forest change was needed.

## Diagnosis

ENRICH rejected more outgoing bulk load than the five classes
could supply. The check was right. In a deposition interval the
only additional source is delivered interrill sediment. With
normalized coordinates the upper bound is the entering load plus
`theta * (xbot - xtop)` when the incoming fractions and delivered
class shares each sum to one. Check every class separately too.
The correction leaves allocation, tolerances and input decks intact.

The [eight parent failures](supply_stops.csv) give the nondimensional
rejected and available loads. The same rows also show the **dimensional**
daily outputs on the first missing OFE-day, taken from the corrected
Rust and Forest histories. The parent has no full-period total on these
inputs. The three Denver decks have distinct management or road roles
and share a first stop.

| Input | OFE / year / Julian day | Failed operation | Rust / Forest sediment leaving (kg/m) |
| --- | --- | --- | ---: |
| Mallorca P14 | 1 / 18 / 269 | Short reach after deposition | 42.015824 / 41.852 |
| Mallorca P41 | 1 / 17 / 68 | Increasing-flow endpoint | 0.000294 / 0.000 |
| Broad site | 3 / 2002 / 22 | Increasing-flow endpoint | 3.72835e-8 / 0.000 |
| Charleston | 2 / 9 / 143 | Short reach after deposition | 2.178174 / 2.176 |
| Birmingham P1 | 2 / 6 / 328 | Short reach after deposition | 9.568591 / 9.569 |
| Denver 2711184 inbare, inveg and outrut open | 2 / 8 / 142 | Increasing-flow endpoint | 6.65819e-8 / 0.000 |

### Increasing-flow endpoint

Pinned openWEPP `ce22bcd`, direct_runtime/erosion_continuity.rs,
uses the earlier Newton loop. Forest src/depend.for safeguards
increasing flow with DEPBIS. If the endpoint rate is nonnegative,
the negative entry rate brackets a crossing. Rust now bisects when
the trial leaves the interval, the derivative vanishes or the
iteration limit is reached. The existing interior maximum and
decreasing-flow checks remain active.

At broad site the parent advanced to 0.05 and requested 0.04757453
from 5.23900286e-7 with zero interrill supply. Feeding the native
ROUTE operands to Rust isolates the solve from earlier history.
Forest returns 2.69187979e-7 as the normalized end coordinate,
with 5.12258396e-7 leaving from 5.23880033e-7 entering. Rust now
agrees within the printed REAL precision. The matched test also
checks Denver and P41. On P41 the uncorrected matched call gave
0.0740674747 at 0.222300006. Forest ends at 0.222202525 and
returns 0.073989138.

### Short below-critical reach

Forest src/erod.for EROSTEP tests the downstream trial before
EROCROSS tests the anchor. A DEPEND residual within 0.001 can leave
load just above capacity at entry to a rising reach. Rust restarted
deposition immediately at that anchor even when the next trial
was admissible. The erroneous deposition tail then added mass.

For a short reach with no rill detachment Rust now tests the linear
load against capacity downstream. It retains the interior maximum
of load minus capacity, so a genuine intermediate overload still
triggers deposition even when capacity recovers. A negative raw
inlet capacity and a sustained overload still select immediate
deposition. At Charleston the matched native trial carries
0.0870125368 unchanged from 0.0001 to 0.0022906072 with zero
interrill input. The parent instead reported a new onset at 0.0001.
Birmingham also carries the original load. P14 adds exactly the
interrill contribution. Both groups of matched tests failed before
the change. Enabling just the DEPEND correction completed five
of the eight runs.

## Replay and limits

The [run list](supply_runs.txt) refers to the
[vendored inventory](../../../diagnostics/hillslopes/inventory.csv).
Use every sidecar and all preceding years. The two Mallorca inputs
use soil 7778 and management 98.4. The six road inputs use V9002 and
97.3. All eight use KSFLAG 0 and hourly balance without chemistry.
The other 20 inputs were previously successful and changed daily
stdout in the full archive comparison.

- The [paired results](supply_metrics.csv) cover 127,106 OFE-days
  on the eight recovered histories and 649,792 across all 28.
  Keys are OFE, calendar year and Julian day. The comparison uses
  daily WAT Q in mm with seven decimals in scientific notation and
  ELEMENT SedLeave at 0.001 kg/m. Absent ELEMENT events count as
  zero reported sediment. Rust uses round-trip decimals. The CSV
  reports the maximum absolute daily difference, both values and
  full-period sums. Sums across OFEs can repeat routed sediment or
  water. Outlet rows use only the last OFE.
- The [20 controls](supply_controls.csv) changed 142 rows, solely
  in sediment. The largest change was 0.00002343 kg/m on P584,
  OFE 3 in 2022 day 308. Both values round to Forest's 0.087 kg/m.
  On earlier partial runs, all non-sediment fields also matched
  through the last emitted row.
- All 1,541 deposition allocations across these 28 histories passed
  an independent check of nonnegative fractions, unit sum and each
  class supply, including 911 on the recovered histories. Diagnostic
  Rust output matched the ordinary daily CSV byte for byte. The
  Forest observer preserved all native output files on the eight.
- Across the archive, 1,670 of 1,674 runs completed, covering
  12,112,664 OFE-days. No new stop appeared. All 340 ordinary tests
  passed with three ignored. Formatting passed and Clippy completed
  with warnings.

Residual model differences remain. Denver inbare and outrut differ
by 1.948524 kg/m on OFE 2, year 16 day 127. The outlet on that date
has 0.66705 mm runoff in Rust and zero in Forest. Charleston outlet
sediment totals 349.6293 versus 343.556 kg/m over 16 years. The
largest daily gap there is 1.695729 kg/m in year 4 day 215.
Attributing these differences requires a separate comparison of
hydraulic inputs and sediment states. See [remaining work](package.md#remaining-work).

## Reproduce

Run in Bash from the Rust repository root with `FOREST` set to a
Forest checkout containing the merge. The [manual replay](supply.py)
stages independent copies. Run the Rust commands from the revision
containing this report for the corrected code.

```bash
set -e
p=docs/work-packages/20261213_hillslope_support
work=$(mktemp -d)
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
git -C "$FOREST" archive 81637c686 src fpm-src | tar -xC "$work"
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
mkdir "$work/parent"
git archive 6d7b09e Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/parent"
(cd "$work/parent" && cargo build --release --locked)
parent="$work/parent/target/release/wepp-forest-rs"
cargo fmt --all --check
cargo test --locked --lib flux_tests::supply_
cargo test --workspace --locked
cargo build --release --locked
python3 -B "$p/supply.py" "$work/paired" "$work/src/wepp_hill" "$parent"
for name in stops controls metrics; do
    diff "$p/supply_$name.csv" "$work/paired/$name.csv"
done
```

For an independent audit apply the [Forest observer](supply_observer.patch)
and [Rust allocation assertions](supply_check.patch) in scratch.
DEND records year, day, OFE, segment, bounds, capacity coefficients,
inlet rate, phi, theta, ktrato, qostar, entering load and the DEPEND
result. BULK gives the segment bounds, entering and outgoing loads and
summed class supplies. SHORT reports EROSTEP bounds, capacity coefficients,
ktrato, rill erodibility, theta, entering and trial loads and the onset
flag. The first eight indices follow the order of the run list.

```bash
patch -d "$work" -p1 --fuzz=0 < "$p/supply_observer.patch"
make -C "$work/src" -j8 wepp_hill
mkdir "$work/check"
git archive ba04c19 Cargo.toml Cargo.lock examples src third_party | tar -xC "$work/check"
patch -d "$work/check" -p1 --fuzz=0 < "$p/supply_check.patch"
(cd "$work/check" && cargo build --release --locked)
python3 -B "$p/supply.py" "$work/audit" "$work/src/wepp_hill" "$parent" \
    --rust "$work/check/target/release/wepp-forest-rs"
grep -h '^ALLOC ' "$work"/audit/fixed/*/case/log | wc -l
for i in {0..27}; do
    cmp "$work/paired/fixed/$i/case/daily.csv" "$work/audit/fixed/$i/case/daily.csv"
done
for i in {0..7}; do
    diff -qr "$work/paired/native/$i/case/output" "$work/audit/native/$i/case/output"
done
grep -E 'DEND +2002 +22 +3 +2 ' "$work/audit/native/2/case/log"
grep -E 'SHORT +9 +143 +2 ' "$work/audit/native/3/case/log"
```
