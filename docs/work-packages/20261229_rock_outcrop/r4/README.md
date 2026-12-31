# R4 · Rock outcrop and the Cedar Creek outlet

29 December 2026 · [Interactive report](cedar.html) · [Campaign](../package.md) · [R3 surface armor](../r3/README.md) · [R2 pathways](../r2/README.md)

## Findings for review

**The fractional-rock case (D0) recovers 11.1% of the autumn volume deficit.** It gets more water to the outlet, especially on the day before the observed peak. This helps volume and detection more than timing. Keep D0 as the primary sensitivity for R5 and hold implementation. The proposed hill execution budget was exceeded, and the event evidence does not favor blanket lateral resurfacing. Leave the separate runon question open.

### The additional water arrives early

Across the same 23 October–November weeks the gauge records 4,218.35 mm. A delivers 2,336.75 mm, leaving 1,881.60 mm missing. D0 delivers 2,545.66 mm. Its 208.91 mm increment is close to the [R0 analytical screen](../r0/README.md), which suggested 11.13% recovery. The two approaches share data and assumptions. Agreement does not independently validate the rock fractions.

| Case | Volume bias | Peak-day bias | Days +1 to +3 bias | Daily MAE m³/s | Misses | Peak on date | Days ≥ half peak | Shape error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Observed | — | — | — | — | — | — | 2.13 | — |
| wepp_260430 | −49.6% | −47.8% | −69.9% | 3.53 | 9 | 13 | 0.78 | 0.267 |
| A · Historical GW8 | −44.6% | −60.5% | −52.1% | 3.17 | 12 | 11 | 0.87 | 0.209 |
| B · OFE soil | −44.9% | −60.8% | −52.1% | 3.17 | 13 | 11 | 0.83 | 0.210 |
| M · Proxy | −45.2% | −61.1% | −52.1% | 3.18 | 14 | 11 | 0.78 | 0.209 |
| D0 · Intact fraction | −39.7% | −55.6% | −51.6% | 3.01 | 8 | 9 | 1.09 | 0.223 |
| D1 · Selected diversion | −40.6% | −56.6% | −51.6% | 3.02 | 10 | 9 | 0.96 | 0.220 |

D0 reduces absolute weekly volume error on 22 of 23 floods, daily MAE on 17 and normalized shape error on five. Its four recovered events are 22 November 1988, 25 November 1991, 11 October 1995 and 21 November 1998. The only week with larger absolute volume error centers on 28 November 1995 and contains all seven estimated autumn days. Excluding it leaves a bias of −48.7% for A and −43.2% for D0. Across the full 100 events, volume bias moves from −19.3% to −16.9% and misses fall from 26 to 20. Weekly volume error improves 74 times, daily MAE 46 times and normalized shape 31 times.

[Aligned hydrographs](results/limbs.csv) show why. Of the extra 208.91 mm, 130.14 mm (62.3%) arrives before the observed peak, 70.86 mm on the peak day and only 7.91 mm during recession. The mean day −1 discharge rises from 5.71 to 6.66 m³/s against 5.56 observed. The observed peak day averages 13.87 m³/s against 5.48 in A and 6.16 in D0. Thirteen nearby peaks are early in D0, two more than in A. The timing discrepancy remains evident after each event is scaled by its own volume. These comparisons do not identify which part of forcing, storage or routing causes the remaining deficit.

| Flood | Observed peak-day m³/s | A | D0 | D1 | Observed week mm | A | D0 | D1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 27 October 1994 | 22.12 | 1.65 | 3.20 | 3.22 | 181.24 | 25.02 | 37.81 | 38.06 |
| 25 November 1999 | 42.76 | 12.86 | 15.38 | 14.66 | 375.28 | 137.16 | 158.31 | 153.68 |

Both floods remain misses. The largest daily outlet increase in the full D0 history is +2.596 m³/s on 31 October 1994 (4.986 → 7.581), one day after the first window ends. We kept the observed dates fixed.

[Paired counts](results/paired_events.csv) · [Hydrograph calculation](patterns_r4.py)

