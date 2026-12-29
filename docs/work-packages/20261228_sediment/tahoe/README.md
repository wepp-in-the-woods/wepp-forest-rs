# Lake Tahoe research notes · Does accumulated channel sediment feed large events?

28 December 2026 · [Sediment study](../package.md) · [Event distributions](../../20261228_groundwater/valley/valley.html) · [Blackwood calibration](../fit/README.md)

Mariana Dobre reports that several Tahoe watersheds may have experienced larger sediment discharge events in recent years. The Lake Tahoe contract offers an opportunity to test this observation with records from additional basins. We have not yet examined those records or established a trend.

**Working hypothesis.** Hillslopes supply sediment that accumulates in channels over several years. An exceptional flood entrains some of that inventory and carries it to the outlet. Two floods with similar discharge could therefore deliver different loads depending on the supply accumulated since the last flushing event. A large export could also leave less material available to a subsequent flood.

## What Blackwood establishes

Both GW7a histories ran from 1 January 1980 through 31 December 1992 with an initially empty loose bed, identical hillslope inputs and the same routed water. The totals below include both initialization years and the months after the paired gauge record ends. They differ from the [1982–92 observation-period balance](../fit/results/ledger.csv).

| Modeled dry mass, metric tonnes | Original R3 | Fitted R3 |
|---|---:|---:|
| Cumulative hillslope supply | 2,193.68 | 2,193.68 |
| Hillslope material in the final loose bed | 1,948.17 | 1,881.07 |
| Share of hillslope supply remaining in the bed | 88.81% | 85.75% |
| Channel material in the final loose bed | 1,262.59 | 11,705.19 |
| Total final loose bed | 3,210.76 | 13,586.26 |
| Minimum final bed mass from hillslope inputs in 1980–81 | 1,038.35 | 971.25 |

**There is a lower bound on multiyear retention.** Only 909.82 t entered from hillslopes in 1982–92. Even if every tonne of that later supply remained in the fitted bed, at least 1,881.07 − 909.82 = 971.25 t must have entered the network by the end of 1981. That material was still in the network eleven years later. It could have moved between reaches or undergone repeated pickup and deposition. The bound does not measure uninterrupted residence in one bed.

Most of the fitted inventory came from channel erosion. Treating all 13,586 t as accumulated hillslope supply would substantially overstate the evidence for the hypothesis. Neither simulation measures actual channel storage or the fraction a flood could mobilize.

### Did the model flush the network in 1986?

Over **13 February through 11 March 1986**, the gauge recorded 5,246.72 t of suspended sediment. The fitted run exported 369.45 t of total sediment. This continuous period includes the days between the [two fixed flood windows](../fit/results/peaks.csv). The daily budget gives the following balance in tonnes.

| Source or destination | Original R3 | Fitted R3 |
|---|---:|---:|
| New hillslope input | 108.66 | 108.66 |
| Fresh channel detachment | 46.74 | 533.41 |
| Outlet export | 37.58 | 369.45 |
| Net change in loose bed plus suspension | **+117.82** | **+272.62** |

Both simulations accumulated sediment across the network during this period. A net gain can coexist with local scour, replacement of older sediment by new material or redeposition farther downstream. Gross pickup can count the same material more than once. Establishing a flush requires the age and origin of exported sediment and the change in storage by reach.

Even assigning **all** modeled hillslope supply since January 1980 to this one period would provide only 1,963.81 t, about 37% of the measured suspended load. The cold start excludes pre-1980 material. Other explanations include underestimated hill supply, bank or gully erosion, underestimated peak flows and limitations on entrainment or delivery. The [historical surveys](../recession/README.md) motivate checking bank change alongside bed storage. This comparison cannot establish the cause of recent Tahoe events.

## What to test with the additional Tahoe records

| Hypothesis | Evidence to seek |
|---|---|
| Accumulation | Repeated surveys or sediment budgets show gains during ordinary years. The model retains older hillslope inputs at the same locations. |
| Flushing | Large events draw down older deposits in contributing reaches and export a measurable share of material supplied in prior years. |
| Supply limitation | At comparable peak discharge, runoff volume, season and duration, events following a major flush export less sediment until stores rebuild. |
| Recent shift | Compare earlier and recent event rates and magnitude distributions within each basin. Determine whether the difference persists at comparable flows and after accounting for changes in sampling, rating procedures, disturbance and sediment supply. |

Start with a basin-by-basin inventory of coverage, missing periods, sampling frequency during floods, sediment fractions, units and changes in measurement methods. Pair flow and sediment at the same station. Check for evidence of bank retreat, gullies, roads, fire and other changes in sediment supply. Preserve the original Blackwood settings as transfer tests before fitting individual basins.

Prioritize **event frequency, magnitude, duration and seasonality**. Apply common physical load thresholds within each basin across eras and compare area-normalized yields across basins. Count events per observed year with comparable coverage. Compare short-duration extremes, mass delivered in the largest days, and loads conditional on discharge. Retain date-matched events to trace mechanisms. In Blackwood the fitted model reproduced five events of at least 500 t, yet all five lasted 33–68 days. Four of the five measured events lasted 4–11 days.

### First diagnostic to consider

[R3](../../../../src/channel_r3.rs) carries loose and suspended sediment across years. Its [source accounting](../../../../src/channel_storage.rs) distinguishes five particle classes, hill and channel origin, and first passage versus prior storage. It does not record the year of entry or distinguish buried material from an active layer.

Use the full available preceding history and test sensitivity to starting inventory. Two years of hydrologic initialization may leave sediment inventories strongly dependent on the cold start. For a research replay, tag material by **year of first entry to the network** and source. Preserve each tag through pickup, redeposition and downstream routing. At each large event, report the shares of export at least 1, 5, 10 and 20 years old where record length permits. Track unknown prehistory separately. Reconcile cohort sums against the existing class and source budgets and verify unchanged water and total sediment output.

Keep age tracking opt-in and measure runtime and memory before broader use. Defer burial, active-layer changes and additional erosion mechanisms until the observations and source accounting identify a need. No new physics, age tracking or calibration is implemented here.

## Reproduce the evidence

[Annual inputs and retention bounds](annual.csv) · [Terminal inventories and flood balances](inventory.csv) · [Reduction script](inventory.py)

Use the two completed histories from the [GW7a replay](../fit/replay.md) at revision 81cf05c1. D100T30 uses original R3. K2settle06 is the experimental channel fit. From the repository root, run the following commands.

```sh
T=docs/work-packages/20261228_sediment/tahoe
V=/workdir/scratch/blackwood-gw7a-fit.YNPAhY7O
OUT=$(mktemp -d)
.venv/bin/python -B "$T/inventory.py" "$V" "$OUT"
diff -u "$T/annual.csv" "$OUT/annual.csv"
diff -u "$T/inventory.csv" "$OUT/inventory.csv"
```

The script verifies the archived sediment budget digests, all 4,749 dates, the terminal bed sums against the earlier audits, and full-history inputs minus outlet export against final bed and suspension. It checks simulated flood export against the committed [daily load record](../fit/results/loads.csv). The annual bounds are cumulative through each listed year and must not be summed.
