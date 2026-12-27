# How much does Kcb control Cedar’s autumn response?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Interactive comparison](kcb.html) · [Plan](plan.md) · [Seasonal root budgets](../roots/README.md)

**Lowering Kcb leaves Cedar wetter going into October. Most of the October storm still goes into the soil.** With Kcb 0.80 instead of 1.10, the 44 sampled hills retained 52.5 mm more water at 600–1,400 mm before the storm. Two-day delivery rose by 3.88 mm. The wetter November 1999 event gained 23.45 mm in a single day. A change based on October alone would carry a sizable annual water cost.

## Cedar response

Distributed hydrology with source hydraulic properties. Depths are mm averaged over the sampled area. Summer uptake covers July–September 1994. Opening stock is water above the wilting reserve including ice at 600–1,400 mm on October 25, limited by profile depth. The two storms show terminal hillslope delivery. Annual means cover 1982–2002.

| Kcb | Summer uptake | Opening stock | Oct 26–27, 1994 | Nov 25, 1999 | Annual ET | Annual delivery |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.20 | 412.1 | 32.5 | 3.05 | 25.88 | 1,010 | 2,673 |
| **1.10** | **386.9** | **42.7** | **3.56** | **30.72** | **935** | **2,748** |
| 0.95 | 343.1 | 64.5 | 4.64 | 39.70 | 816 | 2,866 |
| 0.80 | 293.7 | 95.2 | 7.45 | 54.17 | 692 | 2,988 |
| 0.65 | 239.9 | 133.3 | 11.60 | 75.33 | 566 | 3,113 |
| 0.50 | 184.2 | 178.3 | 16.76 | 98.61 | 437 | 3,240 |

**The original hill 1 question.** With the prepared soil, the 92-day uptake fell from 427.6 mm at 1.10 to 368.1 at 0.95 and 308.5 at 0.80. Mean daily uptake fell from 4.65 to 4.00 to 3.35 mm. The deep interval supplied 291.7, 241.0 and 180.9 mm respectively. At 0.80 the pre-storm deep stock increased from 5.0 to 64.9 mm, yet storm delivery went from 2.55 to only 3.48 mm. Removing the hydraulic overrides gave a similar 2.44 to 3.35 mm.

**Where the water went.** In the 44-hill comparison the entire profile gained 260.38 of the 266.63 mm October liquid input at 1.10 and 256.35 mm at 0.80. Even 0.50 left a 246.90 mm gain. At 0.80 the extra October delivery split into 2.21 mm surface flow, 0.72 mm lateral flow and 0.96 mm groundwater. Surface flow contributed 20.88 mm of the November increase. Mean annual ET fell by 242.46 mm and delivery rose by 240.06 mm, including 38.96 mm more during July–September. Standard hydrology agreed on the direction, with October delivery rising from 1.95 to 6.43 mm and November from 32.08 to 57.00 mm.

## Other floods and Blackwood

The [N5 gauge dates](../n5/centers.csv) set the centers of seven-day windows. At 0.80, distributed Cedar delivery increased in all 50 validation windows, by 0.93 to 64.87 mm with a mean of 10.09 mm. The day of maximum delivery changed in just two. Lower demand broadly changed volume and rarely changed timing. These comparisons use the observed dates only. The small samples and absence of channel routing preclude a conclusion about outlet fit.

Blackwood’s change from 0.95 to 0.80 added just 0.42 mm to 233.15 mm on January 1, 1997. Yet all 50 Blackwood windows gained water, averaging 3.93 mm more, with one peak day moving. Annual delivery rose by 63.25 mm from 1,117.83 mm. The largest absolute daily SWE change across all comparisons was below 0.075 mm for the reported area averages. That does not establish Blackwood protection at the outlet.

Blackwood also illustrates why a lower coefficient can increase actual summer uptake. In 1994 only 11.28 mm of liquid input arrived in July–September. At 0.80 the deep interval ended June with 19.98 mm instead of 9.32 mm. Plants drew 42.78 mm across the profile during summer instead of 29.38 mm. The 44-summer means were nearly equal at 114.84 and 114.37 mm. Check antecedent storage alongside canopy demand.

## Recommendation

**Subsequent operator decision.** Retain 0.80 for Cedar. The [drainage investigation](../drainage/README.md) implements that choice, keeping Blackwood at 0.95. The original recommendation below is superseded.