### Which mechanism matters?

Spatial reassignment changes autumn gauge delivery by −11.94 mm. Changing the mineral proxy adds another −11.37 mm. Adding fractional exposure under the same management increases delivery by 232.23 mm relative to M. Across those weeks D0 generates 386.51 mm of local return from rock. On the way to the gauge it changes surface export, subsurface flow, groundwater and subsequent infiltration. Relative to A the surface gain at the hill toes is 238.45 mm, lateral export falls 16.99 mm and recharge falls 13.46 mm. About 175.6 mm of the 221.5 mm net surface-plus-lateral increase comes from the 796 hills outside the selected contacts.

D1 diverts an additional 56.97 mm of lateral arrivals relative to D0 during the autumn weeks. Yet it sends **39.38 mm less** through the gauge. Its profiles enter the weeks 4.17 mm drier on average and gain 38.92 mm more water over the combined weeks. This reproduces the storage tradeoff seen in [R2](../r2/README.md). The end members test a mechanism. D1 cannot be treated as an upper bound on gauge flow.

### Annual partition and summer storage

| Mean of 1982–2003, mm | A | B | M | D0 | D1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hill surface export | 1,052.86 | 1,036.03 | 1,026.26 | 1,174.98 | 1,186.67 |
| Hill lateral export | 1,422.90 | 1,440.54 | 1,450.22 | 1,355.70 | 1,344.11 |
| Bottom recharge | 513.79 | 513.28 | 513.31 | 483.35 | 483.27 |
| ET | 689.22 | 688.98 | 689.06 | 664.55 | 664.55 |
| Soil on 30 September | 450.70 | 443.28 | 445.99 | 411.17 | 405.91 |
| Soil on 30 November | 812.14 | 806.50 | 810.14 | 745.83 | 743.45 |
| Mean shallow groundwater | 43.80 | 43.76 | 43.77 | 41.26 | 41.28 |
| Spring flow | 524.48 | 524.00 | 524.03 | 494.06 | 494.26 |
| Outlet discharge | 2,999.45 | 2,999.76 | 2,999.70 | 3,023.93 | 3,023.94 |

D0 has less soil water, less ET and less recharge. The 122.12 mm annual increase in surface export largely compensates for smaller subsurface fluxes. The outlet gains 24.48 mm/year, close to the 24.67 mm/year reduction in ET. Mean SWE is 90.36 mm in every case. The September to November soil gain is 361.44 mm in A and 334.66 in D0. A smaller absolute stock can reflect a smaller store. It does not establish greater plant stress. The mean matched low week falls from 0.462 to 0.440 m³/s against 0.238 observed. Summer bias falls from +33.6% to +30.5%. Daily NSE/KGE change from 0.565/0.750 to 0.582/0.768, while volume bias grows from +2.04% to +2.82%. These statistics alone would obscure the recession error.

### A change in sediment source

| Case | Hill supply t/year | Fresh channel t/year | Bed gain t/year | Outlet t/year | Episodes | Days | Largest episode t |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 43.12 | 43.20 | 55.56 | 30.76 | 57 | 81 | 25.38 |
| B | 44.81 | 42.91 | 56.78 | 30.94 | 55 | 78 | 26.00 |
| M | 32.91 | 42.89 | 48.30 | 27.50 | 50 | 72 | 25.76 |
| D0 | 28.82 | 48.47 | 49.28 | 28.02 | 47 | 67 | 22.09 |
| D1 | 31.81 | 47.39 | 49.98 | 29.21 | 45 | 65 | 21.96 |

The proxy affects 22 OFEs on 15 hills, just 1.19% of modeled area. Yet it reduces annual hill supply by 11.90 t relative to B. It changes the entire mineral profile, including conductivity, texture and surface albedo. That contrast dominates the hill sediment difference. Exposing the rock then cuts supply by another 4.09 t/year. D0 exports 0.53 t/year **more** at the outlet than M because fresh channel detachment rises and the bed retains only part of the change.

