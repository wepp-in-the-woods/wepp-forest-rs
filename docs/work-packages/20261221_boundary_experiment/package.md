# Controlled boundary experiment

Started 21 December 2026 on feature/distributed-hillslope-hydrology
at c8e6db9d3a1898d9459396870d9cfc0a11b5d473. Follow the
[2A.3 handoff](../20261221_spatial_convergence/decision.md#next-discriminating-experiment).
Use the same W06 f64 pin, A05 inputs and physical budgets. Manual scratch
experiment only. Keep production, mesh selection, 2A.4 and A06 on hold.

**Complete locally. [Selection held](decision.md).** See the
[manual replay and evidence definitions](methods.md).

## Protocol

1. Replay 1641 profile and 1617 fixed from day one. Capture each receiver
   just before the recorded peak arrival and reproduce its first step.
   Check reports against uninstrumented runs. No antecedent recomputation
   on the comparison meshes.
2. Give both volumes the same dry, impermeable receiving reach. Repeat
   with each real opening, room, cover, rain and friction. Duplicate
   piecewise constant opening depths and split suspended masses by area
   on each receiver doubling. Hold the sampled slope field and rill
   widths fixed. Isolate one arrival, keeping simultaneous background.
   Measure the background separately. Exclude subsequent upstream inputs.
3. Compare instantaneous admission to prescribed rectangular inflows over
   the direct packet's measured release interval and half and twice that
   interval. The return has no measured duration. All finite return
   treatments are laboratory inputs. Separately route a known inventory
   from a uniformly wet impermeable donor with zero head inflow. Cross
   donor and receiver doubling at fixed clock, then halve the clock.
   Compare donor recession with the analytical kinematic wave.
4. Preserve earliest contact. Credit finite inputs at right endpoints.
   Account for water and five mineral classes by source through transit,
   deposition, receiver storage and toe export, including a midnight
   crossing. Check budgets to 10⁻⁷ relative on nonzero physical scales
   and require exact zero on empty paths. Keep loads in flight at cutoff.
5. Compare the first minute on all grids. Test dry pulse depth proportional
   to N and Q proportional to N^(3/2). Check first-strip peaks, duration
   above local critical shear, exposed wetted area integrated over time,
   rill and interrill detachment, class deposition and export. Report
   exact switches, successive differences and reversals. Shrinking gaps
   support a trend only. No empirical materiality threshold or field
   timing is available. A threshold reversal or unsupported return
   timing precludes freezing a mesh.

## First pass and extension

Captured both peak steps from day one. The 1641 packet carries 0.658902 kg,
so the common dry geometry also gets a clear-water twin. The 1617 return
coincides with 0.000210977 m³ of direct flow. Keep the latter in every
1617 comparison including the background. The two uninstrumented product
comparisons and all 362 first-pass budgets passed. The longest three
rectangles (D/2, D and 2D) all gave zero rill detachment. D is the observed
29.30675417834724 s direct release interval. Zero detachment alone cannot
show convergence of positive erosion. Dry toe passage is incomplete at 60 s.

Extend the same halving sequence by D/4, D/8 and D/16. Cross a second
uniform donor at D/8 with the original receiver and clock levels. Follow
the loaded dry pulse, D and D/8 to ten minutes, including remaining stocks.
Exercise midnight on D/8. Split every trial at the same added endpoints.
Rerun the original cases on that clock. Retain the full extended matrix
as the decision evidence. These are sensitivity controls only.

## Verification and handoff

Scaffold 48e2d7c9, first pass 62571586 and extended experiment d7dc6285.
The A05 manifest matched. A fresh archive and the development build
produced the same six result files byte for byte. In each run both
day-one histories completed and observer products matched clean reports,
including the 1617 quality budget. The fresh archive binaries had SHA-256
digests as follows.

| Build | Digest | 1641 peak KiB | 1617 peak KiB |
| --- | --- | ---: | ---: |
| Mesh control | `165ee679c36ab3fe6a5b1dcd08845e202e1e8f65ea659755c17d6ee9a93ff6ec` | 33,868 | 81,728 |
| Observer | `a2ca06f5ec7cbcda944192bab19826b8a77e07deea493a81ce0773207bf39030` | 34,680 | 80,496 |

666 controlled trials, 859 source rows and 1,070 matched differences.
Maximum relative residuals were 7.31e−15 on transfers, 8.82e−14 on
receiver water and 5.56e−14 by source and class. Both midnight controls
matched continuous totals. The loaded case had 0.330089 kg in transit,
retained source (1, 1328) and generated its local sediment on day 1329.
Scratch corruption checks caught a receiver imbalance, missing midnight
receipt, changed class export, relabelled source day and missing trial.
Ruff checks, formatting and rustfmt passed. The following command passed
all 30 focused tests including analytical refinement.

```sh
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests --include-ignored --test-threads=1
```

[Next decision](decision.md#next-decision) depends on independent
integrated exposure and return timing. No production changes, performance
qualification, A06 replay or rollout.
