# N4 · Rust frost withdrawal repair

26 December 2026 · Forest Rust `69ba651b` · [Diagnosis](README.md) · [Original N4](../n4/README.md) · [Native defect ledger](https://github.com/wepp-in-the-woods/wepp-forest/blob/1f0a4db110e88b3fada7465a6f819d2b1eb31328/docs/wepp-forest-defect-ledger-2026-12-13.md#frost-withdrawal-at-the-dry-limit)

**All 112 frozen station histories completed.** Both Rust precisions
now keep the withdrawal in the layer that requested it. All 56
distributed histories passed all five water audits with the original
bounds. The matching native Forest defect remains open. The default
branch change there is documentation only.

## Why the result changes

[Ingress](../../../../src/continuous/frost.rs#L175) still draws on
the liquid reserve, then on water above field capacity. The remaining
withdrawal is distributed across open thickness in the usual order.
Only when the last open cell cannot meet the demand does the code
revisit earlier cells, nearest first. Each supplies at most the liquid
above its dry point on its unfrozen thickness. No ice moves in the
transfer. Removing the profile-wide deficit prevents the next layer
from paying the difference. The reverse order preserves the original
allocation wherever the forward pass could fund the withdrawal.

* The new Niwot regression failed against parent `54a5c67c` in both
  precisions. Distributed returned 0.320912183 mm against a layer 3
  target of 0.310712232 mm. Standard returned 0.32091222 against
  0.31071223 mm. The fixed tests recover the supplied target to
  arithmetic precision, including a separate partially frozen case
  with reserve, dry cells and multiple donors.
* The [native control](https://github.com/wepp-in-the-woods/wepp-forest/blob/1f0a4db110e88b3fada7465a6f819d2b1eb31328/docs/wepp-forest-defect-ledger-2026-12-13.md#frost-withdrawal-at-the-dry-limit)
  on `db053dbdf` and `95067434e` returned 0.0234375 m for a target of
  0.015625 m when the last cell was dry. Reversing the cells recovered
  the target. This exactly representable example isolates the order
  dependence. The [full Niwot input](niwot.in) and [native results](native.txt)
  remain available. No native station histories were simulated.
* Workspace tests passed (717 passed, 5 ignored). The rebuilt release
  executable completed the [12 previously failed histories](repaired.csv)
  covering 188,476 simulated days. The largest absolute daily hillslope
  residual was 5.75 × 10⁻¹⁰ m³. Their pass files and interchange outputs
  matched the scratch instrumented runs byte for byte.

## Effect on the station comparison

The full repeat covers 1,829,232 days, including warmup and sensitivities.
The [frozen design](../n4/plan.md), site weather, controls and observation
dates are unchanged. Compare [station scores](updated/sites.csv),
[group scores](updated/summary.csv), [paired intervals](updated/intervals.csv)
and [water audits](updated/audit.csv). The original interactive report
retains the first experiment and its failed cases.

| Smoothed air, distributed | Sites | Legacy SWE MAE | Phase only | Pack only | Both |
|---|---:|---:|---:|---:|---:|
| Tahoe | 4 | 117.6 | 326.7 | 120.2 | 116.7 |
| Expansion | 5 | 135.7 | 129.2 | 294.1 | 238.0 |

Units are mm SWE. The increase of 102.3 mm with both changes at the
five expansion stations has a paired 95% winter interval of +90.3 to
+113.7 mm. The earlier distributed estimate used only Mica Creek and
Paradise. The new five-site result confirms the original standard-mode
finding. The frost repair does not explain the SWE deficit.

For the 100 histories that completed before repair, **all daily WAT SWE
and liquid delivery values were unchanged**. All 64 Tahoe water tables
matched exactly. All 36 previously completed expansion histories changed
soil stocks. Runoff changed in 28. Even a history that passed the profile
balance could contain a transfer between layers.

[Daily maxima and full-history sums](changes.csv) match OFE, year and
Julian day. Values are mm, stock sums are mm-days and differences are
repaired minus original. The largest daily runoff change was at Snowbird,
standard legacy, OFE 1 on day 156 of 2010, from 0.613239 to 0.338506 mm.
Full-history runoff there fell from 6494.496 to 6491.401 mm. The largest
distributed change among previously completed runs was at Paradise,
both, OFE 1 on day 176 of 1982, from 12.847043 to 12.837599 mm. Total
runoff changed from 1510.707 to 1510.697 mm.

## Reproduce

Use the [N4 environment](../n4/README.md#reproduce-offline), the
repaired Rust source and fresh scratch directories. The direct replay
verifies the original deck hashes and requires full histories. Keep
the paired reanalysis separate from the original study files.

~~~bash
set -e
n=docs/work-packages/20261226_hourly_snowpack
r="$n/frost"
q="$n/n4"
w=$(mktemp -d)
py=.venv/bin/python
cargo test --workspace --locked
cargo build --locked --release
"$py" -B "$q/stage.py" "$w/direct" /workdir/cligen-rs-observed-hourly
cp -a "$w/direct" "$w/series"
"$py" -B "$r/replay.py" "$w/direct" target/release/wepp-forest-rs
mkdir "$w/analysis"
cp "$q"/*.py "$q"/*.csv "$q/inputs.sha256" "$w/analysis/"
sed -i 's/3fe2067c/69ba651b/g' "$w/analysis/instrument.py"
"$py" -B "$w/analysis/instrument.py" "$w/trace"
"$py" -B "$w/analysis/replay.py" "$w/series" "$w/trace/target/release/wepp-forest-rs" 16
for script in collect score; do "$py" -B "$w/analysis/$script.py" "$w/series"; done
for csv in sites summary intervals audit; do cmp "$w/analysis/$csv.csv" "$r/updated/$csv.csv"; done
~~~

For the change table, supply the original N4 output directory from
the original replay and the new series directory to
`compare.py ORIGINAL/main REPEAT/series` in the same Python environment.
