# Lateral drainage and vertical layer boundaries

**Research archive · 23 December 2026**
Keep `research/lateral-hydraulic-gradient` separate from main and the distributed hydrology campaign. All experimental Rust runs in a disposable source copy. This branch has no runtime switches or production code changes.

From the repository root, run the bounded hydraulic and matched-state checks with the command below. Remove `--check` to replay all 504 histories and regenerate the standalone report from the archived inputs. Use a checkout with the parent commit available.

```sh
uv run --locked --group analysis bash docs/work-packages/20261223_lateral_hydraulic_gradient/replay.sh --check
```

**Advance the hourly availability limit on interior faces to a controlled history replay. Keep production unchanged.** Moving one boundary changed first drainage by 237 hours under the existing rule and by one hour with the revised limit. It also changed the first donor from the bottom to the surface under the original rule. The revised limit kept the first donor at the bottom, retained perched drainage above a restriction, and required no additional soil parameters. It also moved large volumes in some individual hours and made the early fraction of covered-plot drainage worse. Those two results rule out selecting it on the column test alone.

[Open the offline comparison](compare.html) · [Reproduce and inspect sources](provenance.md) · [Hydraulic assumptions](assumptions.md) · [Full numerical results](results/comparison.csv)

Start at hour 80, switch between upper splits, then jump to trial onset. The upper plots propagate each alternative from the same dry profile. Blackwood alternatives restart from each original hourly state. They answer different questions.

## 1. What causes the instability in onset?

At 1 mm/h for 360 hours, each millimetre of the upper 200 mm receives the same share regardless of split. All other dimensions and properties are fixed. The 914 mm column starts at wilting, has a sealed base and drains for a further 120 hours. The [committed probe](results/coweeta.csv) and its [step trace](results/coweeta-steps.csv) reproduced byte for byte, including both precision paths. The first positive hour and first debited layer below agree in S and D at one vertical step per hour. L6 is the bottom.

| One change at a time | 50 / 150 mm | 100 / 100 mm | 150 / 50 mm |
|---|---:|---:|---:|
| Original | 307 L6 | 80 L1 | 70 L1 |
| Top-down sweep | 303 L6 | 81 L1 | 70 L1 |
| Require full support to base | 307 L6 | 405 L6 | None |
| All input into L1, diagnostic only | None | 123 L1 | 72 L1 |
| Hourly limit, interior only | 301 L6 | 301 L6 | 302 L6 |
| Hourly limit, all faces | 301 L6 | 301 L6 | 302 L6 |
| Head, endpoint K at 33 kPa | 73 L1 | 72 L1 | 72 L1 |
| Head, endpoint K at 10 kPa | 72 L1 | 70 L1 | 68 L1 |
| Head, secant K at 33 kPa | 265 L6 | 265 L6 | 266 L6 |

**The daily availability limit is the dominant cause in this test.** Write V for liquid excess above ice-adjusted field capacity in metres and F for the existing effective vertical rate in m/s. Original transfer is min(86400 F, V) / 24. The trial uses min(3600 F, V). When water limits the original flux, at most 1/24 of the available pool leaves. A thinner second layer then has less vertical throughput at the same relative wetness, even though it must also pass the inflow from layer 1. At saturation, before direct input, its V/24 is about 0.979, 0.653 or 0.326 mm across the three splits. The trial preserves the existing conductivity, slope, lateral threshold and support logic. A change to the implicit drainage time scale has hydrologic consequences even when the code change is small. The investigation does not establish an accidental transcription error in Rust.

