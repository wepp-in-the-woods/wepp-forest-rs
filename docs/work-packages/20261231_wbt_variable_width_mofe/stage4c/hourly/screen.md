# Earlier erosion screening on Blackwood

1 January 2027 · Forest-RS · 1980–2025 · [Work package](../../package.md) · [Previous mass and time measurements](transport.md) · [Erosion interval sensitivity](sediment.md)

**Follow-up.** [Deferred transport was adopted](deferred.md) after replacing the recursive trial and checking all screened transfers. The radius bound remains experimental.

**Dry-outlet screening is in production at `1add7513`.** The next worthwhile change is to defer the transport calculation for clean water at flowing outlets. That experiment remains in scratch. Both retain the hourly erosion clock and the accepted water. Neither spends an annual sediment error allowance.

## What the screen saves

The earlier 83.4% measured the share of **time inside the mapped erosion solve and accounting** spent handling zero sediment. It included computing widths, shear, transport coefficients and downstream boundary data. It did not measure the cost that can be removed. The [sample profile](sediment.md#how-much-time-goes-to-sediment) attributed about 24% of the whole mapped run to erosion and sediment, including work outside that timer.

The [production screen](../../../../../src/continuous/erosion/timed/distributed.rs) applies to clean inflow with no direct water leaving a distributed element. It checks every slope segment using the current rill hydraulics and a validated profile from earlier in the day. A fully absorbed flow can still erode the interior and redeposit all the sediment. If the screen cannot establish below-critical shear throughout the reach, the full solve runs. The full-reach assumption belongs to the distributed sweep. The separate solver for partial reaches is unchanged.

A regression compares the unscreened Wave-1 calculation on a profile with an interior shear maximum against the decision to skip. One case detaches and redeposits sediment even though both segment ends are below critical. Another produces no sediment. The test also checks critical shear on a uniform profile just below, at and above the inlet value. The workspace tests passed with 773 tests and six ignored. Formatting passed.

## Flowing outlets

Even a clean donor can change erosion on the next element through boundary shear and transport capacity. The experiment first computes the receiving shear profile after the inter-element continuity adjustment. It keeps the full calculation for incoming sediment, possible interrill supply, uncertain crossings, partial support, contours, subnormal rates and the first active solve of the day. It only specializes connected distributed flow.

For a proven zero solution, retain the outgoing slope, shear coefficients and composition. If the transport coefficients follow directly from the water profile, pass those through. Otherwise the **eager** version computes the transport coefficients immediately. The **deferred** version saves the operands needed to reproduce them when another element needs the full solution. A downstream request may evaluate multiple deferred boundaries.

The diagnostic build repeated the original solve at every screened interval. It checked zero loads at every station, gross detachment, deposition, interrill contribution and export. For flowing outlets it forced evaluation of deferred transport and compared the slope, shear and transport coefficients and class fractions against the original boundary. The extra calculations and counters were absent from timed runs.

| Geometry | Dry screened / dry zeros | Flowing screened / flowing zeros | Share of all zeros screened | Deferred boundaries | Downstream requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mapped | 1,428,076 / 1,580,951 | 1,842,782 / 1,918,791 | 93.46% | 1,116,693 | 40,051 |
| Rectangular | 981,012 / 1,077,116 | 741,640 / 770,076 | 93.26% | 354,472 | 2,905 |

These are counts of solves. The [per-profile checks](screen/checks.csv) show why deferral helps. On mapped 548, only 137 downstream requests followed 137,541 deferred boundaries. Mapped 549 accounted for 28,221 of the 40,051 requests and is a useful test of consecutive deferred boundaries. Request counts alone cannot tell us how many individual expressions were evaluated.

## Whole-run cost

Each pair compares two release builds on 547, 548, 549, 350 and 581 in both geometries. Ten single-worker processes per build ran on separate physical cores of a dual Xeon E5-2697 v2 host. The builds swapped sockets for the second round. For each geometry, CPU (user plus system) and elapsed seconds are sums over the five histories averaged across rounds. Elapsed sums describe individual job costs. Peak RSS is the largest single process in MiB. Some builds and tests ran concurrently on spare cores. Repeat small differences before relying on them.

| Pair | Build | Mapped CPU s | Elapsed s | RSS MiB | Rectangular CPU s | Elapsed s | RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | Baseline `08d80fcc` | 163.15 | 164.35 | 100.7 | 91.78 | 91.96 | 79.8 |
| 0 | Dry `1add7513` | 154.79 | 155.77 | 100.5 | 85.45 | 85.68 | 79.7 |
| 1 | Dry | 155.23 | 155.31 | 100.5 | 86.42 | 86.66 | 80.0 |
| 1 | Dry + deferred | 147.00 | 147.17 | 100.4 | 82.41 | 82.45 | 79.3 |
| 2 | Dry | 155.99 | 156.27 | 100.5 | 86.61 | 86.73 | 79.7 |
| 2 | Dry + eager | 150.21 | 150.44 | 99.7 | 84.40 | 84.51 | 79.8 |
| 3 | Dry + deferred | 147.36 | 148.03 | 100.4 | 83.02 | 84.21 | 79.3 |
| 3 | Dry + deferred + radius bound | 144.67 | 145.25 | 99.2 | 82.14 | 82.98 | 79.1 |

[Individual runs](screen/timing.csv) · [Pair totals](screen/totals.csv). The raw labels `adopt`, `lazy` and `bound` denote the baseline, deferred trial and radius trial respectively.

Dry screening saved 5.1% of mapped CPU and 6.9% on rectangles. Against dry screening, deferring transport saved 5.3% and 4.6%. Computing it immediately saved 3.7% and 2.6% in its own pair. The mapped to rectangular CPU ratio with deferred transport was still 1.78, above the 1.10 goal. Both geometries benefit.

Across 160 timed histories and ten diagnostic histories, all ten output files per history matched the corresponding first-round baseline byte for byte. Logs also matched after stripping diagnostic markers. This includes the existing results for 549. Matching them does not resolve the 2012 class allocation question.

## A cheaper dry test

The last trial also bounded dry shear before iterating on rill depth. For unit discharge per rill width `q/w`, slope `S`, friction `f` and `C = sqrt(8g/f)`, the depth iteration in `third_party/openwepp/erosion/erosion_operands.rs` gives

```
D = (q / (C sqrt(S)))^(2/3) (w + 2 Dprev)^(1/3) / w
R = D w / (w + 2 D)
R <= (q / (C sqrt(S) w))^(2/3) (1 + epsilon)^(1/3)
```

The last line uses the final relative depth tolerance `epsilon = 5e-6` and positive width. The maximum normalized segment endpoint slope, floored at one, bounds the dry profile factor since the discharge fraction only decreases downstream. Combining that factor with the radius bound gives a daily discharge per width below which shear stays subcritical. The trial used the current Gilley width and fell back to the dry screen above the limit.

This saved another 1.8% mapped and 1.1% rectangular CPU in pair 3. Only the reported outputs and logs were checked for this variant. Before adoption, check the bound against the original calculation at every skip, allow for rounding near equality and show that skipping depth iteration cannot mask a convergence failure.

## Reproduction and next step

The local archive `/home/workdir/scratch/blackwood-early.teasVJ9M/early.tar.gz` contains the 70 frozen input files and their hashes, scratch substitutions, runner, verification scripts and measurements. Extract into an empty directory and run `bash reproduce.sh /home/workdir/wepp-forest-rs` there with the project Python environment, cached Cargo dependencies and cores 0–23 available (10, 11, 22 and 23 for diagnostics). The script builds both revisions and the experimental variants, runs the matched histories, compares outputs and checks the diagnostic counts.

Review deferred transport first. Replace the prototype's recursive chain of shared allocations with an iterative representation of pending boundaries. Preserve the downstream fields that the full solve consumes, test long chains and compare internal transfers and all five classes again. Keep the radius bound separate. No mass cutoff, watershed replay or change to the H roadmap is part of this study.
