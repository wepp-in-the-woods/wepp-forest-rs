# Soil and surface competition for mineral nitrogen

**Decision** Competition for mineral N can explain part of the low-dose
response. The hillslope model already includes microbial uptake on both
placements. Keep the added assay demand out of production. Check the
allocation of scarce donors in the existing routines before proposing a
new flux or a Forest backport.

## Shared donors

The [scratch experiment](competition.rs) adds the production coupled
soil layer reaction to the [recycling assay](../20261212_surface_recycling/package.md).
Both placements withdraw from the same ammonium and nitrate stocks.
Track native, fertilizer and straw N separately through both microbial
pools, active organic matter, loose residue, mineral N and a separate
fixed pool. Each daily check reconstructs the stocks by source and
closes processed soil C against live growth, cumulative respiration
and unresolved turnover C. The donor checks run after both reactions.

Supply the soil microbes with a separate N-free C input. Test 0, 2,
10, 30, 60 and 100 mg processed C/kg soil/day at unit activity,
efficiency 0.4, microbial C:N 8 and soil turnover 0.05/day. Soil
growth can demand at most 0.05 mg N per mg processed C. No gas,
leaching or subsequent mineralization of active N occurs. This is a
sensitivity to microbial demand under imposed substrate supply.
Neither site provides a matched daily C supply. High rates are stress
tests. For scale, at 100 the minimum soil respiration is 60 mg C/kg/day,
well above the [different wheat experiment's unamended control](../20261212_coupled_calibration/respiration.csv).
Do not infer a calibrated rate from a matching N endpoint.

## Thirty-day residue contrasts

Use the [previous six wheat treatments](../20261212_surface_establishment/observations.csv)
and the dose-specific mass trajectories from the previous assay. Full
mineral access, three daily oxidation fractions (0, 0.1, 1), two
uptake orders, immediate or no preferential recycling, five fast N
shares and two establishment timescales give 120 combinations per C
rate. The order test swaps the two daily reactions after oxidation.
There is no crop here. Quantities are mg per g initial residue except
percentages and ratios. Fertilizer recovery on the surface is the
label in living microbes.

The [contrasts](contrast.csv) test whether raising the dose from 10
to 100 mg N/kg increases remaining N in stems, mixtures and leaves
and whether the mixture has higher fertilizer recovery per remaining
mass than both single materials at both doses. These seven directions
are diagnostics. A ratio with a zero denominator is blank and cannot
establish agreement. Small denominators can also inflate ratios.

| Soil C rate | Settings with all seven directions out of 120 | Also within ±50% on six N stocks |
| ---: | ---: | ---: |
| 0 | 0 | 0 |
| 2 | 0 | 0 |
| 10 | 34 | 17 |
| 30 | 48 | 24 |
| 60 | 46 | 23 |
| 100 | 45 | 45 |

One illustrative comparison holds fast N at 0.63, establishment
timescale at 14 days, full fresh N priority and daily oxidation at
10%. Changes are high minus low in percentage points of initial N.
Ratios use the [Frey tracer figure](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content#page=105)
and should be interpreted cautiously given small low-dose signals.

| Scenario | Stems | Mixture | Leaves | Mix/leaf low, high | Mix/stem low, high |
| --- | ---: | ---: | ---: | ---: | ---: |
| Observed, approximate | 14.8 | 42.7 | 12.2 | 1.80, 1.68 | 2.25, 1.73 |
| No soil demand | 8.8 | 25.3 | −0.3 | 1.05, 1.47 | 1.92, 2.68 |
| Rate 10, surface first | 8.8 | 38.2 | 2.2 | 1.06, 1.47 | 2.06, 2.71 |
| Rate 10, soil first | 8.8 | 38.4 | 2.6 | 1.05, 1.48 | 2.05, 2.71 |

The leaf response changes sign in both orders but remains small. At
rate 10, surface first, the low-dose leaf treatment runs out of mineral
N by day 30 while the high dose retains 8.32 mg/g initial straw. The
mixture-to-leaf contrast stays too weak at low dose. At rate 30 the
low-dose mixture-to-stem ratio reaches 6.75, so stronger competition
can worsen the magnitude despite passing directional checks.

## Separate October tracer experiment

[Frey chapter 3, pp. 58–70 and Tables 3.1, 3.2 and 3.4](https://api.mountainscholar.org/server/api/core/bitstreams/c91e19aa-79f9-47ae-ad8e-95112b3112ce/content#page=97)
reports paired recovery for the October untreated field cores after
six days. The thirty-day laboratory dose treatments lack this same
partition. Compare the October data separately. Nonextractable N
can include immobilized and abiotically fixed N. The three measured
fractions sum to 82.1% of the input. Keep the remaining 17.9%
unassigned. The closed simulation accounts for 100% and cannot
explain the missing label. No normalization or fitted loss was used.

Condition 3.5 g of straw with 0.24% N and C:N 187 through day 185
using exponential mass loss to 73.4% remaining, ample initial N
(84 mg) and no background competition. Multiplying surface turnover
by 0.25 or 1 during conditioning gives 203.88% or 106.70% of original
straw N at sampling against 180.2% observed. Preserve biomass and
reset the mineral pool at the start of the closed comparison using
10.4 mg N/kg as nitrate. The original straw N denominator stays fixed.
Apply 7.8 mg labeled ammonium N per core, allowing 0 or 50% immediate
fixation as bounds. Use 0.20, 0.25 or 0.30 kg surface soil per core
because dry soil mass is uncertain. Continue loss at half, one or
twice the fitted exponential rate. Restore turnover to 0.022/day.
The soil competitor starts with zero live N at labeling. The carbon
supply and soil mass are assumed, and the initial community and
mineral speciation are poorly constrained.

The examples below use 0.25 kg, slower conditioning turnover, twice
the loss rate, full recycling, surface first and complete daily
ammonium oxidation. This last assumption is an extreme diagnostic.
Values are percent of added fertilizer, except respiration in mg C/core.

| Six-day result | Surface | Mineral | Nonextractable | Soil respiration |
| --- | ---: | ---: | ---: | ---: |
| Observed | 1.3 | 31.3 | 49.5 | unavailable |
| Rate 30, half fixed | 1.02 | 32.65 | 66.32 | 27 |
| Rate 100, none fixed | 1.28 | 30.79 | 67.93 | 90 |

The two cases put 41.0% and 64.2% respectively in mineral N on
day 3. Day 6 alone cannot distinguish these trajectories. Across
the tested core histories only 8/1,296 without fixation and 30/1,296
with half fixed put all three recoveries within ±50%. These are
counts over assumptions, not probabilities. The live soil stock,
active transfers and fixed material are reported separately in
core.csv. Early mineral measurements, microbial label recovery
and respiration would help discriminate the mechanisms.

## Seasonal and hillslope controls

The [winter check](winter.csv) repeats the previous seasonal mass
forcing, surface turnover scaled to 0.25, one initial straw N unit
added in spring and 10% daily oxidation. Per unit initial N, supply
0, 0.025, 0.1 or 0.25 units of processed soil C daily. The winter
stock is 92.2%. Final N stays at 106.1% through 0.1 and falls to
98.5–98.7% at 0.25 against roughly 171% observed. Competition
cannot explain the missing seasonal accumulation in these runs.

The [hillslope audit](overlap.csv) uses all 12 original release
histories, annual and silage p1 OFE 1, 2005–07. No artificial soil
C is added to decks. The host runs surface uptake, plant uptake and
then soil reactions. Sum layer growth C divided by 8 plus surface
immobilization to reconstruct daily profile uptake by microbes.
Both placements grew on 728 of 1,095 days in every history. Overlap
alone does not establish mineral limitation.

| No delay or priority | Surface N | Top layer N | Peak day of combined uptake | Peak kg N/ha |
| --- | ---: | ---: | --- | ---: |
| Annual | 26.864226 | 15.624280 | 2007/066 | 1.173157 |
| Silage | 26.023446 | 15.662923 | 2005/061 | 1.034330 |

Totals are kg N/ha. The [previous daily peaks and period totals](../20261212_surface_recycling/history.csv)
reproduced exactly. The two-reaction competition test applies only
to isolated assays.

## Reproduce

Rust 4c071f80a10300f3a75e9056e3267769df7aa243, recycling experiment
650a5128f63c4bb8af2dc2a2570920fd090891ae and Forest fixtures
4c46152ccd91a7de8a55fc417b9dbc20814c527e. Run from the Rust root.

```sh
pkg=docs/work-packages/20261212_surface_competition
work=$(mktemp -d)
python3 "$pkg/run.py" ../wepp-forest "$work/results"
python3 "$pkg/check.py" "$work/results"
(cd "$work/results" && sha256sum -c -) < "$pkg/assays.sha256"
for name in contrast winter overlap
do
    cmp "$pkg/$name.csv" "$work/results/$name.csv"
done
```

The [runner](run.py) repeats the earlier controls and adds three
test-only experiments. Five prior and three new focused tests passed.
Two scratch builds reproduced the 4,320 lab rows, 4,320 core rows,
16 winter rows and both derived reports. The [checks](check.py)
verify no-competition controls, recovery sums and daily N transfers.

**Next action** Trace simultaneous demand and actual donor depletion
in the production crop and soil routines. On a matched opening state
test allocation sensitivity across the three consumers. Do not add a
second soil demand term to hillslopes.