- [First differences](results/first.csv) start with the 0.25 / 0.75, 0.50 / 0.50 and 0.75 / 0.25 mm input shares at hour 1. The normalized wetting rate is identical. The upper 200 mm needs 42 mm to reach field capacity. At hour 42 a roundoff transfer of 1.18 × 10⁻⁸ mm appears in D at the equal split and 2.72 × 10⁻⁷ mm in S at 150 / 50. At hour 43 all splits pass about 0.005686 mm from each upper layer. Removing the same depth from unequal layer thicknesses changes relative wetness differently.
- [Layer 2 first becomes availability limited](results/limits.csv) after reaching FC at hours 74, 66 and 59, respectively. It first fills at hours 334, 80 and 70. At 50 / 150 the bottom activates before L2 becomes full. With 150 / 50 the shallow route switches on first. No artificial delay or minimum flux threshold was added.
- [Hour 80 at 100 / 100](results/snapshots.csv) explains the switch. L2 opens at 36.5531 mm, takes 0.5000 directly, sends (36.5531 + 0.5000 − 21.0000)/24 = 0.6689 down and only then takes 0.4664 from L1. Redistribution pushes 0.1858 back up, leaving 36.6648 mm, exactly full. L3 contains 11.422 of 73.330 mm. The immediate support test allows L1 to supply 0.002914 mm. At 50 / 150, L2 is only at 50.9167 of 54.9972 mm.
- Restarting from that same equal-split hour, reversing order gives 0.6883 mm down, still filling L2. The hourly cap sends 1.9846 mm down but increases L1 delivery too, so L2 still fills in that single restart. The delayed onset requires the preceding history. The full-chain gate simply vetoes a withdrawal after the same buildup. Putting all input in L1 changes the receiving depth, confounds the boundary test and still gives strong sensitivity.

In src/continuous/soil.rs the original production paths share percolate_step (src/continuous/soil.rs lines 643–699) and drain_hourly (805–900). Positive entry is apportioned by thickness before the bottom-up sweep. The donor or lower layer reaching 95% activates the full vertical rate, as does the base. Otherwise the existing relative-stock exponent and 0.002 floor apply. Lower overflow is moved upward from the bottom. Tile withdrawal precedes the lateral calculation where present. Both selection and top-down withdrawal require immediate saturated support or the bottom position. This retains the correction for Forest 077. Remaining surface excess over the inherited 10⁻⁶ m test returns, with smaller excess retained. In driver.rs (1250–1276, 1548–1615, 1905), distributed entry follows accepted wave supply plus lateral runon for hours 1–23. Standard uses the partitioned hourly schedule including transfers. D joins the common loop for hour 24. Final-hour vertical exchange precedes evaporation, then redistribution, drainage and return. Plant water use follows. No tile, roots or ET in the isolated synthetic columns.

## 2. Water budget and convergence

Distributed depths in mm at 480 hours. Initial water including wilting is 45.700 mm, input is 360 mm and deep loss is zero. Recession is included in lateral. The large differences in return are material to surface hydrology.

| Method | Split | Lateral | Return | Closing water | Lateral in last 120 h |
|---|---|---:|---:|---:|---:|
| Original | 50 / 150 | 6.856 | 23.284 | 375.560 | 5.257 |
| Original | 100 / 100 | 2.001 | 85.294 | 318.405 | 0.636 |
| Original | 150 / 50 | 2.317 | 183.201 | 220.181 | 0.190 |
| Hourly | 50 / 150 | 7.090 | 23.050 | 375.560 | 5.257 |
| Hourly | 100 / 100 | 7.087 | 23.054 | 375.560 | 5.257 |
| Hourly | 150 / 50 | 7.054 | 23.086 | 375.560 | 5.257 |
| Head 33 | 100 / 100 | 1.994 | 285.148 | 118.559 | 0.574 |
| Head 10 | 100 / 100 | 2.002 | 285.239 | 118.459 | 0.575 |
| Secant 33 | 100 / 100 | 6.757 | 23.050 | 375.893 | 4.923 |

**Time refinement.** Distribute forcing over n equal internal updates. Scale the original daily-limited amount by 1/(24n) or use min(3600 F/n, V). All external posts stay hourly. At n = 4, 16, 64 and 256, original D onset in the 50 / 150 split changes to 154, 145, 143 and 142 hours with a surface donor. The other splits stay at 80 and 70. The small hourly change gives 302, 302 and 303 hours at every refinement. At n = 256, S gives 143 and 303 respectively for the 50 / 150 split, one hour later than D. The endpoint head trials remain shallow. The secant trial reaches 260, 259 and 260 hours in D at n = 64 and 256.

