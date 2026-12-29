# Forest cover on outcrop-bearing map units

29 December 2026 · [R campaign](package.md) · R0, R1 and R3 evidence note

**Decision.** Keep existing forest management and vegetation cover. Estimate exposed rock from geological evidence and evaluate surface armor independently. Tree crowns can extend beyond their rooting area. Within an OFE, canopy and rock can overlap in plan view. Do not enforce `canopy_fraction ≤ 1 − exposed_rock_fraction`, multiply canopy by soil fraction or infer bare land from a rock majority.

The operator supplied the following exploratory results from a separate investigation. The [R1 reconstruction](#r1-reconstruction) below revisits the raster overlays and matching. Retain the distinct spatial units and denominators below. Neither survey polygons nor classified pixels locate individual trees relative to exposed rock.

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

## R1 reconstruction

29 December 2026 · [Interactive comparison](r1/hillslopes.html#cover) · [Recomputed means](r1/results/cover_summary.csv) · [Matches](r1/results/cover_pairs.csv)

R1 recovered the reported categorical forest shares on majority-rock units to the displayed precision. See the [Cedar](r1/results/cedar_nlcd.csv) and [Blackwood](r1/results/blackwood_nlcd.csv) counts for the archived ever-forest layer and four annual NLCD C1V1 layers. The archived project has 94.48% forest cover on these units at Cedar and 40.59% at Blackwood. Cedar had no class 31 pixel on majority-rock units in any of the five layers. This screen uses SSURGO raster membership. Survey rock percentages remain component estimates.

For the continuous-cover comparison, use the historical **hill assignment** for soil and land cover (forest classes 41–43). Count project pixels for area. Distinguish no recorded outcrop, minor only, at least one major outcrop component up to 50% total and above 50% total. Exclude two Blackwood forest hills with incomplete survey shares from these four groups. Average RAP tree and shrub separately. Match within 100 m elevation and 10 slope percentage points using the same wrapped aspect distance as [R1](r1/README.md#cohort-and-controls), omitting length and area in this vegetation screen. Allow reuse. Weight paired differences by the rocky hill’s area. Historical cover averages nine annual samples per hill, 1995–2003.

| Forest assignment | Supported / total | Unique controls | MRLC tree Δ | RAP tree Δ | RAP shrub Δ | Historical RAP tree Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar mixed | 130 / 130 | 57 | −0.82 | +2.01 | +0.05 | +3.04 |
| Cedar dominant | 8 / 8 | 7 | −6.50 | −7.78 | +0.56 | −8.10 |
| Blackwood mixed | 110 / 111 | 59 | −6.34 | −8.50 | −1.05 | −7.54 |
| Blackwood dominant | 7 / 7 | 6 | −18.55 | −21.97 | −0.03 | −20.65 |

Values are percentage points. The R1 area means on dominant units were 70.37% MRLC and 81.03% RAP at Cedar, 28.81% and 31.14% at Blackwood. The earlier continuous-cover estimates and matched differences do not reproduce exactly. For example, the historical Cedar dominant difference was previously −11.4 points. The previous pixel samples and match identities were unavailable, so the differences cannot be attributed to a particular step. Both assessments support retaining the assigned vegetation. Keep the small group sizes, reuse and differences between instruments visible during R3.

[Sampling code](r1/cover.py) uses the project hill mask and pixel centers from the archived NLCD transform, retaining the [R0 alignment convention](r0/README.md#spatial-support-and-direction). Sample the containing source cell after coordinate transformation. The [MRLC 2021 canopy layer](https://www.mrlc.gov/downloads/sciweb1/shared/mrlc/metadata/nlcd_tcc_conus_2021_v2021-4.tif.html) uses the 30 m WCS display grid in EPSG:3857. [RAP vegetation cover](https://rangelands.app/products) uses v3 bands 5 and 6. Source manifests for [Cedar](r1/results/cedar_sources.csv) and [Blackwood](r1/results/blackwood_sources.csv) hash complete project files and the ordered sampled arrays for external layers. The [Cedar](r1/results/cedar_shares.csv) and [Blackwood](r1/results/blackwood_shares.csv) component extracts pin the October survey rows used here.

For an optional raw rebuild, substitute the following for copying the frozen cover tables in the [manual replay](r1/README.md#reproduction). Use a new scratch directory for changed source data. Compare the regenerated source manifests and tables with the recorded hashes before interpretation.

```sh
B=/wc1/runs/gr/graceful-ratification
N=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
"$PY" -B "$D/cover.py" Cedar "$C" "$N" /wc1/geodata/nlcd "$R"
"$PY" -B "$D/cover.py" Blackwood "$B" "$N" /wc1/geodata/nlcd "$R"
```
