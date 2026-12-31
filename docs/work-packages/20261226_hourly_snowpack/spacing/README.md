# Does dividing the same slope change its hydrology?

27 December 2026 UTC · [Interactive profiles and storm comparisons](spacing.html) · [Plan](plan.md) · [Drainage investigation](../drainage/README.md) · [Hourly snowpack](../package.md)

**Yes. Changing the number of overland flow elements changes how much water remains available to roots.** On a uniform slope under Blackwood weather, replacing one 80 m soil column with forty 2 m columns increased annual delivery by 88.14 mm in the trial with limited receiving space. Cedar gained 20.29 mm annually but delivered slightly less during the October 1994 storm. The same sensitivity appears with the original donor support rule.

**Separate the soil grid from management boundaries before choosing a drainage rule.** A conservative storm calculation gave identical results for all six ways of grouping a fixed set of physical cells. That establishes a useful numerical requirement. It does not establish the correct grid spacing or show that the finely divided plane is closer to field conditions.

## A controlled change in resolution

The 72 [full histories](audit.csv) use a uniform 80 m plane, 160 m wide at 20% grade. Each repeats the first soil and vegetation assignment of hill 1 in the respective basin. Width, grade, aspect, area, weather, roots and management stay fixed within each comparison. The constant grade deliberately removes convergence and slope breaks. Cedar uses Kcb 0.80. Blackwood retains 0.95 and precipitation ×1.20. No additional weather multiplier was applied. These are **synthetic slopes**, distinct from the earlier sampled watershed results.

The [prior experiments](../drainage/methods.md) define Control, Open and Room. Control requires liquid saturation below a lateral donor, except at the base. Open lets each layer supply its own lateral demand after percolation. Room shares the entering mobile stock between lateral and vertical requests and limits downward movement to space below. All treatments use the same-layer receiver, source hydraulics, partial depth, active frost, smoothed temperature, hourly Harder–Pomeroy and single-layer snow. Rust 69ba651b with the earlier scratch changes. No production changes.

### Storage and uptake

Distributed Room results in mm. [Annual and seasonal means](annual.csv) cover calendar years 1982–2002 for Cedar and 1982–2025 for Blackwood. Uptake is the July–September soil debit to roots. September stock is water above the wilting reserve including ice from 600 mm down to 1,400 mm at Cedar and 970 mm at Blackwood. Delivery sums terminal surface, lateral and groundwater volumes divided by 12,800 m².

| Site | OFEs | Summer uptake | September stock | Annual ET | Annual lateral | Annual delivery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar | 1 | 283.09 | 223.99 | 710.86 | 1,514.29 | 2,619.04 |
| Cedar | 10 | 270.40 | 139.06 | 695.86 | 1,689.38 | 2,633.03 |
| Cedar | 40 | 264.55 | 133.42 | 689.30 | 1,705.73 | 2,639.33 |
| Blackwood | 1 | 54.27 | 4.62 | 614.31 | 453.51 | 459.39 |
| Blackwood | 10 | 35.53 | 4.59 | 537.48 | 529.03 | 534.81 |
| Blackwood | 40 | 34.08 | 4.58 | 524.53 | 541.66 | 547.54 |

- **Cedar.** Summer demand after interception and moisture stress fell by 10.71 mm, and the difference between demand and actual uptake grew by 7.83 mm. The dry upper end and wetter toe diverged. In the [40-column profile](cells.csv), September deep stock went from 21.55 mm at the crest to 348.14 mm at the toe. Summer uptake went from 222.43 to 283.09 mm. The single column met all summer demand. A mean water stock conceals that upslope depletion.
- **Blackwood.** End-of-September deep storage is nearly exhausted at every resolution. The [monthly budgets](months.csv) reveal the earlier difference. With forty columns, January–April lateral export was 62.20 mm greater, May–June ET was 64.30 mm lower and June ended with 19.20 mm less deep water. At Cedar, August and September account for 17.62 mm of the 21.56 mm annual ET reduction. Seasonal coincidence alone cannot identify where a particular parcel went.
- **Paired checks.** Standard Room annual delivery rose by 20.56 mm at Cedar and 88.02 mm at Blackwood. Distributed Control rose by 18.15 and 87.84 mm respectively. Distributed Open rose by 19.63 and 89.13 mm. The response predates the experimental donor changes. All profiles used a 2 m forest maximum capped by the 1.60 or 0.97 m soil. Mean summer LAI was 11.875 throughout. The [uptake routine](../../../../src/continuous/uptake.rs) evaluates stress and withdrawal on each soil column.

### The storm response can go either way