**Vertical refinement.** Fix 100 / 100 above and split each lower layer by 1, 2, 4 and 8. In D at one step the hourly cap gives 301, 307, 310 and 287 hours. On the finest mesh the first donor becomes L28 of 34. At 64 steps it gives 302, 308, 310 and 312, each from the bottom. At the same refinement the secant result moves from 265, 277, 222 and 135 hours at one step to 259, 260, 260 and 263 at 64 steps. At one step its finest first donor is L2. No method demonstrated mesh independence for arbitrary layers. Deepening the numerical stack adds interfaces to a sequential transfer scheme.

**Why hold the head approach.** The [prototype](code/study.rs) conserves a signed transfer at every face and allows uphill matric flow. It uses a bounded implicit pair solve with frozen conductivity, working bottom up, without a global saturated pressure solve. It retains the WEPP lower boundary. Neither suction nor unsaturated conductivity is uniquely determined by these soil inputs. Dry receivers dominate endpoint resistances, giving about 285 mm surface return. Averaging K over the pressure range at the same 33 kPa anchor changes the return to about 23 mm. That sensitivity is much larger than the effect of time refinement on the six-cell mesh. Independent retention and conductivity evidence would be needed to select a formulation. See [assumptions and primary sources](assumptions.md).

## 3. Perching, limits and observations

A wet column received 2 mm/h for 48 hours followed by 48 hours without supply. Only L3 conductivity was set to zero in the restriction treatment. Count an hour when L1 or L2 supplies lateral flow over a full immediate support while L4 is unsaturated. The [paired tests](results/perch.csv) show the following at one step in D.

| Method | Open hours | Restricted hours | Restricted L1 + L2 debit, mm |
|---|---:|---:|---:|
| Original | 40 | 88 | 107.832 |
| Hourly | 0 | 65 | 108.529 |
| Full chain | 0 | 0 | 0 |
| Head 33 | 0 | 46 | 35.575 |
| Head 10 | 0 | 52 | 74.092 |
| Secant 33 | 0 | 46 | 35.575 |

No water crossed from L3 into L4 in the restricted tests. The WEPP donor-conductivity rule allowed 15.651 mm net into L3 to fill it. The gradient rule blocked its upper face too. They represent the restriction differently. Both allowed perched flow. In S the hourly cap counted 96 hours due to 31 extra late withdrawals of 1.86 × 10⁻⁶ mm each, one f32 spacing at the L2 threshold. The integrated debit agrees to 0.001 mm. Counts use actual positive debits throughout.

[Limit tests](results/checks_D.csv) passed in both builds for zero hydrostatic flow, unit-gradient conductivity, upward exchange, blocked, dry and full pairs, saturated K and wilting suction. The 33 kPa test moved 2.057 mm upward from a wet lower cell. Unit gradient was checked at short time and against the relaxed finite-step head difference. The pair solver brackets transfers to machine epsilon times combined capacity. The test bounds scale with precision, storage, gravitational and matric flux scales and head exponent. Each transfer is debited and credited once. A transient surplus remains available for the existing upward redistribution and surface return.

**Covered-plot observations and model wetting are separate.** For the 15 m × 0.9 m covered plot on a 40% slope, use 1.3 g/cm³ bulk density, 168 mm/h Ks, 0.25 FC, 0.05 WP, ratio 1, a sealed base and the nominal uniform 84% initialization. Plot length in the paper also appears as 45 ft, which differs from 15 m. Use the metric dimensions consistently. Spatially variable initial stocks remain unknown.

| 30 days | Export at 914 mm, m³ | First 5 days | Export at 1000 mm, m³ | First 5 days |
|---|---:|---:|---:|---:|
| Observed, Boll et al. p. 336 | 1.26 | 76% | — | — |
| Reported WEPP-UI | 1.22 | 90% | — | — |
| Original | 1.923 | 71.5% | 2.064 | 72.4% |
| Hourly | 1.923 | 88.2% | 2.064 | 90.1% |
| Head 33 | 1.555 | 38.2% | 1.825 | 49.7% |
| Head 10 | 1.913 | 65.2% | 2.124 | 69.6% |
| Secant 33 | 1.555 | 38.2% | 1.825 | 49.7% |

