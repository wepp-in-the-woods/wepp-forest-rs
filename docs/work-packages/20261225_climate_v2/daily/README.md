# Hourly winter air from daily weather

25 December 2026 · Daily model revision 1 · Forest baseline `0c8a0ec0`

[Run-file migration](../../../run-files/v1/README.md#hourly-air-temperature) ·
[Climate package](../package.md) · [Station scores](scores.csv) ·
[Connected replay](connected.txt)

## Decision

Use the **smoothed** daily reconstruction by default for hillslopes and
channel planes. Set `hourly_temperature = "legacy_hrtmp"` in `[inputs]` for
replay. Both choices run with either phase rule. RST remains the default.
A phase calibration made under HRTMP should be identified as such.

This extends the [Smooth local experiment](../timing/README.md) to whole
sequences of wet and dry days. A single wet-day regression would apply
storm-day temperature patterns on clear days. Separate fits let the
diurnal shapes differ. Interior anchors need only the daily climate and
keep the midnight join free. The earlier weather-pair and ERA5-Land
experiments remain separate. No station lookup, hourly observations,
external weather service or fitting occurs during a run.

## Reconstruction

[Fit script](fit.py) · [Frozen coefficients](../../../../src/continuous/temperature/coefficients.rs) ·
[Rust implementation](../../../../src/continuous/temperature.rs)

Use the [six airport archives](../solar/air_inputs.txt) for TVL, RNO,
MFR, BZN, SLC and BTV. The [observation loader](../humidity/evaluate.py)
keeps the last valid air and dew-point report per hour, then complete
24-hour local standard days with both neighbors. Derive the limits from
these 24 samples. A wet day has at least one positive measured amount.
A trace or missing amount contributes no evidence of wetness. Train from
2015 through 30 December 2020 to keep tomorrow's predictor in the training
period. There are 7,487 dry and 2,740 wet training days.

For each of 24 hourly bins and each wetness class, fit ordinary least
squares without an intercept. Define M as the midpoint of Tmin and Tmax,
R as their difference (high minus low), and L as daylight hours.
The predicted air temperature in °C is

```text
M + b1 R + b2 (M_previous − M) + b3 (M_next − M) + b4 R (L − 12)
```

Freeze the 192 coefficients at 12 decimals. Day length follows the
[solar study](../solar/README.md#temperature-design) using climate
latitude and FAO-56 declination, sunset angle and day length. Use a
365-day denominator even on leap years and bound the sunset cosine at
polar latitudes. Use the actual adjacent day across year boundaries
and zero midpoint change where a requested history ends. A positive
parametric precipitation depth selects wet on its source date. For
breakpoint rain and explicit timed events mark every date receiving
positive depth, excluding a midnight end from the following day.
Irrigation does not select the profile.

Clip the profile B to daily bounds. Fix the first interior minimum and
maximum (bins 01 through 22) at the supplied limits. If clipping flattens
the interior, choose the times before clipping, then 01 and 22 if still
tied. A flat day stays constant. Reversed bounds fail with the date and
both values. The McCall fixture has four such dates, first on year 1,
December 3 at −1.3 and −1.4 °C. Its historical control requests HRTMP.

Over the whole requested history, minimize the sum of squared deviations
from B plus the sum of squared differences between consecutive hours,
including midnight. Both terms have unit weight as in the timing study.
With the bounds and fixed extrema this strictly convex problem has a
unique solution. Each free update averages B with the available adjacent
hours and clips to the day. The maximum error contracts by a factor at
most 2/3 per sweep. Stop at a maximum change of 1e−12 °C or twice the
float64 significand length in sweeps. Pass the result at float32 precision
to winter physics. Extending the run can change the old ending profile.

All planes for one climate share the calculation. Use the resulting air
directly for snow, frost and phase, including days with range ≤1 °C.
Keep HRTMP's early-hour adjustment and small-range air substitution only
in legacy mode. Radiation, daily ET inputs, activation and precipitation
amounts and timing retain their existing rules. Changes in snow, frost
and soil water can propagate into evaporation, runoff and erosion.

## Observations and limits

[Independent evaluation](verify.py) uses projected gradients and the
same scoring code as the timing study. It joins 9,637 consecutive day
pairs in the 2021–2025 sample. Gaps and station changes break the solve.
Across 9,902 days, 2,565 are wet. Six wet days have invalid reconstructed
RH endpoints, leaving 2,559 for the humidity and phase comparison.

| Measure | HRTMP | Smoothed, airport excluded from fit | Smoothed, frozen fit |
|---|---:|---:|---:|
| Dry day hourly MAE (°C) | 1.730 | 1.346 | 1.258 |
| Wet day hourly MAE (°C) | 2.110 | 1.483 | 1.462 |
| Mean absolute midnight change (°C), observed 0.865 | 1.825 | 0.871 | 0.868 |
| Missed days spanning freezing out of 2,888 | 249 | 0 | 0 |
| Daily freezing duration MAE (h) | 0.678 | 0.712 | 0.700 |
| Daily freezing degree-hour MAE (°C·h) | 2.659 | 3.027 | 2.909 |
| Daily thawing degree-hour MAE (°C·h) | 13.122 | 11.272 | 10.819 |
| Near-freezing wet air MAE (°C) | 2.314 | 1.600 | 1.585 |
| Correct phase reports out of 3,969 | 2,955 | 3,100 | 3,100 |

The last two rows use 4,748 positive-precipitation hours with observed
air between −3 and +5 °C. Score only unambiguous rain or snow reports
for phase. Use H4 from station-derived endpoints, zero-offset hourly
Harder–Pomeroy and a snow fraction of at least 0.5 for snow. The airport
diagnostic evaluates profiles throughout the year without a winter gate.
It does not measure RST accuracy. Tahoe improved from 740 to 800 correct
out of 1,065. Airport reports describe category, not snow mass.

The frozen model uses earlier years at all six sites. The excluded-site
column refits on five airports for each sixth. The same test years
informed candidate selection, so treat the comparisons as exploratory.
Observed daily bounds guarantee crossing coverage when enforced. They
cannot locate a front within the day. Freezing duration and freezing
degree-hour error increased despite better hourly air. Neither airport
scores nor synthetic replays establish better snow storage, frost or
discharge in Blackwood. Further station and watershed work remains on hold.

## Connected controls

[Replay script](replay.py) runs the complete one-year example and the
two [v2 fixtures](../../../../tests/fixtures/climate-v2/) under both
hydrology modes and phase choices. For all 12 cases the 28 files from
explicit legacy matched the parent byte for byte. All 28 files also
matched between omission and explicit smoothed. The receipt gives
ordinal day of maximum absolute SWE change and annual reported RM
(rain plus melt) for each receiver, in mm, legacy then smoothed.
The parent and candidate use the same forcing within each case.

For distributed H4 with Harder–Pomeroy, day 57 hillslope SWE rose from
64.37 to 74.62 mm while annual RM went from 410.23 to 410.21 mm.
Channel SWE on day 60 fell from 13.53 to 8.40 mm. Even small annual
changes can accompany substantial redistribution within a year.
Distributed surface, soil, link, lateral and hillslope residuals remained
within their reported bounds. The three-year snow and soil test covers
both histories. The road test retains its deposition and pass checks
with 418 events. The furrow test integrates the changed outlet interval
across midnight, recovering 4.445 and 1.737 mm from 6.182 mm delivered.

## Reproduction

Run from the Forest root using the [project Python environment](../../../python.md).
The solar preparation also fetches PRISM and gridMET for its own comparisons.
Neither enters this temperature fit. Check the input hashes before reuse.

```sh
set -e
p=docs/work-packages/20261225_climate_v2/daily
tmp=$(mktemp -d)
run_study() {
    uv run --locked --group analysis --with netcdf4==1.7.6 --with scipy==1.18.1 python -B "$@"
}
run_study "$p/../solar/temperature.py" "$tmp" > "$tmp/air_inputs.txt"
diff -u "$p/../solar/air_inputs.txt" "$tmp/air_inputs.txt"
.venv/bin/python -B "$p/fit.py" "$tmp" "$tmp/coefficients.rs"
cmp src/continuous/temperature/coefficients.rs "$tmp/coefficients.rs"
run_study "$p/verify.py" "$tmp" > "$tmp/verify.log"
git diff --exit-code -- "$p/scores.csv"
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --locked
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" .venv/bin/python -B -m unittest discover -s tools
cargo build --release --locked
mkdir "$tmp/base"
git archive 0c8a0ec0 Cargo.toml Cargo.lock src third_party examples/p23-day94 | tar -x -C "$tmp/base"
(cd "$tmp/base" && cargo build --release --locked)
.venv/bin/python -B "$p/replay.py" "$tmp/base/target/release/wepp-forest-rs" target/release/wepp-forest-rs > "$tmp/connected.txt"
diff -u "$p/connected.txt" "$tmp/connected.txt"
```

The cached input hashes and refitted coefficient file matched. Formatting,
debug and release builds passed. Rust reported 686 passed and five ignored.
All 59 Python tests passed. The three-day independent solution in
`verify.log` supplies the Rust numerical regression.
