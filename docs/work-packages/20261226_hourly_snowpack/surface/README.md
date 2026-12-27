# Where did the Blackwood flood water go?

27 December 2026 UTC · [Plan](plan.md) · [ET and gradients](../invariance/README.md) · [Spacing profiles](../spacing/spacing.html) · [Hourly snowpack package](../package.md)

**The difference started before the flood.** On the uniform Blackwood plane, the finer soil grid delivered 5.29 mm more lateral water in December 1996. It entered January 1 with 5.22 mm less profile water, admitted 2.78 mm more water into the soil and exported 2.72 mm less surface runoff. Halving the surface routing spacing alone changed the day's runoff by only 0.001 mm.

These are experiments on simulated hillslopes. They explain a difference between two numerical representations. They do not establish which one better represents the watershed.

## Separate the two changes

In the [previous refinement](../invariance/README.md), a 1 m soil column could hold only one surface strip, so the last step also doubled the number of surface strips. Here we added the missing comparisons at the same 1 m surface spacing. We used the experimental Room rule, which shares mobile water between vertical and lateral drainage and limits downward transfer to available space below. Each soil column is a computational OFE. Changing column width still changes the number of boundaries for runon, infiltration and soil transfer.

[Distributed Blackwood results](events.csv) for January 1, 1997. Depths in mm over the 80 m plane. The hourly peak is the largest hourly surface export in mm/h.

| Soil | Surface | Opening water | Intake | Lateral | Surface export | Hourly peak |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4 m | 2 m | 400.843 | 125.015 | 27.389 | 35.516 | 6.426 |
| 4 m | 1 m | 400.843 | 125.015 | 27.389 | 35.517 | 6.427 |
| 2 m | 2 m | 396.313 | 125.925 | 27.440 | 34.605 | 6.068 |
| 2 m | 1 m | 396.313 | 125.925 | 27.440 | 34.606 | 6.069 |
| 1 m | 1 m | 391.093 | 128.705 | 27.482 | 31.886 | 5.701 |

The [hourly hydrographs](hourly.csv) peak in hour 10 (09–10 model time) throughout. At 1 m surface spacing the volume-weighted mean time of surface export moved from 10.759 to 10.780 hours after midnight as the soil grid went from 2 to 1 m. The principal difference is volume. Standard paired runs also had less surface flow with finer columns, 40.17 to 37.83 mm. Standard and distributed produce different absolute amounts.

### The preceding water balance

The [daily ledger](antecedent.csv) compares the two soil grids on the same 1 m surface grid. Profile water includes ice and excludes the wilting reserve. Both profiles ended September within 0.001 mm of one another. The 1 m profile ended November 0.074 mm wetter. During December both received 389.16 mm liquid, lost 28.55 mm to ET and 0.58 mm to deep seepage, and exported no surface runoff. Lateral export was 147.56 mm with 2 m columns and 152.85 mm with 1 m columns. December 26–31 accounted for 4.24 mm of the difference.

On January 1 the finer profile gained 101.202 mm against 98.464 mm. The extra 2.780 mm of intake supplied 2.738 mm extra profile storage and 0.042 mm extra lateral export. Neither grid generated soil return that day. The remaining 0.060 mm difference between additional intake and reduced surface delivery is accounted for by the change in the other terms of the daily balance. The ledger reports liquid less ET, seepage, terminal surface and lateral export and profile change as `other_change`. It includes non-profile stores and timing. Those terms are not independently partitioned here. The distributed solver checks its full water balance separately.

### Seasonal water use and actual hillslope decks

With 1 m surface routing, [annual ET](runs.csv) fell from 691.64 to 689.30 to 688.12 mm/year at Cedar as soil spacing decreased from 4 to 2 to 1 m. Blackwood fell from 529.42 to 524.53 to 521.28 mm/year. The [summer profiles](gradient.csv) retain the gradient seen [previously](../invariance/gradient.csv). At fixed soil spacing, changing surface resolution altered mean annual ET by less than 0.000001 mm/year on all four planes.

We kept the original geometry and OFEs on six sampled hills. Cedar hills 341, 601 and 421 contributed strongly to the earlier November response. Blackwood hills 421, 501 and 581 had the three largest January 1 surface depths in the [31-hill Room sample](../spacing/hills.csv). We selected them for sensitivity testing. They are not a representative basin sample.

| Event | Hills | Change in terminal delivery with finer surface spacing, mm in listed order |
| --- | --- | --- |
| Cedar, October 26–27, 1994 | 341, 601, 421 | +0.0230, +0.0238, +0.0216 |
| Cedar, November 25, 1999 | 341, 601, 421 | +0.0046, +0.0084, +0.0071 |
| Blackwood, January 1, 1997 | 421, 501, 581 | −0.0041, +0.0062, −0.0006 |

