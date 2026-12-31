# Numerical limits on Cedar 741 and 822

30 December 2026 · [R12 results](README.md) · [Reproduction](methods.md) · [Captured operands](cedar741.txt) · [Numerical check](contact.py)

## Reproducer on hill 741

The R11 release candidate at `0d130a8b` rejected both the actual soil build C and the bedrock-only comparison E. Start the complete hill on 1 January 1980. The first failure was on OFE 4 on 1 February 1983, day 32, minutes 20–25. In C the five-minute runoff depth was 2.908046571054718 × 10⁻⁷ m. Unit-width inflow was 0.00031263390576834557 m²/s with 0.4817361737827508 kg of sediment. ENRICH rejected a normalized routed load of 0.08146357970296743 against 0.08029436147616519 in particle supply. The failure occurred within the hill before publication. No failed pass entered the network.

The [regression](../../../../src/continuous/erosion.rs) embeds the C inputs in `cedar_741_retry_keeps_deposition_within_inflow`. Its companion negative test removes the incoming particle fractions and requires the final attempt to reject the missing supply.

## Why refinement works

Deposition ended at normalized distance 0.13777807611234957. The load equaled local transport capacity. With no interrill input and rising capacity T, the detachment equation is

```text
dG/dx = D(1 − G/T)
d(T − G)/dx = T′ − (D/T)(T − G)
```

At equality the derivative of the gap is positive, so the exact solution stays below capacity while T increases. The first RK4 advance toward 0.14 spans about 19.06 local relaxation lengths T/D. It creates a spurious return to deposition at 0.1381020665566885. The independent midpoint calculation freezes the coefficients on each subinterval and advances by the exponential solution. Every step is a convex combination of the incoming load and midpoint capacity.

| Position | Capacity | 4,096 subintervals | 65,536 | 1,048,576 |
| ---: | ---: | ---: | ---: | ---: |
| 0.13810206656 | 0.08029436148 | 0.080291373536 | 0.080291373536 | 0.080291373536 |
| 0.14 | 0.08034575489 | 0.080342676142 | 0.080342676148 | 0.080342676148 |
| 0.209 | 0.08153022364 | 0.081529571758 | 0.081529573952 | 0.081529573960 |

The correction in [distributed continuity](../../../../third_party/openwepp/erosion/erosion_continuity.rs) at `1f2f279f` treats an infeasible particle balance as a failed numerical trial. It discards all tentative state and uses the same bounded sequence already used for rate-integral failures. The class supply, error bounds, equations and maximum grid stay fixed. A failure at the final level still stops publication. No timestep, input or sediment parameter was fitted to this event.

## Second limit on hill 822

[Replay the R11 parent](parent822.py) on OFE 2 on 31 December 1995, minutes 0–5. The R11 binary encountered an infeasible particle request in both [C](cedar822.txt) and [E](cedar822e.txt). There was no incoming sediment. In C, unit-width water inflow was 0.0003965091498133274 m²/s and local runoff depth was 1.055246609252925 × 10⁻⁶ m. The first correction cleared that failure but still stopped in the independent rate integral at the maximum resolution. The diagnostic sums absolute differences between local load changes and integrated rates, relative to total variation in eligible intervals. This test is separate from exact mass closure.

| C sediment intervals | Relative rate residual | Unit-width export (kg/m) |
| ---: | ---: | ---: |
| 6,400 | 0.481% | 2.2386031116 × 10⁻¹¹ |
| 12,800 | 3.316% | Rejected |
| 25,600 | 1.768% | Rejected |
| 51,200 | 0.000191% | 2.2386031116 × 10⁻¹¹ |
| 409,600 | 0.000000210% | 2.2386031116 × 10⁻¹¹ |

An isolated passing grid at 6,400 would miss subsequent failures. Revision `5c7f9717` retains the existing four-halving sweep. It opens a third sweep only if the second still ends in failure. It preserves every prior successful return path. Among consecutive successful trials through the sweep endpoint the coarsest is retained. The original 0.5% limit and particle rejection both remain active. The 409,600-interval ceiling limits work on pathological inputs. This is spatial quadrature within a single affected sediment interval. It changes neither surface routing nor soil resolution.

[All 42 trials](results/refinement.csv) include an additional halving beyond that ceiling for independent sensitivity. The final five accepted exports agree at printed precision in C and E. Gross detachment in C changes by 1.50 × 10⁻¹² kg from 51,200 to 819,200 intervals. Water and sediment both match the archived native 822 pass at printed precision on all days. Native surface export is 237,829.182 m³ over the history and 165.92 m³ on the affected day, with zero sediment. R11 and the final correction also produced identical full passes on the 822 comparison with the historical erosion inputs (F).

## Checks and limits

All four corrected decks finished all 8,766 days. Six other paired, full-length wet histories on 149, 580 and 720 had byte-identical outputs across executable versions. On the same host and with one thread per hill, summed individual wall times were 1,313.52 and 1,442.08 s, CPU times were 1,241.67 and 1,237.10 s and peak RSS was 80.46 and 80.36 MiB respectively. Other runs shared the host. These [pilot measurements](results/pilot.csv) exclude the two parent failures. They do not establish a release speed comparison. Cargo workspace tests passed with 762 successes and six ignored.

[Native comparison](results/native.csv) uses wepp_260430_hill with the original archived 7778 deck and the same climate. The native full run finished. The native archive and fresh native pass agree in sediment at file precision. Surface water differed on 11 days, first on 20 March 1983 (17.831 versus 17.830 m³) and by at most 0.010 m³ on 16 November 1983 (593.58 versus 593.59 m³). The totals were 1,138,001.03556 and 1,138,001.05766 m³. On 1 February the native deck exported 34.561 m³ and zero sediment. C exported neither at the toe. Intermediate transport can happen even on a day without terminal export.

Native Forest cannot run this fractional D6 deck. The native comparison checks history and reference precision. The analytical sign, independent integration, particle balance and preserved rejection of missing supply are the evidence for the Rust correction.
