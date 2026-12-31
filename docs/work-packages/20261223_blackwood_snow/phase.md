# Hourly Harder–Pomeroy candidate

December 23, 2026 · [Run-file settings and aliases](../../run-files/v1/README.md#snow-and-precipitation-phase) · [S13 observations](package.md#operator-review)

**Scope.** The operator requested an opt-in implementation after the S13
analysis. The [phase trial report](basin/phase.html) compares the candidate
with the [archived controls](blackwood.html). See the [basin findings](basin/README.md). This check covers the new
selector, the hourly split, two individual hills and a small connected
example. The basin trial found worse flood response. Qualification remains on hold.

## Select the candidate

For the Blackwood controls add only the selector to the existing
`[inputs.snow]` table in a scratch copy of the run file. Written with
the new aliases the complete S12 table becomes

```toml
[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
rain_snow_threshold_c = -1.5
fresh_snow_density_kg_m3 = 100.0
settling_density_threshold_kg_m3 = 250.0
```

The original names are `rst`, `newsnw` and `ssd`, respectively.
Use each parameter once. The default `legacy_rst` classifies wet winter
hours at or below the threshold as snow. The candidate leaves the
threshold unused. The two rules share the existing winter activation,
arrival clock and trace handling. Each hillslope and the watershed
channels have their own selection. Pass files retain their source run.

## What the check establishes

[Phase calculations](../../../src/continuous/phase.rs) follow the hourly
[openWEPP solver](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/crates/openwepp-meteorology/src/phase.rs).
Use the same hourly air temperature as Forest after smoothing, derive
relative humidity from liquid-water saturation pressures at the daily
dew point and hourly air temperature, then cap the ratio at one. Solve
for hydrometeor temperature and apply the hourly logistic coefficients.
The [winter routine](../../../src/continuous/winter.rs) subtracts frozen
water equivalent from the hourly arrival to obtain liquid. Only the
frozen part is converted to new depth. Both parts can arrive in one hour.

For an independent numerical check, evaluate air temperatures from −40
through +40 °C with dew-point depressions from 0 through 20 °C, both
in 0.25 °C increments. Compare `snow_fraction(air, air - depression)`
with openWEPP `9a640496` using `relative_humidity_from_dew_point`, then
`harder_pomeroy_phase_from_relative_humidity` with `PhaseTimescale::Hourly`.
The fractions agreed exactly for all 26,001 inputs. The tests also
cover dew point above air temperature, bracketing in warm air, a
four-hour storm crossing midnight in both water precisions and channel
release of rain alongside snow storage.

## Two-hill replay

Rust `e4b37223` · 1980–2025 · S12 climate files with the original
positive precipitation multiplier of 1.20. Both hills opened October 1,
2021 with zero SWE. Entries below are mm over the hill's OFEs, weighted
by WAT area. Precipitation and rain plus melt cover October 1 through
April 9 inclusive. Snow stocks are daily closes in 2022.

| Distributed hill | Phase | Precipitation | Rain + melt | March 11 SWE | April 9 SWE |
|---|---|---:|---:|---:|---:|
| H195 | Legacy | 1,270.32 | 1,270.32 | 162.78 | 0.00 |
| H195 | Harder–Pomeroy | 1,270.32 | 1,218.02 | 499.88 | 52.30 |
| H417 | Legacy | 1,350.96 | 1,350.96 | 273.48 | 0.00 |
| H417 | Harder–Pomeroy | 1,350.96 | 1,157.67 | 613.84 | 193.29 |

On these hills the spring stock increased under the candidate. The
standard check agrees at the displayed precision. Both rules still
released zero on January 8, 2017. Over the full histories the candidate's
largest absolute daily P − RM − ΔSWE residual from consecutive WAT
records was about 0.0002 mm in distributed and 0.0020 mm in standard. The [spatial comparison](spatial/README.md)
uses a different weighting on shared ASO cells. In March the candidate
hill means exceed the corresponding airborne estimates, so increased
storage alone gives no basis for promotion. Daily dew point can also
miss storm humidity changes. No inference about outlet improvement
follows from these two histories.

## Reproduce

From the repository root, use fresh output directories. The following
commands leave the fixtures untouched. These four fixture decks end
with `[inputs.snow]`, so the appended selector belongs to that table. The unmodified and explicitly
selected legacy output directories matched byte for byte, including
all reports and passes. The four legacy passes also matched the archived
[S12 controls](../20261223_blackwood_diagnosis/calibrated/methods.md).

```sh
cargo test --workspace --locked
cargo build --release --locked
.venv/bin/python -B -m unittest discover -s tools -p test_run_files.py
bin=target/release/wepp-forest-rs
work=$(mktemp -d)
for mode in distributed standard; do
    suffix=
    if [ "$mode" = standard ]; then suffix=.standard; fi
    for rule in omitted legacy_rst harder_pomeroy_hourly; do
        dest="$work/$mode/$rule"
        mkdir -p "$dest"
        cp -R tests/fixtures/blackwood_snow/runs "$dest/"
        set -- "$dest/runs/p195$suffix.run.toml" "$dest/runs/p417$suffix.run.toml"
        if [ "$rule" != omitted ]; then
            for deck in "$@"; do
                sed -i "s/^rst =/rain_snow_threshold_c =/; s/^newsnw =/fresh_snow_density_kg_m3 =/; s/^ssd =/settling_density_threshold_kg_m3 =/" "$deck"
                printf '\nprecipitation_phase = "%s"\n' "$rule" >> "$deck"
            done
        fi
        "$bin" hillslopes "$dest/out" "$@"
    done
    diff -qr "$work/$mode/omitted/out" "$work/$mode/legacy_rst/out"
done
```

Read `out/interchange/H.wat.parquet` for each case. Match `wepp_id`,
`OFE`, `year` and `julian`. Compute each day's area-weighted mean of
`P`, `RM` and `Snow-Water`. Sum P and RM over the interval and compare
their difference to the change in stored SWE. For the connected check,
enable the candidate in both [example files](../../run-files/v1/README.md#run-the-included-storm)
and run the normal hillslope and watershed commands. The 365-day
Grand Lake example completed with the candidate in both roles.
