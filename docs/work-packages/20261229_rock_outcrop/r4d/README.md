# R4d · The cost of representing rock outcrop at Cedar Creek

29 December 2026 · [Interactive performance report](performance.html) · [Methods and replay](methods.md) · [Cedar flood results](../r4/cedar.html) · [Campaign](../package.md)

## Decision for review

**Retain the compact reader as the memory candidate.** It cuts D0 peak process memory by 51.5% on identical input. The complete D0 route with this reader takes 4.51% longer than the frozen A reference. That meets the 5% median ceiling with little margin and misses the 2% target. Two of the five pairs exceeded 5%.

The single measured hill pair took 13.62% longer for D0, above the 5% screening limit. Hold adoption. The 155 five-OFE hills account for 74.6% of the net increase in CPU time.

The [R4 flood analysis](../r4/README.md) found that D0 recovered 11.1% of the missing autumn volume. Here A keeps historical soil assignments. D0 includes spatially reassigned soils, a mineral proxy where needed and fractional intact rock under the existing vegetation. The difference measures the cost of the combined scenario. The case for correcting a geological misclassification remains separate from the case for simulating exposed fractions everywhere.

## Hill generation

At operator request we stopped after the first measured pair. The warm-up pair is available in the [raw batch table](results/hills.csv) and excluded from the score. Each release batch used 22 workers and generated 864 fresh passes for 1980–2003. The reader never runs during this stage.

| Batch | Wall s | CPU s | Largest worker MiB | Pass GB |
| --- | ---: | ---: | ---: | ---: |
| A | 976.72 | 21,399.11 | 49.18 | 3.265 |
| D0 | 1,109.73 | 24,308.81 | 56.13 | 3.889 |
| Change | +13.62% | +13.60% | +14.14% | +19.12% |

The 223 hills with identical passes used 1,804.05 CPU seconds in A and 1,802.05 in D0. On the other 641 hills, CPU rose from 19,595.06 to 22,506.76 seconds. The 481 single-OFE hills added 62.58 seconds in total, compared with 2,170.74 on the 155 five-OFE hills. Length, exposure and wetness also vary across these groups.

Wet hill 790 ran faster in D0 (129.10 versus 133.29 s elapsed) despite 2,325 more surface events. On hill 720, CPU rose from 91.87 to 156.69 s despite 257 fewer events. Event counts alone cannot predict cost. If more speed work is authorized, compare the surface and sediment operations on these two five-OFE hills before changing the model.

[Individual hills](results/per_hill.csv) · [All measured and warm-up commands with output hashes](results/workers.csv.gz)

