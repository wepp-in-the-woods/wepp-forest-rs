# Solving strip discharge on Blackwood 548

1 January 2027 · 1980–2025 · [Work package](../../package.md) · [Bounded profile](bounded.md) · [Five hills](five.md)

**The [five-hill follow-up](lookup.md) tested the same lookup on the other four pairs.** It reduced median CPU by 16.9% on G2 and 7.7% on the rectangle while retaining every annual peak hour. The largest change in the volume discharged over the 24 hours following a peak was 4.6 litres. The corrected lookup is the fastest candidate that also satisfies the existing local discharge-law test. Both retain the original [bounded infiltration increment](intake.md), the ten-minute hydraulic step and hourly erosion.

The paired CPU ratio fell from 2.73 to **2.46**. At the new rectangular cost, G2 still needs to save 11.91 CPU seconds to reach 1.50. Check the short storm on 350, wet hill 581, 547 and the class allocation on 549 before drawing a broader conclusion. Keep the watershed on hold.

## Full-history cost

Each pair gives G2 / rectangle. Times are medians of three release runs. Memory is the largest peak per process. The last column measures the change in G2 CPU against Newton with the same infiltration calculation.

| Discharge method | Wall s | CPU s | Peak RSS MiB | G2 CPU change |
| --- | ---: | ---: | ---: | ---: |
| Newton from supply (`base`) | 36.78 / 13.51 | 36.75 / 13.47 | 86.97 / 69.10 | — |
| Tighter upper bound (`upper`) | 38.34 / 13.86 | 38.26 / 13.83 | 87.66 / 69.11 | +4.1% |
| Previous strip estimate (`warm`) | 33.84 / 13.11 | 33.81 / 13.07 | 87.45 / 69.06 | −8.0% |
| Two Halley updates (`two`) | 35.83 / 13.33 | 35.76 / 13.30 | 87.60 / 69.36 | −2.7% |
| Lookup with corrections (`table`) | 32.69 / 12.89 | 32.67 / 12.87 | 87.09 / 69.13 | −11.1% |
| Direct lookup (`direct`) | 30.63 / 12.43 | 30.55 / 12.43 | 87.86 / 69.06 | −16.9% |

