# Can channel calibration recover Blackwood’s storm loads?

28 December 2026 · [Interactive channel calibration](delivery.html) · [Sediment study](../package.md) · [Spatial diagnosis](../spatial/README.md)

**Retain the original D10 parameters.** The best of 22 Forest-RS histories delivered 8.4 times as much sediment during the 36 storms as the control. It still missed almost two thirds of the observed storm mass and delivered 3.8 times the observed load on other days. Its apparent improvement depended on a nineteenfold increase in fresh channel detachment. We have no independent evidence for that source or the resulting bed inventories.

## What the search recovered

All loads below are metric tonnes for the same days. The [protocol](plan.md) weights individual event errors, total storm error and total error outside the windows equally on a log scale. Smaller is better. A hit falls within 50–150% of measured event load. The native reference has its own hydrology. Every Rust treatment received identical hillslope sediment and water, including the same outlet discharge peaks.

| Treatment | Score | Hits / 36 | Storms | Outside | All days | Two 1986 floods |
|---|---:|---:|---:|---:|---:|---:|
| USGS suspended load | — | — | 13,238 | 1,410 | 14,647 | 5,228 |
| wepp_260430 | 1.544 | 6 | 1,700 | 3,769 | 5,469 | 272 |
| D10 control | 2.500 | 1 | 562 | 417 | 979 | 115 |
| K2power4 | **1.162** | 14 | 4,708 | 5,382 | 10,090 | 441 |
| K2settle | 1.174 | 14 | 3,885 | 3,731 | 7,616 | 366 |
| K2C70mixed | 1.316 | 5 | 2,283 | 1,551 | 3,834 | 281 |
| noSettle, diagnostic | 1.233 | 16 | 4,530 | 7,188 | 11,718 | 425 |

**K2power4** doubled channel erodibility from 1×10⁻⁶ to 2×10⁻⁶ in the channel file, kept critical shear at 19 Pa and set the R3 settling exponent to 4. Settling area falls rapidly as stress increases above 19 Pa. Other channel settings retain their defaults. The trial undershot 16 events and overshot six. It hit eight of the first 19 and six of the last 17. Daily load NSE rose from 0.021 to 0.083 while daily correlation fell from 0.500 to 0.403. The median simulated to observed event ratio rose from 0.067 to 0.636.

**K2settle** kept the doubled erodibility and reduced settling area to 10% at all flows with the default exponent of zero. It hit as many windows while exporting 1,651 t less outside them. The score difference of 0.012 gives little reason to prefer one mechanism. In the mixed runs, raising critical shear from 50 to 70 to 100 Pa reduced outside mass from 2,614 to 1,551 to 780 t. Storm mass fell from 3,228 to 2,283 to 1,497 t. Even removing gravitational settling during flow left a large storm deficit and delivered over five times the measured load outside the windows. Dry deposition and transport capacity still apply in that diagnostic.

This was a sparse adaptive search. We used the original route, 19 alternative fits and two diagnostic extremes. The lowest score lies at the largest erodibility and exponent tested. We cannot infer a global optimum or defend the settings as measured properties. Moving the entire network toward greater delivery risks fitting a few more events by supplying sediment throughout the year.

## Is the sediment arriving late?

Both large floods in February and March 1986 reached their daily sediment maxima on the observed dates in K2power4. The model exported just 307 of 2,374 t and 134 of 2,854 t, respectively. Across all 36 windows, 31 modeled load peaks were within a day of the measured peak, compared with 32 in the control. Peak dates inside a fixed window do not measure instantaneous timing or account for missed storms.

Expanding the union of windows by three days on both sides increases the K2power4 share of its own export from 46.7% to 59.1%. The corresponding observed shares are 90.4% and 92.9%. Even seven extra days yield 68.8% versus 94.4%. Overlaps count once. A modest timing error cannot account for the missing concentration of sediment in the storms. Window 26 is a useful follow-up. D10 reproduced 99.2% of the measured water volume. The treatment increased sediment from 32 to 292 t against 625 t measured.

## What changed in the channels?

[Network budgets](results/budgets.csv) · [Selected reaches](results/reaches.csv) · [Balance and identity checks](results/audit.csv)

The same 2,716 t of hillslope material arrived in both simulations. Over the scored days the K2power4 balance in tonnes was

```text
Hillslope input + fresh detachment = outlet export + Δ loose bed + Δ suspended
       2,716.264 + 27,158.219       ≈ 10,089.846 + 19,785.063 − 0.426
```

Fresh detachment increased by 25,757 t. The bed retained 16,647 t more than in the control. Gross pickup fell from 21,603 to 5,608 t. Pickup moves previously deposited material and consumes part of the erosion allowance. Reducing settling can therefore alter both sediment supply and delivery. The share trial independently illustrates this interaction. Halving potential pickup almost doubled fresh detachment from 1,401 to 2,747 t, yet storm export increased by only 30 t.

