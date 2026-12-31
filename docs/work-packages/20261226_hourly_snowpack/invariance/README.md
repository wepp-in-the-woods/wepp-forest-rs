# Does ET stay within 0.1% when we redraw OFEs?

27 December 2026 UTC · [Test plan](plan.md) · [Prior spacing study](../spacing/README.md) · [Interactive profiles](../spacing/spacing.html) · [Hourly snowpack](../package.md)

**Keep the 0.1% check for regrouping the same physical soil states. Allow ET to respond when a finer grid resolves different water availability.** When each overland flow element (OFE) owned a soil column, 54 of 60 changes in OFE count exceeded 0.1% in mean annual actual evapotranspiration (ET). All 60 passed after mapping the inputs to fixed 2 m cells. All 12 additional comparisons with unequal OFEs also passed. This is a scratch demonstration. Forest still assigns soil states by OFE.

## What changes when a boundary moves?

Each plane has exactly the same soil, grade, management, weather and area across the six OFE counts. In the original runs, changing the count also changed the distance over which the model computed lateral drainage and the amount of soil sharing a water balance. The [summer profiles](../spacing/README.md#storage-and-uptake) show different water availability to roots along the slope. One column gives every root access to the same mean profile. Once supply varies downslope, additional water at the toe cannot make up for every unmet demand upslope.

Mean annual ET on the synthetic 80 m planes in mm/year, distributed hydrology. [Control, Open and Room](../spacing/README.md#a-controlled-change-in-resolution) represent three donor and drainage rules. The fixed grid gives the last column for **every** grouping, including one OFE.

| Weather | Rule | One column | Forty columns | Change | Fixed 2 m |
| --- | --- | ---: | ---: | ---: | ---: |
| Cedar | Control | 710.86 | 692.40 | −2.60% | 692.40 |
| Cedar | Open | 710.86 | 689.50 | −3.00% | 689.50 |
| Cedar | Room | 710.86 | 689.30 | −3.03% | 689.30 |
| Blackwood | Control | 615.35 | 525.87 | −14.54% | 525.87 |
| Blackwood | Open | 614.40 | 523.55 | −14.79% | 523.55 |
| Blackwood | Room | 614.31 | 524.53 | −14.61% | 524.53 |

Only Cedar's one-to-two OFE comparisons passed with the original allocation, across the three rules and both hydrologic modes. Standard gave the same diagnosis. Its Room changes were −3.03% and −14.60%. None of these percentages is a measured change in watershed ET. The two synthetic planes represent different soils and climates.

## What the fixed grid proves

The [mapper](expand.py) reads the supplied slope, soil, initial condition and complete management rotation before invoking the solver. It creates one computational OFE per physical cell. Two adjacent management units may share a cell only if their local properties agree. The mapper refuses to erase a physical contrast. It calculates overlap lengths so each reporting OFE receives its share of the simulated cell volume. The [mapping probes](probes.py) check unequal areas, changed properties, incompatible boundaries and the inclusive 0.1% test.

For each basin, mode and rule, 1, 2, 4, 10, 20 and 40 equal input OFEs gave identical solver files on the same grid. An additional four-OFE test used lengths of 1.25, 18.75, 5.5 and 54.5 m, deliberately cutting two cells. We verified [input and output digests](hashes.csv) against the archived 40-column case and reused its simulation when the inputs matched. Four fresh Room histories from the four equal OFEs reproduced the archived water balance and pass Parquet files and binary HBP byte for byte. The coupled solver includes evolving vegetation, snow, infiltration, surface return and lateral transfers.

The largest absolute daily difference after reaggregation was below 3 × 10⁻¹⁵ mm. The largest relative difference across the tested totals was below 5 × 10⁻¹⁴%. This is summation roundoff. Matching is expected once identical inputs reach the solver. This test shows that the management and reporting boundaries can be removed from this calculation. It gives no reason to prefer the ET at any particular grid spacing.

## What happens between the upper slope and the toe?

The [plant calculation](../../../../src/continuous/uptake.rs) first scales transpiration demand by water available in the root zone. That factor reaches one when water is sufficient. Subtracting interception and limiting extraction by layer can reduce uptake further. To illustrate, take two equal areas with the same potential demand and root water equal to half and one and a half times the amount for unstressed demand. Locally the demand factors are 0.5 and 1.0, averaging 0.75. Applying the factor to their mean water gives 1.0. Both calculations start with the same total water. The example isolates just the first stress calculation.

On the distributed Room plane at Cedar, the upper 20 m receives no lateral contribution at its upslope edge. In summer, its roots drew 52.37 mm less than roots in the bottom 20 m. The toe met essentially all of its local demand. It could not compensate for the drier upper slope by taking more.

| Cedar, 2 m cells | Water / pore capacity | Root demand | Actual uptake | ET |
| --- | ---: | ---: | ---: | ---: |
| 0–20 m | 21.7% | 252.18 | 230.72 | 253.89 |
| 20–40 m | 34.8% | 271.42 | 261.90 | 285.09 |
| 40–60 m | 58.5% | 282.82 | 282.47 | 305.69 |
| 60–80 m | 69.4% | 283.09 | 283.09 | 306.30 |

The [strip analysis](gradient.py) compares identical 20 m lengths at each resolution over July–September. Water / pore capacity is the summer mean of daily full-profile water including ice divided by porosity storage capacity. It describes average wetness. A particular layer may saturate even when this percentage is low. Fluxes are mean summer totals in mm. Root demand already includes moisture stress and removal of intercepted water. The [strip results](gradient.csv) include the difference between demand and extraction. At the toe, the apparent 0.00005 mm excess is rounding.

At Cedar the single column drew 283.09 mm across the whole plane. With 2 m columns, average summer demand declined to 272.38 mm and roots extracted 264.55 mm. At Blackwood demand declined from 102.16 to 81.49 mm and uptake from 54.27 to 34.08 mm. In both cases ET fell mainly because roots took less water. The coupled trials also changed how much water drained and when. They cannot assign the whole ET change to spatial averaging alone.

## How much does the physical resolution matter?

The 1 m runs preserved the gradient. Cedar summer pore filling averaged 21.5% at the top and 69.5% at the toe, compared with 21.7% and 69.4% at 2 m. Uptake averaged 229.85 and 283.09 mm in those same strips. The largest change occurred 20–40 m downslope, where uptake fell another 2.90 mm. The pattern looks robust on this plane even though mean ET still moves.

Mean annual Room ET in mm/year. Percent differences use the finer grid as the reference.

| Weather | Mode | 4 m | 2 m | 1 m | 4 vs 2 m | 2 vs 1 m |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cedar | Distributed | 691.64 | 689.30 | 688.12 | 0.339% | 0.173% |
| Cedar | Standard | 691.63 | 689.29 | 688.11 | 0.339% | 0.172% |
| Blackwood | Distributed | 529.42 | 524.53 | 521.28 | 0.932% | 0.625% |
| Blackwood | Standard | 529.55 | 524.67 | 521.43 | 0.929% | 0.622% |

Across all rules and both modes, the annual mean differences decreased with refinement. The largest relative summer differences for distributed Room between 2 and 1 m were 283.13 versus 279.62 mm at Cedar in 2002 (1.26%) and 35.37 versus 33.48 mm at Blackwood in 2005 (5.62%). The Blackwood percentage reflects the smaller summer total. Three spacings at one soil update interval cannot establish a limiting solution.

The [1 m budgets](annual.csv) and [prior budgets](../spacing/annual.csv) show where the water went. At Blackwood, annual distributed Room uptake fell by 3.26 mm between 2 and 1 m while lateral delivery rose by 3.26 mm. Annual total delivery rose 3.21 mm. Yet on January 1, 1997 [surface delivery at 1 m](events.csv) was 31.89 mm against [34.60 mm at 2 m](../spacing/events.csv). Lateral delivery changed only from 27.44 to 27.48 mm. Annual ET alone would miss a change to flood response.

All six distributed [1 m histories](audit.csv) passed the existing surface, soil, link, lateral and hillslope balance checks. Maximum absolute daily error was below 3.80 × 10⁻¹¹ m³ and cumulative drift below 7.21 × 10⁻⁹ m³. Across both modes the largest daily root and stock reconstruction errors were below 0.000036 and 0.000054 mm. Annual liquid supply less ET, exported water and profile storage change left at most 0.085 mm/year including changes in other stores.

**Recommendation.** Preserve physical discontinuities and test identical management splits at fixed resolution. Evaluate physical refinement by following the gradient, summer depletion, terminal volumes and flood timing. Next isolate the surface grid and the soil transfer clock on wet Blackwood storms before choosing a spacing. Keep the same design at Cedar and check hills 341, 601 and 421. No calibration, grid adoption or production change follows from this experiment.

The [surface and clock follow-up](../surface/README.md) now separates the two resolution changes, traces the December stocks and checks six field hills.

## Measurement and scope

- Rust 69ba651b with the [root](../roots/README.md#reproduction) and [drainage](../drainage/methods.md#reproduction) scratch changes. Both planes are 160 m wide at 20% grade. Source hydraulic properties, partial depth, same-layer receipt, frost, hourly Harder–Pomeroy and single-layer snow remain fixed. Cedar Kcb is 0.80. Blackwood retains 0.95 and S12 precipitation ×1.20.
- Read daily WAT Ep + Es + Er in mm at full output precision. Match calendar year, Julian day, OFE and contributing area. Weight ET by area. Include 1980–2003 Cedar and 1980–2025 Blackwood in the full totals and daily maxima. Compare evaluation totals, individual calendar years and individual July–September periods in 1982–2002 and 1982–2025 respectively.
- The [comparison table](checks.csv) reports the absolute percent change from one management OFE for grouping, or from the finer grid for refinement. A zero reference requires zero ET. We tested the proposed 0.1% for each listed period to expose cancellation. For refinement, the passes column only indicates sensitivity relative to that value. No physical convergence tolerance has been selected. Daily differences are in mm. The extreme pair across equal groupings uses the smaller total as denominator.
- For original and fixed rows, `n` counts input OFEs. For refinement rows it counts physical columns. The [distributed surface solver](../../../../src/continuous/wave.rs) retains its 2 m target, with at least one strip per computational OFE. It has 40 surface strips on the 4 and 2 m soil grids and 80 strips at 1 m. The last refinement therefore includes a change in surface resolution. Standard provides a paired check. Neither series isolates soil resolution from every other numerical effect.

## Reproduction

From the repository root use the [spacing archive and builds](../spacing/README.md#reproduction). If regenerating, set `archive` to the directory produced by the plane generator and `experimental` to the combined drainage build. Use a fresh work directory. The `--archive-only` option of [check.py](check.py) omits the new simulations and refinement rows.

```sh
set -eu
i=docs/work-packages/20261226_hourly_snowpack/invariance
archive=/workdir/scratch/forest-spacing.q7giDE/final
roots=/workdir/scratch/forest-roots.xkvIEE
experimental=/workdir/scratch/forest-drainage.OxzfJB/extra
work=$(mktemp -d /workdir/scratch/forest-et-grid.XXXXXX)
py=.venv/bin/python
"$py" -B "$i/probes.py" "$archive" "$work"
"$py" -B "$i/expand.py" "$archive" "$work" "$roots" "$experimental"
"$py" -B "$i/refine.py" "$work"
"$py" -B "$i/gradient.py" "$archive" "$work"
"$py" -B "$i/check.py" "$archive" "$work"
for file in "$i"/*.csv; do
    cmp "$file" "$work/$(basename "$file")"
done
```
