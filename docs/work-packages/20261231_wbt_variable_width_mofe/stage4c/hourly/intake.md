# How much precision does ponded infiltration need?

1 January 2027 · Blackwood 548, 1980–2025 · [Profile](profile548.md) · [Hourly model](../hourly.md) · [Work package](../../package.md) · [Follow-up on conductivity scaling](ks.md)

**Test the bounded Green–Ampt increment on the remaining four hill pairs before adopting it.** The corrected hourly model spent most of its infiltration time recovering a small increment from a much larger cumulative depth. A direct increment with a correction near onset cut mapped CPU by 57% while preserving annual peak hours, flood recession and sediment totals to practical precision on 548. This was a scratch comparison. The production algorithm and hydraulic clock are unchanged.

## What drives the cost

The [strip calculation](../../../../../src/event/ponding.rs) spends water on infiltration, depression storage and mobile flow. The [inversion](../../../../../src/infiltration.rs) reconstructs cumulative infiltration F since the last reset. F is history, distinct from the water on the surface and the water still in the soil. A large F can persist through sustained runon. Calling the function `ponded_depth` makes that distinction easy to miss.

Let s be effective suction and g be effective conductivity times the remaining ponded seconds. The model needs the increment d in metres satisfying

    d − s ln(1 + d / (F + s)) = g.

For a fresh front with F near zero, suction can greatly increase intake above g. For F much larger than s the initial capacity approaches the conductivity. In that regime the next increment can be a small fraction of F. The current code instead brackets F + d from zero, bisects to a relative interval of 10⁻¹², and subtracts F. This protects small increments but makes even an established front expensive.

For diagnosis, split at F = s, where the initial Green–Ampt capacity is twice the conductivity. This split introduces no runtime threshold. On the original mapped trajectory 95.3% of actual solves had F ≥ s. Among those with neither supply nor soil room limiting entry, the median increment was 1.0032 times g. Below that split the median was 2.42 times g. The dynamics differ enough to justify extra work near onset. The data do not justify treating every wet strip as saturated.

The [bounded increment](../speed/methods.md) first checks the available water and soil room. An algebraic estimate gives a lower bound for d. If that estimate takes all the available water or fills the soil, the limit determines entry. Otherwise a relative error bound of 10⁻⁴ on the **increment** decides whether to accept the estimate or apply Newton corrections. The original solver remains a fallback. This criterion controls infiltration and leaves the hydraulic discharge equation and its six steps per hour unchanged.

On the 21.41 million solves in the three busiest elements (G2 OFEs 2–4), the median F was 13.781 mm and median additional intake was 0.0816 mm per ten-minute step. Mobile water, including the strip's incoming flux, was present on 21,405,605 of 21,406,083 calls. None had stored depression water at entry. The high call count reflects sustained moving water. It does not by itself establish surface ponding depth or a failure of the kinematic wave.

Across all G2 calls, the bounded rule would accept 21.85 million midpoint estimates directly and resolve 2.45 million at a water or soil limit. Just 1.27 million (4.98%) needed correction. The fraction needing correction rose from 2.6% for F ≥ s to 53.8% for F < s. The split is descriptive. The implementation uses the error bound at every step.

## Two cases that distinguish the choices

- **Established front, rectangle OFE 2, 15 June 2023 at 18:00.** Cumulative infiltration was 18.316 m. The independent step solution was 4.47166 mm. Relaxing bisection to 10⁻⁴ of the cumulative value gave 5.03060 mm, a 12.5% local error. The bounded increment gave 4.47166 mm. This cumulative value records the infiltration history.
- **Fresh front, G2 OFE 9, 13 October 2009 at 18:40.** The strip received 64.880 mm of available water with 81.355 mm of soil room. The independent calculation admitted 64.836 mm. Midpoint alone admitted 59.831 mm. The bound triggered a correction to 64.836 mm. This local difference of 5.005 mm affects water left for retention and movement. It is much larger than the difference at the hillslope outlet.

## Full-history tests

All values in a pair are **G2 / rectangle**. Timings are for complete 1980–2025 histories of hill 548. The last two columns give the largest absolute difference across both profiles, relative to the corrected release.

