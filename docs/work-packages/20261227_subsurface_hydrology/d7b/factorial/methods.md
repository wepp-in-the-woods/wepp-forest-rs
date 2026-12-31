# Cedar calibration methods and replay

28 December 2026 UTC · [Design](plan.md) · [Findings](README.md) · [Work package](../../package.md)

## Hold the watershed fixed

Start with the [D7b Cedar Map archive](../methods.md). Forest-RS `ae3db413` uses distributed D6, one soil column per source OFE, eight drainage intervals per hour and the 2 m surface target. Preserve all 864 hills, 1,904 OFEs, 371 reaches, the 1 ha threshold for baseflow admission, zero initial groundwater and zero deep loss. Keep the source layer conductivities, partial final depths, 200 mm treatment break and 75% initial saturation. The forcing is the original gridMET/CLIGEN deck without a precipitation multiplier. All five vegetation records use Kcb 0.80. Retain smoothed temperature, hourly Harder–Pomeroy with zero offset, hourly single-layer pack, 100 kg/m³ fresh snow, unit compaction, albedo 0.50 and active frost.

[Stage the factorial](campaign.py) in scratch. The input digest covers filenames and contents. Check the control against the earlier hashes of inputs, combined hill passes and routed outlet. The multiplier applies to each hill's original mapped value before writing its terminal conductivity in mm/h. At the higher anisotropy level, change the ratio on 4,330 layers from 10 to 25. Leave the 3,095 isotropic layers at 1. Preserve the channel planes. Only reuse a hill from the other anisotropy case if its entire soil input matches and the other inputs are shared. The 0.10 mm/h unmapped default never replaces Cedar's project map.

## Separate release from recharge

[Run both recession histories](routes.py) from 1 January 1980. In the distributed driver, groundwater receives the sum of each OFE's daily bottom drainage times its own area. It has no return path into the soil. Previous release leaves storage before the next day's release. With zero seepage and daily release fraction b the equivalent equations in m³ are

```text
available[t] = retained[t−1] + recharge[t]
release[t]   = b × available[t]
retained[t]  = available[t] − release[t]
```

A profile drains through the last soil cell and the restrictive layer in series. The thickness-weighted conductivity is (z + d) / (z/Ksoil + d/Kbed), with last-cell thickness z and bed thickness d. The prepared footer sets d to 10 m. Effective conductivity can slightly exceed Kbed when the soil conducts faster. D6 also limits the bottom rate by the mobile water divided by 24 hours. See [BottomBoundary and the D6 rates](../../../../../src/continuous/soil.rs). Compare daily variability and January–May means with the realized daily maximum in [recharge](results/recharge.csv). The coefficient of variation is sample standard deviation divided by mean over complete years.

The 0.12 cases use ordinary model passes. Reconstruct these releases across every hill and day using the WAT drainage field and the driver's unrounded area convention. At 0.04 repeat the same reservoir calculation using [D7a1's diagnostic](../../d7a1/replay.py). Round through the model's binary32 field and 10⁻⁹ m³ HBP quantum and replace only the decoded groundwater volume. Route each case through all 371 reaches, preserving tributary order, channel storage, losses and the admission threshold. This is a replay of the slow reservoir and the full network. No hill hydrograph is scaled to approximate a routed discharge.