Retain the controls. Use 0.95 as a common conifer reference and 0.80 as a lower sensitivity case while checking the five management assignments and independent summer ET and soil moisture evidence. Check uptake under subdivision and competing vertical and lateral fluxes from matched initial stocks. A plausible reduction in demand can reduce summer depletion while masking a drainage error through extra wet-season surface flow. Require routed annual yield, low flows and floods in both basins under the [Blackwood protection criteria](../qualification.md#shared-melt-physics-and-blackwood-protection) before adoption.

## Why these values?

The original Cedar Creek project `warming-championship` supplies 1.20 in all five plant records. The [earlier calibration](../../20261214_cedar_calibration/package.md#design) compared 1.20, 1.10 and 1.00, retaining 1.10 to bring annual yield closer to the gauge. The [frost-enabled control](../../20261214_cedar_calibration/frost/README.md) and [N5](../n5/plan.md) inherited it. Those records establish the parameter history. We could not verify who selected the original value.

[FAO-56, chapter 7, Table 17 and note 24](https://www.fao.org/4/x0490e/x0490e0c.htm) lists 0.95 for well-watered conifers and notes the influence of stomatal control. That is also Blackwood’s coefficient. The lower values 0.80, 0.65 and 0.50 test sensitivity at equal intervals below 0.95. They are experimental settings. The field evidence does not identify an optimum.

The [Penman–Monteith routine](../../../../src/continuous/uptake.rs) adjusts the basal coefficient each day using wind, humidity and plant height. Kcb affects canopy demand, surface evaporation and the depletion allowed before stress. Holding RAWP fixed leaves those interactions active. Root uptake is the actual debit to layer water. It excludes soil evaporation and canopy interception. The plant ET output includes intercepted water consumed by the canopy.

## Experiment

We used the [root study](../roots/README.md#reproduction) archive and its instrumented Rust `69ba651b` scratch build. This retains the [N5 Both](../n5/plan.md) hourly snowpack and zero-offset Harder–Pomeroy, smoothed temperature, albedo 0.50, active frost, corrected percolation, partial bottom cells and same-layer transfer. The main comparison uses source vertical conductivity and lateral multipliers before land-use specialization. A separate Cedar hill 1 comparison retains the prepared hydraulic overrides. Both retain the vegetation inputs, including the [five Cedar management discrepancies](../roots/exceptions.csv). Hill 1 has a 2 m forest root maximum over 1.6 m of soil.

Change only the second field of every record in each trial’s copy of `pmetpara.txt`. This follows the earlier uniform treatment, including nonforest records and the compatibility fallback. Preserve RAWP 0.75 at Cedar and 0.80 at Blackwood, precipitation including Blackwood ×1.20, and each basin’s other settings. No wetness state was exchanged between runs.

| Basin | Histories | Area sampled | Annual means | Kcb control | Trials |
| --- | --- | --- | --- | ---: | --- |
| Cedar | 1980–2003, 44 hills, 75 OFEs | 4.27% | 1982–2002 | 1.10 | 1.20, 0.95, 0.80, 0.65, 0.50 |
| Blackwood | 1980–2025, 31 hills, 103 OFEs | 4.59% | 1982–2025 | 0.95 | 0.80, 0.65, 0.50 |

Distributed is primary. Standard checks each change independently. The 636 new histories and 152 archived controls include both modes. Area means include all sampled OFEs. Delivery sums terminal surface, lateral and groundwater volumes divided by the sampled area. These are unrouted hillslope results. No direct gauge score, sediment evaluation, change to production or adoption follows from this experiment.

## Evidence and checks

[Responses](response.csv) include monthly mean end stocks, seasonal totals, rates, annual means and the signed largest daily delivery change with its date. [Yearly budgets](years.csv), [daily traces](daily.csv), [storm balances](events.csv) and [seven-day comparisons](peaks.csv) use mm except counts and dates. The peak table compares each mode against its own control. The October 27 single day is a subset of the two-day event.

The [audit](audit.csv) verifies the pass hashes against all 152 archived controls and records every trial digest. We checked sidecar edits, unchanged input links, root depth extrema and profile accounting. The largest absolute differences between reconstructed and reported stocks and uptake were 0.000066 and 0.000055 mm or less. Distributed surface, soil, link, lateral and hillslope balances passed their per-run bounds. Maximum absolute daily discrepancy was 2.79 × 10⁻¹⁰ m³ or less and maximum absolute cumulative drift was below 3.17 × 10⁻⁸ m³. Standard retains the [known precision limitation](../donor/README.md#standard-mode-numerical-finding).

Mean annual liquid input less total ET, terminal delivery and net profile storage change left at most 0.073 mm/year in absolute value. This diagnostic includes untracked changes in interception, surface and groundwater stores. Seepage is internal to the hillslope budget.

## Reproduction

Run from the repository root with the [project environment](../../../python.md). Rebuild the [root study archive](../roots/README.md#reproduction) first if the local copy is absent. Use its completed reductions, logs and instrumented executable. The two worker counts affect scheduling only.

```sh
set -e
k=docs/work-packages/20261226_hourly_snowpack/kcb
prior=/workdir/scratch/forest-roots.xkvIEE
work=$(mktemp -d /workdir/scratch/forest-kcb.XXXXXX)
py=.venv/bin/python
"$py" -B "$k/replay.py" "$prior" "$work" 40 >"$work/replay.log"
"$py" -B "$k/reduce.py" "$work" 6
"$py" -B "$k/compare.py" "$work" "$work"
"$py" -B "$k/report.py" "$work"
for file in "$k"/*.csv "$k/kcb.html"; do
    cmp "$file" "$work/$(basename "$file")"
done
```

To rebuild only the standalone interactive file from the tracked tables, run `.venv/bin/python -B "$k/report.py" "$k"`.
