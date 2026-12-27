# How much water can the rocky profiles hold?

26 December 2026 · [Hourly snowpack](../package.md) · [Design](plan.md) · [Thawed intake](../conductivity/README.md) · [Reproduction](#checks-and-reproduction)

**Follow-up · 27 December 2026 UTC.** The [partial-depth replay](../partial/README.md) tests both bottom adjustments, whole-soil retention and fragment storage in paired full histories. See its [next decision](../partial/README.md#next-decision) for the current handoff.

**Check the pore-volume calculation before changing depth or melt.** Removing the Forest depth increment left the early Cedar flood almost entirely in storage. At Blackwood the same change added 19 mm of sampled delivery on 1 January 1997. The larger unresolved issue is how much water the model allows within the mapped volume of coarse fragments.

The field survey and model describe different quantities. We compare them on identical modeled depths and keep two kinds of evidence separate. The depth experiment reran the model. The rock calculations diagnose existing stocks without altering the water balance.

**27 December follow-up.** The [design history and cell tests](horizons.md) trace both bottom adjustments and reproduce conductivity carryover when the 200 mm boundary is absent. The retention experiment below now has a direct column check on the same panel.

## Where the profile comes from

[Retained horizons](source.csv) · [USDA survey extract](survey.csv) · [Independent reconstruction](producer.py)

The producer is [WEPPpy ssurgo.py at ef5fa09bc](https://github.com/rogerlew/wepppy/blob/ef5fa09bc/wepppy/soils/ssurgo/ssurgo.py). We checked the archived project caches, major component and horizon keys, source file hashes and final V7778 decks. The available producer revision describes the calculations. The archived files establish the values actually used.

1. `ssurgo.py` selects horizons, skips masked ones, stops at a restrictive layer and rounds the last retained bottom **up** to a multiple of 200 mm after a 210 mm minimum. The producer may split a horizon at 200 mm. The preparation process changes surface conductivity. We checked density, rock and water limits against the source across the split.
2. Forest `b96bfced`, `src/input.for` lines 576–603, adds another 200 mm to avoid losing the final layer and caps depth at 1,800 mm. [Rust](../../../../src/continuous/soil.rs) follows it. With all listed bottoms already multiples of 200 mm, removing this increment leaves complete cells. The ceiling still truncates long profiles.
3. `_computeRock` combines the mass fraction larger than 75 mm with the part of the remainder retained by sieve 10. With fractions, rock mass is `r = large + (1 − large) × (1 − passing10)`. The [NRCS soil properties handbook, §§618.7, 618.49 and 618.76–78](https://directives.nrcs.usda.gov/sites/default/files2/1725389482/Part%20618%20Subpart%20A%20%E2%80%93%20General%20Information.pdf) distinguishes fine-earth density and mass-based sieve data from whole-soil volumetric water at 33 and 1,500 kPa and near saturation.
4. For survey water fractions the producer divides each by `1 − min(r, 0.50)` before writing four decimal places. The unrounded mass fraction reproduces both inputs for 67 of 68 retained horizons. Blackwood horizon 84846484 has no survey pair. We used its archived fallback values in the model and excluded the affected profiles from survey comparisons.
5. Forest `src/scon.for` and Rust mix horizon properties into cells and convert rock mass to a fine-earth volume share. With fine-earth density `b` in g/cm³, `CPM = ((1 − r)/b) / ((1 − r)/b + r/2.65)`. Rust bounds density to 0.8–2.0 and rock mass to 85% before mixing. Both field capacity and wilting point receive the CPM factor and model bounds. Initial water also uses CPM. The upper pore limit uses `(1 − b/2.65) × (1 − trapped air)` without that volume factor.

**The two retention adjustments do not cancel.** Cedar hill 1, Zygore H1, has 32.575% rock by mass and density 0.90. The survey’s 25.9% and 13.5% become 38.41% and 20.02% in the file. For the unmixed top cell, Forest recovers 33.00% and 17.20%. Across the active Cedar sample, modeled field capacity and wilting point exceed the survey values integrated over the same cells by 32.71 and 13.95 mm. At Blackwood the differences are +5.91 and +3.13 mm. These signed means hide reversals in rockier horizons. They establish a change of basis and magnitude. Whether the empirical adjustment is desirable requires independent data.

## Pore volume and stored water

[Individual profiles](profiles.csv) · [Area-weighted geometry](geometry.csv) · [Calculations](profiles.py)

On 26 December we retrieved the [NRCS Soil Data Access](https://sdmdataaccess.nrcs.usda.gov/) horizon and fragment records for the 22 sampled map units. We matched all 68 retained horizons on map unit, component name, horizon, top and bottom, density, coarse fractions, sieve and retention attributes. Cedar record keys changed across survey vintages. We retained the original key when needed to disambiguate otherwise identical records. The local cache has a single value per horizon for fragment volume. It is smaller than the sum of the individual size classes in 63 of 67 comparisons. We used the sum from the dated extract for the volume check. The producer’s rock calculation uses the mass fields.

For each distributed OFE, integrate the survey over the same cell intersections used for the deck. This extends the last retained material through any added depth and fills a skipped surface interval with the first retained material. It isolates the storage basis from the depth choice. The following table uses common support within each basin, 100% of sampled Cedar area and 98.23% at Blackwood. All values are mm of water.

| Profile assumption | Cedar active | Cedar listed | Blackwood active | Blackwood listed |
| --- | ---: | ---: | ---: | ---: |
| Forest initial pore limit | 1,154.5 | 1,028.9 | 574.2 | 471.9 |
| Same pores scaled by CPM | 656.1 | 592.9 | 304.6 | 263.5 |
| Same pores scaled by surveyed fine-earth volume | 604.0 | 544.9 | 321.2 | 277.1 |
| Survey near saturation, `wsatiated_r` | 352.9 | 321.5 | 263.4 | 228.5 |

The middle rows assume impermeable fragments, the same fine-earth packing and the model’s trapped air. The last row uses a separate [NRCS estimate of whole-soil water near zero tension](https://directives.nrcs.usda.gov/sites/default/files2/1725389482/Part%20618%20Subpart%20A%20%E2%80%93%20General%20Information.pdf#page=117). These estimates share survey inputs. Neither is a field observation of connected storage. The difference between the middle and last rows is itself unresolved. The profile mean conceals local conflicts. For example, the unmixed Melody A horizon gives 14.48% field capacity after the two adjustments against a rounded 14% survey estimate near saturation. A direct substitution can violate the required ordering.

**Does the simulation use this room?** For each OFE we compare daily closing liquid plus ice with each fixed diagnostic limit and then area-weight the fractions of days. All 8,766 Cedar and 16,802 Blackwood days are included. Cedar active exceeds the surveyed fine-earth pore calculation on 73.5% of area-days, including 72.7% of all area-days with zero reported ice. The comparable Blackwood fractions are 18.0% and 17.1%. Without the extension the exceedance frequencies are still 72.4% and 19.1%. Under active, total water even exceeds the entire geometric volume outside the mapped fragments on 42.0% of Cedar area-days and 5.4% of Blackwood area-days. This last check allows the entire fine-earth volume to be water.

On Cedar hill 1 the survey-volume calculation yields 657.6 mm. Soil water rose from 419.8 to 537.9 mm on 27 October 1994, below that limit even at close. On 25 November 1999 it **already held 767.7 mm at opening** and rose to 911.3 mm. The two storms give different tests of the storage hypothesis. Never clip the opening stock or turn excess over a diagnostic capacity into runoff. Changing capacity alters all preceding transfers and moisture states.

The analysis assumes representative component fractions apply across each OFE. Fragments can store water and connected voids or fractured rock may contribute. We lack colocated profile observations to separate those effects. [Ward Creek soil sensors](../../20261223_blackwood_snow/soil/README.md) are outside Blackwood and measure points at selected depths. No verified Cedar profile record accompanies these decks. Neither a code defect nor a replacement capacity has been established.

## What removing the extra layer changes

Use [N5 Both](../n5/methods.md) at Rust `69ba651b` with hourly Harder–Pomeroy, zero offset, single-layer snow, albedo 0.50, smoothed air, corrected soil transfer and the existing calibrations including Blackwood precipitation ×1.20. Keep the full conductivity expression. The [fixed panel](../conductivity/plan.md) has 44 Cedar and 31 Blackwood hillslopes, 75 and 103 OFEs. Replay distributed (D) and standard (S) from 1980 through 2003 and 2025 respectively. The 150 new histories change only the increment in a [scratch build](build.py).

- **Active** uses the previous frost-enabled control. **Listed** retains frost and removes the 200 mm addition. **Archive** is the protection reference. At Cedar it equals active. At Blackwood archive has KSFlag 0. Changes below compare listed with active unless stated otherwise.
- Across the full sampled areas, mean depth from the last retained survey horizon, listed file and active model is 1,590 → 1,605 → 1,800 mm at Cedar and 730 → 808 → 972 mm at Blackwood. With the ceiling, listed model depths average 1,605 and 790 mm. The extra layer affects 97.7% and 91.0% of area.
- The project records a lithic or paralithic restriction beneath the retained horizons on 89.0% of the Blackwood sample. Producer rounding alone leaves the listed bottom below the last retained horizon there. For example, Waca on hill 1 ends at 970 mm before the restrictive horizon, the file ends at 1,000 mm and the active model at 1,200 mm. Cedar has no such flagged profile in this sample.
- The [plant root ceiling](../../../../src/continuous/perennial.rs) is the smaller of management maximum and modeled depth. Its area mean falls from 1,783 to 1,590 mm at Cedar and from 941 to 780 mm at Blackwood. This bounds possible rooting, without establishing actual uptake depth. Depth changes also move the bottom boundary and alter drainage.

### Storms and seasonal response

[Events](events.csv) · [Whole histories](history.csv) · [Seasonal means](windows.csv) · [N5 date masks](seasons.csv) · [Flood windows](peaks.csv) · [Peak shifts](shifts.csv)

Distributed delivery is surface plus lateral plus baseflow export over the sampled area before channel routing. Values and differences are mm. Seven-day differences include three days either side. The largest daily Cedar change, 6 December 1991, was identified after inspecting the history.

| Basin and day | Active delivery | Listed delivery | Daily change | Seven-day change |
| --- | ---: | ---: | ---: | ---: |
| Cedar 6 Dec 1991 | 42.92 | 66.12 | +23.20 | +50.47 |
| Cedar 27 Oct 1994 | 1.42 | 1.15 | −0.27 | −1.58 |
| Cedar 6 Feb 1996 | 84.80 | 89.05 | +4.25 | +5.78 |
| Cedar 25 Nov 1999 | 27.95 | 30.04 | +2.09 | +11.84 |
| Cedar 13 Apr 2002 | 79.22 | 80.81 | +1.60 | +3.02 |
| Blackwood 17 Nov 1996 | 5.10 | 8.49 | +3.39 | +0.24 |
| Blackwood 1 Jan 1997 | 204.19 | 223.17 | +18.98 | +29.14 |
| Blackwood 13 Oct 2009 | 28.24 | 29.45 | +1.21 | +1.93 |

For the October flood Cedar received 142.28 mm. Removing the extra layer reduced opening soil water from 423.04 to 373.25 mm. The shallower profile gained 140.20 mm against 139.91 mm active. In November it gained 146.83 instead of 149.27 mm. Standard gave daily delivery changes of −0.27 and +2.61 mm. The Blackwood January change in S was +17.36 mm. The D difference from the historical N5 archive on that day was +18.27 mm. The [previous outlet comparison](../recharge/README.md#what-separates-the-basins) already showed an overprediction during that flood.

| Mean annual or seasonal water, mm | Cedar active | Cedar listed | Blackwood active | Blackwood listed |
| --- | ---: | ---: | ---: | ---: |
| Annual ET | 928.85 | 924.25 | 650.48 | 625.81 |
| Annual deep loss | 559.03 | 552.03 | 11.96 | 11.38 |
| Annual delivery | 3,008.24 | 3,004.84 | 1,082.46 | 1,106.63 |
| Jul–Sep soil depletion | 430.53 | 399.78 | 131.14 | 103.22 |
| Jul–Sep delivery | 268.92 | 243.25 | 63.50 | 54.76 |
| Oct–Nov soil refill | 455.80 | 448.45 | 74.46 | 74.62 |
| Oct–Nov delivery | 286.01 | 292.47 | 77.39 | 78.99 |

Use complete validation calendar years 1995–2002 at Cedar and 1982–2025 at Blackwood. Deep loss feeds groundwater. Delivery includes baseflow. Avoid summing them in a land balance. Cedar’s 6.46 mm autumn gain accompanies 25.67 mm less summer delivery. Blackwood’s annual gain accompanies 24.68 mm less ET. Annual delivery alone obscures both tradeoffs.

In the top 50 observed [N5 windows](../n5/centers.csv), daily maximum delivery moves in one Cedar validation window and four Blackwood all-season windows relative to active, five at Blackwood relative to archive. Mean change over days +1 to +3 is +1.95 and +0.26 mm. These tails may contain new inputs. They are not isolated recession constants. The [ASO check](flights.csv) retains the previous 1,340-cell footprint. Listed SWE is 260.08, 61.21 and 67.61 mm on the final March, April and May closes versus 432.56, 239.80 and 236.15 mm observed. Changes from active are below 0.001 mm on those dates. Sampled hillslope changes cannot establish outlet skill or non-regression.


## Next decision

**Keep the surface break.** The [pinned WEPPpy boundary helper](https://github.com/rogerlew/wepppy/blob/ef5fa09bc/wepppy/wepp/soils/horizon_boundary.py) places an internal boundary at 200 mm. The [in-memory check](boundary.csv) added a duplicate-material row to all six Cedar source soils. The sixteen Blackwood files already contained the split. All 22 retained their bottom and properties. A second pass left each file unchanged. Surface management can then alter the upper material. This operation is independent of both final-depth rounding and Forest’s extra bottom cell. All depth replays used the existing prepared breaks.

The [implemented resolver](resolver.md) supersedes the [YAML sketch](soil-yaml.md) for compatibility. The physical questions remain open.

1. Carry the actual retained depth, restrictive contact and provenance separately from the numerical boundaries. Preserve the surface split. Forest currently counts complete 200 mm cells, so supplying a 970 mm bottom alone cannot represent a 170 mm terminal cell. Use the [partial, exact and capped cases](depth-cases.csv) as controls when testing a partial final cell.
2. Specify basis and units for fine-earth bulk density, rock mass, total fragment volume and whole-soil retention. Preserve the fallback path when survey values are missing. Validate all fragment classes before aggregating. Avoid treating a cached single class as total volume. Keep the survey satiated value as a separate check.
3. The [recovery test](horizons.md#do-the-survey-water-limits-survive-averaging) found residual errors in mixed cells. Test direct whole-soil averaging next. Separately investigate a common pore-volume rule in scratch across both basins with fixed geometry. Check dry limits, initial water, frost, uptake, drainage and returns together. Scaling porosity in isolation would apply the fragment factor twice in the current initialization.
4. Seek colocated profile depth, rock porosity, moisture and summer ET evidence. Protect the [Blackwood controls](../qualification.md#shared-melt-physics-and-blackwood-protection) with station and full routed checks before adoption. Retain snow physics, precipitation, calibration and production defaults. No WEPPpy changes or sediment assessment in this study.

## Checks and reproduction

[History checks](history.csv) include every distributed surface, soil, link, lateral and whole-hill balance through the N5 reader. All passed. Across the new histories maximum daily distributed hill and soil residuals were 2.94 × 10⁻¹⁰ and 3.19 × 10⁻¹¹ m³. Maximum local snow and fast-export discrepancies were 0.00137 and 0.00000267 mm. The cumulative reported land remainder, which lacks complete mobile water and ice states, stayed within 1.92 mm. No distributed OFE-day exceeded the reported pore limit by more than 0.001 mm.

[Profile reconstruction](profiles.py) checks depths and field and wilting stores against daily Parquet. Maximum difference was below 0.0002 mm, including static pore limits where unchanged. Fourteen OFEs had time-varying porosity, with a maximum range of 1.27 mm. Diagnostics use the initial geometric calculation. Checks against the running model limit use daily values. In the CSV files `mass` uses CPM, `survey` uses summed fragment volume and `satiated` uses the separate NRCS water estimate. Fractions use 0–1. The `required` fields divide maximum positive storage above each diagnostic by fragment volume for each OFE before area averaging. They describe a conditional volume requirement. The surveys provide no measured fragment water fraction.

Use the [project environment](../../../python.md) and completed [conductivity replay](../conductivity/README.md#reproduction) with its scratch work at `$archive/conductivity`. Keep each project SQLite cache beside its WAL. Use the pinned WEPPpy revision for the boundary check. The scripts read archived inputs and write only in scratch. Run at the Forest-RS root.

```sh
set -eu
p=docs/work-packages/20261226_hourly_snowpack/storage
archive=/home/workdir/blackwood.snowpack.1000/n5
work=$(mktemp -d /workdir/profile.XXXXXXXX)
py=$PWD/.venv/bin/python
black=/wc1/runs/gr/graceful-ratification
cedar=/wc1/runs/wa/warming-championship
sp=docs/work-packages/20261223_blackwood_snow/spatial
sha256sum --quiet -c "$sp/aso.sha256"
(cd "$black" && sha256sum --quiet -c -) < "$sp/terrain.sha256"
"$py" -B "$p/boundary.py" /workdir/wepppy "$cedar/soils" "$black/soils" "$work"
"$py" -B "$p/producer.py" "$cedar/soils" "$black/soils" "$p/survey.csv" "$work"
"$py" -B "$p/build.py" "$work/listed"
"$py" -B "$p/replay.py" "$archive" "$work" 40
"$py" -B "$p/profiles.py" "$archive" "$work" "$work"
uv run --offline --locked --isolated --group analysis --group geo python -B "$p/results.py" "$black" "$work" "$work"
for f in "$p"/*.csv; do
    [ "${f##*/}" = survey.csv ] || cmp "$f" "$work/${f##*/}"
done
```

For a separate online refresh use `"$py" -B "$p/survey.py" "$work"`. The [query](survey.py) returned 1,295 rows twice with identical bytes during this study. Future USDA survey vintages can change. Keep the dated CSV for offline comparisons.