The full 24-year source ledger shows a shift from 418.21 t of hill origin and 318.85 t of channel origin in A to 310.94 and 358.19 t in D0. The channel share rises from 43.3% to 53.5%. The largest daily change is −2.337 t on 11 November 1995. The largest simulated daily load occurs on 27 April 1990 in all cases. With the historical 1.8304 t/day cutoff, the longest episode falls from six days to four in D0, while mean duration stays near 1.42 days. No matched sediment data establish an improvement. Treat the proxy and the fixed [R3 roughness limitation](../r3/README.md) as separate uncertainties before generalizing to disturbed ground.

## Experimental design

A rainfall or melt pulse on exposed rock can bypass mineral storage. Some of that water infiltrates farther down the hillslope. A smaller mineral store can also drain sooner, change summer evapotranspiration and leave a different deficit at the next storm. The relevant response is the hydrograph after the entire preceding history. Adding the water that fell on rock to the control hydrograph would double count part of the supply.

The [Cedar Map control](../../20261228_groundwater/gw8/README.md) spans 1 January 1980 through 31 December 2003. All 864 hills, 1,904 overland flow elements (OFEs) and 371 reaches use the same files for weather, management, slope, winter and routing. GridMET precipitation ×1.00, distributed D6 with eight soil intervals per hour, hourly Harder–Pomeroy at zero offset, the single-layer hourly pack at albedo 0.50, frost, Kcb 0.80, initial saturation 0.75, anisotropy and the existing OFE bottom conductivity remain fixed. The groundwater store uses the archived 100 mm capacity allocation, 30-day turnover, full local return of ordinary withdrawal, next-day spill and zero deep loss. All channel and sediment coefficients stay fixed.

Each case starts from the prescribed saturation fraction. Initial absolute stock can therefore differ with pore volume. The first two years initialize the system. We compare 22 complete calendar years for simulated budgets and the shorter common record for streamflow. The full-history and annual tables identify these periods separately.

| Contrast | What changes | Fresh 24-year hills | Reused passes |
| --- | --- | ---: | --- |
| A · Historical | Rebuild the GW8 assignments, including the existing permeable profile over rock | 864 | None |
| B − A · Spatial | Reassign each OFE to its leading map unit where available | 184 | 680 A |
| M − B · Proxy | Replace the mineral representation on the selected 61829 unit with Aschoff 61825 | 15 | 674 A, 175 B |
| D0 − M · Geology | Apply mapped rock fractions under unchanged vegetation with lateral arrivals admitted to mineral soil | 864 | None |
| D1 − D0 · Connectivity | Divert all lateral arrivals at 71 preselected receivers to surface return | 68 | 796 D0 |

[R0](../r0/README.md) supplies the spatial overlay. The modeled area is 19,258,143.32 m². Pixel-weighted component shares on the modeled OFE footprints imply 154.00 ha of outcrop across 1,428 OFEs on 641 hills. These are mixtures. Neither the dominant map unit nor canopy imagery locates the rock within a footprint. Leave canopy unchanged under the [cover decision](../cover.md). Keep rubble, exposed rock and stones in mineral soil distinct. The Aschoff proxy represents the uncertain soil-bearing remainder. Its difference from B is a separate contrast because the mineral properties beneath the unexposed portion are unknown.

[Staging](stage.py) checks the historical numeric soil blocks against the archived survey decks. It uses the [R1 profile conversion](../r1/replay.py) with actual terminal depth and the 200 mm internal break. It retains the existing OFE management coefficients and lower boundary. For eight tied leaders and 46 footprints led by 61768 (two overlapping), retain the existing soil. The archived 61768 log reports failure to find a valid component. These 52 exceptions cover 22.06 ha, 1.15% of Cedar. They retain their own survey rock fractions. See [assignments](results/assignments.csv) and [case hashes and reuse by hill](results/cases.csv). Unchanged numeric records with different descriptive comments have the same physics.