[Distributed Room event totals](events.csv), one to forty columns, in mm. October 27 is also tabulated separately within the two-day storm.

| Forcing | Lateral | Surface | Groundwater | Delivery |
| --- | ---: | ---: | ---: | ---: |
| Cedar Oct 26–27, 1994 | 5.30 → 5.91 | 0 → 0 | 2.29 → 0.81 | 7.59 → 6.72 |
| Cedar Nov 25, 1999 | 5.06 → 7.63 | 0 → 1.62 | 1.15 → 0.99 | 6.20 → 10.25 |
| Blackwood Jan 1, 1997 | 25.82 → 27.44 | 26.38 → 34.61 | 0.02 → 0.02 | 52.21 → 62.06 |

October deep stock before the storm fell from 82.84 to 44.48 mm. The full profile gained 220.91 and 221.88 mm respectively from the same 230.80 mm of liquid. Additional lateral flow could not offset the lower groundwater contribution. More OFEs will not resolve this event by themselves.

Blackwood’s storm response depends on surface routing and drainage. Standard Room delivery changed from 69.49 to 67.63 mm, opposite the distributed change. On the distributed plane Open rose from 53.29 to 75.08 mm while Control fell from 57.18 to 55.43 mm. Examine surface returns and reinfiltration before using total delivery to rank these alternatives.

## Why length matters

For a layer with effective conductivity Kh, thickness dz and grade s, lateral discharge per unit width is proportional to Kh × dz × sin(atan(s)). Dividing by OFE length converts that flux into a local depth rate. A shorter cell therefore exports a greater fraction of its own stock in an hour. However, an interior cell can also receive water from above. With uniform width the terminal OFE’s area weight cancels its local length in the whole-slope depth. The direct geometric factor for terminal delivery is sin(atan(terminal grade)) divided by **total slope length**. The stocks controlling conductivity can still change greatly with subdivision.

In [the archived 44 real Cedar hills](hills.csv), every hill gained October delivery under Room relative to Control. The unweighted Spearman correlation of that gain with the geometric factor was 0.983 distributed and 0.983 standard. Terminal soil depth had a correlation of 0.027 distributed, but ranged only from 1,560 to 1,620 mm. These are descriptive associations with variables already used by the solver. The sample gives little leverage on shallow profiles. A terminal grade alone cannot establish topographic convergence or a connected subsurface flow path.

The [November result](concentration.csv) was concentrated. Thirty hills gained delivery. Area weighting gave +1.79 mm from gains and −8.18 mm from losses, for −6.39 mm net. Hills 341, 601 and 421 accounted for 60% of the sum of absolute area-weighted changes. Hill 341 alone lost 42.67 mm of surface flow while gaining 0.44 mm laterally. Inspect the balance of those hills through the preceding storms before generalizing the November change.

## Fixed physical grid

The [independent event experiment](grid.py) uses a line of equal soil columns. Start every position from the distributed single-column Open history. Apply the same recorded hourly soil inputs, signed end-of-hour debits and between-hour changes everywhere. Compare Open and Room while varying physical spacing from 80 to 0.5 m. At each substep compute each cell’s layer export, then credit it to the corresponding downslope layer. Transfer through both internal and group faces uses the same volume. Excess moves upward and any surface return leaves the diagnostic. Fluxes cannot cross a second face until the next substep. This differs from the coupled solver's serial within-hour transfer. The test prescribes supply, excludes subsequent reinfiltration and carries no independent vegetation or snow evolution.

- With 40 physical cells and four substeps per hour, grouping into 1, 2, 4, 10, 20 or 40 OFEs left every layer stock, terminal lateral export, mean return and basal loss byte-identical at each substep for all three storms and both methods. The [trace hashes and balances](grid.csv) check this directly. This is an invariance check on a fixed grid. The coupled runs above still assign one soil state to each OFE.
- Refining **space alone** can be misleading. Blackwood Room lateral outflow with hourly updates fell from 25.92 mm at 2 m to 19.00 mm at 0.5 m. At 96 substeps per hour the same two cell sizes gave 25.821 and 25.818 mm. The maximum linear lateral speed was 0.422 m/h, so even the 0.5 m hourly case had a lateral Courant number below one. That bound alone does not control error from competition, redistribution and time splitting.
- The surface component remains sensitive. At the finest tested clock Blackwood surface return rose from 20.26 to 21.43 mm between 2 and 0.5 m. Cedar October Room lateral export was 5.812 mm at each of 2, 1 and 0.5 m. The finest clock is a sensitivity reference. There is no demonstrated universal spacing or convergence of the coupled histories.

