# Why Kamloops hill 45 reports 167 kg of detachment

**Historical result.** The [subsequent correction](../20261222_interrill/package.md)
identified the runoff input defect and reduced calculated detachment
to 0.877 kg. The original evidence below remains pinned to the old model.

**Bounded response · 22 December 2026.** The large detachment and deposition
totals persisted under refinement. Two things explain the apparent jump.
The models feed different water and rainfall rates into the same WEPP
interrill equation, and they count detachment differently. We found
time-step sensitivity in settling and export, with no evidence of runaway
erosion or accumulating suspended sediment in this history.

[Event comparison](comparison.csv) · [All refinements and five exported classes](refinement.csv) · [Original network](../20261222_kamloops/package.md)

## What left the hill

Only hill 45 of 53 produced surface runoff in the original year. Its single
300 m by 342 m OFE had two active hours in 2060, on July 26 (208, hour 2)
and November 9 (314, hour 5). The other 364 days, including the days on
either side of each storm, had zero surface runoff, detachment and deposition.

| Annual mass on 10.26 ha, kg | Detachment | Deposition | Toe export |
|---|---:|---:|---:|
| Standard hourly report | 0.138 | 0.088 | 0.050 |
| Distributed 2 m report | 167.464 | 166.932 | 0.532 |
| Same 2 m transfers counted at hourly stations | 2.291 | 1.759 | 0.532 |