Management inputs stay fixed. Growth can respond to changes in water availability. Short-grass OFEs on four hills (280, 296, 298 and 312) have different simulated canopy and SWE in D0 compared with A. Most of this difference already occurs in B. The maximum local SWE difference was 12.60 mm on hill 296, OFE 1, 28 April 1982. Basin-average SWE differed by at most 0.008 mm on any day. In D0 versus M the largest local SWE change was 0.22 mm. The largest local daily liquid shift versus A was 23.05 mm on hill 253, OFE 1 around 1 January 1996. The [R2 winter timing effect](../r2/README.md) can move supply across midnight. During the selected autumn weeks the largest absolute daily liquid difference was under 0.12 mm locally against A and under 0.001 mm against M. No climate or snow settings changed.

The [R2 release experiment](../r2/solver.patch) applies the same mineral share to storage, exposed soil area and erodibility. Interception and canopy still span the footprint. Local post-interception supply on rock enters the return path at the OFE toe at hour close. The common surface wave sees scaled infiltration conductivity, suction, detention and storage space. Incoming surface water remains available to infiltrate. D1 also converts incoming lateral volume to toe return at the [selected contacts](../r1/results/contacts.csv), preserving volume across unequal areas. Neither case locates individual fractures, creates a separate routing strip, changes how runon enters rills and interrills or converts forest to Armored Bare. Zero mineral area stays a separate R2 boundary test. No OFE in this experiment exceeds 55% rock.

## Observations and comparisons

[Reconstruct the windows](observations.py) before reading candidate results. Use R0's [daily series](../r0/results/daily.csv) at USGS 14139700. The observed period 1 January 1982 through 29 September 2003 contains 7,942 consecutive days, including 304 estimates. Within 1982–1994 and 1995–29 September 2003 separately, rank daily means from highest to lowest, earlier dates first for ties. Exclude the first and last three days in each pool. Take the first 50 centers at least seven days from every earlier selection. The inherited pool labels describe origin only. No parameters were fitted here.

The dates, ranks, flags and metrics for four prior histories must match [R0](../r0/results/event_fit.csv). The 100 windows cover 700 unique days. October and November center dates select 23 weeks, 161 days including seven estimates. Report all weeks and repeat autumn summaries excluding entire affected weeks. This checks sensitivity to flags. It supplies no confidence interval for extreme gauge flows. Native wepp_260430 is a historical reference with additional model and input differences.

- Compare the daily mean on the observed peak day and the highest simulated mean within one day. Break simulated ties by nearest date then earlier date. A miss requires a maximum **strictly below** half the observed peak.
- Use unshifted daily MAE, signed aggregate volume bias, median absolute relative weekly error, volume on days +1 to +3 and count of days reaching at least half the observed peak. Shape error is half the sum of absolute differences between the two seven-day series after dividing each by its own seven-day volume. Zero means identical normalized shape.
- Compute daily NSE and original KGE (correlation, standard deviation ratio, mean ratio) with and without estimates. For each year compare the same lowest observed seven-day mean within July–September, taking the first tied week. Flow duration compares corresponding exceedance ranks independently, with 501 plotted samples.
- Compare sediment by annual mass, origin and episode ranks. Group uninterrupted days above A's post-initialization 99th percentile of daily outlet mass. Rank episodes by their summed load. No threshold feeds back into the model. The sediment comparison has no matched observational target.

[Event metrics](results/floods.csv) · [Event summaries](results/flood_scores.csv) · [Daily scores](results/flow.csv) · [Low weeks](results/low_weeks.csv) · [Daily series](results/daily.csv.gz) · [Sediment episodes](results/episodes.csv) · [Frequency and magnitude](results/sediment.csv)

## Conservation and interfaces

All 1,995 unique histories were generated afresh. Before staging any network, [decode each HBP](handoff.py), including leap-day padding, identities and date slots. Match the terminal f32 surface and lateral volumes through the wire's 10⁻⁹ m³ rounding, verify zero tile, match f64 recharge exactly and compare summed hourly sediment to the terminal ledger. Check hill, surface, soil, link and lateral residuals against each run's precision bounds. [Independent checks](diagnostics.py) cover physical stocks and the per-OFE water ledger. The diagnostic net soil withdrawal includes interception carry and is signed. ET and stocks are checked separately. All 223 hills with unchanged soil and zero rock must reproduce A exactly.

