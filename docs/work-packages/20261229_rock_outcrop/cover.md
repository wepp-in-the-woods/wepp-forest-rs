# Forest cover on outcrop-bearing map units

29 December 2026 · [R campaign](package.md) · R0, R1 and R3 evidence note

**Decision.** Keep existing forest management and vegetation cover. Estimate exposed rock from geological evidence and evaluate surface armor independently. Tree crowns can extend beyond their rooting area. Within an OFE, canopy and rock can overlap in plan view. Do not enforce `canopy_fraction ≤ 1 − exposed_rock_fraction`, multiply canopy by soil fraction or infer bare land from a rock majority.

The operator supplied the following exploratory results from a separate investigation. The campaign has not independently reproduced the raster overlays or matching. Retain the distinct spatial units and denominators below. Neither survey polygons nor classified pixels locate individual trees relative to exposed rock.

## Forest land-cover classification

The reported overlay used the archived `nlcd/ever_forest/2024` and SSURGO rasters with October 2026 national component data. Forest here is a categorical land-cover assignment. The rock share is the survey component percentage within the map unit.

| Basin | Map unit | Rock share | Map-unit area classified as forest |
| --- | --- | ---: | ---: |
| Cedar | Zygore–Rock outcrop (61859) | 25% | 97.1% |
| Cedar | Rock outcrop–Rubble land (61829) | 55% | 94.5% |
| Blackwood | Ellispeak–Rock outcrop | 40% | 51.9% |
| Blackwood | Melody–Rock outcrop | 25% | 43.3% |
| Blackwood | Rock outcrop, volcanic | 90% | 40.6% |

| Area measure | Cedar | Blackwood |
| --- | ---: | ---: |
| Forest share of watershed | 98.3% | 78.7% |
| Forest area on units with any outcrop, as share of forest | 62.6% | 57.3% |
| Forest area on units with a major outcrop component, as share of forest | 20.8% | 18.0% |
| Forest area on majority-rock units, as share of forest | 1.4% | 1.1% |

These three outcrop groups overlap. The reported Blackwood exposure to whole-unit forest replacement was approximately 22.3 ha. Resolve the footprint separately from other Armored Bare area estimates.

| NLCD source | Cedar majority-rock area classified as forest | Blackwood majority-rock area classified as forest |
| --- | ---: | ---: |
| Annual 1994 | 76.8% | 38.8% |
| Annual 1997 | 78.1% | 37.0% |
| Annual 1999 | 79.7% | 36.7% |
| Annual 2024 | 94.5% | 35.4% |
| Archived ever-forest | 94.5% | 40.6% |

No Cedar majority-rock pixels were reported as Bare in those annual layers. Forest and shrub classifications persisted even where the survey described substantial rock.

## Continuous tree cover

Area-weighted 2021 tree cover on **forest-assigned hillslopes**. The hill counts differ from the R1 transition inventory, which uses individual OFE footprints.

| Basin | Outcrop group | Hills | MRLC tree canopy | RAP tree cover |
| --- | --- | ---: | ---: | ---: |
| Cedar | None mapped | 357 | 77.9% | 88.1% |
| Cedar | Minor | 354 | 78.8% | 88.4% |
| Cedar | Major mixed, 25% | 130 | 74.9% | 85.3% |
| Cedar | Dominant, 55% | 8 | 70.6% | 81.1% |
| Blackwood | None mapped | 216 | 47.5% | 54.2% |
| Blackwood | Minor | 182 | 52.8% | 62.2% |
| Blackwood | Major mixed, ≤50% | 111 | 40.6% | 41.6% |
| Blackwood | Dominant, >50% | 7 | 28.5% | 31.1% |

The side investigation matched rocky forest hillslopes to forest hillslopes with no mapped outcrop within 100 m elevation and 10 percentage points of slope, also accounting for aspect. Values below are rocky minus matched control in **percentage points**.

| Basin | Group | MRLC 2021 | RAP 2021 | RAP 1995–2003 mean |
| --- | --- | ---: | ---: | ---: |
| Cedar | Major mixed | +0.2 | +0.5 | +1.2 |
| Cedar | Dominant | −7.2 | −9.8 | −11.4 |
| Blackwood | Major mixed | −6.1 | −7.3 | −6.9 |
| Blackwood | Dominant | −18.7 | −22.0 | −20.2 |

Terrain matching largely removes the Cedar mixed-unit difference. Both products show lower cover in the dominant groups, especially at Blackwood. Those groups contain only eight and seven hills. The historical RAP comparison starts in 1995 and cannot describe the October 1994 event directly. These associations do not justify a transferable canopy adjustment.

For R0–R1, recover source versions and masks, document area weights, terrain matching, control reuse, aspect distance and unmatched hills, and reconcile the reported groups. Keep RAP shrub cover separate from tree cover. R3 should show canopy context alongside unchanged vegetation inputs and the modeled water and erosion response to armor. Report any unresolved differences without using them to tune cover.
