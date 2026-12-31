# Blackwood computational investigation

31 December 2026 · [Stage 4c](../../package.md) · Forest-RS 393823976 · Peridot 5879f46 · [Reproduction](methods.md)

**Retain the bounded Green–Ampt increment for investigation. Keep the watershed paused.** On six hills in both geometries the candidate used 63.41 CPU seconds against 246.34 for the release. On hill 549 G2, one year fell from 67.85 to 11.94 seconds. The solver still costs too much to meet the [operating targets](../../package.md). All changes were in scratch.

## Why stop the campaign?

The [stopped batch](stopped.csv) includes 1,224 accepted histories. Among 241 hills with all three shapes complete, G2 used 1.623 times rectangular CPU and exceeded 1.50 on 126 hills. Hill 350 reached 5.36 times. The equal-width control used 1.587 times rectangular CPU. Most of the extra cost persists with the new lengths, slope sequences, OFE counts and assignment changes held at G2 and width variation removed.

Long profiles ran first. The 44 interrupted histories, one G2 sediment failure, 534 unstarted histories and four interrupted diagnostic retries contribute no timings to those completed-row statistics. The equal-width run on 549 had already spent over 49 minutes. Neither the complete-watershed runtime nor a gauge result can be inferred from this partial sample. Do not route a partial set or restart the previous batch.

## Where time went

Sampling the unmodified release on G2 hill 549 for 1980 put 50.39% of CPU samples in log1p and 30.41% in ponded_depth. These are separate leaf symbols. Other callers can use the same math library. The ponding solver searches for cumulative infiltration by bisection to a relative bracket width of 10⁻¹². Each comparison can require a logarithm. The [instrumented replay](work.csv) on this hill recorded 3,448,696 surface advances and 2,174,481 incoming packets. OFE 6 issued 627,677 positive direct departures. OFE 7 received 630,893 packets including returns. Day 170 alone took 66,438 advances across nine OFEs.

The instrumented release spent 60.77 s advancing hydrology and 7.37 s routing sediment on this hill. Diagnostics produced the same output bytes as the release in all twelve tests. The hydrology timer covers the whole hill and is repeated for each OFE in the table. Count it once.

## How much precision earns its keep?

For each year on each hill compare changes in surface export, lateral export, basal drainage, their sum, ET and year-end soil water. Use **less than 5 mm in each** as the practical water screen. Keep the existing conservation and class checks. Evaluate daily volumes, peak magnitude and timing, and sediment independently.

The [first-year experiment](times.csv) uses 1980 from initialization on hills 547, 548 and 549 with high rock exposure, 350 with a large geometric cost, wet hill 581 and hill 31 as a control. Both rectangular and G2 use the archived 4c decks. Each row covers the same twelve runs. CPU and elapsed seconds are sums over workers. RSS is the largest individual resident set. The last column is the worst absolute water difference for the six quantities above.

| Calculation | CPU s | Σ elapsed s | Peak MiB | Max mm |
|---|---:|---:|---:|---:|
| Release bisection 10⁻¹² | 246.34 | 246.44 | 26.8 | 0 |
| Bisection 10⁻⁶ | 161.24 | 161.42 | 27.1 | 0.000180 |
| Bisection 10⁻⁴ | 134.17 | 134.32 | 25.5 | 0.117 |
| Newton 10⁻¹² | 82.18 | 82.26 | 27.1 | 5.91 × 10⁻¹² |
| Newton 10⁻⁶ | 78.82 | 79.00 | 27.0 | 1.33 × 10⁻⁷ |
| Newton 10⁻⁴ | 76.86 | 76.95 | 27.5 | 0.00000124 |
| Newton 10⁻² | 75.44 | 75.51 | 27.5 | 0.00169 |
| Midpoint alone | 62.27 | 62.46 | 26.2 | 0.0180 |
| **Bounded midpoint, 10⁻⁴ increment** | **63.41** | **63.50** | **27.1** | **0.000315** |
| Additional rate bound | 64.56 | 64.65 | 26.5 | 0.000315 |

The first three tolerances apply to the bisection bracket. Newton tests the correction relative to the cumulative depth. The midpoint bound applies to the increment. These criteria differ. The operator's annual screen gives them a common application test. Reducing bisection precision alone left a 1.24 mm daily error in the worst case, despite only 0.117 mm on the annual checks.

A direct midpoint update used slightly less CPU but underestimated some stress-test increments by 7.16%. The bound limits that weakness at dry starts. An extra shortcut using initial and final rates showed no convincing benefit. Timing differences of a few percent need repeated measurements.

Two exploratory alternatives retained tight Newton and reduced the number of surface strips. At 30 m, CPU dropped to 35.09 seconds, but rectangular 581 lost 8.91 mm of surface runoff and gained 8.88 mm of lateral export. A single strip per OFE cost 43.52 seconds, exceeded 5 mm on that hill and increased its annual sediment export by 122%. Across all twelve, maximum ten-minute peak changes reached 15.7% and 26.3% respectively. Retain the 2 m reference mesh for the inversion comparison.

## Does error accumulate?

We checked 14 continuous [four-year histories](longer.csv) against the matching prefixes of the original 4c runs. The [56 annual comparisons](years.csv) include 1980 again. Maximum absolute differences were 0.000315 mm surface, 0.000312 mm lateral, 0.000599 mm basal, 0.000614 mm combined, 0.000164 mm ET and **0.00609 mm year-end soil water**. The largest closing difference was on rectangular 199 in 1983.

No annual maximum moved to a different ten-minute bin. The largest relative peak change was 0.000356%. Annual hill sediment changed by at most 0.00179 kg. These are implementation differences from the release. The decks have empty five-minute diagnostic fields, so peak comparisons use the accepted HBP water bins. This checks neither five-minute timing nor watershed sediment delivery. No independence from the prior 4c data is assumed.

## How often does the solver iterate?

Across 97,185,879 [calls in the twelve replays](branches.csv), 749,587 (0.77%) needed Newton corrections. They took 1,530,601 iterations and none reached the bisection fallback. Only 2.32% of successive calls repeated the same front, suction, gravity increment and cap within one wave step. G2 549 alone made 29.66 million calls, compared with 4.31 million on the rectangular hill. On that G2 hill 0.56% needed Newton. All twelve probe outputs matched the bounded build byte for byte. The [CPU samples](profiles.csv) and call counts point to the volume of surface work as the next constraint.

## What remains

* G2 still cost **2.96 times** rectangular CPU on the six single-year pairs with the bounded update, with a maximum ratio of 5.60. These deliberately difficult cases cannot qualify the complete workload. On 549 the bounded profile put 2.45% of samples in log1p, 22.98% in wave advancement, 15.03% in pow and 8.97% in the ponding step. Next investigate repeated surface transfers and erosion evaluations under sustained water input. Test representative lengths and band counts separately. Preserve timing, balances and class supply.
* The original G2 549 failed on 30 November 2012, day 335, minute 115 of Wave-1, OFE 6. Requested load 4.2082195345357154 × 10⁻⁵ exceeded available class supply 4.2082195343853555 × 10⁻⁵ by 1.5036 × 10⁻¹⁵ in the allocator's own units. [The local reproducer](check_local.py) confirms that the actual allocator rejects the supplied values for three sets of weights and accepts the sum. The discrepancy exceeds rounding in the final five-term sum. Capture the upstream scalar load, class fractions and region endpoints before changing that calculation. The available record cannot establish the cause. No erosion parameter substitution or relaxed mass check qualifies this event.
* Keep adoption, full runs and the watershed report on hold. The first-year and four-year results do not establish the 46-year speed targets or long-term sediment stability.
