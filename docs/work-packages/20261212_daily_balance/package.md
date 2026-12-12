# Daily agricultural water balance

## Repair and verification

Rust `b1a06f820c13a2bcfdc81dae2c460430f6c1e56f` with Forest
`48e50aa5b3c6bd3d17d820ca565e981163bf1a7a` passes all 19,349 days.
Every daily difference in the [updated comparison](thaw/comparison.csv)
is below 0.01 mm. Keep both focused tests and the full-history replay
when changing winter processing. The original results follow below.

| Maximum absolute daily difference in mm | Original | After bottom thaw | After both fixes |
| --- | ---: | ---: | ---: |
| Evapotranspiration | 0.046952 | 0.015703 | 0.000877 |
| Total profile water | 0.081209 | 0.025399 | 0.005488 |
| Net storage change | 0.046969 | 0.015693 | 0.003336 |
| Runoff | 0.003295 | 0.003307 | 0.003307 |

Worst daily closure is 0.000292 mm in Forest and 0.000308 in Rust,
both on conservation till year 1 day 222. Signed residuals sum to
−0.170010 and −0.170004 mm. Runoff sums are 750.327359 and 750.332132 mm.
The slight increase in the runoff gap accompanies two independent corrections
to timing. ET sums are 22278.709810 and 22278.710654 mm. The updated CSV
gives both values at each maximum and full-period flux sums.

### Bottom thaw in conservation till

On OFE 1, year 1 day 129 of corn,soybean,wheat,alfalfa(4yrs)- consv till,
the first layer already differed by 0.081569 mm before hourly infiltration.
Air minimum was −1.8 °C. Hour 4 began with the first 10 mm cell frozen
and holding 0.96 mm ice. Dry-point restoration had left the next cell
flagged 2 with zero ice and zero frozen thickness. Both models supplied
8.42457962 W/m² net heat. The parent stopped after clearing the flag because
zero ice consumed zero energy. This lost the rest of the hour.

Forest src/mltbtm.for charges at least one second per completed cell.
The remaining 3599 seconds supply enough heat to melt 0.090508 mm
using 335 MJ/m³. The retreat proposal is below 1 mm so frozen thickness
stays fixed and melt enters the next cell. Forest carries 0.869492302 mm
ice into hour 5. Rust `772e52d` now advances elapsed time for each completed
cell and spends the remaining time on partial melt. The focused test
failed on `5a61ff5`. It checks zero and trace ice, latent heat and water
conservation. Day 131 ET is now 1.455121 mm against 1.45512051 in Forest,
down from 1.5020727. Pinned openWEPP ce22bcd coupling/frost.rs also
stops on zero energy consumption.

### Winter entry in conventional till

On OFE 1, year 5 day 270 of corn,soybean,wheat,alfalfa(4yrs)- conv till,
Forest enters WINTER with 0.0642715022 mm frost depth and Rust with
0.06427022 mm. Forest src/winter.for clears all four reported depths
below 0.1 mm. The fine cells retain water until FROSTN exchanges it.
Rust reconstructed the retired front from those cells and continued
WINTER on days 271–273, carrying a warm previous temperature into day
274. Forest restarts at the daily minimum. The different early frost hours
changed redistribution and evaporation.

Rust `b1a06f8` keeps the depth reset separate from fine-cell ice. The
regression failed on `772e52d` with the native depth. It checks a warm
day, preservation of water and the exact 0.1 mm boundary. Day 274 ET
is now 0.53251299 mm against 0.532514561 in Forest, up from 0.51681182.

### Checks

Run the replay command below with a fresh directory for each comparison.
It defaults to the repaired Rust commit. Pass `5a61ff5` or `772e52d` as a
third argument for the preceding stages. In the two rotations' native logs,
inspect ICE and HEAT for entering cells and STEP for the MLTBTM cell,
flag, seconds elapsed, heat flux, required energy, time spent, proposed
retreat and melt fraction. ENTRY records WINTER dispatch, depth in metres
and previous winter status on days 269–274 of year 5.

```sh
cargo test --locked bottom_thaw_continues
cargo test --locked winter_retires
cargo test --workspace --locked
cargo build --release --locked
```

All 258 ordinary tests passed. Harvest and contour checks and the separately
staged [sediment pass test](../20261212_sediment_delivery/package.md)
passed. The [peak replay](../20261212_ag_peaks/package.md) with the Forest
revision above found 213 active dates, maximum gap 0.001025245 mm/h on
conventional till year 7 day 28. Ten exports sum to 0.2048486558 versus
0.2048449403 kg/m. The largest difference was 0.000004873 kg/m on
conservation till year 6 day 41.