Across the four plane pairs and six field pairs, the [largest daily change](differences.csv) in terminal delivery was 0.02353 mm on Cedar hill 341 on October 29, 1997. The maximum change in annual mean ET was 0.00024 mm/year or less. This checks the effect of surface routing resolution only. The real hills retain their original soil columns.

## Does the transfer clock matter?

The [clock experiment](clock.py) starts each event with every column's own layer water, uses that column's recorded surface intake and reapplies the same local ice and non-drainage changes. It removes the recorded upstream transfer and recomputes it layer by layer. A neighboring cell can spend the incoming transfer during the same substep, as in the coupled model. We divide the hourly surface input evenly over the substeps. The timing of soil drainage changes, while the hourly intake history stays prescribed. This cannot predict the feedback to infiltration during a coupled run.

[Terminal lateral flow](clock.csv) in mm. Columns refer to the time interval between updates. Both soil grids use the same 1 m surface resolution.

| Event | Soil | 1 hour | 15 min | 5 min | 1 min | 30 s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cedar, October 26–27, 1994 | 2 m | 5.914 | 6.412 | 6.456 | 6.473 | 6.044 |
| Cedar, October 26–27, 1994 | 1 m | 5.791 | 6.468 | 6.524 | 6.546 | 6.119 |
| Cedar, November 25, 1999 | 2 m | 7.633 | 7.521 | 7.486 | 7.464 | 7.462 |
| Cedar, November 25, 1999 | 1 m | 7.716 | 7.550 | 7.509 | 7.482 | 7.478 |
| Blackwood, January 1, 1997 | 2 m | 27.440 | 27.377 | 27.362 | 27.333 | 27.325 |
| Blackwood, January 1, 1997 | 1 m | 27.482 | 27.349 | 27.320 | 27.309 | 27.304 |

At Blackwood the change from hourly to 30 seconds was less than 0.18 mm on either grid. The existing difference in opening water is much larger. The December drainage history remains a possible source of sensitivity to the clock. At Cedar the 30-second estimate for October changed abruptly after apparently settling near one minute. Using the finest trial as ground truth would be premature.

The hourly reconstruction matched the coupled layer states, fluxes and debits within 0.000004 mm. All refined event budgets closed within 4 × 10⁻¹² mm. The first fine-clock trial encountered a prescribed overnight debit larger than the available water on October 27. For example, on the 2 m grid at one minute this would have left −0.000680 mm in cell 19 at 1,000–1,200 mm depth. The diagnostic caps each debit at available water and records the shortfall. At most 0.000056 mm was unavailable over the plane. The signed `net_other_loss` includes changes between hours and the recorded day-end evaporation step. It can be negative when the [evaporation routine](../../../../src/continuous/uptake.rs) transfers intercepted residue water to soil.

### Why October jumps

[Hourly percolation](../../../../src/continuous/soil.rs) uses full vertical conductivity when either layer reaches 95% of its model water limit. The lower layer has already processed its own drainage when this test runs. The limit refers to liquid plus ice relative to the model's layer storage limit. It differs from the full-profile pore fraction used in the summer study. The Room experiment retains that rule and caps the request by remaining space below.

In an [unfrozen two-layer check](boundary.csv), the top cell uses the uppermost column's October 26 opening water, 18.230 mm, or 39.46% of its model limit. Hold the base closed, turn off lateral loss and move only the receiving cell by one floating-point increment on either side of the trigger. These are constructed inputs. The [probe](boundary.py) checks both cells against an independent minimum of available supply, request and receiving capacity.

| Receiver | Conductivity factor | One-hour transfer | One-minute transfer |
| --- | ---: | ---: | ---: |
| Just below 95% | 0.005005 | 0.1622 mm | 0.00270 mm |
| At 95% | 1 | 2.3098 mm | 0.54000 mm |
| Just above 95% | 1 | 2.3098 mm | 0.54000 mm |

A small increase in the water already held below can therefore trigger substantially more downward transfer from the same partly dry soil above. Having only 2.31 mm of space left in the receiver limits the hour's transfer. At a minute, the full conductivity request fits entirely.

The [October 2 m replay](switch.csv) isolates each trigger. Each experiment uses the same opening profile and local intake. With neither trigger, the existing conductivity power law continues to saturation with the existing floor. Values are terminal lateral export in mm over 48 hours.

| Update interval | Both triggers | Donor only | Receiver only | Neither |
| --- | ---: | ---: | ---: | ---: |
| 1 hour | 5.914 | 5.914 | 5.929 | 5.929 |
| 5 minutes | 6.456 | 6.456 | 6.463 | 6.463 |
| 60 seconds | 6.473 | 6.473 | 5.300 | 6.480 |
| 40 seconds | 6.474 | 6.474 | 5.298 | 6.481 |
| 30 seconds | 6.044 | 6.475 | 5.296 | 6.482 |
| 7.5 seconds | 6.046 | 6.476 | 5.294 | 6.483 |

