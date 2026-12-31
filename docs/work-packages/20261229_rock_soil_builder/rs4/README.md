# RS4 · National soil decisions

**29 December 2026 · Experimental native build 5cc9973 · October 2026 SSURGO · Exception review required**

[Interactive explorer](national.html) · [Package](../package.md) · [R7 cross-repository replay](../../20261229_rock_outcrop/r7/README.md) · [Decision rules](../../20261229_rock_outcrop/r6/soil.md)

The builder returned one decision for every one of the 331,762 map units. Only **112,992 (34.1%)** qualify as candidates. The other **218,770** retain explicit reasons for review. All counts are records. Survey polygons differ greatly in size. No area weighting or watershed simulation enters these results.

## What would most improve coverage?

| Reason | Units with reason | Units with only this reason | First MUKEY |
| --- | ---: | ---: | ---: |
| Unclassified or additional restriction | 65,306 | 27,334 | 49315 |
| Weathered contact | 55,968 | 15,391 | 49427 |
| No eligible mineral profile | 55,342 | 3,200 | 49315 |
| Missing or incomplete shares | 48,499 | 27,005 | 50115 |
| Unknown component | 37,768 | 17,993 | 52231 |
| Unconfirmed rock | 29,902 | 6,577 | 49384 |
| Survey or national substitute | 9,678 | 1,020 | 52684 |
| Rubble | 4,814 | 675 | 49384 |

The first column overlaps. A single remaining reason identifies cases to investigate. It gives no assurance that resolving that issue will produce a valid soil. The [full counts](results/national.json) distinguish component exclusions from map-unit decisions. A component can fail texture, fragment, retention, pore space, boundary K or pedotransfer checks while another eligible component represents the mineral area.

1. **Start with buried restrictions.** Separate paralithic contact, densic material, multiple restrictions and disagreements about depth. Retain the mapped mineral intervals above a credible contact. A depth alone gives no hydraulic conductivity. Blackwood has 26 weathered-contact cases among its 34 keys, 13 with a restriction review and 11 with uncertain rock. Twenty-seven have a mineral profile, yet none has a fully resolved mixture.
2. **Resolve rubble independently.** Eight of Cedar's 14 keys have rubble. Eleven have a mineral profile and only four clear the unit checks. For 61829, preserve the 55% outcrop and the 15% identified soils. Decide how to treat 30% rubble separately. In 61859 the 6% rubble component also has inconsistent contact evidence. The 55% Zygore and 25% confirmed outcrop components remain distinct. Blackwood 1652136 retains 90% outcrop and a mineral tie. Keep it in review.
3. **Keep the universal fallback narrow.** Retain the survey and national substitutes as diagnostics for identified soils. They cannot resolve unspecified shares or transform other materials into soil. Water, urban and organic labels require their own handling. The report routes none of these through the mineral fallback. Keep stage R8's boundary tests independent of whether a watershed can yet be staged.

### Audit the representative soil

**Operator decision, 29 December 2026.** Keep the largest eligible mineral component. The size of an excluded alternative carries no extra review requirement. Preserve the selection and exclusions in the build artifacts so a user can trace a site-specific concern.

Among candidates, 8,494 have an excluded alternative and 21,115 contain at least one field transfer or profile substitution. The [selection audit](results/alternatives.csv) lists every excluded alternative for candidates, alongside the selected COKEY and both shares. In 2,418 units an excluded component is at least as large as the selected soil. In 1,845 an excluded alternative lacks conductivity at a buried contact. The groups overlap.

