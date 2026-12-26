# N3 · Hourly pack integration

26 December 2026 · [Package](../package.md) · [Run-file contract](../../../run-files/v1/README.md#select-a-snowpack) · [Evaluation freeze](../qualification.md#evaluation-freeze)

**Forest `3fe2067c` supports the fixed-albedo hourly pack as an opt-in.**
The parent is `30a13414`. The existing pack and RST remain the defaults.
No calibration, additional process or change to precipitation was
included. These checks establish compatibility and conservation. They
cannot establish predictive skill at a gauge or station.

## Blackwood hillslope 14

[All OFEs and both precisions](blackwood.csv) · [Largest daily changes and paired totals](differences.csv) · [January storm by hour](event.csv)

Run the [S12 fixture](../../../../tests/fixtures/snow.md#blackwood-controls)
from 1 January 1980 through 31 December 2025 in each case. Preserve
its precipitation ×1.20, RST −1.5 °C, hourly soil balance and eight OFEs.
Each replay has 134,416 daily OFE records. With the selector omitted
or explicitly `legacy_forest`, every published output file including
the binary pass was byte-identical to the corresponding parent in each
precision. This comparison isolates a single hillslope.

| Distributed comparison | Peak SWE range, mm | Days with closing snow | Terminal SWE, mm |
|---|---:|---:|---:|
| Legacy, RST | 886–938 | 4,698–5,350 | 0 |
| Hourly, RST | 563–603 | 3,268–3,950 | 0 |
| Hourly, H–P at zero offset | 979–1,052 | 5,421–5,982 | 29.56–34.02 |

H–P more than offset the peak storage decrease seen when switching
packs at fixed RST. On OFE 3, day 122 of 1983, hourly H–P closed at
823.81 mm versus 9.46 mm for legacy RST. Both had zero precipitation
that day. Their opening stocks were already 837.72 and 27.32 mm.
Large differences can develop well before a target date.

**8 January 2017, OFE 3.** The largest pack-only daily release change
occurred during rain on snow. The supplied storm contained 130.20 mm
over 5.30 h with daily minimum and maximum 0.7 and 6.9 °C. WINTER
delivered five equal 26.04 mm arrivals in slots 7–11 in all three runs.

| Treatment | Opening SWE | Rain | Snow | Melt | Released | Closing SWE |
|---|---:|---:|---:|---:|---:|---:|
| Legacy RST | 134.940 | 130.200 | 0 | — | 0 | 265.140 |
| Hourly RST | 137.877 | 130.200 | 0 | 14.374 | 144.574 | 123.503 |
| Hourly H–P | 223.542 | 127.787 | 2.413 | 13.955 | 141.742 | 212.000 |

All values are mm water. Legacy retained the entire rain input as
pack water. The hourly runs had zero refreezing and released rain plus
melt. The legacy trace supplies the phase flag and opening stocks.
Daily RM is exactly zero and releases are nonnegative, so each legacy
hour has zero release. Legacy internal melt and refreezing are left
blank. The candidate trace supplies these quantities directly.
OFE 3 reported zero Q in all three cases. Closing total soil water
was 50.20, 147.84 and 143.90 mm respectively. Snow delivery alone
cannot predict flood response.

Daily tables use calendar year, Julian day and OFE. P, Snow-Water,
RM, Q and SoilWaterTotal are mm. SWE and soil water sums in
[the comparison table](differences.csv) are stock-days, not volumes.
`primary` is distributed. `S` means corresponding standard and
`legacy` means distributed legacy RST. The largest D versus S daily
SWE difference across the hourly cases was 0.00165 mm on OFE 7,
day 117 of 1993, 309.92511 versus 309.92346 mm with H–P.
Across the three treatments the absolute full-period P minus RM
minus terminal SWE was below 0.0001 mm in D and 0.010 mm in S.
The tables round to the report precision. The distributed H–P
internal whole-hill balance drift was 6.16e−10 m³ over 16,802 days.

## Connected controls

[Full comparison and balances](connected.csv) · [Hill hours](january-h.csv) · [Channel hours](january-w.csv)

The one-year Grand Lake text example includes an 80 mm opening storm.
The [v3 fixture](../../../../tests/fixtures/climate-v3/site.cli.parquet)
supplies two years of embedded air and daily RH extrema. Use one
hillslope with the example channel, regenerated passes, default RST
0 °C and H–P offset 0 °C. In the table, `h` identifies the hill and
`w` the channel plane. D and S select hillslope precision. Channels
always use standard precision. Outlet and budget values repeat on
both rows of a pair and must be counted once.

| Grand Lake, D | Hill winter days | Channel winter days | Hill winter arrivals, mm | Hill snowfall, mm | Outlet volume, m³ |
|---|---:|---:|---:|---:|---:|
| Omitted legacy RST | 215 | 220 | 159.0 | 79.74 | 8,694.09 |
| H–P only | 222 | 224 | 176.1 | 117.68 | 8,681.01 |
| Hourly pack only | 213 | 218 | 159.0 | 79.74 | 8,839.91 |
| Both | 216 | 220 | 161.2 | 117.68 | 8,835.92 |

Preserving WINTER's dispatch rule allows different histories to
change its activation. Under H–P, changing packs changed the water
entering WINTER in 13 hillslope hours (14.9 mm absolute change)
and 10 channel hours (14.3 mm). These are differences in the winter
path. The annual weather still supplied 421.4 mm. Compare total
precipitation, omitted traces, storage and liquid together. At fixed
RST the accepted hourly sequences agreed despite different dispatch
counts. All four D runs had a 2.0503 m³/s peak and 4,914.50 kg
sediment export. This case provides little evidence about sensitivity
of storm sediment to snow.

The v3 histories had 585 WINTER days in both roles with identical
arrivals across cases. On 3 January 2019 at −1 °C, H–P with the hourly
pack received 7.25 mm. The open channel carried 3.625 mm by hour 8
and exhausted its ice by hour 15. The hillslope retained 5.851 mm
and released 1.399 mm. Both histories show refreezing before daytime
melt. The hourly files use metres of water, hours 1–24, air °C and
cold content in metres of melt equivalent. Channel and hill geometry
and cover differ. A zero daily stock can conceal a transient pack.

### Accounting and verification

* [WINTER checks](../../../../src/continuous/winter_hourly_tests.rs)
  compare a prescribed two-day fractional storm against independent
  hourly calls to the N1 column, including midnight, cold carry,
  compaction and each opening frost state. The first callback receives
  INIDAT 100 kg/m³ before density is derived from rounded stocks.
  Initial 2 cm at 0 °C gives 2 mm SWE. Tests check the RST neighbors
  and arrival-hour exhaustion, cover, wind, low-range solar distribution,
  frost radiation and unsupported geometry. The warm initial temperature
  remains an assumption. No field inference is drawn from spin-up.
* [Private instrumentation](instrument.py) records arrivals and the
  [N1 heat terms](../n1/README.md#heat-accounting) in a scratch build.
  Verify that all files match the uninstrumented run. Each hour,
  check partition, opening plus arrivals against closing plus release,
  snowfall plus freezing less melting against change in ice, and signed
  heat including change in cold content. Maximum absolute water and heat
  residuals in mm equivalent were 1.74e−15 and 8.68e−16 on D hills,
  4.08e−7 and 2.23e−7 on S hills and 4.66e−7 and 2.02e−7 on channels.
  Across these controls maximum network daily water and sediment
  residuals were 8.49e−5 m³ and 7.28e−12 kg.
* [Connected replay](connected.py) checks omitted and explicit legacy,
  parent compatibility including H–P, implicit and explicit candidate
  controls, one and three workers, inherited settings and rejected
  CLI overrides. With a fixed H–P legacy pass, switching only the
  channel pack preserved the pass bytes and changed local snow.
  With channel controls fixed, local P, SWE and RM matched across
  different passes. Changing hill runon can change channel soil,
  flow and frost. Those fields should respond.
* The locked Rust workspace passed 713 tests with 5 ignored in
  57.2 s. The six new hourly checks took under 0.01 s together after
  compilation. The [reader check](../../../../tests/run_files.rs)
  took 0.02 s and covers wrong models, duplicate settings, aliases,
  precision, invalid controls and incompatible legacy inputs. Formatting,
  the release build and 59 Python tests passed. Manual connected
  verification took about 48 s plus a separate 76 s scratch build.
  Individual 46-year replays took 4–31 s on this host with concurrent
  work. These timings are for planning only.

## Reproduction

Use the [analysis environment](../../../python.md) and a checkout
with the N3 evidence. For exact reproduction use the source at
`3fe2067c` with these scripts. Keep the scratch runs outside the tree.

```sh
set -e
n=docs/work-packages/20261226_hourly_snowpack/n3
work=$(mktemp -d)
mkdir "$work/parent"
git archive 30a13414 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$work/parent"
(cd "$work/parent" && cargo build --locked --release)
parent="$work/parent/target/release/wepp-forest-rs"
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --locked --release
exe="$PWD/target/release/wepp-forest-rs"
sha256sum --quiet -c tests/fixtures/snow.sha256
.venv/bin/python -B docs/work-packages/20261223_blackwood_snow/baseline.py
.venv/bin/python -B "$n/verify.py" "$work/real" "$parent" "$exe"
for k in omitted hourly hp
do
    (cd "$work/real/p14-D-$k" && "$exe" run h.toml --trace 38 8 >/dev/null 2>jan.log)
done
.venv/bin/python -B "$n/event.py" "$work/real"
.venv/bin/python -B "$n/instrument.py" "$work/trace"
.venv/bin/python -B "$n/connected.py" "$work/small" "$parent" "$exe" "$work/trace/target/release/wepp-forest-rs"
for f in blackwood differences event
do
    cmp "$work/real/$f.csv" "$n/$f.csv"
done
for f in connected january-h january-w
do
    cmp "$work/small/$f.csv" "$n/$f.csv"
done
```

Trace year 38 is calendar 2017. Retain the original full history.
The [fixture manifest](../../../../tests/fixtures/snow.sha256), S13
baseline, [air snapshot](../../20261223_blackwood_snow/air/snapshot.sha256)
and [ASO files](../../20261223_blackwood_snow/spatial/aso.sha256)
were checked before handoff. The station and basin evaluation
remains separate from this integration exercise.
