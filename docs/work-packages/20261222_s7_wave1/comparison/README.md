# Hillslope comparison

Open [hillslopes.html](../hillslopes.html) locally. Only that file is
needed. The report starts on 1143 with the same dates in each OFE
column. Drag to zoom, click to pin, or jump to a large daily difference.
Switch to **Hill outlet** for the pass series. Export preserves daily
values for the selected window across all OFEs and models.

## Inputs

The [eight benchmark histories](../../20261221_hydrology_architecture/cases.csv)
and [Kamloops hill 45](../../20261222_kamloops/inputs.sha256) span
26,300 hill-days and 76,708 OFE-days per model. All 27 runs started on
the first day. Management, climate, soil, slope and text sidecars were
matched across models. Both Rust runs retained the P11 chemistry inputs.
The separate comparison uses the requested historical Fortran release.
The [S7 runtime results](../package.md) retain their original native
reference.

| Model | Executable | Revision |
|---|---|---|
| Fortran | `wepp_260430_hill` | `dac3c950d8b16cc73774bf5ce2e7e11f80baac70` |
| Production Rust | [1.3.3 Linux release](../../../../release/records/wepp_forest_rs_261222.json) | `65990305d76f8aa5065e3ba4a43a6e104ea957c2` |
| Candidate Rust | S7 with distributed hydrology | `03c3fd2206c14d7ade0f51c884aa5ccb2468a1f1` |

Candidate outputs matched all 92 [pre-integration products](../../20261222_s5_coupled/products.csv)
byte for byte. The independent hill 45 candidate pass also matched
the S7 connected run. The report lists the executable and input hashes.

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
decks, the Kamloops run and the pinned S7 release build. The scratch
directory used here was `/home/workdir/hcompare-GM97Dnac`. From the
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
and WebKit with network access disabled for interactions. All nine
histories, linked cursors, zoom, OFE selection, comparison modes and
CSV export worked. Both browsers exported identical 39,456-row daily
CSVs for 1143. The daily rows reproduced all five hill summary fields
for each model.
