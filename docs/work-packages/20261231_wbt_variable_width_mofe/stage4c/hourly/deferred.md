# Deferring transport on clean flowing intervals

1 January 2027 · Blackwood · 1980–2025 · [Work package](../../package.md) · [Dry screen and earlier trials](screen.md) · [Where the time went before screening](transport.md)

**Adopted at `af3cfcf9`.** Deferring transport saved 5.6% of mapped CPU and 5.0% on the rectangular controls, relative to the dry screen at `1add7513`. Every profile ran faster. The same hourly water, station loads and five sediment classes were retained. This change uses no mass cutoff or annual error allowance.

## How the screen works

A clean packet can change the next element's shear profile even when it carries no sediment. The [distributed sweep](../../../../../src/continuous/erosion/timed/distributed.rs) computes the receiving shear after applying the donor boundary condition. It checks every slope segment using [the same PARAM and XCRIT calculations as the full solve](../../../../../third_party/openwepp/erosion/erosion_continuity.rs). Inflow and outflow are both positive when the upstream transport correction applies. The inlet capacity is nonnegative and the two discharge factors in the inlet rate have matching signs. With zero inflow the screen checks the initial capacity gradient instead.

The screen needs clean inflow, no interrill supply, full flow support and below-critical shear throughout. The first active solve on an element each day still establishes its inputs. Contours, unconnected hydrographs, partial support, subnormal rates and uncertain classifications retain the full path. Every accepted interval still transfers water on its original clock.

For a zero solution the next element needs slopes, shear coefficients and class fractions immediately. It may need transport capacity later. The ledger moves an ordered list of the remaining calculations with the packet, sharing particle properties within an element-day. A full solve with direct water entering and leaving evaluates the list in flow order. A dry receiver can consume incoming material without computing the donor's transport coefficients. Clean return alone has no donor profile.

A regression checks the critical threshold and a receiver where upstream shear reverses the decision to skip. Another compares a chain of 1,024 deferred boundaries with successive full distributed solutions, including changes to the end shear.

## Release replays

Two builds each ran ten single-threaded histories on separate physical cores of a dual Xeon E5-2697 v2 host and swapped sockets for the second round. Inputs, requested reports and the 16,802-day sequence were fixed. Some compilation and checks used the remaining four cores. Values below are mean CPU seconds per history. The [raw timings](deferred/timing.csv) also retain core, elapsed time and maximum resident memory.

| Hill | Mapped dry | Mapped deferred | Rectangle dry | Rectangle deferred |
| --- | ---: | ---: | ---: | ---: |
| 547 | 31.925 | 29.560 | 23.295 | 21.300 |
| 548 | 26.545 | 25.290 | 10.735 | 10.450 |
| 549 | 32.575 | 30.760 | 22.720 | 21.655 |
| 350 | 39.465 | 37.475 | 16.515 | 15.960 |
| 581 | 25.125 | 23.810 | 13.095 | 12.680 |
| **Total** | **155.635** | **146.895** | **86.360** | **82.045** |

Mapped elapsed seconds summed across hills fell from 156.13 to 147.43 and peak RSS per process from 100.5 to 99.4 MiB. The corresponding rectangular values were 86.45 to 82.15 seconds and 80.0 to 79.5 MiB. The CPU ratio fell from 1.80 to 1.79. The paired goal is 1.10.

## Internal checks

A separate release build ran the full solve alongside every successful flowing screen. It forced the entire pending list and compared outlet slope, shear and transport polynomials and all five fractions to the full result. All stations carried zero sediment. Detachment, deposition, interrill contribution and export were zero on every screened interval. [Counts by profile](deferred/checks.csv) separate downstream requests from the number of calculations they would execute. The diagnostic comparisons themselves are excluded from these counts.

| Geometry | Flowing screens | Deferred | Requests | Calculations required | Longest list |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mapped | 1,842,782 | 1,116,628 | 40,051 | 127,021 | 9 |
| Rectangle | 741,640 | 354,472 | 2,905 | 4,736 | 6 |

The mapped sweep needed only 11.4% of the deferred calculations. On 548 it needed 248 out of 137,541. On 549 it needed 92,039 out of 208,871. The production implementation also recognizes the zero-capacity branch of PARAM immediately. This removed 65 pending boundaries from the earlier mapped prototype count.

## Remaining cost

**Follow-up.** The [mean-slope shear study](shear.md) checks the hourly width update and dry-outlet screen against the original two-slope calculation.

