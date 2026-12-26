# Day length, solar radiation and wet-day weather

25 December 2026 · Forest `ec9a0e11` · cligen-rs `d2c8750` inspected ·
[Climate v2 package](../package.md) · [Earlier humidity study](../humidity/README.md)

**Retain the three-day temperature model with day length as the leading
candidate for phase tests.** The extra benefit of gridMET radiation was
small. Even the leading candidate misses the daily temperature extremes.
Evaluate frost, melt and temperature continuity before changing any shared
air temperature calculation.

**For CLIGEN, test solar radiation as a predictor of precipitation
concentration.** Its value depended on whether a site had local training
data. Keep the faithful generator and the observed Parquet contract unchanged.
This study fits statistical predictors to observations. It does not run
CLIGEN, change storm draws or simulate a watershed.

[Airport results](temperature.csv) · [Radiometer results](sensor.csv) ·
[Storm results](duration.csv) · [Paired differences](paired.csv)

## Temperature at precipitation hours

The six airports from the [humidity comparison](../humidity/README.md)
provided 4,748 precipitation hours between −3 and +5 °C in 2021–2025.
Of those, 3,969 had unambiguous rain or snow reports. Models use identical
station daily extrema, observed precipitation times, VPD-derived H4 and
the Forest zero-offset Harder–Pomeroy solver. Temperatures used to form
the extrema include the target hour. This estimates reconstruction error
under favorable daily forcing.

| Hourly air | Air MAE (°C) | Phase correct | Fraction MSE | Lake Tahoe MAE (°C) | Tahoe correct |
|---|---:|---:|---:|---:|---:|
| Forest HRTMP | 2.314 | 74.45% | 0.2090 | 2.405 | 69.48% |
| MetSim-style Hermite | 2.155 | 75.99% | 0.1930 | 2.200 | 72.30% |
| Constant daily midpoint | 1.818 | 77.05% | 0.1799 | 1.634 | 75.31% |
| Three days | 1.621 | 77.98% | 0.1709 | 1.639 | 75.68% |
| Three days + daylight | **1.567** | **78.38%** | 0.1662 | 1.547 | **75.77%** |
| Three days + daylight + gridMET radiation | 1.563 | 78.23% | 0.1657 | 1.538 | 75.77% |
| Daylight curve stretched to extrema | 1.795 | 77.22% | 0.1767 | 1.884 | 74.08% |
| Measured hourly air, reconstructed humidity | 0 | 88.41% | 0.0850 | 0 | 86.29% |

Daylight reduced air MAE by 0.054 °C beyond the three-day fit (paired 95%
interval 0.029–0.080). Adding gridMET radiation reduced it by 0.004 °C
(interval −0.007 to +0.016) and lost six correct classifications. Compared
with HRTMP, daylight gained 156 correct hours, a 3.93 percentage point
increase (2.18–5.74). Its transition-hour warm bias remained +0.61 °C.

Across all 2,559 scored wet days the daylight curve missed minima by
1.19 °C and maxima by 1.42 °C in absolute terms. It averaged 0.46 fewer
hours at or below freezing per day than measured, rising to 0.73 fewer
at Tahoe. Linearly stretching the 24 values to attain the supplied extrema
increased transition-hour MAE by 0.229 °C. A phase improvement alone cannot
establish the sign of the change in snow storage.

### Temperature design

[Temperature script](temperature.py) · [Solar calculations](sun.py)

Use local standard days and retain complete days with complete neighbors.
Train on all 24 hours of wet days from 2015 through 30 December 2020.
Omit the final training date to keep the next day's inputs out of 2021.
Fit each station's predictions using only the other five stations.
Use the earlier study's quality, phase, H4 eligibility and clock rules.
The reuse of earlier evaluation years makes this an exploratory comparison.

Let M be the average of Tmin and Tmax, R their difference, L the day
length in hours, and K daily surface shortwave energy divided by
extraterrestrial horizontal radiation. For each hour separately, regress
temperature minus M by least squares without an intercept on

- R, yesterday's M minus today's M and tomorrow's M minus today's M
- additionally R × (L − 12) in the daylight case
- additionally R × K in the solar case.

