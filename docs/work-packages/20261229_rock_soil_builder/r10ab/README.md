# R10a–R10b · Continental soil construction

**30 December 2026 · Offline input qualification · October 2026 SSURGO**

[Soil package](../package.md) · [Decision rules](contract.md) · [Reproduction](methods.md) · [Inventory by cause and state](inventory.csv) · [Footprints](boundaries.csv) · [Examples and checksums](results.json)

**Forest read all 324,031 contiguous-state and DC survey units and all 331,762 units in the national release.** There were zero generation or reader failures. Every key went through native resolution, WEPPpy staging, Disturbed forest specialization where soil existed, the Parquet index and the Forest YAML reader. The [earlier screen](../rs4/README.md) had held 218,770 national units for review. The revised policy preserves scientific warnings while allowing generation to finish.

## How much did we have to assume?

The first three rows are mutually exclusive. Acres describe entire map units with known survey area. Do not interpret the acreage of a map unit containing outcrop as exposed area.

| Profile used | CONUS units | Reported CONUS acres | National units |
| --- | ---: | ---: | ---: |
| Mineral leader from this map unit | 303,382 | 1,791,216,625 | 309,723 |
| Borrowed profile | 20,242 | 141,284,469 | 21,599 |
| Fully exposed, no mineral layers | 407 | 2,384,224 | 440 |
| Total | 324,031 | 1,934,885,318 | 331,762 |

A replacement profile was necessary for 6.25% of CONUS units covering 7.30% of reported acres. Of these, 183 used the same series locally, 66 the same series elsewhere, 19,955 the survey center and 38 the national center. Those last 38 account for **18,511,043 reported acres**, including areas without digital data or survey access. For example, 3295655 alone covers 4,164,393 reported acres. Using a single proxy there permits computation while leaving high uncertainty in water storage and erosion.

A local winner may still require substantial assumptions. Among CONUS units, 64,078 used estimated fields on the winner and 1,347 borrowed fields. At least one component lacked horizons in 48,907 units. Contact conductivity was missing on a component in 33,436 units. A flag can refer to an excluded component. It does not prove that the selected boundary used the default. In 1,264 cases the effective boundary retained zero conductivity. See [all overlapping flags](inventory.csv). The raw area field was missing for 570 units and eight keys had no polygon record. All remain in the count. The survey-prefix denominator, omissions and spatial sampling limits are in [methods](methods.md).

## Surface material and sediment

The producer treats intact exposed bedrock as noninfiltrating D0 area with no mineral sediment supply. It assigns **half of identified rubble** to that endpoint. The remaining half shares the OFE's representative substrate. This midpoint is an assumption. A pure rubble site still has permeable and erodible area. Fracture flow, actual fine content and the location of individual outcrops remain unresolved. Canopy follows the existing management selection.

Component-weighting the reported acres gives 52.81 million acres of modeled bedrock and 4.39 million acres of rubble in CONUS. Their effective armor is 55.01 million acres. The one-increment convention for unquantified exposure with no residual share affected 33 units totaling 30,218 acres. These are modeled fractions, not mapped patches. Unknown shares left 31.23 million equivalent acres of unidentified substrate. Keep them visible when interpreting local results.

| MUKEY | Bedrock | Rubble | Effective armor | Mineral result |
| --- | ---: | ---: | ---: | --- |
| Cedar 61829 | 55% | 30% | 70% | Aschoff, 1,520 mm |
| Cedar 61859 | 25% | 6% | 28% | Zygore, 1,600 mm |
| Cedar 61718 | 0% | 100% | 50% | Survey proxy, 1,520 mm |
| Blackwood 1652136 | 90% | 2% | 91% | Lithnip, 130 mm, boundary 0.018 mm/h |
| Blackwood 464804 | 30% | 60% | 60% | Survey proxy with 10% unidentified area |

[Inspect the 61829 build](61829.json). The 4% Aschoff component 28066775 wins among usable soils. Its compatible field donor is 28066747. The receipt shows the larger excluded components and the measured and assumed shares. The 30% effective mineral area uses the forest loam specialization. In 1652136 the newly eligible Lithnip profile ties at 2% and wins by numeric key. Its 13 cm contact is shallower than the 33 cm Meiss example in R6. This is a consequential site-specific uncertainty for RS5.

## Independent source checks

A [second classification of direct evidence](audit.py) examined [1,204,944 original components](signals.json). It used canonical outcrop and rubble names, surface bedrock designations, texture codes and zero-depth restrictions. These tests provide a lower bound because the producer also checks variant labels, descriptions and phase fields.

Of 45,028 components with direct evidence, 417 had a reported zero share. All other 44,611 contributed to armor, including 26,541 identified by a single family of evidence. No outcrop or rubble component became a mineral donor recipient or received Rosetta estimates. The 76,919 selected profiles with identified geological limits stayed within those limits. In 1,516 cases a zero boundary value coincided with the retained contact and remained zero.

## Checks and limits

- All 49 real survey boundary squares crossed multiple map units. The additional northern-edge example had 88,174.4 m² unmapped out of 90,000 m². The weighted footprint retained both mapped contributions. The national proxy won the single mineral profile there. A completely unmapped case also built. The original R10 mixture retained 5% armor.
- Both independent builds matched across 324 partitions and all 61 footprint cases. The [aggregate digest](results.json) covers base, evidence and effective YAML hashes and decoded Parquet rows. The original catalog reproduced every RS4 decision byte for byte.
- The native code is [wepppyo3 1dfd349](https://github.com/wepp-in-the-woods/wepppyo3/commit/1dfd34937f70ca5393ba573c2532604b01d0bb6f). Forest used the release reader at 45235763, unchanged from 175bd632. [WEPPpy 5d231baef](https://github.com/rogerlew/wepppy/commit/5d231baef6e6e3173c6de50e0033a912ec2fbf59) supplied the offline coverage adapter. No shipped defaults or installed pins changed.

**Next is RS5.** Exercise real project footprints and persistence, then assess shallow California soils against deeper or unexposed controls. The build test measures input coverage. It cannot determine whether missing armor explains high sediment discharge or whether the rubble approximation predicts infiltration accurately. The installed R10 Builder continues to apply its original holds.