Reach 821 alone stored another 10,203 t during scoring in K2power4, with no recorded pickup. Its control gain was 771 t. Verify its grade independently. Upstream, gross pickup at 759 fell from 1,128 to 52 t and export rose from 196 to 1,772 t. At 739, export rose from 1,135 to 11,234 t. These reach exports include upstream arrivals and cannot be added as distinct sources. The calibration shows sensitivity to settling and fresh supply. It does not isolate the effect of replacing ten spatial segments with one.

Across 104,478 route days and 32,910,570 reach-days the largest absolute reach bed discrepancy was 9.13×10⁻⁸ kg. The largest daily network discrepancy was 9.04×10⁻⁸ kg, and the largest absolute cumulative discrepancy was 1.02×10⁻⁵ kg. The largest solver-reported class error was 1.72×10⁻⁹ kg. Source and class tracking and substrate availability still require an independent interval check. A second reduction reproduced all seven tables byte for byte.

**Next decision.** Compare the control and K2power4 on matched water and incoming class loads at 759 and 739. Trace pickup, fresh erosion, redeposition, remaining substrate and capacity rejection on each accepted interval with the correct opening inventories. Include windows 22, 23 and 26. Check the physical evidence for channel supply before fitting more parameters or changing spatial resolution.

## Data and reproduction

[Search decisions and objective](plan.md) · [All settings](grid.csv) · [Channel parameter definitions](../../../usersum/channel-parameterization.md) · [Hydrology and observation sources](../package.md#reproduction)

We used the archived Forest-RS D10 executable (ae3db413) and the original 601 hillslope passes. D10 uses distributed hydrology, anisotropy 10, Kcb 0.95, Daymet ×1.20, hourly Harder–Pomeroy with snowpack, and frost. The [D7a archive](../../20261227_subsurface_hydrology/d7a/README.md) includes the pass manifest. Every treatment uses the same 315 reaches, mapped widths, slopes, roughness, erodible depths, particle properties and routing clock. Changes apply uniformly to the network. R3 computes two sediment updates within each accepted MC4 water interval. F is a separate historical simulation with wepp_260430 (dac3c950) and its own calibration. Only contrasts between Rust treatments isolate channel settings.

The watershed reader requires the year count to match the passes. [prefix.py](prefix.py) verifies each original SHA-256 digest, copies the first 13 complete annual blocks verbatim and rebuilds the header, indexes and checksums. All treatments begin with empty channel sediment stores on January 1, 1980. Two years build up sediment before scoring. Each route ends December 31, 1992. The shortened control must match the original D10 budget byte for byte over this prefix and reproduce all corresponding water, peak and event records exactly.

We fit all 3,925 days with measured suspended loads at USGS 10336660, January 1, 1982 through September 29, 1992. We keep zero loads, convert US short tons to kg with 907.18474 and sum in metric tonnes. The gauge excludes bedload, while the models report total export. The model area is 8.12% smaller. Neither difference is corrected. The 36 fixed windows occupy 282 days. Other days include smaller storms and recessions. All dates inform the fit, including both early and late groups. Those splits describe sensitivity within the calibration period.

The [daily data](results/daily.csv) are kg/day. The [scores](results/scores.csv), [event loads](results/events.csv) and [window sensitivity](results/timing.csv) can be reproduced from the repository with the [project environment](../../../python.md) and the pinned gauge fixture. The report itself needs only the committed tables and the shared theme.

```sh
k=docs/work-packages/20261228_sediment/calibration
py=$PWD/.venv/bin/python
tmp=$(mktemp -d)
"$py" -B "$k/metrics.py" "$k/results" "$tmp"
for f in scores events timing; do cmp "$tmp/$f.csv" "$k/results/$f.csv"; done
"$py" -B "$k/report.py"
```

### Manual reroute

This requires the original local archives, GNU time and scratch space. Use a new working directory. The two integers passed to [route.py](route.py) control concurrent jobs and threads per job. Reduce job concurrency on smaller machines. Run the control first. [reduce.py](reduce.py) checks every history against the control, rechecks the settings and compares the control and F scores with their earlier published values.

```sh
a=/workdir/scratch/forest-d7a.ice44
b="$a/base/blackwood/D-both"
native=/workdir/blackwood-three-TOsLHmyQ/260430/daily.csv
w=$(mktemp -d /workdir/scratch/blackwood-delivery.XXXXXXXX)
uv run --no-project --with google-crc32c python -B "$k/prefix.py" "$b" "$w/passes"
"$py" -B "$k/route.py" "$a" "$w" 1 10 control
"$py" -B "$k/route.py" "$a" "$w" 8 5 K2 C10 K2C10 settle share loose combined limit
"$py" -B "$k/route.py" "$a" "$w" 8 5 power2 power4 delayed K2C50 K2C100 K2C50mixed K2C100mixed noSettle
"$py" -B "$k/route.py" "$a" "$w" 5 8 K2C70mixed K2C35 K2power4 K2settle settle03
"$py" -B "$k/reduce.py" "$b" "$w" "$native" "$w/results"
diff -rq "$k/results" "$w/results"
```