Linux perf sampled one additional release replay per profile at 499 Hz on the user CPU clock with DWARF call stacks. Estimates multiply each sample fraction by that hill's uninstrumented CPU time from round 2 in the timing file. Inlining limits attribution. The totals for that single round were 147.57 and 82.07 seconds. [Whole-run categories and first erosion frame](deferred/categories.csv) · [Sediment groups](deferred/profile.csv) · [Shear callers](deferred/shears.csv)

| CPU seconds | Mapped | Rectangle |
| --- | ---: | ---: |
| D6 and soil | 36.88 | 22.72 |
| Erosion and sediment | 23.75 | 10.50 |
| Weather, snow and frost | 20.89 | 13.98 |
| Kinematic routing | 19.02 | 7.30 |
| Strip intake and retention | 14.50 | 7.36 |
| Output and compression | 14.09 | 9.80 |
| Other and unresolved | 18.45 | 10.40 |

The mapped erosion group fell from [39.33 seconds before both screens](sediment.md#how-much-time-goes-to-sediment) to about 23.75 seconds, or 16.1% of the current run. Transport capacity fell from 8.52 to 1.49 seconds. Continuity and station totals together still take 6.15 seconds. Mapped 549 accounts for 2.77 of those seconds.

The largest named erosion routine is now SHEARS at 5.56 mapped seconds. About 2.90 seconds appear under hourly routing, 2.35 under the distributed sweep and 0.31 under the full solve. These estimates are included in the erosion group above. The hourly width update also computes a peak shear and discards the toe shear. Check whether the mean-slope calculation alone can supply the same width and peak before changing any positive-load physics.

## Independent dry-depth trial

The experimental [radius bound](screen.md#a-cheaper-dry-test) used the original friction arithmetic, guarded the segment maximum against cancellation and reserved an additional depth tolerance below the limit. It required positive normal single-precision range for the discharge, grown width, friction and positive slopes. Outside this range it retained the original calculation. The mean slope must be positive. The original floor handles a nonpositive end slope.

The depth update is a contraction in log depth. For fixed width w and positive factor u, the derivative of log of the updated depth with respect to log depth is `2D / (3(w + 2D))`, below one third. The restricted input range keeps the binary64 iterates away from overflow and underflow. An independent [numerical probe](deferred/probe.log) called the original rill hydraulics on 1,091,560 pairs of mean and end slopes with varying widths, flows, friction and thresholds. All converged. The 526,016 accepted cases included 35,768 immediately below the discharge limit. The largest bounded shear divided by its critical value was 0.99999334 or less.

The diagnostic replay called the original depth iteration and dry shear test on every proposed skip. All 1,427,846 mapped and 980,478 rectangular skips passed. This check covers the tested histories and the numerical probe covers the depth calculation. An arbitrary slope profile can still exercise different branches in the legacy classifier.

The [second timing pair](deferred/totals.csv) saved 0.9% mapped and 1.7% rectangular CPU. Mapped CPU fell from 145.02 to 143.69 seconds and elapsed time from 145.08 to 143.80 seconds. Maximum RSS was 99.4 MiB for both. Rectangular CPU fell from 82.48 to 81.11 seconds and elapsed time from 82.59 to 81.18 seconds, with 79.5 MiB peak RSS for both. This small gain favors the rectangle and is sensitive to timing variation. Keep the bound experimental. Before adoption, check flat and nearly flat segments against XCRIT's uniform-slope crossing rule and repeat the timings.

## Verification and reproduction

All ten files and model logs in each of 80 timed, ten diagnostic and ten sampled histories matched the corresponding dry reference byte for byte after removing observer and perf messages. Reports include the five-class recharge series, event detachment and deposition, element delivery, and pass files. Matching the historical reference leaves the separate 2012 class allocation question on 549 open. The workspace suite passed 775 tests with six ignored. Formatting passed.

The local archive `/home/workdir/scratch/blackwood-defer.2s60fQND/deferred.tar.gz` contains 70 frozen input files with hashes, release commands, the scratch depth and diagnostic substitutions, numerical probe, checks and profile analysis. Extract it in an empty directory and run `bash reproduce.sh /home/workdir/wepp-forest-rs` with the project Python environment, cached Cargo dependencies, Linux perf and cores 0–23 available. Pair 1 uses rounds 2–3 and pair 2 uses rounds 4–5. The diagnostic is round 6. Reproduction excludes preliminary development builds. The H roadmap and watershed replays remain on hold.