The original soil mapping yields 1000 mm. The shorter trial trims the last cell to 114 mm. At 914 mm the hourly limit accelerates early drainage and leaves the total almost unchanged. The 33 kPa trials reduce total export but delay the recession substantially.

Fig. 4 on p. 337 compares models starting at wilting, with onsets of 42 and 64 days. Use 1.5 g/cm³, 47.63 mm/day Ks and 0.26 FC, retaining 0.05 WP and ratio 1 as assumptions. At 914 mm the printed 2 mm/h continuous supply gives onset at hour 38 in the original and 154 with the hourly limit. Interpreting the plateau as 2 mm/day gives hour 2957 for uniform delivery and 2946 for one daily pulse in both. At 1000 mm both daily schedules give no flow within 125 days for those two methods. None of these observations identifies the original schedule or justifies tuning toward day 64.

## 4. What actually happens at Blackwood?

Six unmodified-input histories were replayed with scratch observation from January 1980. For H572, H90 and both H417 OFEs the control replay reproduced all 576 hourly closing profiles and returns exactly across both modes and three dates. Against the May 19 archive, the 192 sampled input, lateral, deep and return fluxes agree at file precision and all masks match. No frozen water or tile in the selected samples. [Original layers](results/blackwood.csv) · [Selected controls](results/actual.csv) · [Archive](results/archive.csv) · [Alternatives](results/matched_sums.csv)

On May 19, 2005, the complete archived screen covers 56,040 OFE-hours per mode. Define shallow-only as positive lateral flow with only L1 eligible. Gross volumes include upstream transfers. Toe volumes count only the final OFE and precede channel routing.

| Mode | Shallow-only hours | Shallow-only / gross, m³ | Shallow-only / toe, m³ | Toe share |
|---|---:|---:|---:|---:|
| D | 4259 | 12,450 / 793,869 | 3562 / 244,267 | 1.46% |
| S | 3959 | 12,278 / 811,830 | 3523 / 244,798 | 1.44% |

These are exposed volumes under a narrow definition. They neither establish that the water was spurious nor bound the propagated effect of changing the profile. A top debit can also occur with several eligible layers.

**H572 OFE 1, May 19, hour 14, D.** Soil entry was 2.517 mm. L2 opened full at 56.688 mm. It delivered 2.148 mm down despite a 60 mm/h saturated rate, then sent 1.076 mm back up after receiving L1 water. L3 held 34.313 / 126.668 mm above wilting with 100.8 mm/h saturated conductivity. L6 held only 0.007 / 126.668 mm. The saturated conductivity profile shows no barrier at the L2–L3 face. Unsaturated resistance remains uncertain. L1 supplied 1.809 mm. On the same opening stocks the interior limit sent 51.549 mm down from L2 and shut off lateral discharge. The 33 kPa endpoint trial sent about 0.0008 mm down and discharged 1.898 mm laterally. Its L1 inferred air-entry head is only about 0.00014 m. The secant trial sent 0.678 mm down and discharged 1.870 mm. The inputs do not independently validate any of these transfer rates.

**H90 and H417, same hour.** H90 also had a full L2. L3 and L4 held 33.879 / 69.237 and 39.933 / 69.701 mm. Both L1 and L4 qualified and L1 supplied 1.575 mm. On H417 the lower two layers held 47.166 and 48.129 mm on OFE 1 and 51.163 and 94.092 mm on OFE 2, each with capacity 103.471 mm. Again L1 and L4 qualified. The L1 debits of 2.155 and 3.760 mm have different destinations. Only the latter leaves the hill. Across the day H417 produced 4260 m³ upstream and 7928 m³ at the toe. Summing both would double-count routed water.

**Contrast.** On January 1, 1997 the sole shallow-only D hour on the sampled hills was H417 OFE 1 hour 7. The full L2 sat above 9.245 and 8.598 mm of 103.471 in L3 and L4. The 16.37 m³ went to the next OFE and contributed zero direct shallow-only toe volume. On October 16, 2016 four D hours accounted for 33.48 m³ of 3969.14 m³ at the three toes. On May 19 the seven D hours all occurred on H572 and supplied 50.71 m³ of 11,218.77 m³.

