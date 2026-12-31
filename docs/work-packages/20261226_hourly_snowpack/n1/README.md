# N1 · Analytic snow column verification

26 December 2026 · Forest `435a325b` · Station benchmark `07c65f88` · Col de Porte, winters 1993–94 through 2010–11

[Package](../package.md) · [Column](../../../../src/continuous/snowpack.rs) · [Unit tests](../../../../src/continuous/snowpack_tests.rs) · [Archived interactive comparison](../../20261223_blackwood_snow/coupled/coupled.html)

**The isolated column reproduced all four archived hourly histories
for SWE, depth, temperature, melt, refreezing and liquid delivery
exactly in both water precisions.** There were no differences in hours
with ice present. This verifies the port with supplied forcing. The
radiation estimate for ordinary climate files remains open in N2.

The module currently builds in Rust tests and the manual replay.
Production WINTER, phase selection, run files, S12 and defaults are
unchanged. There is no new CLI setting. The station's archived rain
and snow enter directly. No basin runs or fitting took place.

## What was checked

[Comparison inputs and outputs](differences.csv) · [Scores and residuals](scores.csv) · [Winter balances](winters.csv)

The [manual runner](column.rs) starts a bare column once per winter
and advances every hour without resetting at events or year boundaries.
Each treatment contains 103,968 hours, including 308 fully observed
storm windows. Verify raw distributed (D) reference values against
the earlier Parquet archive and regenerate both D and standard (S)
forcing through the prior harness to preserve the exact pre-conversion
inputs. S uses f32 water and physical depth. D uses f64. Both carry
f64 heat and temperature. Compare 12 quantities at every hour for
each treatment and precision, 831,744 paired hours in total.

| Distributed replay | Survey SWE MAE, mm | 5 m² collector MAE, mm/h | Delivered, mm | Terminal SWE, mm |
|---|---:|---:|---:|---:|
| Empirical control | 181.969 | 0.351 | 22,410.074 | 0 |
| Measured incoming longwave | 87.887 | 0.321 | 22,410.074 | 0 |
| Measured solar absorption | 123.162 | 0.318 | 22,410.074 | 0 |
| Both | 46.859 | 0.258 | 22,402.650 | 7.424 |

Retain all 297 noon pits and 58,440 hours with positive measured
depth and both collectors. The terminal column sums the stock at
each winter's last hour. Only the combined treatment ends with ice
in May 1994. The [prior study](../../20261223_blackwood_snow/coupled/README.md)
describes the observation masks, interpretation of storm peaks,
temperature limitations and source uncertainty. Data adapted from
[Morin et al. (2012), PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.774249),
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

### Heat accounting

There were two differences in the integrated dry atmospheric heat
ledger in D. In each, partly frozen rain finished freezing before the
hour ended. The prior independent integral computed heat capacity from
opening ice plus all arrivals. The column uses ice after transfer for
both temperature and the integrated heat. Reordering the additions
changes mass by one floating-point step. Re-evaluating the same integral
with each mass reproduces both values. Keep one capacity in the column.

| Station time | Trial | Earlier heat, mm equivalent | Column heat, mm equivalent |
|---|---|---:|---:|
| 2010-11-11 18:00 | Solar | −0.32863023940875058 | −0.32863023940875064 |
| 2011-03-31 04:00 | Both | −0.49711305872434525 | −0.49711305872434536 |

On the first date, entering SWE was 15.983281 mm and each precipitation
phase supplied 0.29988 mm at 0.16 °C air temperature. On the second,
entering SWE was 51.432561 mm with 0.10008 mm rain, no snow and
2.34 °C air. Daily integrated heat and full-period totals agree. All
12 fields agree exactly in S on the four direct replays.

### Independent flux conversion

An additional pass in each precision (`fluxes`) reconstructs the
combined run through the new W/m² interface. Recover the wind intercept
and derivative from the archived control after removing the empirical
radiation terms. This keeps the original weather rounding. Feed
incident sunlight, measured reflectivity and incoming longwave to the
column. Where the original study retained empirical sunlight, supply
twice that absorbed term with 0.50 albedo to preserve the old energy.
That fallback exists only in the verification harness.