**HBP 3.0 scope.** R2 and R3 diagnostic passes remain outside the routing contract. We regenerated R4 passes with a separate, hashed mineral fraction and diversion record per hill. The soil snapshot is still per mineral area. The wire format alone cannot reconstruct the experimental footprint. Use the scratch files only in this audited flux replay. No fractional restart, transfer to another consumer or production schema is authorized by this test. The pinned [reader](../../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/recharge.rs) verifies the record including snapshot structure. The watershed [pass conversion](../../../../src/pass_store.rs) consumes flux and event fields. R4 verifies these against hill histories before use, then compares all 3,252,186 receiving reach-day recharge values per case to a separate reduction through the structure file.

The first route attempt stopped in the checkpoint reader because the individual write-pass command does not publish the batch recharge receipt. No first-round outputs entered the analysis. [Receipt generation](receipts.py) reconstitutes the dated projections from the pass, sums the five classes in interval order and compares all historical projection columns and metadata to GW8. For A, the byte-identical GW8 passes and archived projection files reproduce the original generation receipt. For the other cases the scratch inventory hashes the actual source deck, experimental binary and additional fraction file for each hill, the pass and its fresh projection. The [five receipts](results/receipts.csv) bind distinct generations. All routes use the original checkpoint validation. Retain the fraction sidecars with the scratch bundle. This extra experimental input role belongs to this sensitivity only.

[Network staging](network.py) checks each of 4,320 placements and all 408 overlapping R2 histories in B, M, D0 and D1. The historical passes and all published network output files must match GW8 exactly. [Management regrouping](regroup.py) verifies identical crop, initial-condition and annual scenario bodies after resolving references. It assigns the same initial and annual scenario IDs to every OFE on hills 149, 790 and 793 in A, D0 and D1. Water, terminal diagnostics and HBP bytes must match the corresponding individual histories. This tests equivalent management assignment on a fixed mesh. It does not test splitting physical OFEs.

[Analysis](analyze.py) invokes the [GW8 audit](../../20261228_groundwater/gw8/evaluate.py) with the original reach and class checks, including the 144 routing intervals per day. The network starts with empty sediment stores. Subtract final bed and suspended mass of each origin from the corresponding hillslope supply or fresh channel detachment to find the full-period export by origin. Deposit and release are internal transfers. The two initialization years are necessary here. Calendar-year channel budgets include changes in storage.

[Water and sediment audit](results/audit.csv) · [Management replays](results/regroup.csv) · [HBP checks](results/handoff.csv.gz) · [Full totals](results/total.csv) · [Annual budgets](results/annual.csv) · [Monthly budgets](results/monthly.csv.gz) · [Cohorts](results/cohorts.csv) · [Largest daily changes](results/differences.csv) · [OFE-level checks](results/local.csv.gz) · [Liquid timing](results/liquid.csv.gz)


## Timing and machine-readable evidence