The [R4a profile](../r4a/README.md#the-cost-of-transfer) helps interpret the remaining work. Across 15 selected D0 hills, return-only sediment sweeps took 0.61 s. Mixed sweeps took 334.62 s, including 232.42 s on days that ultimately exported zero sediment. Compression took 4.15 s. A change in timing category can move work from an ordinary sweep to a mixed sweep. These numbers do not attribute the whole basin increase to a single routine. Skipping mixed sweeps based on eventual export would discard physical exchanges.

## Watershed routing

The table gives separate medians over five measured runs per combination. D1 is a single verification run per build. Each command used ten threads, annual reads and a 4,096 MiB pass budget. All runs used warm local storage. NFS performance remains unmeasured.

| History and reader | Wall s | CPU s | Peak RSS MiB | Pass GB | Output MB |
| --- | ---: | ---: | ---: | ---: | ---: |
| A frozen GW8 | 203.29 | 1,566.83 | 816.9 | 3.265 | 669.63 |
| A original | 202.97 | 1,566.66 | 814.7 | 3.265 | 669.63 |
| A compact | 203.13 | 1,564.53 | 525.4 | 3.265 | 669.63 |
| D0 original | 216.10 | 1,670.60 | 1,358.6 | 3.889 | 680.42 |
| D0 compact | 212.66 | 1,662.23 | 653.2 | 3.889 | 680.42 |
| D1 original | 219.98 | 1,713.44 | 1,386.6 | 3.964 | 685.31 |
| D1 compact | 218.30 | 1,693.94 | 667.2 | 3.964 | 685.31 |

The score takes the median **after** dividing paired observations. Each pair used adjacent commands with order reversed between blocks. A ratio below one means lower cost.

| Wall time comparison | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Pair 5 | Median | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D0 compact / A frozen | 1.0438 | 1.0426 | 1.0537 | 1.0451 | 1.0526 | 1.0451 | 1.0537 |
| D0 compact / D0 original | 0.9795 | 0.9840 | 0.9914 | 0.9894 | 0.9841 | 0.9841 | 0.9914 |
| A compact / A original | 0.9955 | 1.0183 | 1.0021 | 0.9957 | 0.9968 | 0.9968 | 1.0183 |

D0 ran faster with compact storage in every pair. The small A change falls within run variability. The clearest reason to keep this design is the repeatable reduction in peak RSS on both A (35.1%) and D0 (51.5%). Peak process memory for compact D0 was 20.1% below frozen A, while total CPU time rose 6.2%.

Holding the reader fixed within each block, the median D0/A elapsed ratio was 1.0616 on the original reader and 1.0453 on the compact reader. Those two contrasts have intervening commands. They illustrate the cost of changing the soil scenario. The frozen GW8 comparison remains the budget reference.

[All 32 commands](results/routes.csv) · [Individual ratios](results/pairs.csv) · [Summary and ranges](results/summary.csv)

## What the reader saves

| History | Surface events | Zero export | Largest original year, MiB | Largest compact year, MiB |
| --- | ---: | ---: | ---: | ---: |
| A | 1,316,535 | 1,280,239 | 536.7 | 142.4 |
| D0 | 2,899,807 | 2,827,430 | 1,023.8 | 244.4 |
| D1 | 2,957,985 | 2,828,942 | 1,038.6 | 261.9 |

The [annual decoded allocation](results/annual.csv) is only one part of peak process memory. The compact reader still opens 20,736 HBP files per command counting repeated opens, validates all 24 annual blocks per hill and decodes years two through 24 again. The [R4c probe](../r4c/README.md) measured 123.03 summed worker seconds for initial D0 validation and 110.67 for later decoding, compared with 4.48 for the original conversion. Improving retained storage leaves much of the input cost in place.

## Scientific checks

The two readers agreed on 22,721,472 hill-days, including D1 resurfacing. All 32 routes matched their own archived scientific results. We checked ordinary files, channel diagnostics and annual restart states, including the identity-dependent hashes described in the [verification procedure](methods.md#verification). The [R4 balances](results/cases.csv) therefore carry forward without any change to water, exported sediment, final bed storage or residuals. There was no first differing day, reach or class.

The release binary passed 104 tests including the 512 MiB legacy admission boundary. The [connected HBP 2.2 control](results/legacy.csv) retained its published output. The supported fork and pending-spill controls restarted across read policies. These controls do not establish mineral-state restart for rock fractions.

## Recommendations for R5

- **Clean return.** Keep the existing return-only path. Preserve mixed sweeps and downstream routing, including when final hill export is zero.
- **Memory.** Retain the [experimental reader](candidate.patch) for review. Keep the 2.x admission reservation and annual read default. The evidence supports a memory saving. Avoid counting on a speedup for ordinary projects.
- **Compression.** Keep current compression. The D0 passes grow 19.1% despite 120.3% more surface events. Every reader comparison used the same files.
- **Wire format.** Keep HBP 3.0. Include the explicit [zero-export representation](../../../requirements/hbp-recharge.md#next-hbp-revision--zero-sediment-export) when another requirement justifies a format revision.

[Reproduction and scripts](methods.md) · [Input and binary hashes](results/builds.json) · [Evidence checksums](evidence.sha256)
