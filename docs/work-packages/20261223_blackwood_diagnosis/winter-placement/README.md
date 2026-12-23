# Winter storm placement at Blackwood Creek

[Standalone viewer](placement.html) · [Compensation review](review.md) · [Scores](scores.csv) · [Paired changes](contrasts.csv) · [Events](events.csv) · [Years](years.csv)

**Keep the Rust midnight correction.** Preserving the generated start explains 30.47 mm of the 33.79 mm increase in March 31 snow water between Forest 260430 and standard Rust. It explains 0.87 day of the 2.64-day April–July outlet delay. Other differences still account for most of the seasonal timing gap. This experiment establishes why the models differ. The gauge cannot tell us which snow stock is right.

## Controlled change

In Forest, generated hour 23 means 22:00. On day 24, a two-hour storm beginning then should finish at midnight. Historical STMTIM moves it an hour earlier. For a three-hour storm, Forest uses hours 21–23 of the first day. Corrected Rust uses hours 23–24 followed by hour 1 of the next day. The air temperature of each receiving hour determines phase. The [original correction](../../20261216_mr02_winter/package.md#verified-winter-arrivals) at `9cff319a` is a defect fix.

The [scratch change](historical.patch) restores only the historical start adjustment in standard Rust. The [clock probe](verify-clock.sh) matched the start generator, applied start and wet-hour count of native STMTIM for all 366 Julian days × 24 integer durations on both `dac3c950` and `56e47a6c` with above-trace rainfall. This checks the placement rule. Temperature history, melt, downstream interception and event dispatch remain Rust's. The historical calculation runs only in the experiment.

Use the [April–July controls](../spring/README.md) for F (archived Fortran 260430), S (corrected standard Rust) and D (corrected distributed Rust). H is standard Rust with historical placement on hills and channels. X routes H passes through corrected channels. Y routes S passes through historical channels. All runs use the original unadjusted weather, hourly water balance, corrected widths, 600 s routing, n = 0.040, 601 hillslopes, 2,335 OFEs and 315 channels. No parameters were fit. The runs begin in 1980. Scores cover every day in 1982–2025 at USGS 10336660, outlet 916, with no holdout.

## Where fit changes

| Daily outlet measure | F | H | S | D |
|---|---:|---:|---:|---:|
| Full NSE | 0.5775 | 0.5275 | 0.5230 | 0.5227 |
| Full KGE | 0.5923 | 0.5667 | 0.5629 | 0.5614 |
| Full volume bias | −27.0% | −27.7% | −27.7% | −27.8% |
| November–December NSE | 0.5360 | 0.5278 | 0.4857 | 0.4924 |
| November–December volume bias | +16.3% | +16.4% | +9.9% | +9.4% |
| April–July NSE | 0.4889 | 0.4151 | 0.3693 | 0.3623 |
| April–July KGE | 0.6161 | 0.5777 | 0.5796 | 0.5765 |
| April–July volume bias | −30.7% | −31.4% | −29.7% | −29.7% |
| April–July center relative to gauge | +3.78 d | +5.56 d | +6.42 d | +6.55 d |

The correction decreases excess discharge in late autumn and increases spring volume. **November and December behave differently.** From H to S, November bias changes little (+49.7% to +49.2%). December goes from +0.1% to −9.3%. April–May remains about 50% low, while June–July goes from −3.2% to +2.4%. The seasonal center is the discharge-weighted mean day on April 1–July 31, differenced against observed and averaged equally over 44 years. S centers later than H in 39 years. Daily squared error increases in 23 of 44 seasons.

The H → S increase in summed daily squared error is 1,177.55 of the 3,074.03 (m³/s)² gap from F to S in April–July (38.3%). Omitting estimated days and flagged historical peaks gives 924.18 of 2,689.23 (34.4%). These fractions depend on the comparison order. Enabling the historical clock **only in channels** changes the spring center by +0.0032 day (S → Y). With historical hills, H → X changes it by −0.0032 day. The largest absolute spring daily effect of either channel substitution is below 0.030 m³/s.

Full-record NSE hides large offsets between events. H → S adds only 239.06 (m³/s)² across 16,071 days, or 1,508.31 if October 2021 is excluded. Over the scored record total volume changes by +59,832 m³ against 1.006 billion m³. Selected daily means in m³/s illustrate both directions.

| Date | Gauge | F | H | S | D |
|---|---:|---:|---:|---:|---:|
| May 19, 2005 | 16.71 | 8.61 | 6.70 | 6.87 | 6.32 |
| Dec 15, 2016 | 10.08 | 11.46 | 16.75 | 3.20 | 2.88 |
| Oct 24, 2021 | 6.65 | 35.79 | 43.16 | 9.94 | 9.19 |
| Oct 25, 2021 | 3.17 | 4.46 | 2.48 | 10.48 | 10.57 |

[Contrasts](contrasts.csv) give the date, both values, observed discharge and total change for each pairing. The largest absolute H → S spring difference was July 17, 2017, from 2.068 to 4.807 m³/s against 0.977 observed. The December and October examples above are the largest H → S differences in November–December and the full record respectively.

## Hillslope water

[Seasonal accounting](seasons.csv) uses October of the preceding year through March for each winter. [Monthly results](monthly-water.csv) group calendar months of the scored years. Depths are in mm over the 26.579 km² of contributing hillslopes. Liquid is rain plus melt. Delivery includes surface, lateral, tile drainage and groundwater baseflow.

| Annual mean stock or period total (mm) | F | H | S | D |
|---|---:|---:|---:|---:|
| October–March precipitation | 1,280.99 | 1,280.99 | 1,280.99 | 1,280.99 |
| October–March liquid | 590.92 | 587.81 | 557.34 | 557.34 |
| March 31 snow water | 690.05 | 693.37 | 723.84 | 723.84 |
| March 31 soil water | 235.46 | 238.82 | 228.09 | 228.87 |
| April–May liquid | 572.01 | 559.26 | 565.95 | 565.95 |
| April–May soil gain | 99.83 | 104.53 | 116.70 | 116.94 |
| April–May delivery | 295.61 | 276.30 | 272.38 | 270.93 |
| May 31 snow water | 302.20 | 319.55 | 343.33 | 343.33 |
| June–July liquid | 330.41 | 347.58 | 371.17 | 371.17 |
| June–July delivery | 313.27 | 326.32 | 345.20 | 346.23 |

Over 1980–2025 H and S both receive 70,391.797 mm of precipitation and 70,267.23 mm of liquid to the precision shown. The correction redistributes water across seasons. It leaves less soil water entering April and accounts for 12.16 mm of the 16.87 mm extra April–May soil gain. Even with the historical schedule, H delivers 19.31 mm less than F in April–May. The pre-channel seasonal center shifts 1.71 days from F to H and another 0.86 day from H to S. Next isolate soil entry and lateral transfers on May 19, 2005 with matched entering states. See the [review](review.md).

## Reproduce manually

Use the archived [standard full runs](../spring/README.md) in the same directory as the S8 calibration controls. Their release executable is from `535a3bf2`, with identical production source at `4f5d644c`. The trial used the latter archive. Run from the Rust root with the project Python environment. The separate scratch directory keeps all generated model output away from the repository.

```bash
set -eu
d=docs/work-packages/20261223_blackwood_diagnosis
wp="$d/winter-placement"
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
w="$cal/spring"
h=$(mktemp -d "$cal/winter-placement.XXXXXXXX")
p=.venv/bin/python
mkdir "$h/tree" "$h/full" "$h/results"
git archive 4f5d644c Cargo.toml Cargo.lock src third_party examples | tar -x -C "$h/tree"
patch -d "$h/tree" -p1 < "$wp/historical.patch"
(cd "$h/tree" && cargo build --locked --release)
cp "$h/tree/target/release/wepp-forest-rs" "$h/full/model"
bash "$wp/verify-clock.sh" /workdir/wepp-forest "$h/tree"
bash "$wp/verify-clock.sh" /workdir/wepp-forest "$h/tree" 56e47a6c
"$p" -B "$d/spring/replay.py" "$cal/final/p100_t0" "$h/full" standard --workers 36 --threads 16
bash "$wp/cross.sh" "$h" "$w" channels
bash "$wp/cross.sh" "$h" "$w" hills
"$p" -B "$wp/hydrology.py" "$w" "$h" "$h/results" --workers 8
"$p" -B "$wp/compare.py" "$w" "$h" "$h/results"
"$p" -B "$wp/report.py" "$h" "$h/results"
```

The first routing jobs were interrupted. All three routes restarted from January 1980 with the original complete passes. [Pass hashes](passes.csv) identify each historical and corrected pass and the unchanged deck. All 16,802 dates and 2,335 OFEs were read. The [route checks](runs.csv) verify complete outlet and sediment budget calendars with matching export. The largest absolute water residual was 1.0352 m³, and the largest absolute sediment residual was below 2.2 × 10⁻⁹ kg. Historic text precision and peak warnings follow the [three-way study](../spring/README.md). Scores use daily volume divided by 86,400 s. The HTML contains all daily discharge values and hillslope series rounded to six decimal places in mm. Download selected days directly from the viewer.