In Alaska 49524 the 70% component failed the pore-space check, while the 20% and one 5% component failed texture checks. The remaining 5% component supplies the staged profile. The [R7 artifact replay](../../20261229_rock_outcrop/r7/README.md#audit-a-staged-soil) reconstructs that decision from the saved soil and its receipt. No area threshold or new calibration parameter enters the calculation.

### How far does borrowing go?

Among the 122,603 components classified as identified soils without horizons, the [component table](results/groups.csv) gives these outcomes. Unit status follows the entire mixture. The final row includes missing or zero shares and components held by other evidence.

| Method | Components | In candidate units | In review units |
| --- | ---: | ---: | ---: |
| Existing mineral soil in the unit | 74,661 | 45,406 | 29,255 |
| Same series, same survey | 13,912 | 322 | 13,590 |
| Same series, different survey | 6,716 | 190 | 6,526 |
| Survey center | 16,207 | 0 | 16,207 |
| National Rothican profile | 3 | 0 | 3 |
| No recorded donor | 11,104 | 0 | 11,104 |

The national substitute occurs just three times. In 500960 it describes only the 10% Entisols component. The other 90% is dune material. The [RS1 withheld-profile experiment](../rs1/README.md) estimated 67.9 mm mean absolute error in available water for the national profile compared with 22.1 mm for local same-series transfers. Those are RS1 diagnostics. The present, more selective catalog has no independent validation for missing profiles.

The pilot first failed the expected donor scope for 500960. It matched “Entisols” as a series and then selected a family-level center after the initial repair. Requiring actual Series donors with complete ranking inputs restored the pinned national example. Neither higher taxonomic names nor center profiles authorize automatic publication. The final build started from empty output after these corrections.

### Checks against source evidence

[Source audit](results/audit.json) · [Inventory](results/inventory.csv) · [Detailed cases](results/cases.json) · [National totals and hashes](results/national.json)

- The independent Python audit paired all 1,204,944 components and 366,754 restriction identities to the normalized evidence. It checked that 54,293 copied fields were null in their recipient. The native builder recorded 10,007 retained horizons with hydraulic estimates across evaluated mineral profiles, including alternatives to the leader.
- Across 3,855,789 source horizons, 10,143 report zero K. Many belong to excluded or unselected materials. The audit checked 836,811 reported conductivities in selected mineral intervals, including 11 zeros, and confirmed zero lower conductivity at 543 geological and 106 hydraulic boundaries. These counts include diagnostic profiles on held units.
- The [RS0 prefix screen](../rs0/README.md) found 9,645 components with both surface signals. Requiring the exact Rock outcrop name admits 9,633. The remaining 12 carry lithology suffixes, five diabase, four basalt, two sandstone and shale, and one sandstone. Review their identities separately. A candidate needs complete shares and an unambiguous eligible profile wherever mineral soil remains. Of 2,552 candidates containing confirmed rock, 67 are entirely rock.
- The [partition ledger](results/partitions.csv) binds the source rows and decisions to SHA-256 per partition. The [explorer](national.html) provides an example for each review reason. MUKEY identifies the map unit, COKEY a component and CHKEY a horizon. The JSON download includes the decision, restrictions, available donor field transfers and prepared leader. For raw values, select those identifiers in the pinned [source](../rs0/README.md#source-and-replay) or query the R7 endpoint. The full survey and per-unit build stay in scratch.

## Reproduction and cost

Run the [R7 instructions](../../20261229_rock_outcrop/r7/README.md#reproduce-the-checks) first. Keep the Python interpreter in normal mode so assertions run. [Build](build.py) loads the frozen donor pool once. It processes 324 input partitions with at most 1,024 units each, in groups of at most 64. A restart reuses an output only if its checksum, input manifest and native library match. [Summary](summary.py) verifies partition receipts, unique keys, ordered layers, bounds, percentages and decision totals. [Audit](audit.py) verifies the normalized records independently. [Report](report.py) embeds the tables and shared theme in one file.

| Step on Intel Xeon E5-2697 v2, local storage | Wall time | CPU user + system | Peak RSS |
| --- | ---: | ---: | ---: |
| GeoPackage projection, source hash and PostgreSQL load, 12 projection workers | 903.63 s | 1,056.20 s | 251,064 KiB |
| Native release catalog and all decisions, one Python process | 209.06 s | 208.33 s | 2,272,208 KiB |
| Fresh build, reverse donor partition order | 212.65 s | 209.27 s | 2,236,068 KiB |

All 324 result partitions and their receipts matched byte for byte between builds.

GNU time reports peak process RSS, excluding the separate database server and any sum across workers. Other experiments shared the machine. National derivation and writing averaged 1,587 units/s including donor initialization. Uncompressed result records occupy 685,859,719 bytes. Keep a prebuilt catalog or a shared donor lookup for project work. Loading a national catalog per hillslope or web request would be impractical. The full load here tests correctness and measures preparation costs. It does not measure a project service latency or change model runtime.