The 0.04 cases refer to the 0.12 HBP files for the other fluxes. Their embedded groundwater state is superseded by the replay ledger. The [closure table](results/closure.csv) repeats source hill costs and pass hashes across these pairs. The route costs and outlet hashes are specific to each run. The checks use hills 157 and 854 at the extrema of mapped K and hills 15, 477, 429 and 395 with two through five OFEs. Run these directly at 0.04 under each soil treatment. Require identical daily surface, lateral, recharge, soil water and SWE arrays between rates, then compare release to the independent reconstruction with [D7a1's single-precision tolerance](../../d7a1/groundwater.py). The reported WAT and pass quantities have separate roundoff. These checks do not establish byte identity with a complete direct 0.04 watershed run.

## Score against USGS 14139700

Use [the earlier daily gauge](../../../20261226_hourly_snowpack/n5/cedar.csv) without area correction. The model covers 19.33 km² against 20.54 km² for the gauge. Depth equivalents use 19.25814332 km² of hillslopes for both series. Full simulations end on 31 December 2003. Exclude the first two years from scores and stop on 29 September 2003, the last observation. Include 304 estimated days in the 7,942-day primary record and repeat without them. Monthly comparisons take the mean over the retained dates in each month. The historical split and the partial last year are included in the [score table](results/fit.csv). Neither period is independent of development.

[Score](analysis.py) using original KGE, NSE and their arithmetic mean. Positive bias means excess simulated volume. Pair the same calendar years in 10,000 bootstrap resamples using seed 20261226. Resample partial 2003 as a block in the periods containing it. Intervals show sampling variation about a comparison to the control, conditional on the model and forcing. They do not account for selection among eight cases. For each of the three changes, hold the other two factors fixed in each of four [paired differences](results/effects.csv). Equal weighting gives a main effect within these levels. The spread shows interactions. Two levels cannot identify curvature or an interior optimum.

Use complete calendar years 1982–2002 for [monthly means](results/cycle.csv) and budgets. Seasonal groups retain November–March, April–July and August–October within each calendar year. Compute spring timing from days since April 1. The 284 dry windows use eight consecutive non-estimated gauge readings within August or September with zero control liquid supply on the last seven days. Windows can overlap. Use the median closing discharge. Use [the 100 fixed gauge peaks](../../../20261226_hourly_snowpack/n5/centers.csv) and [existing review rules](../../d7a/plan.md#consequence-screens) in both periods. 'Nearby' chooses the largest daily mean from −1 to +1 day, preferring the center and then the earlier date on ties. Sum the centered seven days and separately the three following days. A miss means the nearby peak was below half the observation. Peak and volume biases compare sums over the same events. The [storm budgets](results/storms.csv) include soil and snow storage on the evening before each seven-day window.

After observing the NSE and flood rankings, split the [sum of squared daily errors](results/squared.csv) between the 100 exact gauge peak dates and all remaining 7,842 days. This describes where the change in NSE comes from. The second group includes other storm days. No events or scoring weights changed.

The [daily table](results/daily.csv) gives outlet discharge in m³/s and land fluxes and stocks in mm. Soil fields are shared across each pair. A suffix of 04 distinguishes the slower release. The [ledger](../reduce.py) checks local solver balances, reservoir closure, groundwater admission and channel storage. Its land remainder omits surface and frost stores. Stock differences there and in the channel reconstruction start on day two. Keep reported channel residuals and unmet demand separate. This calibration does not qualify sediment or provide independent observations of the subsurface fractions.

## Manual replay

From the repository root use the [project environment](../../../../python.md), the pinned [D7a binaries](../../d7a/methods.md) and original [D7b Map archive](../methods.md). No changes to the soil producer or shipped CLI are needed.

```sh
P=$PWD/.venv/bin/python
D=docs/work-packages/20261227_subsurface_hydrology/d7b/factorial
W=/workdir/scratch/forest-d7a.ice44
U=/workdir/scratch/forest-d7b-83519a07
R=$(mktemp -d /workdir/scratch/cedar-d7b.XXXXXXXX)
"$P" -B "$D/../../d7a1/replay.py" "$R"
X=$R/diagnostic/target/release/wepp-forest-rs
"$P" -B "$D/campaign.py" "$W" "$U" "$R" 43
"$P" -B "$D/routes.py" "$R" "$W" "$X" 6 map
"$P" -B "$D/routes.py" "$R" "$W" "$X" 7 half fast
"$P" -B "$D/routes.py" "$R" "$W" "$X" 16 both
"$P" -B "$D/decks.py" "$R"
"$P" -B "$D/analysis.py" "$R"
"$P" -B "$D/report.py"
"$P" -B "$D/verify.py"
uv run --no-project --with playwright python -B "$D/browser.py" "$R"
```

The [deck check](decks.py) examines all eight input directories and verifies pass reuse. The study used `/workdir/scratch/cedar-d7b-152c3893` and the existing D7a1 replay binary with SHA-256 `3dde5a8681e9c515e7b7d040d5eac92d78914d2718b9d7b09f8855eff4794e13`. Routing overlapped the simulation of the next soil deck where possible. For existing runs start with the deck check. The initial request for 18 threads on the final pair was rejected before simulation. Both routes used 16 workers on retry. For a portable check without scratch archives, run the report and verification steps alone. The latter independently recomputes reservoir release by convolution with geometric survival and checks published scores, event windows, table pairing and embedded data. The [browser check](browser.py) accepts explicit file and project preview URLs after the screenshot directory.
