# Blackwood · Three models with the same calibration

December 23, 2026 · [Work package](../package.md) · [Standalone comparison](three.html) · [Methods](methods.md) · [Scores](scores.csv) · [Daily flow](daily.csv) · [Differences](differences.csv) · [Influential days](influence.csv)

**Standard and distributed Rust have almost identical daily skill.** Relative
to Fortran 260430, standard Rust gains 0.07393 daily NSE. Enabling distributed
hydrology changes NSE by −0.00054. Both Rust modes improve correlation with
the gauge while reducing simulated variability. Fortran has the highest
monthly KGE and smaller deficits on the largest observed floods.

All three runs use precipitation ×1.20, rain–snow threshold −1.5 °C,
Kcb 0.95 and anisotropy 25 on horizons originally at 10. The two Rust
modes use the same release build with hourly percolation corrected. Each
model starts in 1980. All 16,071 daily observations at USGS 10336660 in
1982–2025 enter the primary scores.

| Model | Daily NSE | Daily KGE | Volume bias | Monthly NSE | Monthly KGE |
|---|---:|---:|---:|---:|---:|
| F · Fortran 260430 | 0.5462 | 0.7683 | −2.21% | 0.7522 | 0.8191 |
| S · Rust standard | 0.6201 | 0.7712 | −2.41% | 0.7662 | 0.8149 |
| D · Rust distributed | 0.6195 | 0.7699 | −2.42% | 0.7653 | 0.8137 |

Each Rust mode reduces squared daily error against Fortran in 31 of 44
years. On October 24, 2021 the gauge averaged 6.65 m³/s against 49.12,
6.91 and 5.93 for F, S and D. This is the largest daily separation from
Fortran for both Rust modes. Omitting all October 2021 leaves NSE at
0.5827, 0.6250 and 0.6248. The largest S to D separation was December
30, 2005, with 22.13 versus 20.34 m³/s against 10.82 observed.

## November–December excess

[Seasonal split](season.csv) · [Hillslope water](water.csv) · [Flood totals](floods.csv) · [Observed event ranking](events.csv) · [Nine example weeks](weeks.csv)

| Period | Fortran NSE / bias | Standard NSE / bias | Distributed NSE / bias |
|---|---:|---:|---:|
| November–December | −0.1952 / +114.7% | 0.1993 / +104.0% | 0.1987 / +103.7% |
| April–July | 0.6454 / −25.8% | 0.6344 / −23.3% | 0.6325 / −23.2% |

**Most of the November–December excess occurs outside the largest observed
flood weeks.** Among the 2,684 days in these months, 128 fall within three
days of the 20 largest independent observed events in the same months.
Summed November–December outlet volumes in million m³ over 44 years are

| Dates | Gauge | Fortran | Standard | Distributed |
|---|---:|---:|---:|---:|
| Inside those windows | 36.89 | 59.41 | 50.34 | 49.89 |
| Outside those windows | 47.95 | 122.71 | 122.73 | 122.88 |
| Share of net excess outside | — | 76.9% | 84.8% | 85.2% |

Even expanding to 50 observed events leaves 67%, 74% and 74% of net
excess outside their windows. With the 20-event split, the models exceed
the gauge on 1,952, 2,018 and 2,019 of the remaining 2,556 days. Lateral
flow supplies 90–94% of the water delivered by hillslopes on those dates.
This identifies the dominant pathway. Antecedent storage, water supply,
drainage rates and mistimed storms remain possible contributors. Neither
this partition nor outlet discharge alone identifies a snow defect.

Follow the [lateral flow traces](../drainage/README.md) for the timing, soil depth groups and hourly donor checks using these same calibrated runs.

## Floods and sediment

For the largest 20 observed events across **all months**, peak daily bias
within ±1 day is −30.5%, −37.7% and −38.0%. Centered seven-day volume
bias is −18.6%, −25.8% and −26.5%. On January 1, 1997 the gauge averaged
56.63 m³/s against 41.38, 22.70 and 23.75. December 31, 2005 goes the
other direction, with 37.94 observed against 42.85, 39.80 and 41.27.

[Unfitted sediment](sediment.csv) also separates Fortran from both Rust
modes. Against 14,647 t of suspended load through September 29, 1992,
outlet export was 5,469 t, 942 t and 927 t. Observed suspended load
and simulated total export differ in scope. These results give no basis
to attribute the large sediment gap to the distributed switch alone.

## Run checks

The fresh Fortran and distributed outlet files reproduced their previous
calibrated digests exactly. All 601 pass files per model were checked.
Both [Rust outlet audits](audit.csv) cover 16,802 days. The eight historical
Fortran peak flags have negligible impact on the daily scores. See
[standard](standard-passes.csv) and [distributed](distributed-passes.csv)
pass manifests and [native hashes](../lateral/availability/passes-F25.sha256).

Run files remain on forest under `/home/workdir/blackwood-three-TOsLHmyQ`.
After interrupted launcher sessions, standard resumed twice from 57 and
82 verified passes and distributed resumed from 56. Unfinished hills
restarted from January 1980. The native watershed restarted from 1980
using all 601 fresh native passes. No partial route entered the comparison.
Concurrent work and restarts make elapsed times unsuitable for benchmarking.