The receiving-layer trigger is necessary for this abrupt drop in the tested cases. The donor trigger changes where it occurs. The [terminal layer exports](layers.csv) show that the top two cells, together spanning 200 mm, lost 0.403 mm of lateral export between 60 and 30 seconds. This accounts for most of the net 0.428 mm decrease. The unavailable overnight debit is less than 0.02% of that change. This sensitivity belongs to a prescribed-input experiment with the Room rule. It does not establish a Rust translation defect or validate a replacement conductivity law.

**Next experiment.** Keep the original 2 m surface target. Test the receiving-layer trigger against the continuous conductivity calculation in a scratch paired replay. Start with the October response, the December Blackwood drainage history, the January flood and Cedar's wet November hills. Track the first differing contact, soil water, peak timing and summer uptake. Retain both controls, the same rule in both climates and the [Blackwood protection criteria](../qualification.md#shared-melt-physics-and-blackwood-protection). Defer new settings, calibration and adoption.

## Audit and reproduction

27 December 2026 UTC. Rust 69ba651b plus the [Room scratch changes](../drainage/methods.md#reproduction). The [original plane study](../spacing/README.md) specifies uniform geometry, source hydraulic properties and management. Cedar Kcb 0.80, Blackwood Kcb 0.95 and precipitation ×1.20 at Blackwood. Partial depths, same-layer transfer, frost, smoothed temperature, hourly Harder–Pomeroy and the single-layer snow candidate remain fixed. Full histories span 1980–2003 at Cedar and 1980–2025 at Blackwood. Annual means use 1982–2002 and 1982–2025 respectively. The full-period totals and daily extremes include spin-up.

- Of 34 distinct comparisons and controls in [runs.csv](runs.csv), ten use new distributed histories, the rest archived runs. Three additional repeat runs matched HBP, WAT and PASS bytes, both standard 40-column histories and the Blackwood 80-column case where both surface targets give one strip per column. Early launches before the build completed were stopped and excluded. The analysis checks the actual target in each distributed log.
- The run key gives basin, hill, mode, Room, optional plane column count and configured target in metres. Hill 1 means a synthetic plane here. D is distributed and S standard. Target 0 labels standard. Use the actual number of strips in `surface_cells` when comparing resolution. At 80 columns each 1 m OFE has one strip even with the 2 m target. Delivery includes surface, lateral and groundwater export. The October 27 event row is a subset of October 26–27.
- All distributed checks passed. Maximum absolute daily and cumulative errors were below 2.89 × 10⁻¹⁰ and 7.56 × 10⁻⁸ m³. The [hourly reconstruction](results.py) sums cell volumes before dividing by hillslope area. Intake removes internal lateral transfers from gross input. Terminal lateral and [HBP surface volumes](hourly.rs) reproduce daily PASS within output precision. Maximum hourly soil imbalance was below 6 × 10⁻¹³ mm. Surface timing uses hourly midpoints. The soil trace records local return separately from routed surface export.
- The [trigger sweep](switch.py) independently implements the unfrozen serial calculation, checks against [the column solver](../drainage/column.py) at all five common time intervals, and conserves water within 10⁻⁸ mm. In the layer file, hours 1–48 start at midnight on October 26, layer indices begin at zero, `out` is terminal export in mm and `active` is the fraction of cell updates where the switch was on with unsaturated donor water above field capacity and a positive downward request.

Use [the archived builds and plane histories](../invariance/README.md#reproduction) or the corresponding regenerated directories. If rebuilding the combined drainage study, point `field` to its panel directory. Run from the repository root with the project Python environment. Keep the build and simulations sequential.

```sh
set -eu
u=docs/work-packages/20261226_hourly_snowpack/surface
planes=/workdir/scratch/forest-spacing.q7giDE/final
fine=/workdir/scratch/forest-et-grid.dGvfXQ
field=/workdir/scratch/forest-drainage.OxzfJB/extra
work=$(mktemp -d /workdir/scratch/forest-surface.XXXXXX)
py=.venv/bin/python
"$py" -B "$u/build.py" "$field" "$work"
"$py" -B "$u/run.py" "$planes" "$fine" "$field" "$work"
"$py" -B "$u/reduce.py" "$work"
deps="$work/model/target/release/deps"
rustc --edition 2024 -O "$u/hourly.rs" -L "dependency=$deps" \
  --extern openwepp_input_contract="$(find "$deps" -name 'libwepp_forest_input_contract-*.rlib' -print -quit)" -o "$work/hourly"
"$py" -B "$u/results.py" "$planes" "$fine" "$field" "$work"
"$py" -B "$u/clock.py" "$work" "$fine"
"$py" -B "$u/switch.py" "$work"
"$py" -B "$u/boundary.py" "$work"
for file in "$u"/*.csv; do
    cmp "$file" "$work/$(basename "$file")"
done
```