## Original baseline

Verified on 2026-12-12. Forest `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`
and Rust `4a65a5e5662d5dc0790762075cd4ac745a8a8678` both pass.
All 25 schedules use the [agricultural archive](../20261211_agricultural_management/)
with its sidecars, soil version 7778, mukey 68497, station 454338 and hourly
seepage. This covers 53 simulation years and 19,349 matched days on OFE 1.
Daily closure here refers to daily totals from hourly balance runs.

## Reproduce

From the Rust repository with Cargo, gfortran, make, patch and Python 3.10+
available, choose an unused directory on a filesystem with build space.

```sh
pkg=docs/work-packages/20261212_daily_balance
bash "$pkg/replay.sh" /path/to/new-directory ../wepp-forest
```

The script builds pinned archives with read-only diagnostic writes in scratch
copies. It checks the traced Rust daily CSV byte for byte against the standard
build after the agricultural calendar and harvest checks. In the verification
run, all 25 Forest H2.wat.dat files also matched the prior uninstrumented
replay byte for byte. Inspect `cases/<schedule>/{native,rust}` for OPENWB and
DAYWB in metres. The [comparison](comparison.csv) records flux sums, mean
absolute differences, counts above 0.01 mm and the worst paired values in
mm. The script regenerates it in the scratch directory. Last digits may vary
with compiler and floating-point formatting.

## Independent checks

Use single-precision model values before rounding to report columns
(several Forest fields print to 0.01 mm). Start with initialized profile
water, snow water equivalent and intercepted water, with empty thaw stores.
Keep the previous evening's stocks across year boundaries. Match OFE,
simulation year and Julian day. Check for zero irrigation, tile flow and
surface and subsurface runon. For each day, Δ means closing minus opening.

* Snow residual = precipitation − liquid input − Δ snow water equivalent.
* Land residual = liquid input − runoff − transpiration − soil and residue
  evaporation − percolation − lateral outflow − Δ (profile water including
  ice + canopy carry + surface pond + bottom water).
* Whole residual = snow residual + land residual. Liquid input cancels.

The test allows 0.001 mm per day for each residual and 0.05 mm absolute
signed drift over each schedule for roundoff. These are local test limits.
The 0.01 mm model comparison is diagnostic. Sums across independent runs
are sums of depths. Only changes in storage are accumulated.

| Metric in mm | Forest | Rust |
| --- | ---: | ---: |
| Precipitation | 20449.700968 | 20449.700857 |
| Runoff | 750.327359 | 750.328772 |
| Evapotranspiration | 22278.709810 | 22278.716597 |
| Deep percolation | 2047.677558 | 2047.677533 |
| Lateral outflow | 2365.757671 | 2365.753929 |
| Net storage change | −6992.601420 | −6992.605854 |
| Signed residual across schedules | −0.170010 | −0.170119 |
| Largest absolute schedule drift | 0.022787 | 0.022446 |
| Largest absolute daily residual | 0.000292 | 0.000295 |

The largest Forest residual was on conservation till corn/soybean/wheat/alfalfa
year 1 day 222. Rust peaked on fallow tilled 0.5% contours year 1 day 238.
Both residuals were negative. Storage drawdown supplies the excess of
outflows over precipitation.

As a negative control, omitting the pond produces 22 daily failures above
0.01 mm in each model. On corn,soybean-fall mulch till year 2 day 18,
Forest held 1.36256637 mm and Rust 1.3625664 mm overnight. Both released
it on day 19. Including that store gives day 18 residuals of −0.000007544
and −0.000008630 mm. The two-day cancellation hides this omission in totals.

## Model differences before repair

Four daily ET differences exceed 0.01 mm. For corn,soybean,wheat,alfalfa(4yrs)-
consv till, evaporation differs on year 1 days 130 and 131 and transpiration
on day 196. Day 131 has the largest ET gap, 1.45512051 versus 1.5020727 mm.
In the conventional till rotation, evaporation differs on year 5 days 274
and 275, with transpiration offsetting enough on day 275 to bring ET within
0.01 mm. Profile stocks differ by over 0.01 mm on 98 days, peaking in the
conservation rotation on year 1 day 133 at 554.689109 versus 554.607900 mm.

The first lead was redistribution between the upper layers in the conservation
rotation on year 1 day 129. Both receive 10.4 mm of rain with zero runoff.
Lateral flow is already 0.318599778 versus 0.31821948 mm before the larger
evaporation differences. The full replay traced this to frost processing.
No conservation failure was found.
