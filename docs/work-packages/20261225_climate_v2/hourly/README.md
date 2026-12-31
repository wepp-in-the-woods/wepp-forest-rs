# Embedded hourly air and daily reconstruction

25 December 2026 · Forest `ef58062a` against `956c0e30` · cligen-rs `b63800b`
on `feat/observed-hourly-parquet` · Airport comparison 2021–2025

[Climate package](../package.md) · [Run files](../../../run-files/v1/README.md#climate-parquet-v3) ·
[Airport scores](airports.csv) · [Seasonal exposure](seasons.csv) ·
[Paired differences](paired.csv) · [Connected runs](connected.txt)

## Decision

Use v3 when the project supplies an hourly temperature series. Retain
the [smoothed default](../daily/README.md) for daily inputs. **Keep
ERA5-Land experimental for Blackwood.** It improved wet-hour air near
freezing at every airport, but the phase benefit depended on the site
and phase rule. At Lake Tahoe Airport the embedded series also missed
more of the observed spring warmth.

Before considering a change for Blackwood, compare the two temperature
sources at the four snow stations with identical daily forcing and
unchanged S12 settings. Check dates of peak SWE, loss after peak and
snow disappearance against observations. Separate the phase and melt
responses before refitting anything. This study leaves Blackwood, storm
timing, other hourly variables, ET and calibration unchanged.

## Observations

| Airport | Wet air MAE daily → embedded (°C) | Correct H–P reports daily → embedded | Reports |
|---|---:|---:|---:|
| Lake Tahoe | 1.612 → 1.308 | 800 → 824 | 1,065 |
| Reno | 1.706 → 1.632 | 359 → 354 | 445 |
| Medford | 1.108 → 1.017 | 383 → 386 | 445 |
| Bozeman | 1.803 → 1.633 | 362 → 367 | 470 |
| Salt Lake City | 1.910 → 1.595 | 567 → 556 | 725 |
| Burlington | 1.322 → 0.878 | 629 → 681 | 819 |
| **Pooled** | **1.585 → 1.317** | **3,100 → 3,168** | **3,969** |

Air error covers 4,748 hours with positive measured precipitation and
observed air from −3 through +5 °C. The subset with unambiguous rain
or snow codes gives the phase score. Use the same daily H4 humidity
endpoints and zero-offset hourly Harder–Pomeroy (H–P). Classify snow
when the fraction reaches 0.5. With embedded air, rain hits increased
from 1,538 to 1,604 of 1,796. Snow hits increased from 1,562 to 1,564
of 2,173. The Tahoe gain comprised 23 rain reports and one snow report.

Pooled accuracy rose from 78.11% to 79.82%. The paired difference
was +1.71 percentage points (95% interval +0.30 to +3.11). Burlington
accounted for 52 of the 68 net additional hits. Excluding it as an
exploratory check gives +0.51 points (−0.80 to +1.85). The wet-hour air
improvement remained 0.22 °C (0.11 to 0.36) without Burlington. The
[paired calculation](../solar/paired.py) resamples whole year-months
across stations together in 10,000 draws. It conditions on these sites,
models and observed years. The data informed earlier experiments.

For the **default RST threshold of 0 °C**, hits fell from 2,595 to
2,587 on the same 3,969 reports. At the [S12 threshold](../../20261223_blackwood_snow/calibration/README.md)
of −1.5 °C, hits fell from 2,221 to 2,141. RST classifies snow at or
below the threshold. These diagnostic classifications use observed
precipitation hours without a winter activation gate. They cannot
establish snowfall amount, snowpack or streamflow response.

### Why the melt check matters

| Mean absolute error | Daily v2 | Embedded v3 |
|---|---:|---:|
| All 237,336 air temperatures (°C) | 1.309 | 1.352 |
| Daily freezing degree-hours (°C·h) | 2.88 | 2.80 |
| Daily thawing degree-hours (°C·h) | 10.81 | 13.34 |
| March–May thawing degree-hours (°C·h) | 10.92 | 13.21 |
| Tahoe March–May thawing degree-hours (°C·h) | 11.41 | 17.12 |

Sum hourly departures above and below 0 °C separately before scoring
the daily totals. For 417 Tahoe spring days, the mean signed thawing
error changed from −6.37 to −11.85 °C·h per day. This is a temperature
exposure diagnostic. Snow cover, radiation and other melt terms were
not modeled in the station calculation.

### Comparison design

[Preparation and scoring](airports.py) · [Rust probe](air.rs) ·
[Airport inputs](../solar/air_inputs.txt) · [ERA5-Land grid cells](../timing/era5.txt) ·
[Generated climate SHA-256 values](inputs.txt)

Use [the archived airport observations](../humidity/README.md) and
[hourly ERA5-Land air](../timing/reanalysis.py) from the earlier
[timing investigation](../timing/README.md). Use the last valid airport
air and dew point report per UTC hour. Assign to fixed local standard
hours, with the donor value at each hour start. Reports can occur later
in the bin. A reanalysis grid cell can differ from the point station and
can share information with observations through its atmospheric forcing.

Prepare two complete 2021–2025 climate files per site with identical
daily inputs. Use measured hourly minima and maxima for daily air
limits. Sum available positive hourly precipitation, treating traces
and missing amounts as zero. Use mean reported dew point for the scalar.
Convert the day's observed VPD extrema to RH at the corresponding
temperature limits as in the [humidity study](../humidity/evaluate.py).
The preparation uses airport latitude and longitude, a placeholder
elevation of zero and the Mt Wilson donor for CLIGEN fields outside this
diagnostic. Do not use these evaluation files as site simulations.

Incomplete observation days use zero precipitation and interpolated
daily weather, extending the nearest value at open ends. Interpolate
invalid RH pairs too. Mark such dates ineligible while preserving their
place in the temperature solve. Score only eligible dates with complete
temperature neighbors. Of the [daily comparison's](../daily/README.md)
9,902 dates, 13 Burlington dates had reversed RH endpoints, including
six wet days. This leaves 9,889 days and the same precipitation reports
as the earlier phase check. Values adjacent to gaps can reflect the
boundary assumptions.

The daily file uses `observed_parquet_v1`. The hourly file uses
`observed_hourly_parquet_v1` and the producer's `bounded_smooth_v1`
over every hour of the full record. Daily fields, including generated
storms, are identical apart from run and profile identity. The Rust
probe uses Forest's reader, adapter, temperature selection and production
phase code. Every v3 slot matched its stored value after projection to
winter precision. The earlier timing study smoothed only adjacent
eligible wet days and used a different daily control. Its scores remain
specific to that design.

## Forest integration

The local cligen-rs contract at `b63800b` is
`docs/specifications/SPEC-OBSERVED-HOURLY-PARQUET.md`. The checked-in [portable fixture](../../../../tests/fixtures/climate-v3/site.cli.parquet)
has SHA-256 `363c7dd356d1d0113048eb0a81d0e1001a3d8bb722fa2b9e2c9da3ee6aec202a`.
Regeneration matched exactly. The independent H1 solution agreed within
3.81 × 10⁻¹³ °C across 17,544 samples. This is a synthetic transport test.

The [reader](../../../../src/continuous/climate_input.rs) checks the
footer and Arrow declarations separately. The merged Arrow view gives
footer keys priority. Also verify profile, provenance 6, compact effective
run identity, calendar, header, humidity pairs, observation counts and
hourly method. Require 24 non-null Float64 samples per row with both
extrema and all values in bounds. Hash the original little-endian values
in date and slot order. Project to float32 for the existing winter
routines. The largest projection change in the fixture was 9.51 × 10⁻⁷ °C.

The [selection boundary](../../../../src/continuous/temperature.rs)
keeps the validated file's time axis, including masked days and storm
tails. Both roles reject explicit daily reconstruction settings on v3.
No second temperature solve occurs. The [transport checks](transport.py)
reject variable, nullable, narrow, short and long layouts. One year
of the two-year file gave exactly the same 365 daily rows in both
receivers as the start of the full run. See [results](transport.txt).

[Connected verification](replay.py) used distributed and standard
hydrology. All 24 text and v2 cases matched the parent across 28
files per case. The eight two-year v3 cases use both phases with H4
and linear VPD. RST outputs matched byte for byte across humidity
methods in both hydrology modes. All 140 reported distributed balance
checks in the replay were within their bounds.

For the January 3, 2019 isothermal storm, 7.25 mm of water entered
each receiver. Under H–P, H4 gave 6.9051 mm SWE and 0.3449 mm liquid.
VPD gave 7.1523 mm SWE and 0.0977 mm liquid. RST retained 7.25 mm.
January 13 supplied another 7.25 mm over 14 hours. Its last 0.51786 mm
arrived on January 14 at 4.10535 °C from slot zero of the new day.
February 29, 2020 retained its 2 mm input despite its false mask.

## Reproduction

Run from the Forest root with the [project Python environment](../../../python.md).
The producer checkout must contain `b63800b`. Its
`docs/work-packages/20261225-observed-hourly-delivery/package.md`
describes offline fixture regeneration. The regular Forest tests need
only the portable artifact.

```sh
set -e
v=docs/work-packages/20261225_climate_v2/hourly
cl=/workdir/cligen-rs-observed-hourly
work=$(mktemp -d)
(cd "$cl" && cargo build --locked --offline -p cligen --bin cligen)
cmp tests/fixtures/climate-v3/site.cli.parquet "$cl/docs/work-packages/20261225-observed-hourly-delivery/artifacts/consumer/site.cli.parquet"
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --locked
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" .venv/bin/python -B -m unittest discover -s tools
cargo build --release --locked
bin=target/release/wepp-forest-rs
mkdir "$work/parent"
git archive 956c0e30 Cargo.toml Cargo.lock src third_party examples/p23-day94 | tar -x -C "$work/parent"
(cd "$work/parent" && cargo build --release --locked)
.venv/bin/python -B "$v/transport.py" "$bin" > "$work/transport.txt"
diff -u "$v/transport.txt" "$work/transport.txt"
.venv/bin/python -B "$v/replay.py" "$cl" "$work/parent/target/release/wepp-forest-rs" "$bin" > "$work/connected.txt" 2> "$work/balances"
diff -u "$v/connected.txt" "$work/connected.txt"
```

For the airport step, reuse the scratch directory from the
[solar study](../solar/README.md#reproduction) through the airport
preparation and [timing study](../timing/README.md#reproduction).
Set `cache` to that directory. The six CSVs and hourly donor hashes
are verified. The shared loader also expects its six cached PRISM JSON
files. PRISM data do not enter the calculations.

```sh
bash "$v/build.sh" "$work/probe"
.venv/bin/python -B "$v/airports.py" "$cache" "$work/probe" "$cl" > "$work/input.log"
grep -E ' (daily|embedded) ' "$work/input.log" | diff -u "$v/inputs.txt" -
git diff --exit-code -- "$v/airports.csv" "$v/seasons.csv" "$v/paired.csv"
```

The full suite passed with 688 Rust tests, five ignored, and 59 Python
tests. The two focused reader and connected tests took 3.22 s in the
debug build. They guard against silent substitution, invalid metadata,
loss of precision before hashing, misaligned temperatures and water loss.
Two fresh paired generations from cached data reproduced the same 12
climate files by hash. Generated bytes depend on writer versions.