| Method | Wall s | CPU s | RSS MiB | Annual water mm | Daily surface mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Release bisection, 10⁻¹² | 86.54 / 20.14 | 86.49 / 20.13 | 87.32 / 69.59 | — | — |
| Newton, 10⁻¹² correction | 41.08 / 13.92 | 41.04 / 13.88 | 87.37 / 68.83 | <10⁻¹¹ | 0 |
| Bisection, 10⁻⁴ | 55.87 / 15.88 | 55.83 / 15.85 | 87.54 / 69.29 | 0.0460 | 0.10654 |
| Midpoint alone | 35.86 / 13.42 | 35.82 / 13.38 | 86.88 / 69.21 | 0.00742 | 0.01670 |
| Bounded increment | 37.06 / 13.46 | 37.02 / 13.42 | 87.41 / 69.16 | 0.000066 | 0.000478 |

Newton and bisection use different stopping tests on the cumulative value. Holding nominal precision high while changing the algorithm saved 45.45 G2 CPU s. The bounded calculation saved 49.47 s. It cost 1.20 s more than midpoint alone on G2 in this single comparison.

The bounded calculation kept all 92 annual peak hours. Maximum annual peak magnitude change was 0.000452%. Maximum absolute hourly discharge change was 0.00000391 m³/s. The 24 hours after each reference annual peak changed by at most 0.0112 m³. Across May and June the sum of absolute hourly changes divided by total reference volume stayed under 0.000011%. Total exported sediment differed by at most 0.000123% and every full-period class total by less than 0.00018%. Annual water checks include surface, lateral and basal exports, their sum, ET and closing soil water.

The bounded run used 2.76 times rectangular CPU, still above 1.50. If rectangle cost stays fixed, reaching that target requires another 16.89 G2 CPU s. Profile the new cost distribution before adjusting geometry or hydraulics.

## Checks and reproduction

The [runs](intake/runs.csv) use the [frozen inputs](../speed/decks.json), identical initialization, all 16,802 days, one thread per process and the same HBP and Parquet outputs. The benchmark used the production executable from the [five-hill study](five.md). Rust code at `8fdb895a` matches that build. The [experimental substitutions](../speed/candidate.py) ran in separate release builds. The two bisection arms differ in relative bracket tolerance. The tight Newton arm starts from an upper estimate of the cumulative depth. The two increment arms change only the timed strip update. Each timing is a single observation. Ten processes ran concurrently pinned to distinct physical cores on a Xeon E5-2697 v2 host. GNU time measured wall, user plus system seconds and peak resident memory. Other work on the host can affect elapsed time.

Every run passed five water balance checks. Absolute cumulative hill drift stayed below 2.6 × 10⁻⁹ m³. Independent pass decoding verified nonnegative interval volumes and classes, daily water and all five class totals against the recharge records. See the [annual extrema](intake/annual.csv), [daily and hourly extrema](intake/extremes.csv), [OFE checks](intake/elements.csv) and [annual peaks and following day](intake/peaks.csv). These checks quantify numerical sensitivity on one hill. They cannot validate infiltration against observations.

A separate recording build saved inputs for actual inversions on the reference trajectories after reuse of adjacent solutions. Its outputs matched the production files byte for byte and its per-OFE call counts matched the [previous profile](profile548/elements.csv). The first trace shared an OFE label across suspended tasks. The corrected trace carries the label in each task. All numerical inputs, solutions and interval indices matched the first trace exactly. Only the corrected labels are used here.

The [step distributions](intake/regimes.csv) and [regime split](intake/stages.csv) replay individual calls with frozen inputs. These are call-weighted statistics. They exclude skipped solves and reuse, and cannot be summed as a water balance. The correction percentages estimate how often the guard would fire on the reference calls. Actual candidate timing includes its own state evolution and reuse policy. [Extreme inputs](intake/examples.csv) give metres, calendar year, Julian day, one-based OFE and zero-based ten-minute slot. The steps may have different available water on the full candidate trajectory. The [independent check](intake/independent.csv) used 65-digit decimal logarithms and 135 bisections on the available increment for 256 equally spaced records per profile plus selected extremes. Maximum relative error for the bounded result across 520 cases was below 0.000095.

The scratch archive `/home/workdir/scratch/blackwood-548-intake.nLkHzZds/intake548.tar.gz` contains decks, scripts, logs and tables. From a fresh extraction run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies and CPUs 0–9 and 12–13 available. It regenerates the large binary traces locally.
