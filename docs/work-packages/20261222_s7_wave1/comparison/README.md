# Hillslope comparison

[Event correlation](../events.html) · [Findings and methods](events.md)

Open [hillslopes.html](../hillslopes.html) locally. Only that file is
needed. The report opens on H2637 with all 19 OFEs. Each row shares one
vertical scale across the displayed elements and models. The date range
above the chart applies to every column. Select an OFE header to expand
it and select it again to restore all columns. Drag to zoom, click to pin,
or jump to a large daily difference.
Switch to **Hill outlet** for the pass series. Export preserves daily
values for the selected window across all OFEs and models.

## Inputs

The [eight benchmark histories](../../20261221_hydrology_architecture/cases.csv),
[Kamloops hill 45](../../20261222_kamloops/inputs.sha256) and
[H2637](https://github.com/wepp-in-the-woods/wepp-forest/tree/b03b7b644b81e961e775778fec672f6aa5e6e8e7/docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/artifacts/replays/with_wepp_ui/runs)
span 38,719 hill-days and 312,669 OFE-days per model. All 30 runs started on
the first day. Management, climate, soil, slope and text sidecars were
matched across models. Both Rust runs retained the P11 chemistry inputs.
The separate comparison uses the requested historical Fortran release.
The [S7 runtime results](../package.md) retain their original native
reference.

| Model | Executable | Revision |
|---|---|---|
| Fortran | `wepp_260430_hill` | `dac3c950d8b16cc73774bf5ce2e7e11f80baac70` |
| Production Rust | [1.3.3 Linux release](../../../../release/records/wepp_forest_rs_261222.json) | `65990305d76f8aa5065e3ba4a43a6e104ea957c2` |
| Candidate Rust | S7 with the deposition boundary fixes | `d5a72f2b6fba5d9b5816e6fe548aa55c53f6eefe` |

## H2637 and the two deposition boundaries

The archived hourly deck includes `wepp_ui.txt`, 19 elements of 26.11 m
each, 416.3 m width, soil version 9002 and 34 years from 1987 through
2020. The report uses the corrected candidate for every hill.
The historical comparison executable remains 260430. The separate
routine checks below use Forest `b96bfced`.

* At 1987/032 minute 361 on OFE 7 the original S7 run stopped with
  sediment leaving without water. At the dry toe, the polynomial
  left dimensionless load 8.87765290351074e-16. Use the strict wet
  interval from [DEPOS](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/depos.for#L99).
  At the endpoint the rate, load and capacity are zero.
* After that correction the run reached 1988/040 minute 321 on OFE 9.
  At normalized inflow 4.776914444193889e-8, the old guard erased the
  inlet condition and shifted a wet coordinate across zero. A fractional
  power then returned NaN. Keep the true wet coordinate and preserve
  the inlet rate, as in [DEPEQS](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/depeqs.for#L54).
  The origin uses the analytic limit.

Both focused tests failed on `6a890bb4`. With the same inputs the compiled
Forest routines and corrected Rust returned zero dry load and rate,
and reproduced an imposed wet inlet rate of −1. Run
`cargo test --locked --lib h2637` to reproduce the Rust checks.
No erosion coefficients or process relationships changed.

The original nine hills retained identical daily report values.
Of the 92 [pre-integration products](../../20261222_s5_coupled/products.csv),
91 matched byte for byte. Decoding 1143's changed HBP with the
[S5 checker](../../20261222_s5_coupled/pass.rs) isolated two class masses in
zero-based ten-minute bin 17 on 2021/013. The largest change was
1.735 × 10⁻¹⁸ kg in class 1, from 0.003185271347949902 to
0.0031852713479499036 kg. Water and daily sediment totals were identical.
Hill 45 still matched the S7 connected pass. The report lists executable
and input hashes.

The release build used for replay preceded the addition of the focused
tests and a source comment. The final rebuild and the replay executable
have identical loadable bytes after excluding the ELF build ID
(`objcopy -O binary -R .note.gnu.build-id`, SHA-256
`c4cf8f34fa316a81b4ae9174ff64be5158124d15857a979db87809b39b445286`).
The workspace test run passed 657 tests and ignored five.

### H2637 results

Across 12,419 days the hill passes recorded 25,331,187 m³ in Fortran,
9,343,582 m³ in production Rust and 9,343,140 m³ in the candidate.
Export was 3,674.85, 1,350.43 and 1,323.31 t respectively. The
[full-precision totals](histories.csv) use the values as reported.
The largest absolute daily OFE differences from the candidate were

| Reference | Measure | Date | OFE | Reference value | Candidate value |
|---|---|---|---:|---:|---:|
| Fortran | Runoff (mm) | 1996-02-06 | 19 | 2709.141 | 151.24185 |
| Fortran | Peak (mm/h) | 1996-02-06 | 19 | 112.881 | 7.44826 |
| Fortran | Sediment leaving (kg/m) | 1996-02-06 | 19 | 729.540 | 86.31761 |
| Production Rust | Runoff (mm) | 1993-03-16 | 1 | 0.85429 | 16.22670 |
| Production Rust | Peak (mm/h) | 2013-12-03 | 2 | 0 | 6.22383 |
| Production Rust | Sediment leaving (kg/m) | 2006-11-07 | 19 | 52.75030 | 65.00505 |

## Reading the series

The OFE panels show WAT Q, ELEMENT PeakRO and ELEMENT SedLeave.
PeakRO keeps each model's own definition. It excludes Rust's separate
five-minute estimate. Treat small printed zeros cautiously. Fortran
ELEMENT reports three decimal places. Load change is the difference
between two adjacent outgoing loads per unit width on the same date.
A midnight transfer can influence this difference. No gross OFE
detachment or deposition can be inferred from these fields alone.

The [hill totals](histories.csv) use pass volumes, peak discharge,
class concentrations and sediment budgets. Fortran 260430
[WSHpas](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/wshpas.for#L155)
requires 1 mm of terminal runoff for a surface event. On Kamloops
hill 45, WAT Q measured 0.002232654 and 0.002182491 mm on days 208
and 314 in 2060. Both pass records are NO EVENT. The report flags
such omissions in the selected period. Fortran passes also omit
internal sediment activity on days without a surface event.

For 1143 over 2020–2025, the passes delivered 137.88 t in Fortran,
3,452.76 t in production Rust and 3,493.86 t in S7. Maximum reported
discharge was 0.99345, 0.207095 and 0.168392 m³/s respectively.
The historical model and the two Rust models differ in more than
their erosion coupling. This comparison alone cannot establish field
accuracy or isolate a cause.

## Rebuild on forest

Use the repository Python environment with PyArrow, the archived
decks, the Kamloops run, the Forest repository and the corrected candidate. The scratch
directory used here was `/home/workdir/hcompare-GM97Dnac/wet`. From the
repository root with the S7 model sources, run

```bash
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s7_wave1
w=$(mktemp -d)
mkdir "$w/production" "$w/candidate"
git -C ../wepp-forest show dac3c950d8b16cc73774bf5ce2e7e11f80baac70:release/wepp_260430_hill > "$w/native"
chmod +x "$w/native"
gh release download wepp_forest_rs_261222 --repo wepp-in-the-woods/wepp-forest-rs \
    -p '*x86_64-unknown-linux-gnu.tar.gz' -D "$w/production"
archive="$w/production/wepp_forest_rs_261222-x86_64-unknown-linux-gnu.tar.gz"
echo "0056781368cb8083123e27fbd5907025b936d6f6f969b709e936330ddb7165af  $archive" | sha256sum -c -
tar -xzf "$archive" -C "$w/production"
cp "$w/production/wepp_forest_rs_261222/wepp_forest_rs_261222_hill" "$w/production/model"
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$w/candidate/model"
"$p" -B "$s/comparison/replay.py" "$w"
"$p" -B "$s/comparison/build.py" "$w"
```

The [builder](build.py) checks unique dates, calendar coverage,
runoff agreement and element coverage on wet days. Its sparse arrays
omit only all-zero observations. The [viewer template](viewer.html)
is a build input. The generated report was checked locally in Chromium
and WebKit with network access disabled for interactions. All ten
histories, linked cursors, zoom, OFE selection, comparison modes and
CSV export worked. Both browsers showed three shared axes and 57 adjoining
panels for H2637. Exports matched byte for byte across browsers with
745,140 daily rows for H2637 and 39,456 for 1143. The daily rows reproduced all five hill summary fields
for each model.