Use the [manual watershed budget](../../../requirements/groundwater.md#watershed-runtime-budget) as the timing reference. All trials ran locally on a dual Xeon E5-2697 v2 host with 48 logical CPUs. Wall and CPU are seconds. RSS is MiB. The hill and network measurements answer separate questions.

| Work | A wall | D0 wall | A CPU | D0 CPU | A peak | D0 peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All 864 hills, 22 workers each | 1,584.37 | 1,704.01 | 34,112.86 | 36,717.52 | 46.46 | 52.10 |
| Wet hill 790, one pinned worker | 216.82 | 206.00 | 214.98 | 204.73 | 46.84 | 44.71 |
| Network, median seconds and largest RSS | 203.08 | 220.21 | 1,570.08 | 1,689.86 | 816.36 | 1,380.36 |

The hill batch exceeded the 5% proposal by 2.55 percentage points. Its largest worker RSS rose by 12.1%. The series ran concurrently, each longest first, with fewer competitors as A finished. All 223 identical hills used 2,889 CPU seconds in A against 2,400 in D0. This hardware contention favors D0 on that subset and precludes reading the batch ratio as a precise implementation overhead. Among the 641 hills bearing rock, CPU rose from 31,224 to 34,318 seconds. The independent staging replay took 52.32 s wall, 47.66 CPU and 124.1 MiB for all five cases, including hashing and validation. There is no production producer benchmark here.

Hill 790 is 456 m long with five OFEs, two selected contacts and 4,132 historical HBP event days. The pinned wet replays used CPU 9 with other hills in flight. The original hill batch gave 204.89 → 200.57 s on this hill. The archived uninstrumented GW8 production binary also reproduced the historical pass in 145.54 s at lighter system load. Use the two identically instrumented cases for the comparison. The wet-hill timing alone would miss the watershed penalty.

[Event records](results/activity.csv) rise from 1,316,535 to 2,899,807 hill-days. D0 adds 1,664,513 and loses 81,241 relative to A. Dates with an event in D0 alone account for 50.89 million m³ (9.6% of its surface volume) and 12.47 t (1.8% of hill sediment). They are not disposable zero-flow records. The hill pass set grows from 3.265 to 3.889 GB. This suggests a workload effect even with unchanged routing geometry. Elapsed times alone cannot isolate the cost of the individual pathways.

The median within-pair wall increase was **8.63%** and the worst was 9.82%. All five ratios exceeded 1.05. Peak RSS rose 69%. One interrupted launch produced no completed observation. We discarded it and ran a fresh complete series with order A/D0, D0/A, A/D0, D0/A, A/D0. The command timed the same frozen router with ten threads and a 4,096 MiB pass budget, from launch through publication. Every measured output tree matched its own warm-up digest, including the original GW8 digest for A. No release qualification is claimed. The measurement compares two different physical input sets using a common binary. Profile the cost of the extra event records and pass storage before considering implementation. Retain water and class conservation when evaluating any future optimization.

Across the five routes, the largest discrepancies between decoded hills and network inputs were 1.14 × 10⁻¹³ m³ per reach-day for recharge and 3.64 × 10⁻¹¹ kg per day for sediment. The largest absolute daily basin water residual was 0.0932 m³. The maximum absolute daily network sediment discrepancy was 2.70 × 10⁻⁹ kg. The largest full source imbalance was 2.89 × 10⁻⁷ kg. See the [activity counts](results/activity.csv) and [reducer](activity.py).

[Input checksums](results/inputs.sha256) · [Router and solver checksums](results/router.sha256) · [All hill times](results/hill_cost.csv) · [Hill ledger sums](results/hill_totals.csv.gz) · [Wet hill](results/wet.csv) · [Router samples](results/network_cost.csv) · [Timing pairs](results/pairs.csv) · [Stage costs](results/cost.csv)

Each daily model record in [daily.csv.gz](results/daily.csv.gz) uses m³/s for `q` and `peak`, kg for explicitly named masses and m³ for all water amounts. `q` is daily mean discharge and `peak` is the routed interval peak. The `end` and `snow` fields are closing profile and pack volumes. The [daily observations](../r0/results/daily.csv) and the selector use the mean. Hill sums report m³ or kg, including sums of daily closing stocks in m³-days. Regional, annual, monthly and week tables convert volumes to mm over all modeled hills. Mass columns ending `_t` use metric tonnes. Flood fields `obs7`, `sim7`, `obs3` and `sim3` use m³. Signed differences in [differences.csv](results/differences.csv) are candidate minus named reference in the original daily units. In [local.csv.gz](results/local.csv.gz), water depths are m over the OFE footprint and canopy is a fraction. Find maximum absolute daily differences per hill by OFE and date. The full totals include 1980 and 1981.

## Reproduction

Use the project [Python environment](../../../python.md) with the R0 analysis additions. The manual replay requires the archived Cedar project, the pinned GW8 workspace and a fresh writable scratch directory. The checked-in tables suffice for an offline report rebuild. From the repository root run

```sh
D=docs/work-packages/20261229_rock_outcrop/r4
PY=$PWD/.venv/bin/python
X=$(mktemp -d /workdir/scratch/cedar-r4.XXXXXXXX)
uv pip install --python "$PY" --target "$X/lib" numpy==2.6.0 playwright==1.66.1
export PYTHONPATH="$X/lib" OPENBLAS_NUM_THREADS=1
(cd "$D/results" && sha256sum --quiet -c outputs.sha256)
(cd "$D" && sha256sum --quiet -c evidence.sha256)
"$PY" -B "$D/observations.py"
"$PY" -B "$D/report.py" "$D/results" "$X/cedar.html"
cmp "$X/cedar.html" "$D/cedar.html"
```

To replay the model, continue in the same shell. The original study reused the archived R2 release executable for the main histories. [Regrouping](regroup.py) and the [wet replay](timing.py) use a new release build of the documented R2 source. Executable hashes can differ with build paths. Compare the pass, water and terminal digests. Unchanged production binary and original hill data digests are in [inputs.sha256](results/inputs.sha256).

```sh
set -eu
I=/workdir/scratch/forest-gw8.cUfVUdSA
C=/wc1/runs/wa/warming-championship
mkdir "$X/fresh"
git archive babcf255 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$X/fresh"
patch -d "$X/fresh" -p1 < "$D/../r2/solver.patch"
(cd "$X/fresh" && cargo build --release --locked)
cp "$X/fresh/target/release/wepp-forest-rs" "$X/solver"
"$PY" -B "$D/stage.py" "$I" "$C" "$X"
for f in inputs.sha256 cases.csv assignments.csv; do
  cmp "$D/results/$f" "$X/results/$f"
done
"$PY" -B "$D/timing.py" producer "$I" "$C" "$X"
"$PY" -B "$D/hills.py" "$X" 22 A D0
"$PY" -B "$D/hills.py" "$X" 44 B,M,D1
"$PY" -B "$D/handoff.py" "$X" "$I/full/Map" A D0 B M D1
"$PY" -B "$D/regroup.py" "$X" run
"$PY" -B "$D/regroup.py" "$X" compare
"$PY" -B "$D/timing.py" wet "$I" "$X"
"$PY" -B "$D/activity.py" "$I" "$X"
"$PY" -B "$D/network.py" "$I" "$X" stage
"$PY" -B "$D/diagnostics.py" "$X"
"$PY" -B "$D/receipts.py" "$I/full/Map" "$X"
```

The original run overlapped the independent wire checks, management replays, a wet hill timing and a fresh build with hill generation. The commands above serialize those checks to simplify reproduction. Run each scientific route once in a fresh directory. These routes serve as warm-ups. The study ran the five warm-ups concurrently with separate output roots. Only the measured pairs use the isolated serial schedule on CPUs 16–25. CPU IDs refer to the study host. Do not run the expensive watershed benchmark in CI.

```sh
for a in B M D1 A D0; do
  "$PY" -B "$D/network.py" "$I" "$X" "$a" main
done
"$PY" -B "$D/analyze.py" "$X" A B M D0 D1
"$PY" -B "$D/analyze.py" "$X" compare
"$PY" -B "$D/patterns_r4.py" "$X/results"
"$PY" -B "$D/network.py" "$I" "$X" paired
"$PY" -B "$D/timing.py" scores "$X"
"$PY" -B "$D/publish.py" "$X/results" "$X/tables"
"$PY" -B "$D/report.py" "$X/tables" "$X/replay.html"
for f in audit.csv flood_scores.csv flow.csv annual.csv sediment.csv differences.csv; do
  cmp "$X/tables/$f" "$D/results/$f"
done
```

Timing and binary identity fields are machine dependent. Tables use 12 significant digits. The standalone HTML embeds its data, scripts and styles. Run [browser.py](browser.py) with the Chromium executable, local HTML and built Pages URL as positional arguments to verify desktop, mobile, keyboard controls, chart readouts and CSV export.