Bound these estimates by the day's extrema. No hourly rain timing, hourly
temperature or hourly radiation enters the predictors. The adjacent days
require lookahead. The experiment does not prescribe a record-edge rule.
The [MetSim-style comparator](https://github.com/UW-Hydro/MetSim/blob/master/metsim/disaggregate.py#L191-L262)
uses monotone piecewise cubic Hermite interpolation across consecutive
days, with minima at sunrise and maxima 67% through daylight. Sample at
hour end. Solar noon is 12 local standard hours. This uses our solar
geometry and approximates MetSim. It can exceed a given day's range when
interpolating between days.

Use [FAO solar geometry](https://www.fao.org/media/docs/aquacroplibraries/default-document-library/annexesaquacropversion7-2.pdf#page=85)
on flat ground. Convert daily mean W/m² to MJ/m²/day by multiplying by
0.0864. Select the nearest [gridMET](https://www.climatologylab.org/gridmet.html)
pixel on the labeled date. Its nominal 07 UTC day boundary differs from
local midnight by up to two hours here. Its shortwave comes from regional
reanalysis, with no local terrain adjustment.

### Independent network with directly measured sunlight

Repeat the hourly regressions separately using NOAA's US Climate Reference
Network (USCRN) at Yosemite Village, Corvallis, Boulder, Manhattan KS,
Sebring FL and Ithaca NY, starting in 2017. Use hourly averages of the
five-minute temperatures, their daily extremes, and summed hourly
precipitation. Fit six leave-one-station-out models per method as above.
Florida contributed training data and no eligible transition hours in
the test period.

| Air MAE (°C) | Three days | + daylight | + gridMET shortwave | + measured shortwave |
|---|---:|---:|---:|---:|
| 17,649 wet hours | 1.520 | 1.495 | 1.487 | 1.465 |
| 5,066 transition hours | 1.341 | 1.304 | 1.281 | 1.251 |

The last two columns add alternative K sources to daylight. The measured
improvement was 0.053 °C near freezing (0.027–0.081), versus 0.023 °C
(0.009–0.038) for gridMET here. No phase reports were inferred from
these gauges.

## What solar radiation could add to cligen-rs

[Storm script](duration.py) · [Observed Parquet contract](https://github.com/rogerlew/cligen-rs/blob/d2c8750/docs/specifications/SPEC-OBSERVED-PARQUET.md#generation-and-artifact-contract)

In cligen-rs, [ALPHB](https://github.com/rogerlew/cligen-rs/blob/d2c8750/crates/cligen/src/daily.rs#L465-L496)
uses a stochastic maximum half-hour fraction with donor monthly statistics
and an amount-dependent limit. The [storm calculation](https://github.com/rogerlew/cligen-rs/blob/d2c8750/crates/cligen/src/storm.rs#L234-L270)
uses its first draw for duration and a second draw for peak intensity.
The observed profile preserves those draws. Mapping solar radiation or
changing target geometry leaves that behavior intact.

We tested three outcomes from each complete local day. The first is the
fraction F of daily precipitation in the largest rolling six-bin sum.
The second is the equivalent duration obtained by inserting observed F
into CLIGEN's expression min(24, −3.99 / (2 ln(1 − F))) hours. Use its
zero limit at F = 1 solely for this diagnostic. Third, wet time counts
positive five-minute bins divided by 12. These outcomes answer different
questions. Midnight can split a storm and a day may include multiple
storms. Wet time depends on gauge resolution. Snow accumulation and delayed
catch can affect cold-day timing.

### Predicting later years at the same sites

Errors are mean absolute errors across 3,466 wet days in 2021–2025.
Every row includes amount and station-specific calendar month. The two
radiation rows use alternative sources in addition to daylight and temperature.

| Additional inputs | Half-hour fraction | Equivalent duration (h) | Gauge wet time (h) |
|---|---:|---:|---:|
| None | 0.1491 | 2.641 | 0.653 |
| Daylight | 0.1488 | 2.633 | 0.658 |
| Temperature midpoint and range | 0.1393 | 2.486 | 0.649 |
| Daylight and temperature | 0.1393 | 2.492 | 0.653 |
| Also gridMET radiation | 0.1363 | 2.444 | 0.653 |
| Also measured radiation | 0.1368 | 2.433 | 0.650 |

Higher measured K was associated with a greater half-hour fraction and
shorter equivalent duration after accounting for the other predictors.
Measured radiation reduced equivalent-duration MAE by 3.5 minutes
(2.3–4.8) beyond daylight and temperature, with gains at all six sites.
GridMET reduced it by 2.8 minutes (1.9–3.8). The measured improvement
persisted on days above freezing throughout (2.245 to 2.194 h), days
with at least 1 mm (2.857 to 2.786 h) and days away from both formula
limits (2.648 to 2.587 h). Improvement in counted wet time was uncertain.

### Predicting unobserved sites

Holding out each site and testing later years gave 3,472 wet days.
Amount plus month had 2.992 h equivalent-duration MAE. Adding raw
latitude raised it to 3.095 h and adding day length too raised it to
3.150 h. Adding temperature to that model brought it to 2.564 h. The
incremental gain from measured radiation was only 0.017 h (−0.002 to
+0.036) and from gridMET 0.010 h (−0.008 to +0.028). Measured K helped
five of six stations, with worse results at Ithaca. The airport and
USCRN samples do not establish a universal location correction.

**Recommended experiment.** Within a separate research profile, condition
the distribution of the half-hour fraction on observed amount, donor month,
temperature range and midpoint, then test normalized radiation. Preserve
the donor marginal distributions and the daily water total. Check the
joint behavior of duration and the separate peak draw, boundary masses,
intensity tails, solar source, and storm timing against independent
stations before adoption. Compare replicated faithful draws and candidate
draws using distribution scores. This screen estimates mean predictability,
so its MAE changes cannot be claimed as gains over the stochastic generator.
Use actual shortwave supplied by a producer where available. Generating a
predictor from the same storm could introduce circular dependence.

### Data and error checks

Use [NOAA USCRN five-minute records](https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01/README.txt)
for 2017–2025. Assign end-labeled observations to the preceding five
minutes. Require 288 intervals, valid precipitation and temperature and
solar quality flag zero. Keep signed radiation when aggregating. Of 18,182
complete days, 6,392 had measurable precipitation. The same-site fit used
2017–2020 with separate station-month intercepts. Six Yosemite July test
days lacked a fitted station-month and were excluded in every same-site
model. The geographic fit uses month intercepts shared across training sites.
For each outcome fit ordinary least squares on log daily mm, its square
and the listed additional predictors. Bound forecasts by the physical
range. Each site-day receives one vote.

[Paired comparisons](paired.py) resample calendar year-month blocks
10,000 times with stations kept together and fixed fits. The reported
95% percentile intervals measure test-period variability. CSV differences
are candidate minus control. The procedure does not quantify uncertainty
from training or a new region.

## Reproduction

From the repository root, use a fresh scratch directory with at least
1 GB available. The [airport inputs](air_inputs.txt) include the earlier
loader's IEM and PRISM hashes. The PRISM series is unused here. Both
input logs record selected gridMET coordinates and SHA-256 of the decoded
daily W/m² values as little-endian float64. The [storm inputs](storm_inputs.txt)
also record raw NOAA hashes and daily coverage. Source revisions may
require reviewing the hashes before comparing scores.

```sh
set -e
p=docs/work-packages/20261225_climate_v2/solar
tmp=$(mktemp -d)
run_study() {
    uv run --locked --group analysis --with netcdf4==1.7.6 --with scipy==1.18.1 python -B "$@"
}
run_study "$p/temperature.py" "$tmp" > "$tmp/air_inputs.txt"
run_study "$p/duration.py" "$tmp" > "$tmp/storm_inputs.txt"
run_study "$p/paired.py" "$tmp"
for f in air_inputs.txt storm_inputs.txt temperature.csv duration.csv sensor.csv paired.csv; do
    diff -u "$p/$f" "$tmp/$f"
done
```

A second run from the cached sources reproduced all six files byte for
byte. An independent fixed-column read of the middle eligible wet date
in 2022 at each USCRN station confirmed its daily amount, maximum rolling
half-hour fraction and wet time.
