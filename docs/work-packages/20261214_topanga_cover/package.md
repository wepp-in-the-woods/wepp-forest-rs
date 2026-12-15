# Why Topanga cover changes can raise the peak

**Investigated and verified.** The dominant undisturbed response comes
from the timing of residue water in the hourly balance. More cover can
hold back water for 23 hours and then supply it to an already full
surface layer in hour 24. Both models reproduce this behavior. We found
no violated water conservation rule in that sequence. The hour assigned
to that water still matters for peak flow and erosion.

We also found and [corrected a Rust rainfall precision defect](#burned-hill-78)
in commit `2c8435c`. It explains the largest runoff disagreement and
leaves the high frequency of undisturbed peak reversals essentially
unchanged. Forest and the production residue water calculation are unchanged.

![Hourly return on Hill 106 rises sharply in hour 24. Holding the interception capacity fixed leaves all three peaks near 2.980 mm/h.](hill106.png)

## What changed when we held interception fixed

We repeated the [original cover study](../20261214_topanga_mutations/package.md)
in each engine. The experiment changed both initial rill and interrill
cover by one percentage point in either direction. A **reversal** here
means a strict change in the same direction as cover. The original
incongruence count also includes ties. The pair count includes repeated
storms and both directions.

For a second run of every mutation, we fed each model its own control
history of residue interception capacity before limiting interception
by snow cover and available water. The other cover, friction, biomass,
evaporation and erosion calculations still use the mutated deck. All
runs start on 1 January 1980. This tests the entire interception pathway,
including prior changes to soil water.

| Original strict reversals in Rust | Pairs | Still reversed | Tied | Now inverse | Reduction in sum of absolute changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Undisturbed peak | 37,186 | 634 | 24,275 | 12,277 | 93.18% |
| Burned peak | 9,376 | 4,015 | 1,200 | 4,161 | 73.37% |
| Undisturbed runoff | 41,019 | 1,948 | 22,421 | 16,650 | 99.45% |
| Burned runoff | 29,132 | 24,751 | 475 | 3,906 | 61.75% |

On the same screen in Forest, 639 of 37,187 undisturbed peak reversals
persisted. The median absolute peak change for these original reversals
fell from 0.0673 mm/h to zero in both models. The reduction column
compares the sums of absolute mutant-minus-control differences on the
same rows. It measures the sensitivity of the original reversals to the
intervention. It cannot estimate the fraction of all runoff caused by
interception.

Of 63,633 sediment pairs in Rust, 27,605 tied at EBE precision (0.1 kg/m)
and 6,165 reversed strictly. With fixed capacity, 2 still reversed,
3,082 tied, 3,076 went inverse and 5 lost a positive reported delivery.
Forest gave the same transition counts. [Intervention results](intervention.csv)
retain the original eligibility screen and separate lost positive values.
[Direction counts](directions.csv) distinguish pure return, storm only,
and cases with both sources or a change of source.

Of 95,506 peak comparisons, 30 were outside the 0.5–2 ratio band.
None of those 30 had only return flow in both histories. With fixed
capacity, 27 of those same 30 were inside the band in both models.
The remaining [three cases](tails.csv) are burned hills 91, 110 and
119. A frequent directional reversal and an extreme ratio identify
different sets of events.

## Evidence for the final hour

In 37,039 of 37,186 undisturbed Rust peak reversals (Forest 37,040 of
37,187), **both** control and mutation had residue interception above
soil evaporation and greater surface return in hour 24 than in any
previous hour. This observation alone cannot separate the components
of a mixed peak.

Restricting that set to zero storm runoff **before** adding return
leaves [25,429 reversals in each model](return-only.csv). All 25,429
changes in residue interception and final hourly return followed the
cover change. The maximum return over hours 1–23 moved inversely in
23,401, tied in 1,952 and moved with cover in 76. The change in hour
24 alone reproduced the change in the published peak to within
0.00000173 mm/h. We measured the separate components to avoid
misclassifying rounding in the runoff depth and length conversions.

In Forest, IDAT computes interception from residue mass and ground
cover. WATBAL_HOURLY spreads the remaining infiltration input over the
day. After percolation in hour 24, EVAPPM adds any positive difference
between intercepted residue water and evaporation to the first layer.
The balance redistributes excess and draws lateral flow before exporting
water over the ice-adjusted surface limit. MIXPEAK uses the greatest
hourly return rate alongside any direct storm component. The reason for
placing all unused residue water in this particular hour is undocumented.
This timing is a model assumption. An observed clock hour of peak flow
cannot be inferred from it.

### Undisturbed Hill 106

The first affected water flux was on 6 January 1980. Baseline and
increased cover entered with 148.453563 mm stored and received 4.1 mm.
Residue interception rose from 1.886095 to 1.959835 mm and net
infiltration input fell from 1.855788 to 1.782047 mm. Evaporation
remained 0.353720 mm. The top layer was drier before the last evaporation
step and wetter immediately afterwards. Neither run produced runoff.

On 15 February 1986 (OFE 1, day 46), all three runs received 64.7 mm
and produced only surface return. The higher-cover run entered the day
with slightly less stored water. Soil evaporation was 0.670339 mm.

| Initial cover | Entering storage (mm) | Residue interception (mm) | Largest return in hours 1–23 (mm/h) | Peak (mm/h) | Runoff (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 89% | 212.37695 | 1.81665 | 1.79495 | 2.91274 | 43.24764 |
| 90% | 212.34900 | 1.88681 | 1.79228 | 2.98014 | 43.25257 |
| 91% | 212.31958 | 1.96051 | 1.78948 | 3.05094 | 43.25782 |

The fixed-capacity peaks were 2.980145, 2.980141 and 2.980141 mm/h.
Over 45 years the 90% to 91% change increased Rust return by 7.480 mm,
decreased direct storm runoff by 2.940 mm and increased total runoff by
4.540 mm. Total delivery fell from 152.387 to 151.745 kg/m.
See [daily traces](events.csv) and [complete history totals](histories.csv).

### Physical checks

* Across the 792 original histories in each model, the largest discrepancy
  between the measured first-layer gain during evaporation and unused
  residue water was below 0.000002 mm for positive surpluses. Independent
  subtraction of the surface limit from native pre-export stock, with
  the existing WATBAL_HOURLY export condition, reproduced every final
  hourly return. The maximum final-hour Rust–Forest gap was 0.0000261 mm.
* Rust daily closure uses precipitation minus runoff, lateral flow,
  deep percolation, evaporation, transpiration and change in total
  storage, including canopy carry, snow and soil. The largest absolute
  residual was 0.0002543 mm or less, on undisturbed Hill 67, 1992 day
  342. The largest absolute full-history residual in the original
  histories was 0.786 mm, burned Hill 132. These are numerical checks.
  They do not validate the within-day distribution of fluxes.

## Burned Hill 78

The independent Rust defect appeared on OFE 1, 4 April 2006 (day 94)
with cover reduced by 0.01, after the full preceding history. The
profile held 89.89682 mm in Rust and 89.90 mm in the Forest water
report. Rain was 44.5 mm over 10,440 s with relative peak time 0.1
and peak ratio 5. Neither model produced surface return.

Forest DBLEX calls EQROOT with the single-precision reciprocal of the
peak ratio. Its value is 0.20000000298023224. Forest compares it with
the same REAL representation of 0.2. Rust widened the input and compared
it with double-precision 0.2, selecting the next empirical starting
estimate. That estimate passed the convergence test without an update.
The production native [EQROOT driver](eqroot.f90) returned 4.9651141
and parent Rust returned 4.965117. The correction preserves REAL
expressions through the seed and the original double-precision iteration
for Forest storm shapes. The general double-precision adapter and
channel solver are unchanged.

Both focused tests failed on the parent. The correction matches all
seven native rain endpoints and all 12 native roots below, at and above
the four seed boundaries. The tests also integrate the storm depth and
check the defining equation independently. The empirical seeds and
stopping rule in Forest src/eqroot.for allow small discontinuities in
the rounded solution. We retained the native rule and tested the
resulting fluxes.

Between 2,433.57666 and 2,700 seconds native GRNA had a positive excess
rate of 6.9913 × 10⁻¹² m/s. Parent Rust had zero excess increment there.
REID counts the whole interval for any positive rate. The duration used
by QINF changed from 1,785.079 to 2,051.501 s despite less than
0.000006 mm difference in pre-recession runoff. This sensitivity to
roundoff in the duration calculation remains in both models.

| P78 cover −0.01 | Parent Rust | Corrected Rust | Forest |
| --- | ---: | ---: | ---: |
| Daily runoff (mm) | 3.525618 | 3.648702 | 3.648702 |
| Daily peak (mm/h) | 8.646440 | 8.641122 | 8.641122 |
| Daily delivery (kg/m) | 0.597150 | 0.617485 | 0.617 |
| 45-year runoff (mm) | 3392.358806 | 3392.481849 | 3392.481806 |
| 45-year delivery (kg/m) | 795.136756 | 795.157086 | 795.159 |

Forest delivery here is from ELEMENT at 0.001 kg/m. Rust delivery uses
unrounded event values. All three largest daily changes from the Rust
correction were on this date and deck. The control now agrees at
3.632922 mm, restoring the same direction of response.

Across the cover study, the [maximum direct runoff gap](parity.csv)
fell from 0.123084 to 0.0001863 mm. Three runoff labels, two peak
labels and one EBE label still differ. The largest direct peak gap was
0.0171764 mm/h. The largest Rust versus ELEMENT delivery gap was
0.000608 kg/m or less.

## Reproduction and next action

Run the [pinned mutation study](../20261214_topanga_mutations/run.sh)
first. Pass its printed scratch directory to
`bash docs/work-packages/20261214_topanga_cover/run.sh /path/to/topanga-mutations.XXXXXXXX`.
The [runner](run.sh) accepts the same Python, Forest repository, job
count and scratch root overrides. It retains native probes, the joined
event ledger and the P78 SHAPE, ROW and QINF lines in the burned
h78/cover-minus Forest log. Only scratch executables receive observers
or fixed-capacity substitutions.

* The original ledger used Rust `c1cb58f64d9c6dba202cb24634e812a22786279c`,
  identical in model code to parent `9448eebda4c6bea2fa61a73842896ffab13bc680`.
  The corrected build is `2c8435c567f2a988ddc3a4b2ca19b6c58bcfce4b`.
  Forest is `23918d27f54dde8e45ee55b244080f1091fec517`.
* We retained the archived hourly settings, Penman–Monteith parameters,
  sidecars and soil inputs. The 133 eligible burned hills and 131 eligible
  undisturbed hills each have one OFE. They gave 264 controls, 528 mutations
  and 528 fixed-capacity runs per model. All histories span 16,437 days in
  1980–2024. The 32 excluded
  cover trials would have clipped. No conductivity mutations were used.
* The observers preserved Rust daily output and the seven Forest reports
  and IRS records for every original history byte for byte. Matching uses
  scenario, hill, case, OFE, calendar year and Julian day. History dates
  are YYYYDDD. IRS rates and depths use native REAL precision. Runoff
  requires a control of at least 0.01 mm and peak at least 0.36 mm/h.
  Each requires a positive mutation, and EBE requires both printed
  values positive. The exact same original pairs passed in each model.
  In the tables, fixed means the experiment, f_ denotes native probe
  fields and delivery uses kg/m. Full-history peak values are maxima.
* `cargo test --workspace --locked` passed 417 tests with 3 ignored.
  The release build and focused deck replay passed.

**Next action.** Trace the mixed peak on undisturbed Hill 114, 1995
day 3. The cover-minus change is +0.030483 mm/h in corrected Rust and
−0.002600 mm/h in Forest. For a separate model evaluation, test how
residue drainage timing compares with observed subdaily flow before
changing the shared hourly rule.
