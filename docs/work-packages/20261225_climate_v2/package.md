# Climate Parquet v2 and v3, hourly temperature and humidity

25 December 2026 · Verified locally on `feature/distributed-hillslope-hydrology` · [Run-file guide](../../run-files/v1/README.md#hourly-air-temperature)

## Embedded hourly air · Implemented and verified

[Forest v3 instructions](../../run-files/v1/README.md#climate-parquet-v3) ·
[Six-airport evaluation and reproduction](hourly/README.md) ·
[Connected verification](hourly/connected.txt) · [Seasonal diagnostics](hourly/seasons.csv)

Forest `ef58062a` consumes cligen-rs `b63800b` standalone v3 directly.
Omit `inputs.hourly_temperature` for these files. The 24 earlier text
and v2 replay cases reproduced the parent’s outputs byte for byte.
Production defaults for daily files and precipitation phase are unchanged.

For 3,969 near-freezing airport reports, embedded ERA5-Land temperatures
increased H–P accuracy from 78.11% to 79.82%. Burlington supplied 52 of
68 net additional hits. Both fixed RST thresholds lost hits. At Tahoe,
March–May thawing degree-hour MAE increased from 11.41 to 17.12 °C·h.
Keep the reanalysis candidate experimental. The [four-station follow-up](../20261223_blackwood_snow/air/README.md)
found smaller H–P accumulation errors but larger post-peak errors.
[Inspect the snowpack comparison](../20261223_blackwood_snow/air/stations.html)
before changing station forcing or calibration.

## Daily temperature · Implemented and verified

[Decision and reproduction](daily/README.md) · [Airport scores](daily/scores.csv) ·
[Connected controls](daily/connected.txt)

The daily-input default is now `smoothed` for hillslopes and watershed
channels. Set `hourly_temperature = "legacy_hrtmp"` in each `[inputs]`
table for historical replay. Against Forest `0c8a0ec0`, all 12 legacy
cases reproduced 28 files each byte for byte. The phase default remains
`legacy_rst`. No precipitation, ET equation, calibration or wepppy changes.

The frozen wet and dry profiles reduced near-freezing wet-hour air MAE
from 2.31 to 1.59 °C. Daily freezing degree-hour error increased from
2.66 to 2.91 °C·h. Keep the [Blackwood follow-up](../20261223_blackwood_snow/package.md)
on hold. When resumed, separate the temperature change from forcing
and phase changes using paired controls.

## Wet-day temperature timing · Earlier experiment

[Interactive timing comparison](timing/timing.html) ·
[Methods and reproduction](timing/README.md) · [Airport scores](timing/scores.csv) ·
[Paired intervals](timing/paired.csv)

At Forest `8aa8888d`, smoothing a rescaled ERA5-Land trajectory lowered
near-freezing wet-hour air MAE from 1.57 to 1.26 °C versus Daylight.
All six airports improved on temperature. Phase accuracy rose from
78.38% to 80.27%, with 63 of 75 net additional hits at Burlington.
The daily-input smoothed weather pair recovered the full range and reached
78.36%. Keep these as historical and daily controls respectively. Review
storm timing separately before considering adoption or Blackwood runs.

## Localized temperature correction · Earlier experiment

[Interactive investigation](localized/temperature.html) ·
[Methods and reproduction](localized/README.md) · [Scores](localized/scores.csv)

The ±3-hour candidate restores the supplied extrema on 2,559 complete
wet days and preserves the first and last hourly temperatures. It reduces
daily freezing-hour MAE from 0.99 to 0.78 h relative to the daylight model.
Near-freezing rain and snow accuracy falls from 78.38% to 77.78%.
This earlier correction remained diagnostic. The daily default above
uses constrained smoothing in place of the localized taper.

## Wet-day temperature and storm duration

The [daylight and radiation study](solar/README.md) at Forest `ec9a0e11`
used six airports and six USCRN stations. Adding day length to a three-day
temperature model reduced near-freezing wet-hour air MAE from 1.62 to
1.57 °C at the airports. Forest HRTMP gave 2.31 °C. The candidate still
compresses the daily temperature range. Review frost and melt sensitivity
before any adoption. Measured radiation provided modest extra information
about the maximum half-hour precipitation fraction at known sites.
Its benefit for CLIGEN-equivalent duration was uncertain at unseen sites.
Hold generator changes and further Blackwood calibration for review.

## Hourly humidity against observations

The [six-airport diagnostic](humidity/README.md) compares both proposed
VPD reconstructions with linear VPD and measured dewpoint at Forest
`0bb3cd27`. With PRISM daily extrema and observed hourly air, conversion
to RH followed by H4 gave lower dewpoint MAE at all six stations across
10,663 wet hours from −3 to +5 °C. In a separate station experiment,
replacing measured air with Forest hourly air reduced phase accuracy
by about 14 percentage points. This motivated the wet-day study above.

## Implementation

[The shared reader](../../../src/continuous/climate_input.rs) binds the
[23 v2 fields](https://github.com/rogerlew/cligen-rs/blob/d2c8750/docs/specifications/cli-parquet-v2.fields.json)
for observed and stochastic climates, including both K10 variants. It
uses Zstd, validates the footer and header digest, station, geometry,
span, daily identities, calendar, physical columns and active humidity
pair. It accepts mapped provenance 2 and 4 and generated provenance 5.
The mask records observation eligibility. A false flag never skips water.
It does not reproduce producer QC or recompute the source station fit.

The three header positions `isim, itemp, igcode` become Forest
`itemp, ibrkpt, iwind`. The parametric adapter receives unrounded
millimetres and hours. The existing text parser still handles breakpoint
and ordinary text. The `forcing` diagnostic retains its historical text
peak convention and uses the Forest adapter for v2.

[Hourly reconstruction](../../../src/continuous/phase.rs) follows the
[cligen-rs contract](https://github.com/rogerlew/cligen-rs/blob/d2c8750/docs/specifications/SPEC-OBSERVED-PARQUET.md#hourly-reconstruction-in-wepp-forest-rs).
Only a positive incoming winter hour under Harder–Pomeroy evaluates
the receiving day's pair. Apply the selected hourly air temperature,
convert actual vapor pressure to equivalent dew point and retain the
existing phase solver, ice saturation and temperature offset. The
daily scalar remains available for melt and ET. Neither producer
saturation statistics nor the observation mask switch the phase rule.

## Connected verification

[Fixtures](../../../tests/fixtures/climate-v2) · [Producer script](fixtures.py) · [Connected comparison](compare.py) · [Results](connected.txt)

Two synthetic files use the Grand Lake example's daily weather mapped
to 2021 and the Mt Wilson test donor. The target elevation is 2554.25 m.
[Fixture construction](fixtures.py) specifies the changes to temperature,
humidity, trace precipitation and the mask. Only the run ID, method
and four humidity columns differ between the files. Both supply 421.42 mm
over 365 days. The first day is marked unobserved to test full forcing.
Day three carries 0.02 mm, retained at the reader even though text can
round it to zero.

On January 1 the 80 mm storm has constant −1 °C air and −6 °C scalar dew
point. The equal-temperature convention gives 60% RH or 5 Pa deficit.
There is no melt. Day-end snow plus liquid release closes within
0.000012 mm in each run.

| Phase and input | Distributed SWE (mm) | Standard SWE (mm) | Channel SWE (mm) | Distributed liquid (mm) |
|---|---:|---:|---:|---:|
| RST, either pair | 80.0000 | 80.0000 | 80.0000 | 0.0000 |
| Harder–Pomeroy, H4 | 79.9745 | 79.9745 | 79.9745 | 0.0255 |
| Harder–Pomeroy, VPD | 76.5642 | 76.5642 | 76.5642 | 3.4358 |

In the receipt, False means standard and True means distributed.
Numeric columns after the table name give SWE, liquid and their sum
minus precipitation in mm. Each of four text controls matched the parent
byte for byte on all 28 connected files. RST also matched all 28 across
the two v2 inputs for each hydrology mode with a common climate filename.
The HBP header records that filename. Debug and optimized builds gave
the same receipt. These are software checks with different humidity
inputs. They do not rank either method against observations.

## Producer interoperability

[Replay](profiles.py) · [Output and producer messages](profiles.txt)

Nine standalone files from cligen-rs A3 and A4a covered all four
profiles. The receipt lists example, days and duration caps.
All 15,342 dates, precipitation amounts and adapted durations matched.
The first apparent duration difference was continuous year 1, January 1.
Forest's existing 23.999 h limit gives 86,396.4 s for 24 h. The same
rule explains all 19 capped rows. cligen-rs reported random-deviate
quality failures for parameters 5 and 7 while completing the stochastic
examples. Use those examples only for transport and calendar checks.

## Reproduction of the original v2 reader

Use Forest `0c8a0ec0` for these original reader checks against `60885499`.
For the current default and historical opt-in use the
[daily replay](daily/README.md#reproduction).

From the Forest repository root, use a cligen-rs checkout at `d2c8750`
with its debug executable built. The checked writer identifies itself as
6.0.1. The check used Linux, Rust 1.92.0, Python 3.12.3 and PyArrow 26.0.1.
The checked-in fixtures allow routine Rust tests without a producer build.

```sh
set -e
p=docs/work-packages/20261225_climate_v2
cl=/workdir/cligen-rs
tmp=$(mktemp -d)
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --locked
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" .venv/bin/python -B -m unittest discover -s tools
cargo build --release --locked
bin=target/release/wepp-forest-rs
mkdir "$tmp/base"
git archive 60885499 Cargo.toml Cargo.lock src third_party examples/p23-day94 | tar -x -C "$tmp/base"
(cd "$tmp/base" && CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked)
.venv/bin/python -B "$p/compare.py" "$tmp/base/target/debug/wepp-forest-rs" "$bin" > "$tmp/connected"
diff -u "$p/connected.txt" "$tmp/connected"
.venv/bin/python -B "$p/fixtures.py" "$cl" "$tmp/fixtures"
diff -qr tests/fixtures/climate-v2 "$tmp/fixtures"
.venv/bin/python -B "$p/profiles.py" "$cl" "$bin" > "$tmp/profiles" 2>&1
diff -u "$p/profiles.txt" "$tmp/profiles"
```

Formatting and both builds passed. The workspace reported 681 passed,
five ignored, zero failed. All 59 Python tests passed. The two focused
Parquet tests took 3.43 s together in the local debug build. They catch
lost precision or forcing, incompatible headers, calendar and pair
errors, and missing humidity propagation into either receiver.
The phase and winter tests also cover interpolation, dry hours, RST,
invalid pressure and a storm crossing midnight in both water precisions.
