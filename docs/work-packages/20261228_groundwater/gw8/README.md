# GW8 · Production candidate and qualification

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