The [matched restarts](results/matched_D.csv) reset each hour, preserving observed model input, original incoming flow, soil evaporation and current parameters. The chosen samples need no ice or tile correction. The daily FIN argument only selects an ice adjustment in redistribution and is immaterial here. Bed settings follow the 10 m boundary records, H572 at 0.0018 mm/h and the other two at zero. None of the 8640 restarts lacked water for the fixed evaporation term. Aggregating independent May D restarts removes all seven H572 shallow-only hours under the interior change but also increases the sum of H90 fluxes from 3241 to 6421 m³ and H417 OFE 2 from 7928 to 14,071 m³. The same old stocks can be tapped again in successive restarts. **These sums are sensitivity diagnostics only.** They are unsuitable as daily predictions or evidence for improved gauge fit.

## 5. Checks, costs and defect

The two precision specializations each passed five [scratch tests](raw/extra.log). The 504 column histories had no failed runs, negative closing stores, nonfinite totals or deep leakage. No recorded withdrawal in the six-layer wetting or matched split ledgers was from an ineligible donor. Independent balances cover 501,120 propagated and 116,640 restarted layer-hours. The accounting bound uses (4n + 8) times machine epsilon times layer depth plus input, allowing for addition, incident face exchanges and hourly redistribution and drainage. The cumulative screen replaces layer thickness with total profile thickness plus mean hourly input and sums operation counts across hours. These are conservative scale checks. [Layer residuals](results/check_layers.csv) peak at 0.001901 mm in S and below 3 × 10⁻¹² mm in D. Largest cumulative residuals in S were 0.0337 mm at one step and 1.029 mm across all refinements, the latter during 6000 mm supply. D stayed below 7 × 10⁻¹⁰ mm. High substep counts accumulate f32 error. Water was never added to close a balance.

[Runtime](results/runtime.csv) is median elapsed time over five timed batches after warmup, using three splits × 480 hours per repetition, including profile resets, excluding setup, curve creation, tracing, I/O and the rest of the model. The original calls production code. Scratch alternatives also incur method dispatch. This is a comparison of implementations as tested.

| One update per hour | S µs/h | S ratio | D µs/h | D ratio |
|---|---:|---:|---:|---:|
| Original | 0.186 | 1.00 | 0.197 | 1.00 |
| Interior limit | 0.216 | 1.16 | 0.229 | 1.16 |
| All-face limit | 0.220 | 1.18 | 0.229 | 1.16 |
| Head 10 | 11.635 | 62.47 | 11.608 | 58.93 |
| Head 33 | 14.460 | 77.64 | 13.657 | 69.33 |
| Secant 33 | 18.765 | 100.76 | 19.603 | 99.52 |

At 64 internal updates D cost 35.85× for the original, 40.28× for the hourly rule and 2982–5268× for the head methods relative to the single original post. This gives no estimate of whole-watershed runtime.

**Verified openWEPP defect.** Run [code/open.sh](code/open.sh) with empty raw and results directories in a fresh copy of the code directory's parent. [The three-layer test](code/open.rs) calls the actual run_lateral routine in the orchestrator. Each layer is 100 mm thick with 10 mm threshold, 40 mm upper limit, COCA 1 and vertical and lateral K of 10⁻⁶ m/s. Stocks above wilting are 20, 5 and 25 mm. Slope is 0.1, length 10 m, 24 substeps with hourly carry. Only L3 qualifies. Both main and the pinned revision debit the entire 0.0429856066 mm from L1, an ineligible layer. Total mass still closes. The invariant is that the withdrawal must come from the eligible pool. The [openWEPP probes](provenance.md) are evidence of a separate defect and supply no reference solution. Rust already enforces that invariant. This investigation leaves Forest, openWEPP and the Rust production tree unchanged.

## Decision boundary

The next discriminating test would propagate only the interior change through the same three hill histories, with the existing bottom and lateral rules. Compare early drainage pulses, L2–L3 storage, returns, root uptake, toe exports and event recession before any watershed fit. The 51.55 mm H572 transfer, residual vertical resolution dependence and early covered-plot drainage are reasons to withhold production integration. Keep anisotropy, meteorology, snow, ET inputs, surface resistance, erosion and channel routing fixed. S9 remains independent.