Direct lookup used 30.39–30.75 G2 CPU seconds against 36.66–36.88 for the control. The [earlier sample profile](bounded.md#hydraulic-work) attributed 6.27 G2 seconds to Newton. The 6.20 seconds saved here include the cost of the replacement and any changes in surrounding code. These are end-to-end measurements.

## What the alternatives compute

The [implicit strip update](../../../../../src/continuous/wave.rs) divides available mobile depth S into storage h and transferred depth q. It solves h + k h^(3/2) = S with k = α Δt / Δx. Set x = k √S, w = √(h/S) and u = xw. The positive solution satisfies w²(1 + xw) = 1. We compute the smaller of h = S/(1 + u) and q = Su/(1 + u) directly, then subtract from S for the other depth. Every method returns two zeros for dry supply. No low-flow cutoff is used.

The tighter upper bound takes the smaller of S and (S/k)^(2/3) for positive k. On G2 the [counter builds](discharge/iterations.csv) recorded 204.41 million Newton updates, down from 328.67 million. The cube-root calculation cost more than the saved iterations. Starting at S/(1 + previous u) instead took 162.24 million updates. This estimate resets at the start of each strip sweep and uses the last positive supply within the sweep. It can start below the root, so convergence uses the absolute update. Both instrumented builds reproduced their corresponding plain outputs. Their observed x ranges lay between 0.0002388 and 507.

The fixed two-step method starts at the smaller of √S and the cube root of S/k and applies Halley's method to the normalized cubic for √h. It still pays for a cube root in fast flow.

The lookup methods tabulate w by bisection. The binary exponent and leading fraction bits of 1 + x select equally spaced intervals within each factor of two. Linear interpolation gives w. The corrected version uses 16 intervals per doubling followed by a Halley update and a Newton update. The direct version uses 64 intervals per doubling and no corrections. The tables hold 513 and 2,049 doubles respectively. At 1 + x ≥ 2³² both fall back to the original Newton solver. This limit bounds table size and has no hydraulic significance.

### How much can interpolation change the split?

For positive x, w′ = −w²/(2 + 3u) and w″ = w³(10 + 12u)/(2 + 3u)³. The curve is convex, so linear interpolation slightly **overestimates transfer at fixed supply**. A later strip or hour can see less water as a result.

Since w ≤ 1, (1 + x)² w″ / w ≤ (1 + u)²(10 + 12u)/(2 + 3u)³ ≤ 5/4. Also −(1 + x) w′ / w ≤ 1/2. On a direct interval starting at a, the width is at most (1 + a)/64 and the ratio of endpoint w values is at most √(65/64). The linear interpolation error bound (maximum curvature times squared width divided by eight) thus limits relative w error to (5/4)√(65/64)/(8 × 64²), or **0.00385%**. The same relative bound applies to each positive depth in the complementary split in exact arithmetic. This is a local bound. Accumulation needs a history test.

## Water, peaks and sediment

Across both geometries, direct lookup gave the following differences from the bounded control.

- All 92 annual peaks retained their hour. The maximum magnitude change was 0.000487% or less. The largest hourly difference was 0.000001332 m³/s at 00:00 on 25 October 1982 on G2. The largest absolute change in the next 24 hours followed the G2 peak on 24 October 2021, from 7,279.880890 to 7,279.876313 m³.
- The largest daily surface change was on G2 on 18 November 1996, from 63.690812 to 63.690728 mm. The largest annual water difference was 0.0000341 mm or less across surface, lateral, basal, combined export, ET and year-end soil. Full-period G2 surface runoff went from 58,757.288905 to 58,757.289000 mm.
- G2 sediment went from 117,692.187 to 117,692.324 kg. The largest change in a full-period class total across either geometry was under 0.00014%. The corrected lookup kept maximum hourly differences within 2.23 × 10⁻¹⁶ m³/s.

A separate [unforced recession](discharge/decay.csv) began with 1 mm of mobile water on an isolated strip. Eight initial x values from 10⁻⁶ to 10³ each ran for 52,560 ten-minute steps. Transfer decreased monotonically and stayed positive. With direct lookup the sum of absolute hourly differences was at most 0.00215% of initial water. The greatest storage difference was 0.00001074 mm. Cumulative balance error stayed below 7.1 × 10⁻¹³ of initial water.

## Verification and replay

The [scalar check](discharge/scalar.csv) compared each method against bisection for h/S on 811,529 cases, including dry and level strips, sudden supply changes, table boundaries and x from 2⁻⁶⁰ to 2³⁶. Both outputs stayed nonnegative and their sum closed within machine epsilon times S. Direct lookup had a maximum relative discharge-law residual |k h^(3/2) − q| / q of 0.00371% or less. It failed 13 of the 25 existing unit-test inputs at the current eight-epsilon limit. Two Halley updates failed three. Both Newton starts and the corrected lookup passed that limit throughout the sweep. Adopting the direct approximation would require an explicit accuracy decision and regression checks for its error bound, conservation and recession.

All 36 runs passed the five water balances. Repeats of each method and geometry reproduced all ten files and the balance log byte for byte. The control reproduced both earlier bounded output sets. Independent pass decoding checked nonnegative interval volumes and all five sediment classes against daily totals. [Timings](discharge/timings.csv), [first-round totals](discharge/runs.csv), [method comparisons](discharge/comparison.csv), [peak hours and following volumes](discharge/peaks.csv), [annual extrema](discharge/annual.csv), [daily and hourly extrema](discharge/extremes.csv) and [OFE checks](discharge/elements.csv) preserve the measurements.

The control was the [previous binary](bounded.md#measurement-and-verification) from model code at `8fdb895a` with the bounded increment. Only scratch copies of the discharge calculation and its caller changed. Each round ran twelve single-worker processes concurrently on separate physical cores of one Xeon E5-2697 v2 socket, rotating assignments by four cores per round. GNU time measured wall time, user plus system CPU and peak RSS. All runs used the same [frozen inputs](../speed/decks.json) and 16,802-day history. Counter builds ran separately from the timed executables on the second socket.

The local archive `/home/workdir/scratch/blackwood-548-discharge.Ykwj7sZU/discharge548.tar.gz` contains the decks, substitutions, scalar and recession tests, logs and analysis. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` on the study host with project Python, cached Cargo dependencies and CPUs 0–23 available.
