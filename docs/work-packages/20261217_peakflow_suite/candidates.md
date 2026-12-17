# Rolling five-minute hillslope peaks · 17 December 2026

**Subsequent decision.** [P6b is now a default report](integration.md).
The following record describes the screening before integration.

**Manual diagnostic on revised-peakflow.** All 240 controls ran through
30 years in each campaign. The [methods](methods.md) include commands,
revision selection and units. Candidate code lives on four isolated
family branches sharing `fc5e2e5`. The 32-cell sensitivity revision is
a separate tip on the adaptive branch's history. Only the scratch harness,
contract, reporting code and evidence belong here.

**Advance P6b at 32 cells to independent storm checks.** It preserved the
rolling peak of the matched 32-cell wave at much lower erosion cost.
Keep P2 as the inexpensive peak-only comparator. Hold production adoption
until collocated rain, discharge and event sediment can test the model,
especially soil return and recession. No candidate was merged.

## First comparison

The common sample has 25,632 untimed hillslope-days, 1,283 with five-minute
breakpoint input and 1,059 with hourly breakpoint input. [Coverage](candidate-results/coverage.csv)
includes 37 controls without an eligible date. Each control uses the same
87.9 m plane. Only four stations and clay loam have paired breakpoint
inputs. Fixed high severity supplies 23,036 of the untimed dates. The
same station storm appears across treatments.

The table gives **sum of absolute daily peak differences divided by sum
of reference peaks**. Lower means closer agreement with that simulation.
The untimed reference W32 is an excess-only wave with 32 strips.
The breakpoint reference P5 is native timed surface discharge on the
same input. P5 includes reinfiltration and storage. Read across each
row with those different references in mind.

| Method | Untimed vs W32 | Five-minute rain vs P5 | Hourly rain vs P5 | Untimed steady erosion calls |
| --- | ---: | ---: | ---: | ---: |
| P0 hourly direct | 49.69% | 61.07% | 46.14% | 53,750 |
| P1 reconstructed excess | 25.81% | 25.55% | 11.57% | 409,777 |
| P2 concentration time | 6.01% | 5.98% | 2.41% | 551,784 |
| P3 reservoir | 7.54% | 9.03% | 2.37% | 7,173,231 |
| P4 eight strips | 4.67% | 5.96% | 1.63% | 7,173,231 |
| P6a active five minutes | 6.53% | 6.28% | 1.75% | 7,173,231 |
| P6b physical triggers | 4.69% | 5.92% | 1.62% | 2,959,899 |
| P6c step doubling | 4.56% | 5.81% | 1.57% | 3,126,258 |
| W32 matched wave | 0% | 1.85% | 0.65% | 7,173,231 |

[Totals](candidate-results/totals.csv) · [Station, treatment, texture and mechanism](candidate-results/strata.csv) ·
[Largest daily differences](candidate-results/extremes.csv) · [Run revisions](candidate-results/run.json) ·
[Audit](candidate-results/audit.csv)

P6b's untimed difference ranged from 2.51% to 6.26% by station, 4.33%
to 5.04% by texture and 4.60% to 5.81% by severity. Peak-weighted
absolute timing differences were 0.88 minutes on untimed days and
1.08 minutes on five-minute breakpoint input. P6c reduced these to
0.86 and 1.06 minutes. Its 43,047 rejected untimed trials are in
addition to the accepted pairs. Median routing time increased from
36 to 59 microseconds per untimed event-day. Steady erosion dominated
the cost. P6b averaged 2.49 ms for that part, P6c 2.64 ms and P4 5.02 ms.

## Spatial check and decisions

Changing only the P6 grid from eight to 32 strips closed most of the
peak gap. At Middlebourne on the date below, P6b increased from 76.180
to 81.553 mm/h against P5's 83.002 mm/h. The solver must resolve travel
along the slope as well as storm timing.

| P6 with 32 strips | Untimed vs W32 | Five-minute rain vs P5 | Hourly rain vs P5 | Untimed steady erosion calls |
| --- | ---: | ---: | ---: | ---: |
| P6a | 2.111% | 2.248% | 0.705% | 7,173,231 |
| P6b | 0.056% | 1.842% | 0.641% | 3,326,020 |
| P6c | 0.034% | 1.816% | 0.645% | 9,573,590 |

[32-cell totals](candidate-results/32/totals.csv) · [Strata](candidate-results/32/strata.csv) ·
[Largest differences](candidate-results/32/extremes.csv) · [Revisions](candidate-results/32/run.json) ·
[Audit](candidate-results/32/audit.csv)

