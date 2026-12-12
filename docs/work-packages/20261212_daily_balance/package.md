# Daily agricultural water balance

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

## Remaining model differences

Four daily ET differences exceed 0.01 mm. For corn,soybean,wheat,alfalfa(4yrs)-
consv till, evaporation differs on year 1 days 130 and 131 and transpiration
on day 196. Day 131 has the largest ET gap, 1.45512051 versus 1.5020727 mm.
In the conventional till rotation, evaporation differs on year 5 days 274
and 275, with transpiration offsetting enough on day 275 to bring ET within
0.01 mm. Profile stocks differ by over 0.01 mm on 98 days, peaking in the
conservation rotation on year 1 day 133 at 554.689109 versus 554.607900 mm.

Next trace hourly redistribution between the upper layers in the conservation
rotation on year 1 day 129. Both receive 10.4 mm of rain with zero runoff.
Lateral flow is already 0.318599778 versus 0.31821948 mm before the larger
evaporation differences. Replay from initialization and compare entering
layer stocks before isolating a routine. No conservation failure was found.
