# How much deposition does each water step capture?

1 January 2027 · Experimental replays of Forest-RS `6c29f5d4` · Blackwood Creek, 1980–2025

[Interactive comparison and daily CSV export](onset.html) · [Selected dates](onset/panel.csv) · [Results by group and hillslope](onset/results.csv) · [Work package](../../package.md)

**Use ten minutes as the base interval and test refinement to five or two minutes when liquid input or direct flow rises.** Keep erosion hourly. The [original profiles](length.html) varied water routing and soil exchange. The [separate erosion study](clocks.html) varied the sediment clock on fixed water. This study changes only the water calculation and keeps both production geometries unchanged.

## Deposition capture

Sum gross deposited mass across all station intervals, overland flow elements (OFEs) and hours on each hillslope-day. Let D be that sum and R the same day's 30-second result in kg. Credit the smaller of D and R. Report any amount above R separately. All percentages below use the sum of R as denominator.

- Capture = sum of min(D, R) divided by sum of R.
- Excess = sum of max(D − R, 0) divided by sum of R.
- Total ratio = capture + excess. The absolute daily gap = 100% − capture + excess.

Moving deposition within a hillslope-day has no effect. A surplus on one day cannot cover a shortfall on another. This measures agreement in deposited mass with a numerical reference. The share of detached mass that deposits is a separate quantity, `retained_pct` in the results.

### Mapped widths, 691 additional hillslope-days

| Water schedule | Capture | Excess | Total ratio | Daily deposition gap | Daily outlet gap | Relative time |
|---|---:|---:|---:|---:|---:|---:|
| Production | 68.87% | 7.24% | 76.12% | 38.37% | 7.98% | 0.72× |
| Fixed 10 min | 92.34% | 4.17% | 96.51% | 11.84% | 2.12% | 1.00× |
| Flow 5 min | 96.47% | 2.33% | 98.80% | 5.87% | 1.08% | 1.29× |
| Fixed 5 min | 96.63% | 2.32% | 98.95% | 5.68% | 1.03% | 1.51× |
| Flow 2 min | 98.82% | 1.04% | 99.86% | 2.23% | 0.44% | 2.30× |
| Flow 1 min | 99.52% | 0.35% | 99.87% | 0.83% | 0.22% | 3.98× |
| Fixed 1 min | 99.63% | 0.34% | 99.97% | 0.72% | 0.13% | 6.14× |
| Fixed 30 s | 100% | 0% | 100% | 0% | 0% | 11.93× |

The four original mapped days gave fixed ten minutes nearly full capture with 3.73% excess. The additional days exposed misses. On 8 November 2002, mapped 350 deposited 2,115.69 kg at ten minutes and 4,334.78 kg at 30 seconds. Delivery rose from 2,491.30 to 4,769.19 kg at the coarser step.

Flow 2 min captured 115,066.74 of 116,445.16 kg, missed 1,378.42 kg and added 1,212.72 kg on other days. On mapped 549 it captured 97.96% with 9.01% excess. Check that excess and the 501.63 kg shortfall on mapped 350 on 30 December 2022. A fine step throughout the day has diminishing returns on this sample. A one-minute surface step with ten-minute exchanges captured 95.09% at 3.18×.

Rectangles also responded. Production, fixed ten minutes, Flow 5 min and Flow 2 min captured 60.87%, 83.62%, 93.66% and 98.41%, respectively, on the same additional dates. There is no observational validation here. Agreement among finer calculations alone cannot establish a physical mechanism specific to mapped widths.

## Trial design

For each of 350, 547, 548, 549 and 581 we took the union across geometries of each year's largest positive daily production delivery and largest positive daily deposition in the [continuous ten-minute study](reuse.md). Ties go to the first day. We also sampled one day per year with positive production surface discharge in either geometry when available, using NumPy's default generator seeded by hillslope. Each hill and date appears once per geometry. We report the four original cases separately, leaving 463 annual extremes and 228 other wet days. This sample favors large events. It cannot estimate annual impacts or annual cost.

Each geometry followed its own continuous production history. After receiving the weather and before preparing a selected day, we copied the entering state for each trial. All OFEs ran together on the same forcing with the same 2 m target spacing and hourly soil return convention. Only production advanced the history. Thus the 19,460 distinct trials isolate the response within a day. They omit cumulative changes in storage under alternative schedules.

Production routes the surface at ten minutes, exchanges hourly and takes eight internal D6 steps per hour. Fixed 10 min exchanges six times with twelve internal steps. Finer fixed runs advance the surface, exchange and D6 together. Surface only uses one-minute routing and six exchanges per hour. Surface rise does this only during rising input.

All adaptive schedules start at ten minutes. Rise refines when net local liquid input on any OFE exceeds the preceding hour. Rise + 1 includes the next hour too. Flow refines on rising input or when direct outflow on any OFE increased in the last completed hour. All OFEs share that decision. Comparisons start at zero each day. No future flow or reference deposition enters the decision. Test overnight continuity before adopting a trigger.

The report ranks cost against deposition capture and shows excess separately. Daily outlet and peak gaps sum absolute daily differences and divide by the matching reference sum. The peak is the largest hourly mean. Optional spatial diagnostics sum absolute gaps by OFE or by 100 intervals per OFE, counting both ends of a move. They do not enter capture.

## Checks, timing and next decision

Both diagnostic builds reproduced all 100 production output files byte for byte. Three common schedules agreed on physical outputs across 4,170 repeated trials. All five water balances passed. Checks covered nonnegative mass, station totals, OFE continuity, the five outlet classes and hillslope closure. The largest mass residual was 1.46 × 10⁻¹¹ kg. The 40 overlapping original cases agreed on detachment, deposition and delivery within 10⁻⁸ kg absolute and 10⁻¹⁰ relative tolerance.

Time sums elapsed microseconds from day preparation through erosion and checks, divided by the same build's fixed ten-minute time. State copying, output and preceding history are excluded. Ten single-thread histories ran concurrently on CPUs 8–17 with rotating trial order. Repeated aggregate timings differed by less than 1%. These diagnostic builds reconstruct D6 work at exchanges. Their ratios do not predict production speed.

The local replay archive is `/home/workdir/scratch/blackwood-onset.9X3QdfkB/onset.tar.gz`. In a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and those CPUs available. The archive includes decks, hashes, patches, raw worker timings and the measured daily rows. The report exports the selected days for every schedule.

The [continuous five-minute study](flow5.html) compares Flow 5 min with fixed five and ten minutes, production and 30 seconds with [D6 reuse](reuse.md). Flow 2 min remains outside that comparison. Compare captured and excess kg, annual outlet mass by class, water balance, wall and CPU time and peak memory. Keep the spatial plots for diagnosing why mass changes. Leave production and the watershed run unchanged pending that test.
