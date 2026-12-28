# Replay the Blackwood flood comparison

28 December 2026 UTC · [Results](README.md) · [Experimental controls](../controls.md#development-panel) · [Source histories](../d6/README.md#what-the-original-histories-establish)

## Reference and scope

Start at `6f71d06c` with the scripts here and the local [D6 archive](../d6/README.md#reproduce-the-original-experiment). We used the original distributed D6 executables derived from the `22a06dae` surface-thaw tree. The inherited arm uses the earlier drainage routine from `6a39076a`. The [compact driver](../d6_speed/README.md) reproduces the source candidate files. Both arms are experimental. No scientific setting was fitted. Keep Kcb 0.95, precipitation ×1.20, hourly Harder–Pomeroy at zero offset, albedo 0.50, frost, upper-heat surface thaw, source hydraulic properties, partial final layers, bedrock and groundwater fixed. Run every day of 1980–2025.

One source OFE per hill removes upstream runon, lateral receipt, intermediate surface boundaries and interior reconstruction. Hill 101 is 25.9 m long with 13 surface strips and six soil layers. Hill 561 is 53.9 m with 27 strips and three layers. Both have 2 m target surface spacing. D6 uses eight analytical soil intervals per hour. Inherited drainage advances hourly. Both exchange water hourly. This comparison changes the whole drainage implementation, including its clock. It cannot attribute every difference to one equation.

## Interventions

[Verify the panel](../d6/panel.py) first. The [source replay](flood_replay.py) checks both executable hashes and all 24 WAT, daily pass and hourly pass checksums for the two hills and both hydrology modes. It turns on the existing layer marker in new scratch directories and verifies all 11 output files in each distributed history. The [standard table](standard.csv) reads the archived daily pairs. Standard has its own surface calculation.

The [diagnostic patch](diagnostic.py) logs accepted water before hourly pass rescaling, borrows the candidate's stock exchange hook for inherited drainage and adds an isolated counterfactual. Read the post-uptake December 31 liquid from the ROOT trace. Before the January 1 daily preparation, at zero-based day 6210, verify the exact recipient state, zero ice and identical depths and hydraulic limits. Replace the requested liquid only and adjust the opening accounting reference by the signed volume change. This is an imposed initial condition. It is excluded from that day's atmospheric supply. The other states including snow, groundwater, surface water and plant history stay with the receiving run. Histories through December 31 must match exactly.

| Trial | Definition |
| --- | --- |
| source | Archived binary with 46 traced dates per history |
| self, all | Reapply the identical liquid profile or substitute the other arm's entire profile |
| top, deep | Substitute the upper 200 mm or everything below it |
| mid, below400 | On 101 substitute 200–400 mm or everything below 400 mm |
| bypass | Reapply inherited liquid and bypass just the two interior 95% overrides on January 1 |
| nov | [Extend the trace](autumn.py) to November, 76 dates per history with unchanged calculations |
| power | Use the continuous interior multiplier throughout 1980–2025 |

For both bypass trials the multiplier is the donor saturation ratio raised to the original layer exponent, bounded between 0.002 and 1. Preserve the basal and lateral rules and the available-water limit. Independently recompute the counterfactual flux as the smaller of hourly conductivity times this multiplier and the donor surplus above field capacity. Inherited drainage visits the bottom first, so a donor has its own initial liquid plus local intake before its calculation. There was no layer ice on January 1. The [contact check](percolation.csv) uses the actual single-precision hydraulic properties. Flags 1 and 2 indicate donor and receiver overrides, 3 indicates both, and 0 indicates neither or no surplus. Only internal contacts enter the count.

In [effects](effects.csv) the first subscript identifies the driver and the second identifies the opening liquid. For any response Y let L be inherited and C be D6. The liquid contribution is ½[(Y_LC − Y_LL) + (Y_CC − Y_CL)]. The remaining contribution is ½[(Y_CL − Y_LL) + (Y_CC − Y_LC)]. Their sum equals the observed model difference Y_CC − Y_LL. The interaction is (Y_CC − Y_CL) − (Y_LC − Y_LL). This symmetric attribution leaves other inherited states with the driver. Individual layer exchanges need not add exactly.

## Measurements and checks

The [reducer](reduce.py) uses the original [daily reader](../d6/results.py) and [native contact balance](../d6/layers.py). Event and daily opening or closing stock measures total profile water, including ice and the wilting reserve. The reserve is 58.170 mm at 101 and 20.947 mm at 561. Hourly and native layer liquid exclude both. We verified closing liquid plus ice plus the reported reserve against WAT at every traced day close. The space available for intake is the sum of positive unfilled volumes in the top two layers.

All water depths use mm. Hour 1 ends at 01:00 model time. Hourly and rolling five-minute peak rates use mm/h. The five-minute start uses seconds since midnight. Net water is local supply after interception. Surface storage change equals net minus intake minus direct export on these isolated hills. Hourly direct plus return agrees with the daily pass and peak to writer precision. The trace uses accepted fluxes before the writer scales hourly values to the rounded daily volume. In [hourly](hourly.csv), ks is mm/h and initial_room is the day's opening capacity. [Daily](daily.csv) begins September 30, 1996. Net supply and intake only have native traces from November 1. [Event](event.csv) covers January 1 with separate January 2 and January 1–7 fields.

In [contacts](contacts.csv), [layers](layers.csv) and [antecedent budgets](antecedent.csv), down and up cross the lower face of each layer. Basal leakage is separate. Depths are measured from the surface. Lateral is actual withdrawal. Request is the inherited share of pooled demand or the D6 integral of opening lateral rates. D6 can draw on incoming recharge. The hourly soil_evap term measures the signed change in liquid across evaporation, including the residue adjustment in EVAPPM. A negative draw credits the top layer when residue interception exceeds evaporation. It differs from reported Es. The November 17–21 net credit on 101 was 10.47 mm in both arms. The root column records actual liquid removal at day close.

All [32 complete histories](runs.csv) passed the five water ledgers. Across 185,040 layer-hours including repeated controls, maximum absolute native layer residual was below 5.56 × 10⁻¹⁷ m. The largest daily hillslope residual was below 5.64 × 10⁻¹¹ m³ and cumulative magnitude below 9.59 × 10⁻¹⁰ m³. Every source, self, nov and day-only bypass output matched its reference byte for byte. Timing columns include logging and concurrent load. These histories do not constitute a speed benchmark.

## Manual commands

Use the [project Python](../../../python.md), original local archives, offline Cargo dependencies and a fresh scratch path. The completed run used `/workdir/scratch/forest-bw97.FJCSAIgQ`. The [build manifest](builds.sha256) covers the four scratch builds. Binary hashes can depend on build path.

```sh
set -eu
p=docs/work-packages/20261227_subsurface_hydrology
f=$p/d6_bw97
py=$PWD/.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-bw97.XXXXXXXX)
"$py" -B "$p/d6/panel.py" > "$w/panel.csv"
cmp "$w/panel.csv" "$p/d6/panel.csv"
"$py" -B "$f/flood_replay.py" "$w"
"$py" -B "$f/diagnostic.py" "$w" build
"$py" -B "$f/diagnostic.py" "$w" run
"$py" -B "$f/autumn.py" "$w"
"$py" -B "$f/reduce.py" "$w"
"$py" -B "$f/plot.py" "$w/flood.png"
```

Run only the reduction on a completed archive to regenerate the ten CSVs. The [figure generator](plot.py) reads the committed tables and works independently of the archive. The novel interventions are confined to private copies of the experimental drivers.