The largest D SWE change was 2.56 × 10⁻¹³ mm on 6 May 1994 at 09:00,
134.18072019047474 versus 134.18072019047449 mm. The largest hourly
delivery difference was 2.42 × 10⁻¹³ mm. Both quantities matched exactly
in S. Reordering the energy conversions changes the last bits of the
forcing. The script requires exact agreement for direct inputs except
for one machine epsilon at the field maximum for integrated heat.
For the flux conversion it screens differences at the field maximum
times f64 epsilon times the longest winter in hours. This is a
numerical regression check. It gives no estimate of observation error.

## Conservation and controls

Maximum absolute residual in mm water or mm melt equivalent across
both input paths. Include opening and closing stocks for every window.

| Precision | Hour water | Hour heat | Storm water | Storm heat | Winter water | Winter heat |
|---|---:|---:|---:|---:|---:|---:|
| D | 1.60e−13 | 1.13e−14 | 5.19e−13 | 4.17e−14 | 2.96e−12 | 6.61e−13 |
| S | 2.97e−5 | 9.69e−7 | 2.24e−4 | 1.69e−6 | 1.11e−3 | 1.66e−5 |

[Verification](verify_column.py) checks water, solid, liquid and
enthalpy against the source precipitation, retaining conversion error.
It checks rain-first bookkeeping at the actual input precision and
reintegrates atmospheric exchange over ice exposure in each hour.
The differences table reports first and worst timestamps, both opening
states and forcing. Daily comparisons use final-hour stocks and summed
flows. Reference and column totals apply to flows. The last digits
can depend on compiler, platform and math library.

Eight focused cases run in each precision. They exercise the
[four controls](../controls.md#one-hour-checks), mixing, first arrival,
partial freezing, warming, ice exhaustion, excess heat and adjacent
floating-point values around phase boundaries. In a multihour storm
the geometry controls change depth while SWE, temperature, melt,
refreezing and release agree exactly. A prescribed nonzero Forest
initial depth starts at 100 kg/m³ and 0 °C. The bare station histories
cannot validate that initial temperature. Check spin-up in N3.

## Reproduce

Use the [project analysis environment](../../../python.md) from the
repository root. Reuse the station history and coupled output directories
from the [previous replay](../../20261223_blackwood_snow/coupled/README.md#reproduction)
when available. The first block rebuilds them if needed. The previous
generators also rewrite their own evidence tables, so use a clean scratch
checkout for a full rebuild.

```sh
b=docs/work-packages/20261223_blackwood_snow
src=$(mktemp -d)
history=$(mktemp -d)
archive=$(mktemp -d)
.venv/bin/python -B "$b/outflow/sources.py" "$src"
.venv/bin/python -B "$b/col_de_porte/replay.py" "$src" "$history"
.venv/bin/python -B "$b/coupled/simulate.py" "$history" "$archive"
.venv/bin/python -B "$b/coupled/measure.py" "$src" "$archive"
.venv/bin/python -B "$b/coupled/checks.py" "$src" "$archive"
```

```sh
n=docs/work-packages/20261226_hourly_snowpack/n1
work=$(mktemp -d)
cargo test --locked --lib snowpack::
.venv/bin/python -B "$n/verify_column.py" "$history" "$archive" "$work"
for table in differences scores winters; do
    cmp "$n/$table.csv" "$work/$table.csv"
done
```

The two verified archive copies produced byte-identical tables locally.
The manual replay stays outside CI. Three warm focused Cargo runs
took 0.21, 0.19 and 0.18 s including launch. The 16 tests themselves
reported under 0.01 s. `cargo fmt --all -- --check`,
`cargo test --workspace --locked` (704 passed, five existing manual
tests ignored, 50.30 s) and `cargo build --locked --release` passed.
The release executable still uses the legacy pack.