* **Advance P6b for diagnostics.** It used 53.6% fewer untimed erosion
  calls than the fixed five-minute W32 replay. At 32 cells the average
  routing and erosion times were 0.195 and 2.781 ms per untimed date.
  The peak-weighted absolute timing difference from W32 was 4.3 seconds.
  On five-minute breakpoint rain, the largest peak discrepancy was
  20.209 versus 16.837 mm/h on Canoga Park `746/p1-bp5.toml`, 1993
  day 7. It coincides with a 3.306 mm water delivery discrepancy.
  Investigate reinfiltration here before changing a timing rule.
* **Keep P6c as a numerical check.** Step doubling made little difference
  on the native breakpoint comparison and needed 2.88 times the erosion
  calls of P6b at 32 cells. P4 and W32 remain useful fixed-clock controls.
* **Keep P2 for a low-cost peak estimate.** Its event-wide concentration
  time uses future supply and can overstate the peak. A single travel
  time cannot track changing storage during multiple pulses.
* **Hold P1, P3 and P6a as replacements.** P1 lacks attenuation. P3
  releases water too early on the analytical rising limb and its long
  recession drove as many erosion calls as W32. P6a smooths the
  forcing while retaining that same erosion cost. Keep P0 as the hourly
  control and P5 as the native breakpoint reference.
* **Hold the sediment substitution.** P6b at 32 cells differed from W32
  by 0.89% in untimed export, yet differed from production by 19.35%
  on direct days and 75.57% on mixed dates. Check mass delivery with
  measured storm sediment and resolve the return-water path before
  choosing a coupled method. Site-wise comparisons here are sensitivity
  checks. No field validation or tuning took place.

Both campaigns yielded 254,108 rows over 27,974 hillslope-days each.
All 170,186 non-P6 results agreed across runs excluding wall time.
Production histories and the original five-minute comparisons were byte
identical to their controls in both campaigns. No sediment solves were
held after correction. Maximum water residual was 1.81 × 10⁻¹² mm.
Maximum absolute detachment less deposition and export was
3.56 × 10⁻¹⁴ kg/m or less. All 22,739 untimed direct-only P0 dates
reproduced the production hourly sediment total exactly.

### One event with four different peaks

At Middlebourne `1342/p4-bp5.toml`, OFE 1, year 6, day 208, the hourly
direct peak is 16.393 mm/h. The highest aligned five minutes reaches
82.745 mm/h. Sliding the window to 2,685.19 seconds after midnight
gives **83.002 mm/h**. The largest native hydraulic step mean reaches
91.994 mm/h. The step mean depends on the numerical step length.
The rolling window has a fixed interpretation across methods. On this
same date P1 gives 111.273, P2 88.590, eight-cell P6b 76.180 and W32 81.552 mm/h.

### Water and sediment limits

On five-minute breakpoint inputs the summed gross spill was 9,669.83 mm
and the native surface outlet delivered 9,015.34 mm. On hourly breakpoint
inputs these sums were 8,091.28 and 7,469.48 mm. Every selected breakpoint
day had positive native direct delivery. An excess-only wave cannot recover
the native loss terms. On `746/p1-bp5.toml`, OFE 1, 1993 day 7, eight-cell P6b
delivered 5.878 mm against 2.573 mm in P5. Retain the water balance check
even if a peak agrees.

On the untimed sample eight-cell P6b exported 36,029.00 kg/m pooled over the deck,
versus 36,118.73 for the matched W32 calculation and 43,766.57 for
production. The summed absolute daily difference was 1.29% against W32
and 39.52% against production. Against production it was **18.36% on
22,739 direct days and 75.68% on 2,893 mixed days**. Even the hourly
direct control differed by 77.7% on mixed dates because it excludes
return water. On the five-minute breakpoint sample the P5 steady replay
itself differed by 4.33% from native timed sediment. Keep peak estimation,
soil return treatment and sediment transport as separate decisions.

### Checks and review disposition

The first pilot at `6b2df1c` reused outlet depth as local rain excess.
That can generate splash in a recession. The steady solver rejected
particle supplies in the following scratch cases. The adapter at
`e1ec5a8` separates the local and routed operands and logs any further
failures without substituting zero export. All three reruns completed.

| Input, OFE 1 | Year and day | Model | Failed interval in seconds | Routed depth in m | Corrected daily export in kg/m |
| --- | --- | --- | --- | ---: | ---: |
| 1342/p4-bp5.toml | 6, 329 | P3 | 8700–9000 | 1.413148799e-7 | 1.293298168e-8 |
| 746/p4-bp60.toml | 1982, 75 | W32 | 15300–15600 | 1.446624457e-7 | 3.412295992 |
| 746/p4-cligen.toml | 1991, 57 | W32 | 17700–18000 | 1.420926318e-7 | 0.326142268 |

The review also caught roundoff moving a flat hourly peak from second
zero to second 3,300. A prefix-sum error bound now protects tied start
times, with a plateau regression and independent half-second enumeration.
Exclude P0 timing from scores. Retain long-interval detachment coverage
as a proxy only. The original five-minute activity reports remain separate.
