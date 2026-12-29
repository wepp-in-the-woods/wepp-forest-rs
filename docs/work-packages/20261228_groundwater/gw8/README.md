# GW8 · Production candidate and qualification

**29 December 2026 · Complete, awaiting operator review** · [Interactive results](../qualification.html) · [Reproduction](methods.md)

Recommend HBP 3.0 with local shallow return for new eligible projects. The ownership, balances, rollback and speed checks passed. Treat 100 mm storage, 30 days and full local return as starting values. The full histories give mixed discharge effects. The sediment-event deficit remains. Keep the existing channel parameters pending independent Tahoe evidence.

[Groundwater package](../package.md) · [Runtime protocol](../../../requirements/groundwater.md#watershed-runtime-budget)

The operator requested GW7a as the default for new distributed recharge projects. Carry the daily restrictive-layer debit in HBP 3.0. Keep local shallow emergence, one-way deep loss and original R3. Exclude the valley transport experiment and fitted sediment parameters. Preserve explicitly versioned v1 controls for prior 2.x runs, historical rollback and unsupported project types. Do not reinterpret old pass bytes. The compatibility and test plan follows.

1. Integrate the staged v2 hillslope, v3 watershed, channel v2 and one-way aquifer interfaces. Verify omitted and conflicting layouts, capability pairing, receipt integrity, mixed inputs and restart rejection.
2. Stage WEPPpy from the merged GW7 runner. Update preflight, report identities, the reach generator and migration. Compare a clean project with a migrated generation, verify watershed-only reuse and exact rollback. Preserve the previous approved installation.
3. Test 100 mm basin-equivalent capacity (footprint allowance then direct hill area), 30 days turnover, full local return and empty stores. Verify local fractions 0, 0.5 and 1. Preserve each basin's R3 settings. Keep the calibration values provisional until qualification.
4. Compare full histories and alternating legacy and recharge timings against GW0. Hold the merge if a required comparison fails or remains incomplete.

## Integration checkpoint

The source build at `babcf255` implements the new hill and watershed controls. Revision `831319f3` adds a profile-aware diagnostic CSV and sidecar default validation. Use the [recharge guide](../../../run-files/recharge.md) for the current contract. The integrated WEPPpy runner is on `feat/forest-gw7a-default` at `cb121cf63`. The approved installation still uses its own historical controls.

- 750 Rust tests passed with six ignored. The manual GW3 network test passed separately. All 60 Python tool tests passed. All 146 WEPPpy runner tests passed. The independent wepppyo3 reader and both native APIs accepted the expected profiles and rejected incompatible bytes across 48 passes and six networks. See [fixture replay](fixtures.py).
- The [private pair receipt](pair.json) records the actual binary, reader and sidecar hashes. Clean and migrated controls agreed. A reroute with zero local return reused all eight hills. The router and reporter rejected mixed passes, obsolete inputs, stale reports and changed backups. A fresh 261222 replay reproduced 82 original files. Both the fork and the nonempty spill queue matched annual restart byte for byte. The diagnostic pass export recovered all 8,760 hill-days.
- The [preliminary 1,000-hill series](results/d2-pilot.csv) uses a development binary with all reaches explicitly specified, before the optional table and diagnostic changes. Across the five measured pairs, legacy wall time was 1.0098 times control and recharge was 0.9608 times control. Legacy output and stderr matched GW0. Maximum daily basin residual was 0.02592 m³. Repeat on the final binary for the gate.

## Does automatic allocation reproduce the earlier trial?

[13-year replay](results/pilot.csv) · Blackwood Rule, 1980–1992, all 601 archived hills and 315 reaches, full local return and unmodified R3. The explicit reference uses the D100T30 records from the [GW7a fit](../../20261228_sediment/fit/README.md). Reuse those HBP 3.0 passes and remove the explicit reach rows from a private copy of the reference channel control. Preserve both the input paths and original hydraulics. The new route uses the same MC4 forcing and dates.

The earlier area inventory and the areas serialized in HBP differ slightly in precision. Their capacities total 2,657,911.449 and 2,657,911.461 m³ respectively. The difference in total outlet discharge is +0.063 m³ out of 424.6 million m³. The difference in total export is −0.009 kg. The largest daily discharge-volume change is −8.725 m³. Reach inputs agree exactly. The largest reach storage residual is 1.1 × 10⁻¹¹ m³ and the sum of signed basin residuals is −1.79 m³. The trial checks the implementation at a fitted site. It cannot establish a suitable capacity for a different basin.

## Does the daily spill queue suppress sediment events?

[Interactive comparison](../qualification.html) · [Reproduction](methods.md) · [Discharge and fixed windows](results/discharge.csv) · [Independent event counts](results/patterns.csv)

The diagnostic advances 62.70 million m³ of spill into the hour after the excess is certain. The largest daily change in routed volume relative to the automatic allocation is about 77,061 m³ on 16 February 1986. The complete 13-year discharge changes by less than 1 m³. Daily NSE shifts from 0.7390 to 0.7382, KGE from 0.8219 to 0.8228. The median discharge ratio after seven falling days in summer stays high at 0.80 against 0.62 observed. The earlier release does little to improve recession.

On the 3,925 sediment days the measured series contains 40 events above 8.346 t/day with two clear days between events. Fifteen exceed 100 t. The historical and revised Rust runs each produce three events, all under 100 t. The original R3 configuration delivers 837 t with hill baseflow, 849 t with watershed return and 856 t with earlier spill against 14,647 t of estimated suspended load. In the 36 independently defined observation windows, earlier spill raises delivery from 386 to 391 t against 13,238 t. Keep daily spill. Neither its timing nor relocation of baseflow explains the missing events. No test here identifies a sediment source from outlet load alone.

## Full-history inputs · 29 December

WEPPpy `8b20cc79f` records 14,915 passing tests in the sampled broad suite, 585 skipped and 1,154 deselected. A separate review reproduced the 516 Roads summaries and 3,612 native output hashes before accepting the three changed files in the source inventory. The older full-project routing warning remains.

The [pass inventory](results/inputs.csv) covers 37,867,830 hill-days. All event payloads, non-groundwater states, calendar padding and recharge projections passed the [paired checks](check_passes.py). The 3.0 pass files are smaller in all four cases. Projection and watershed output costs are separate.

| Configuration | Hills | Years from 1980 | Recharge (mm/year) |
| --- | ---: | ---: | ---: |
| Blackwood D10 | 601 | 46 | 11.62 |
| Blackwood D25 | 601 | 46 | 11.25 |
| Blackwood Rule | 601 | 46 | 656.34 |
| Cedar Map | 864 | 24 | 514.21 |

The mapped lower boundary changes the amount of water available for return. Comparing Rule with D25 changes that supply even at identical anisotropy. Compare groundwater routing within each configuration. Basin-average recharge is a modeled bottom flux. It includes neither subsequent channel recharge nor evidence that springs emerge at particular locations.

## Paired watershed results

[Daily scores](results/flow.csv) · [Monthly means](results/months.csv) · [Annual budgets](results/budgets.csv) · [Reach totals](results/reaches.csv) · [Residuals and attribution](results/closure.csv)

Each arrow goes from the original HBP 2.2 project to HBP 3.0 with the new-project defaults. All 16 new histories start on 1 January 1980. Use the first two years for initialization. The four earlier local controls come from the [GW1 replay](../gw01/methods.md). The annual tables include initialization. The comparison uses the same time series, sediment settings and hillslope payloads within each row.

| Setup | Daily NSE | KGE | Volume bias | Summer low-week MAE (m³/s) |
| --- | ---: | ---: | ---: | ---: |
| Rule | 0.744 → 0.728 | 0.774 → 0.788 | +13.46 → +13.37% | 0.049 → 0.042 |
| D10 | 0.729 → 0.729 | 0.864 → 0.864 | +1.44 → +1.43% | 0.046 → 0.046 |
| D25 | 0.712 → 0.712 | 0.852 → 0.852 | +2.86 → +2.85% | 0.051 → 0.050 |
| Cedar Map | 0.566 → 0.565 | 0.751 → 0.750 | +2.03 → +2.04% | 0.206 → 0.223 |

- Blackwood has 16,071 matched days through 2025, including 2,021 estimated days. The largest daily mean was 56.6 m³/s on 1 January 1997. Rule gives 54.7 then 55.5 on that day. D10 and D25 remain above 75. The 1982–92 improvement in Rule NSE reverses over the longer record. The seven-day summer recession ratio increases from 0.775 to 0.808 against 0.688 observed.
- Cedar has 7,942 reported days through 29 September 2003, including 304 estimates. The observed maximum daily mean of 42.8 m³/s occurred on 25 November 1999. Both simulations peak near 29.2 on 27 April 1990. The candidate averages 0.462 m³/s on the observed low weeks against 0.238. The 50% local share lowers low-week MAE to 0.072 m³/s while shifting volume bias to −6.83%. Cedar provides no independent sediment qualification.
- The footer-only case disables the generated channel restriction with the old hill baseflow. On Rule it lowers volume bias to +12.85%. Moving recharge into the watershed and retaining all drainage locally recovers much of that change. The local fraction tests at 0, 0.5 and 1 bound ordinary return. They are uncalibrated sensitivity cases. Rule at 50% scores KGE 0.804 but loses 269 million m³ to deep storage. The gauge alone cannot determine this partition.

### Storage, recycling and balance

Rule receives 802.47 million m³ of hill recharge and 9.12 million m³ through channel soil over 46 years. At full return 537.88 million m³ enters the channel as ordinary spring discharge and 271.70 million m³ as spill, 33.5% of gross input. The difference remains in shallow storage or the spill queue. Even zero ordinary return admits overflow. No other setup spills at full return. Channel recharge is about 39% of gross input on D10 and D25, compared with 1.1% on Rule and 2.0% on Cedar. Channel intake can involve previously returned water. A unique count of recycled water would require a tracer.

For a reach, sum spring, spill and channel-soil return and subtract channel intake. This gives a positive net contribution on 293 of 315 Rule reaches, 219 of 315 each for D10 and D25, and 363 of 371 Cedar reaches at full return. This balance is internal to the model. Spring locations remain unverified.

The twelve 3.0 routes each recover their complete hill recharge and accumulate deep seepage exactly once to the precision of the independent sum. The largest absolute reach residual is below 1.73 × 10⁻¹¹ m³. Maximum absolute daily basin imbalance is 0.244 m³ and the largest absolute signed full-history sum is 8.40 m³. The ten-minute ledgers recover daily discharge and all sediment classes. No interval carries sediment without water.

### Sediment frequency, magnitude and origin

[Event distributions](results/network/patterns.csv) · [Individual events](results/network/events.csv) · [Annual totals](results/network/annual.csv) · [Windows](results/windows.csv) · [Reach examples](results/sections.csv)

All 15 Blackwood Rust cases miss the upper tail. At the central threshold, D10 with full return generates seven events and 979 t across all days. D25 gives three and 894 t, Rule three and 849 t. The historical wepp_260430 series gives 51 events, nine at least 100 t and 5,469 t over all days. Its inputs and algorithms differ from these pairs. Observed suspended load has 40 events and 15 of at least 100 t. Do not infer gully erosion or multi-year flushing from this discrepancy alone.

The Rule source balance over 1980–2025 starts empty. Of 13,122 t delivered by hills and 7,825 t freshly detached in the channel, 1,213 t of hill material and 3,228 t of channel material reach the outlet. The final loose bed holds 16,506 t. This inventory makes delayed release worth testing with the [Tahoe records](../../20261228_sediment/tahoe/README.md). It cannot establish that stored sediment is accessible during a particular event. Across all 20 histories the largest source reconstruction error is below 0.000027 kg. Hold the existing R3 settings for this decision.

### Comparison across requested durations

The [overlap check](results/overlap.csv) finds very small differences between the 13-year and 46-year Rule runs on 1980–92. Hill 16 first supplies 1.996432370351704 versus 1.9964323673736095 m³ to reach 307 on 17 March 1980. A repeat of the 13-year pass with the final writer matched the earlier 13-year bytes. All event payloads for that hill match over the shared period. The reason for the numerical difference in bottom drainage with run duration remains unresolved.

Over those 4,749 days the largest absolute daily outlet differences were 1.733 m³ on 4 June 1983 and 0.00318 kg on 18 April 1984. The longer history changes total delivery by −0.0154 m³ and +0.00168 kg. Use the paired pilot for spill timing and the full histories for the basin comparison. The repeated runs at fixed duration are deterministic.

## Speed decision

[All ratios and sizes](results/runtime.csv) · [D2](results/D2-samples.csv) · [D10](results/D10-samples.csv) · [Rule](results/Rule-samples.csv) · [Map](results/Map-samples.csv) · [Wet hill](results/wet.csv) · [D2 audit](results/D2-audit.json)

All eight comparisons meet the +2% target. The largest median increase was 0.76%. Each percentage is the median of five paired wall-time changes against the original release. Durations are separate medians. RSS is maximum resident memory across measured trials. The first pair warms the builds. All 96 watershed runs completed, including 16 warm-ups.

| Deck | Path | Control → candidate wall (s) | Change | Candidate CPU (s) | Candidate RSS (MiB) |
| --- | --- | ---: | ---: | ---: | ---: |
| D2 | Legacy | 14.32 → 14.29 | −0.49% | 94.20 | 165 |
| D2 | Recharge | 14.21 → 13.68 | −3.73% | 88.09 | 123 |
| D10 | Legacy | 326.68 → 328.93 | +0.56% | 2,600.48 | 4,163 |
| D10 | Recharge | 326.23 → 308.17 | −5.25% | 2,418.62 | 772 |
| Rule | Legacy | 306.19 → 307.43 | +0.76% | 2,480.97 | 3,382 |
| Rule | Recharge | 304.87 → 281.67 | −8.15% | 2,222.08 | 585 |
| Cedar Map | Legacy | 206.54 → 206.77 | +0.11% | 1,656.04 | 3,636 |
| Cedar Map | Recharge | 206.18 → 203.31 | −1.39% | 1,570.37 | 825 |

The legacy runs reproduced the control output bytes. All repeat fingerprints agreed and the long 3.0 runs reproduced the independently audited outputs. The connected 1,000-hill case had a maximum daily residual of 0.02592 m³. The new ledgers increased watershed output from 701 to 1,264 MB for Rule and 346 to 670 MB for Cedar. Budget additional disk space when retaining full histories.

On wet Blackwood hill 581 the median wall time was 33.91 → 34.02 s, CPU 33.90 → 34.01 s, maximum RSS 32.38 → 30.92 MiB. All eight hill passes, including warm-up, matched their own complete generation byte for byte. These measurements concern pass writing and watershed execution. They exclude project preparation and report rendering.