The [standard calculation](../../../third_party/openwepp/erosion/erosion_continuity.rs#L2194)
sums positive and negative load changes between 101 stations each hour.
The [distributed calculation](../../../src/continuous/erosion/timed.rs#L396)
counts every source and sink, including material that settles where it
detached. About 99.68% of the distributed supply settled on this hill.
The annual export increase was 0.482 kg. The largest daily increase was
0.261 kg on day 208. Both days increased. Similar watershed totals reflect
the dominance of channel erosion.

For the third row we summed actual hourly sediment crossings at each strip
face, interpolated cumulative load linearly to the 3 m stations and split
the signed differences. The native 2 m faces give 2.295 kg positive change.
The 3, 1, 0.5 and 0.25 m runs have exact station locations. There was
no runon or suspended stock across hour boundaries in these events.
This calculation changes only the accounting. It leaves a real difference
in local redistribution and export.

## Why the sediment supply changed

Both paths use [DETINR](../../../third_party/openwepp/erosion/erosion_operands.rs#L921)
with effective interrill erodibility 312,360 kg s/m⁴ and delivery ratio
0.601566. At fixed width the area and duration factors cancel, giving
mass equal to erodibility times delivery ratio times rain intensity (m/s)
times excess volume (m³). The [hourly path](../../../src/continuous/erosion.rs#L284)
uses the hour's runoff at the toe and effective rain intensity. The
[distributed path](../../../src/continuous/erosion/timed.rs#L373) uses
local spill and the rain rate during each flowing step. Water moving in
from the previous strip does not generate a second interrill source.

| Day | Local spill, m³ | Reinfiltrated, m³ | Toe, m³ | Hourly rain, mm/h | Spill-weighted rain, mm/h | Distributed supply, kg |
|---|---:|---:|---:|---:|---:|---:|
| 208 | 51.453 | 51.011 | 0.441 | 14.43 | 47.98 | 128.851 |
| 314 | 31.462 | 31.104 | 0.359 | 14.69 | 23.51 | 38.613 |

Across both events, the standard interrill supply before routing was
0.587 kg. Recomputing the source offline with hourly intensity and
distributed toe water gives 0.607 kg. Using local spill instead gives
62.875 kg. Using the actual rain rate at spill gives 167.464 kg.
The same water can produce local detachment and later infiltrate.
Peak distributed shear across all trials was 0.295 Pa against a 1.428 Pa
threshold. Rill detachment was zero throughout.

## Stability and remaining sensitivity

We replayed the full year at six spacings from 4 to 0.25 m and five
hydraulic step limits, plus four small changes at 2 m. The divisor
reduces both the Courant limit and the 60 s ceiling. Rain breakpoints,
outer clock, hourly soil balance and erosion relationships stayed fixed.
The [stability requirement](../../requirements/distributed-hydrology-performance.md#sediment-stability)
distinguishes conservation within a run from differences between runs.

| Strip, m | Divisor | Day 208 export, kg | Day 314 export, kg | Year, kg | Sum of absolute daily changes from 2 m default, kg |
|---:|---:|---:|---:|---:|---:|
| 2 | 1 | 0.26069 | 0.27123 | 0.53192 | 0 |
| 2 | 16 | 0.33699 | 0.27380 | 0.61079 | 0.07887 |
| 0.25 | 8 | 0.32504 | 0.26949 | 0.59453 | 0.06609 |
| 0.25 | 16 | 0.32661 | 0.27091 | 0.59752 | 0.06622 |
| 4 | 16 | 0.36004 | 0.27883 | 0.63887 | 0.10695 |

- Gross detachment stayed at 167.464 kg. Annual export ranged from
  0.532 to 0.639 kg. Day 314 varied nonmonotonically. At 0.25 m the
  final halving changed annual export by 0.003 kg. Peak step export
  stayed below 0.003 kg/s. The sum of positive load changes at native
  faces remained within 1.516–1.591 kg on day 208 and 0.574–0.705 kg
  on day 314 (rounded). Refinement showed no growing spatial variation.
- On day 208 the last interrill supply ended at 4070.55 s. At 2 m,
  reducing the ceiling from 60 to 3.75 s raised suspended mass then
  from 84.059 to 92.034 kg. The algorithm adds new material, settles
  excess over the step and then exports the water-carried fraction.
  Shorter steps change how much settles before each transfer. During
  recession another 7.925 kg settled and another 0.050 kg left the hill
  relative to the default. The rest of the 0.076 kg export difference
  occurred during supply. Class 2 accounted for 0.0757 kg of the change.
- Reducing the 2 m ceiling with divisors 1.01, 1.001, 1.0001 and 1.00001
  introduced short final steps within minutes. The largest absolute daily
  export changes shrank from 0.00807 to 0.000119, 0.0000119 and
  0.00000119 kg respectively.
- All five class checks passed on each step. Observed water, mobile
  sediment and transfers stayed nonnegative and both storms ended with
  zero mobile sediment. The largest error among source reconstruction,
  strip balances, toe loads and total event closure was below 8 × 10⁻¹¹ kg.

## Decision

Keep the 2 m development configuration and existing WEPP relationships.
Use yield for off-site comparisons and common stations for local soil
redistribution. Retain gross terms for conservation. These simulated
storms cannot establish field accuracy or convergence for larger events.
Continue with the [side-inflow check](../20261222_kamloops/package.md#next-action).

## Reproduce manually

Use model `12d5b18b00654af3fa411207753d016fcb806515`, the project Python
with NumPy and PyArrow, an offline Cargo cache and the staged
[Kamloops runs](../20261222_kamloops/methods.md). The original scratch
directory was `/home/workdir/hill45-aV6ujYnY`. The [replay](run.py)
instruments an isolated source archive and compares both baseline HBP
files byte for byte with the original runs. The [audit](audit.py)
checks the 366 daily records against the event reports and step logs.
It reproduces the single-precision depth and volume conversions for
pass water. CSV values use 12 significant digits.

```sh
set -e
s=docs/work-packages/20261222_hill45
k=/home/workdir/kamloops-4C68BpsE
z=$(mktemp -d)
.venv/bin/python -B "$s/run.py" "$z" "$k"
.venv/bin/python -B "$s/audit.py" "$z"
cmp "$s/refinement.csv" "$z/refinement.csv"
cmp "$s/comparison.csv" "$z/comparison.csv"
cargo test --locked --test timed_rain --test run_files distributed_
```