## Forcing and numerical checks

Each basin used one climate file hash. **Daily WAT precipitation can differ even with identical climate files.** The [winter routine](../../../../src/continuous/winter.rs) can allocate a storm across midnight when winter processing is active. On May 3, 1999, the downslope OFE of the two-column Cedar Room trial carried 34.58 mm to May 4, while the single-column trial carried none. This raised the two-column mean WAT precipitation by 17.29 mm on May 4. The [daily trace](tails.csv) shows differing snow, ice and pending inputs. Adding the change in pending precipitation to daily WAT precipitation recovered the source day to within 0.000007 mm across all histories. This is a timing effect. It warrants a separate check of winter activation.

All 36 distributed histories passed surface, soil, link, lateral and hillslope bounds. The peak absolute daily discrepancy was below 3.61 × 10⁻¹¹ m³ and the maximum cumulative drift below 1.46 × 10⁻⁸ m³. Maximum reconstructed stock and root debit differences were under 0.000059 and 0.000040 mm. WAT and terminal PASS comparisons differed by less than 0.000014 mm. Mean annual liquid less ET, delivery and profile storage change left at most 0.063 mm/year including other stores. The 258 independent column tests closed within 8 × 10⁻¹² mm overall. Their largest group discrepancy was below 3 × 10⁻¹³ mm.

[Daily extrema and full totals](differences.csv) compare every history to one OFE within each basin, rule and mode. The largest absolute distributed Room delivery changes at 40 OFEs were −71.13 mm on November 24, 1990 at Cedar and −15.46 mm on January 2, 1997 at Blackwood. The full-period changes including spin-up were +656.61 and +4,123.94 mm. The standard precision question from the [donor study](../donor/README.md) remains separate.

## Follow-up

The [coupled ET investigation](../invariance/README.md) separates regrouping the same soil states from resolving a gradient in water availability. It adds a 1 m grid and tests reporting boundaries inside cells.

## Recommendation

Keep the existing coefficients and defer choosing a drainage law. Next, test a coupled scratch model with physical soil cells independent of management boundaries. Include root uptake, surface return and reinfiltration and preserve each layer’s lateral volume. Determine whether identical land use can be regrouped without changing the full history. Use the same grid and clock criteria at both sites. Test expensive refinement first on the wet Blackwood case and on Cedar hills 341, 601 and 421. Require stable seasonal ET, soil water and flood pathways before a routed comparison. Do not use OFE count to tune flow. No production, calibration, fire or sediment changes follow from this experiment.

## Reproduction

Use Cargo archives from [the root study](../roots/README.md#reproduction) for Control, [Kcb](../kcb/README.md#reproduction) for its field controls and [drainage](../drainage/methods.md#reproduction) for Open and Room. The original follow-up executable is in the separate `extra` copy. A regenerated drainage archive has the combined build in `panel` itself, so use that directory for both `panel` and `experimental`. The scripts use the [project Python environment](../../../python.md) from the repository root.

```sh
set -eu
s=docs/work-packages/20261226_hourly_snowpack/spacing
roots=/workdir/scratch/forest-roots.xkvIEE
kcb=/workdir/scratch/forest-kcb.mPK2EK
panel=/workdir/scratch/forest-drainage.OxzfJB/panel
experimental=/workdir/scratch/forest-drainage.OxzfJB/extra
work=$(mktemp -d /workdir/scratch/forest-spacing.XXXXXX)
py=.venv/bin/python
"$py" -B "$s/planes.py" "$roots" "$panel" "$experimental" "$work" 28
"$py" -B "$s/budgets.py" "$work" "$work" 8
"$py" -B "$s/seasons.py" "$work" "$work"
"$py" -B "$s/grid.py" "$work" "$work"
"$py" -B "$s/field.py" "$kcb" "$panel" "$work"
"$py" -B "$s/report.py" "$work"
for file in "$s"/*.csv "$s/spacing.html"; do
    cmp "$file" "$work/$(basename "$file")"
done
```

The [plane generator](planes.py) retains the distributed 2 m surface target and replicates the first year-by-year rotation. [Daily extraction](budgets.py) matches calendar year, Julian day and OFE, checks the root ledger and uses terminal PASS volumes. [Monthly summaries](seasons.py) reconstruct the annual totals. [Field attribution](field.py) checks pass digests and reproduces earlier area means before ranking the changes. The initial scratch build lacked Room and was excluded. Thirteen interrupted histories on the combined build were restarted from 1980. Rebuild only the standalone file from tracked tables with `.venv/bin/python -B "$s/report.py" "$s"`.
