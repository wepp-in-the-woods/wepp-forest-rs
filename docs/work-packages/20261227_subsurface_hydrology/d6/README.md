# D6 · Hillslope integration and the lateral flow report

27–28 December 2026 UTC · [Interactive D6 report](lateral-flow.html) · [Decision and regression checks](../package.md#current-handoff) · [Fixed controls](../controls.md#development-panel)

**D6 closed.** Retain [compact distributed D6](../d6_speed/README.md) with one layered soil column per original OFE, 2 m target surface strips, hourly exchange and eight synchronized soil steps per hour. Vertical and lateral drainage compete for the same mobile liquid. The donor supplies lateral flow at its own depth. The receiving profile accepts that volume by depth overlap, with deeper water assigned to the bottom layer.

The [annual comparison](lateral-flow.html#field) covers 300 complete histories. The [January flood](lateral-flow.html#flood) on Blackwood 101 and 561 completes the eight-hill layer investigation. The [compact replay](lateral-flow.html#performance) preserves all checked files and water balances. Treat peaks and runoff partitioning as sensitive to [within-OFE terrain](../d6_volumes/README.md).

Both histories include [surface-only thaw](../d5_thaw/README.md) from January 1980. Standard hydrology supplies a paired check. The [1 m grid](../d5_sync/integration.md) and [variable-grade correction](../d6_coupled/README.md) are separate numerical experiments. The subsequent [production integration](../integration/README.md) makes this drainage calculation part of distributed hydrology and queues D7 for watershed evaluation. The numerical results here refer to the experimental builds.

## Inputs checked before coupling

The [read-only inventory](panel.py) checked the D1 manifest digest and all 150 run files and their external inputs against the [D1 archive](../d1/README.md). Each pair has identical input hashes and identical parsed run settings after accounting for hydrology mode. Each original OFE area from the slope file matches the [contact inventory](../../20261226_hourly_snowpack/contacts/prepared.csv) exactly in decimal arithmetic. These are the field inputs from the drainage study. Reproduce the [source hydraulics and partial-depth processing](../../20261226_hourly_snowpack/drainage/methods.md) separately from the files. Copying a run file alone does not reproduce the experimental soil.

| [Hillslope geometry](panel.csv) | Hills | OFEs | Multi-OFE hills | Nonintegral length in m | Longest hill |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cedar | 44 | 75 | 14 | 40 | 761.80 m |
| Blackwood | 31 | 103 | 19 | 26 | 804.87 m |

Use the repository root, [project Python](../../../python.md) and original local archives. No simulation is involved.

```sh
p=docs/work-packages/20261227_subsurface_hydrology/d6
w=$(mktemp -d)
.venv/bin/python -B "$p/panel.py" > "$w/panel.csv" && cmp "$w/panel.csv" "$p/panel.csv"
```

Preserve actual length, area, slope breaks and changes of material across the physical grid. Account for fractional coverage at boundaries. Repeating the same management description must leave the grid invariant. For example, Blackwood 41 spans 804.87 m across eleven OFEs. Rounding each 73.17 m reach to 73 m would discard 1.87 m of slope. Record actual soil and surface widths separately. The 0.5 m surface strips in the refinement experiments controlled that comparison.

## What the original histories establish

The [300 histories](records.csv) use the original OFEs for both arms. Compare the inherited 95% treatment from 6a39076a and upper-layer lateral receipt with the competing D4 calculation and depth-preserving receipt. Distributed uses a 2 m target for surface routing and the earlier exact-coefficient integrated faces for D4. Standard uses the sequential analytical cascade. Both experimental arms derive from the verified [thaw tree](../d5_thaw/README.md) at 22a06dae. Neither is the unmodified production executable. No parameter was fitted.

The [area-weighted annual series](years.csv) give the following candidate minus inherited changes in mm/year. September soil water is a snapshot in mm, including ice. Summer means July through September. These are development-panel hillslope exports before channel routing. Delivery sums surface, lateral and groundwater flow. See the [individual means](annual.csv), [event windows](events.csv) and [first differences, extremes and totals](extremes.csv).

| Sample | Surface | Lateral | Groundwater | Delivery | ET | Summer ET | September soil water |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar distributed | −13.85 | +15.68 | +0.38 | +2.21 | −1.56 | −1.32 | −8.84 |
| Cedar standard | −15.60 | +17.34 | +0.40 | +2.13 | −1.56 | −1.32 | −8.89 |
| Blackwood distributed | −0.74 | +14.76 | −0.11 | +13.91 | −13.92 | −3.43 | −0.31 |
| Blackwood standard | −0.87 | +14.89 | −0.11 | +13.91 | −13.93 | −3.44 | −0.32 |

Cedar mainly exchanges surface for lateral export. At Blackwood reduced ET supplies nearly the whole increase in delivery. September storage alone misses most of the change. Standard reproduces these broad directions, but its completed-day handoff lacks synchronized downstream openings. It cannot qualify either spatial correction.

The [Blackwood flood follow-up](../d6_bw97/README.md) adds hills 101 and 561. The original [layer audit](closure.csv) covers six hills in both distributed arms, 46 sampled days per history and 150,144 layer-hours. The largest liquid residual was 5.56 × 10⁻¹⁷ m or less. Lateral debits and downstream credits agreed within 8.53 × 10⁻¹⁴ m³. See the [contact totals](contacts.csv), [native columns](selected.csv) and [hourly profiles](timeline.csv). Root extraction is booked at day close. The hourly local balance starts after the thermal update. Soil water from WAT includes ice. The plotted layer liquid excludes it. The [coupled investigation](../d6_coupled/README.md) evaluates a different numerical question at finer spacing.

## Blackwood 581 grade check

The [worked example](lateral-flow.html#grade-example) compares an independent unfrozen rate calculation with the actual January 1, 1997 layer withdrawals. The [source inventory](../d3/inventory.csv) supplies horizontal conductivity. The [preparation inventory](../../20261226_hourly_snowpack/contacts/prepared.csv) identifies mapped cover only. Its land-use conductivity overrides are absent from these decks. The 200–400 mm layer in every OFE has 100.8 mm/h vertical conductivity and horizontal multiplier 10. The bottom cell spans two materials at [different conductivities](../d3/README.md).

Use the archived distributed files verified by the [panel check](#inputs-checked-before-coupling). The slope file has normalized distance and gradient pairs. Integrate the linear segments by trapezoids, then project the mean grade onto the slope. Keep the full OFE length in the denominator. Use mm/h for conductivity and metres for both thickness and length. Run from the repository root.

```sh
.venv/bin/python -B - <<'PY'
import csv
import math
from pathlib import Path

d = Path("docs/work-packages/20261227_subsurface_hydrology/d6")
deck = Path("/workdir/scratch/forest-drainage.OxzfJB/extra/blackwood/D-room/runs")
profile = (deck / "p581.slp").read_text().splitlines()

def layer(path, index):
    with path.open() as stream:
        return {
            int(r[index]): r for r in csv.DictReader(stream)
            if r["basin"] == "blackwood" and r["hill"] == "581"
            and r["top"] == "200" and r["bottom"] == "400"
            and (index == "ofe" or (r["arm"] == "candidate" and r["date"] == "1997-01-01"))
        }

soil = layer(d.parent / "d3/inventory.csv", "ofe")
event = layer(d / "selected.csv", "cell")
for i in range(1, 6):
    length = float(profile[2*i + 1].split()[1])
    points = list(map(float, profile[2*i + 2].replace(",", " ").split()))
    x, g = points[::2], points[1::2]
    s = sum((b-a)*(u+v)/2 for a,b,u,v in zip(x,x[1:],g,g[1:])) / x[-1]
    h = float(soil[i]["kh"]) * 0.2 / length * math.sin(math.atan(s))
    actual = float(event[i]["lateral"])
    print(f"{i} {s:.2%} {h:.3f} {24*h:.2f} {actual:.2f}")
PY
```

The largest absolute difference between 24 times the independent rate and the archived daily withdrawal is 0.00000244 mm. The calculation uses the decimal inputs while the driver integrates the supplied grades in single precision. The agreement is specific to this layer and day. A daily match cannot identify the subhourly wetting history or establish that the hydraulic inputs are accurate in the field.

The distributed implementation in the [matched build](../d6_speed/methods.md) computes OFE grade and surface parameters in `scheduled.rs`. In `coupled_soil.rs`, `Column::submit` builds storage limits and rates for the hour. The [soil sweep](../d5_sync/sweep.rs) estimates each receiver’s allowance as its unfilled depth divided by the step duration plus its opening vertical and lateral discharge rates, less local and upslope supply, bounded below by zero. The [analytical integration](../d4/README.md) limits vertical loss by that allowance and contact conductivity. The [depth transfer](../d5/link.rs) remaps each donor’s volume to the receiving column. The [D6 performance study](../d6_speed/README.md#hydraulic-reconstruction) records when the additional face correction can operate.

## Blackwood 581 flux figure

The [soil cross section](lateral-flow.html#fluxes) uses January 1, 1997 from the distributed histories beginning in 1980. We chose this flood because all five OFEs have the same area and four aligned layers, and nearly identical lateral export conceals a change in withdrawal depth. The [geometry](panel.csv) gives 59.64 m per OFE, 72.4 m width and 298.2 m total length. The drawing spaces layers evenly for readability.

Filter [daily cells](selected.csv) to Blackwood 581 on that date. Compare the 20 rows per arm from the original geometry. Rebuild with the command below. The figure exports the selected drawing as SVG and both sets of cell records as CSV.

- Follow actual `lateral` withdrawals to the next OFE’s `received` values. In D6 each depth feeds the matching depth. In this inherited run the top 100 mm supplied every withdrawal and the next OFE split it equally between its two upper cells. The fork label gives the total before the split.
- Subtract `up` from `down` at each lower soil contact. Positive values point down and negative values point up. Keep `basal` separate. Arrow thickness uses the same square-root scale in both drawings. The expandable table preserves the gross movements.
- Check each cell by adding intake, lateral receipt and net flow from above to opening liquid. Subtract withdrawals, net flow through the lower contact, basal leakage, surface return, evaporation and uptake. Across the 40 rounded rows, closing liquid agreed within 0.0000015 mm. The largest mismatch between transferred and received volumes was below 0.000000022 m³.
- Multiply lateral withdrawals from OFE 5 by its area and divide their sum by the whole hill area. This gives 14.11658 mm under D6 and 14.15897 mm under inherited drainage. Both agree with the [one-day distributed event](events.csv) within 0.0000005 mm. Summing all five columns would count internal transfers again.

## Reproduce the original experiment

Rebuild the self-contained report from checked-in reductions with `.venv/bin/python -B docs/work-packages/20261227_subsurface_hydrology/d6/report.py`. All graphs and exports work offline. The supporting documents and study references are links.

For a fresh reduction use `src=/workdir/scratch/forest-d6.jbgPoGgb` and only the last command below, with a new output directory. It reads the archived outputs through symlinks. For a full manual replay use the pinned local archives in [panel.py](panel.py) and [build.py](build.py), including the D5 thaw source hashes and hourly HBP reader. Run from the repository root.

```sh
d=docs/work-packages/20261227_subsurface_hydrology/d6
py=.venv/bin/python
src=$(mktemp -d /workdir/scratch/forest-d6.XXXXXXXX)
"$py" -B "$d/geometry.py" "$src"
"$py" -B "$d/build.py" "$src" legacy
"$py" -B "$d/build.py" "$src" candidate
"$py" -B "$d/standard.py" "$src"
"$py" -B "$d/histories.py" "$src" screen 8
"$py" -B "$d/histories.py" "$src" source 20
"$py" -B "$d/original.py" "$src"
"$py" -B "$d/original.py" "$src" "$src/analysis"
```

The screen measures first-hour [rate and eligibility](rates.csv) on the mapped profiles. It does not substitute for full histories. The original Blackwood 21 standard candidate stopped at a volume-to-depth diagnostic. The explicit retry adds half the smallest representable single-precision subnormal depth per converted entry, multiplied by area, only to that assertion. The [retry](standard.py) is the accepted standard record. The earlier [pilot plan](plan.md) and launch scripts pilot.sh, refined.py, paired.py and stencil.py document preliminary runs and are excluded from these tables. The first Blackwood 581 pilot exceeded 9 GB before completion. Leave these pilots paused.

## Supporting experiments and original analysis design

The [paired standard and management tests](../d6_group/README.md) verify equivalent fixed grids and identify a timing sensitivity in standard hydrology. The [diagnostic follow-up](../d6_diagnostic/README.md) and [interactive comparisons](lateral-flow.html#diagnostics) describe the refined profiles. The following design records the earlier research questions and their measurement conventions.

### What the layer comparison must measure

For each hour and physical column retain depth bounds, area, opening and closing liquid and ice, field capacity, upper limit, local intake, root withdrawal, evaporation, vertical inflow and outflow, basal leakage, redistribution, surface return and lateral receipts and debits. Include temperature or frost limits, the donor and receiver switch states, and requested versus accepted fluxes. Sum subinterval volumes before converting to mm on the displayed area. Cancel each internal link once. Show bottom leakage separately from groundwater discharge.

The [inherited routine](../d1/stocks.md) pools lateral demand and can withdraw from different layers. Show generating layer, actual withdrawal and receiving depth separately. Reconcile incoming lateral water assigned to the upper layers with local infiltration. In D5 record actual face credits, including overlap and bottom fallback. Gross water crossing multiple internal faces is distinct from export at the toe. Compare vertical flux at common physical interfaces. Where a face is absent, show the native depths and mark the missing measurement. Do not assign a flux by interpolating a storage profile.

Keep three contrasts separate. The [rule perturbations](../d5_rule95/README.md) isolate the 95% comparisons. Matched inherited versus D5 changes several processes. The full input-to-output history additionally includes changes in soil preparation. Existing [storage differences](../d5_sync/layers.csv) and annual totals alone cannot supply the paired layer fluxes.

## Supporting material in the interactive report

The [report](lateral-flow.html) follows the [viewer conventions](../../20261223_pages_viewer/package.md) and opens with results for the selected calculation. The [supporting studies](lateral-flow.html#archive) retain the earlier experiments, data and downloads at their original section links.

### Why does the same forest use less water when we draw more boundaries?

Start with a uniform 80 m hillslope. Give the reader 1, 2, 4, 10, 20 and 40 management OFEs. Draw the soil columns separately below the surface. Keep weather, grade, area, vegetation and soil unchanged within each experiment. Link the profile to annual evapotranspiration (ET), lateral export and total delivery. Show two ways of dividing the hill.

- **One soil column per OFE.** Begin with the [original Cedar transfer experiment](../../20261226_hourly_snowpack/lateral/uniform.csv). Going from one to ten OFEs with upper-layer receipt raises annual lateral export by 112.93 mm and lowers ET by 36.11 mm. Retaining donor depth increases the lateral difference to 149.71 mm. Connect to [Kebebew et al. and the Phelps Creek comparison](../../20261226_hourly_snowpack/interflow/README.md#why-the-number-of-ofes-matters). Keep watershed flux shares separate from plane depths. The uniform plane changes even without curvature, and its lateral response has the opposite direction.
- **Hold the physical grid fixed.** Repeat the [later spacing experiment](../../20261226_hourly_snowpack/spacing/README.md) with independent management boundaries over forty 2 m cells. With soil resolution tied to OFEs, 54 of 60 mean annual ET changes exceeded 0.1%. With the [same physical cells](../../20261226_hourly_snowpack/invariance/checks.csv), all 60 equal and 12 unequal regroupings passed. Include the off-grid boundaries. The 0.1% check applies to regrouping equivalent properties. Resolving a new moisture gradient can change plant water supply.

### Where did the ET change occur?

In the later distributed Room experiment, compare one 80 m column with forty 2 m columns. [Mean annual results](../../20261226_hourly_snowpack/spacing/annual.csv) in mm/year use 1982–2002 at Cedar and 1982–2025 at Blackwood. Changes are forty minus one, calculated before rounding. These are synthetic slopes with a common drainage rule within each pair. The earlier Cedar transfer study used different hydraulic and plant demand settings. Keep the experiments separate.

| Plane | ET at 1 column | ET at 40 columns | ET change | Root uptake change | Delivery change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cedar | 710.86 | 689.30 | −21.56 | −21.56 | +20.29 |
| Blackwood | 614.31 | 524.53 | −89.78 | −89.93 | +88.14 |

Use [monthly budgets](../../20261226_hourly_snowpack/spacing/months.csv) and [downslope profiles](../../20261226_hourly_snowpack/invariance/gradient.csv) to explain why the timing differs.

- Cedar lost 17.62 mm of ET in August–September. On the 2 m grid, July–September uptake was 230.72 mm in the upper 20 m and 283.09 mm in the lowest 20 m. The toe already met local demand. Extra water there could not meet demand at the dry crest.
- Blackwood exported 62.20 mm more lateral water in January–April and lost 64.30 mm of ET in May–June. Show June storage alongside September storage. September alone misses the earlier depletion. Those seasonal totals cannot track individual water parcels.

Plot actual root extraction beside [total ET](../../20261226_hourly_snowpack/spacing/budgets.py) (Ep + Er + Es). Account for canopy interception and carryover within plant ET. Separate soil and residue evaporation. Never add root uptake to total ET. Show storage change and balance residual alongside delivery. Use the [root depth analysis](../../20261226_hourly_snowpack/roots/README.md) and [Cedar Kcb sensitivity](../../20261226_hourly_snowpack/kcb/README.md) to explain the separate change in demand. The spacing comparisons hold Kcb at 0.80 for Cedar and 0.95 for Blackwood.

### From the discrepancy to the selected calculation

1. **From survey to modeled soil.** Use a linked profile and storage chart. Trace the [April 2022 rationale](../../20261226_hourly_snowpack/storage/horizons.md), V7778 producer ceiling and Forest's additional 200 mm under the depth cap. The two bottom adjustments extend the last material. They do not double every horizon. Keep the upper 200 mm treatment boundary distinct. Show [active, listed and partial depths](../../20261226_hourly_snowpack/partial/README.md) and their respective upper storage limits of 1,155, 1,029 and 1,019 mm at Cedar and 572, 470 and 424 mm at Blackwood.
2. **Where rock enters the calculation.** Trace [mass fraction, volume share, retention and pore capacity](../../20261226_hourly_snowpack/storage/README.md) through the producer and consumer with one real horizon. Distinguish the inconsistent accounting from the uncertain water capacity of fragments. Show the ET cost of excluding all fragment storage and label that sensitivity experiment.
3. **Why hourly flow jumps.** Plot effective hydraulic conductivity against donor saturation for receivers just below, at and above 95%. Pair the [native probe](../d2/native.csv) with the [Cedar clock sweep](../../20261226_hourly_snowpack/surface/switch.csv). Separate the vertical switch from the saturated support test for lateral demand, machine precision from timestep sensitivity, and contact behavior from annual delivery.
4. **What the literature led us to test.** Connect the [review and article manifest](../../20261226_hourly_snowpack/interflow/README.md), [donor evidence](../../20261226_hourly_snowpack/donor/README.md), [placement](../../20261226_hourly_snowpack/lateral/README.md) and [contact refinement](../../20261226_hourly_snowpack/contacts/README.md). Show why perched water remained a hypothesis. Explain the alternatives examined and distinguish rejected tests from deferred physics.
5. **Follow one interval.** Link equations to a worked water ledger for [vertical resistance](../d2/README.md), [horizontal transmissivity and anisotropy](../d3/README.md), [analytical competing losses](../d4/README.md), [bounded face integration](../d5_integrated/derivation.md) and [synchronized receipt](../d5_sync/integration.md). Include field-capacity activation, receiving space, frost and the basal boundary. Show how the [cascade](../d5/README.md), [reconstruction](../d5_spatial/numerics.md) and two-delivery trial differ.
6. **Why 1 m and 8/h.** Give separate controls for soil spacing, surface spacing and time. At fixed 0.5 m surface and 8/h, moving from 0.5 to 1 m soil cut measured CPU time from 1,045 to 549 s at Blackwood and 2,559 to 1,150 s at Cedar in the [instrumented histories](../d5_sync/manifest.csv). On 0.5 m soil the [8 to 60/h comparison](../d5_sync/README.md#clock-accuracy-and-cost) changed the selected flood-day surface volumes by 0.0148 and 0.0023 mm respectively. Show pulse dispersion, deeper storage exchanges, failed screens, annual pathway compensation, [peak reversals](../d5_sensitivity/README.md) and the independent thaw diagnosis. Explain the operator's cost and uncertainty judgment. No measured distribution of field uncertainty is available.
7. **Where the water went.** Link an event timeline, depth profiles, downslope position and layer budgets for the inherited 95% routine and D5. Allow switching between percolation, lateral demand, actual lateral transfer, storage and balance residuals. Include both wet and dry cases, annual context and all failures. Label modeled diagnostics and historical observations separately. The waived routed comparisons cannot support a claim of improved outlet skill.

**Return to the opening hill.** With D5 on the original pre-thaw planes, [all 28 management checks](../d5_sync/regroup.csv) agreed to roundoff. In a separate [physical refinement](../d5_sync/increments.csv) from 1 to 0.5 m soil at 8/h and fixed 0.5 m surface spacing, annual ET changed by −0.150 mm at Cedar and −0.241 mm at Blackwood. The 80 to 2 m and 1 to 0.5 m experiments span different resolutions and equations. Do not present their ratio as an improvement factor. Repeat the ET component and seasonal comparisons under the common D6 thaw treatment and identify any changes to the conclusion.
