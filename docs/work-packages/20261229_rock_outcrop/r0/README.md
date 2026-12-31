# R0 · Cedar Creek outcrop inventory

29 December 2026 · Archived analysis complete · [Interactive inventory](inventory.html) · [R campaign](../package.md) · [Transition list](results/transitions.csv)

**Decision.** Carry the 64 majority hills through R1. Keep four additional hills with weaker receiver evidence as a separate group. Preserve the existing vegetation. The two identified soil-input problems warrant investigation even though runoff from the estimated rock footprint alone falls well short of the autumn discharge deficit. No model runs, production edits or new calibration were needed for R0.

## Transition cohort

A contact joins consecutive overland flow elements (OFEs) on the same hill. An entry requires different unique leading map units on the two sides. The receiver must lead with 61829 or 61859. Majority means strictly more than half of receiver pixels. No minimum rock percentage or slope change enters selection.

| Screen | 61829 contacts / hills | 61859 contacts / hills | Shared hills | Unique hills |
| --- | ---: | ---: | ---: | ---: |
| Majority receiver, every donor pixel forest | 7 / 7 | 56 / 54 | 790 | 60 |
| Majority receiver, assigned vegetation | 7 / 7 | 60 / 58 | 790 | 64 |
| All unique leaders, including plurality | 8 / 8 | 63 / 61 | 790 | 68 |

All [seven original records](../package.md#r1--full-cohort-and-terrain) match WEPP, TOPAZ and OFE order. Only a count was available for the other group. The all-forest screen reproduces 54, but historical membership and the original filter remain unverified. The [contact table](results/transitions.csv) preserves the count-compatible subset in `all_forest_origin`, the reported IDs in `reported_61829` and the corrected selection in `majority`. Filter on `mode` for the receiving unit.

- Hills 525, 553, 556 and 725 have 64.1%, 86.6%, 70.2% and 98.9% forest pixels upstream. All four have forest management. Retaining them avoids converting pixel purity into a physical requirement.
- The extra receivers are 133/3 (50.0%), 224/4 (44.4%), 396/2 (49.3%) and 792/2 (47.5%). The last enters 61829. Hill 733 enters a majority receiver from a plurality upstream. Requiring a majority on both sides would drop it.
- Hills 615 and 640 each enter 61859 twice. Hill 790 enters 61859 then 61829. Count contacts separately from hills. Sixty of the 67 majority contacts have some estimated rock on both sides. An entry often changes the share of rock already present.
- [All 1,040 adjacencies](results/adjacency.csv) include nonentries. [Exceptions](results/exceptions.csv) flag ties, 50% shares and selection differences. Eight OFEs tie, including single-OFE hills. Read `leading_keys` on a tie. The first sorted key in `mode` has no priority.
- Hill 1 is a separate historical diagnostic. Its single OFE has 4.22% estimated outcrop. It cannot serve as a rock-free control. Add terrain-matched controls during R1.

### Spatial support and direction

The [pixel crosswalk](results/pixels.csv.gz) uses zero-based row and column in the original [grids](results/grids.csv), one-based WEPP and OFE IDs, map-unit key, NLCD and D8 distance. [OFE records](results/ofes.csv) add TOPAZ, treatment, management and slope filenames, areas, lengths, leading units and capacities. [Footprints](results/footprints.csv) preserve counts for every map unit crossing each OFE.

Every one of the 192,583 hill pixels matches the [earlier terrain grid](../../20261227_subsurface_hydrology/d7b/regolith/README.md) after cropping. The 10 m UTM zone 10N grids have the same shape. TOPAZ origins differ from the soil and NLCD grids by 0.27 m east and 0.33 m south. Nearest centers preserve the original indices. Count whole pixels, exclude channels, and make no partial-pixel correction. No hill pixel lacks a unit or land-cover value. The 32 mapped Water pixels carry no assigned outcrop share.

Following TOPAZ FLOVEC from northwest code 1 to southeast code 9 gives 173,614 within-OFE steps, 11,773 steps to the next OFE and 7,196 exits to channel codes. Every path terminates. Distance sums 10 m orthogonal or 10√2 m diagonal steps to the first channel center. Mean distance decreases at all 1,040 contacts. The idealized slope-file distance from an OFE toe to the channel separately sums downstream segment lengths.

| [Hill area basis](results/hill_areas.csv) | Total m² | Use |
| --- | ---: | --- |
| Raster | 19,258,300 | Footprint shares |
| Project catalog | 19,258,267 | 33 hills differ by 1 m² from pixel counts |
| H.wat | 19,258,143.320 | OFE capacity and event depth |
| HBP 3.0 | 19,258,143.283 | GW8 passage and gauge control |

Model geometry redistributes area among OFEs. The largest absolute OFE difference is 938.6 m² on hill 187 OFE 1. The largest whole-hill difference is 61.86 m² on hill 719. Do not scale the measured hydrograph to close those differences.

## Survey audit

The 14 raster map units reduce to nine assigned units. All 864 hills use one unit throughout. Of 1,904 OFEs, 440 have a different unique raster leader. The [October component inventory](results/components.csv) contains 80 components totaling 100% in every unit, [179 horizons](results/horizons.csv) and [14 restriction records](results/restrictions.csv). Retain all restrictions by component. Blank fields mean unavailable. Depths are cm and survey conductivity is µm/s. [Prepared layers](results/layers.csv) use mm and mm/h.

The [September cache](results/cache_component.csv) predates the national extract. Join by map-unit key, name and representative component share. All 23 cached components match, including 21 flagged major in October and two minor Cryofibrists. The 57 additional components are minor. This project behaves like a truncated inventory, with exceptions to a major-only rule. Component and horizon IDs changed between vintages. The cache preserves [restriction kind](results/cache_corestrictions.csv) without depth. Keep [cached horizons](results/cache_chorizon.csv) and negative lookup tables separate. A failed lookup does not establish unrestricted soil.

| Unit | Footprint ha | Survey rock | Estimated rock ha |
| --- | ---: | ---: | ---: |
| 61859 Zygore–Rock outcrop | 378.74 | 25% | 94.6850 |
| 61857 Zygore | 609.09 | 6% | 36.5454 |
| 61829 Rock outcrop–Rubble land | 27.37 | 55% | 15.0535 |
| 61858 Zygore | 98.68 | 6% | 5.9208 |
| 61825 Aschoff | 90.39 | 2% | 1.8078 |

The five Rock outcrop components have surface lithic contacts and R horizons from 0 to 152 cm with missing K. The survey does not locate them within map units. Keep rubble land and rock fragments in soil separate. The cache omits the minor outcrops on 61825, 61857 and 61858, representing 44.27 ha by this calculation.

**Two producer paths lead to deep soil.** The archived build logs and source files are pinned in the [input manifest](results/inputs.sha256). On 61859 the builder found two components, selected Zygore 26818726 and retained three soil horizons after masking the organic surface. The 25% rock component 26818727 never became a separate surface. This unit supplies 393 OFEs on 131 hills, 21.48% of modeled area.

On 61829 the selected component 26818660 is itself rock outcrop. Both cache and October records show an R horizon with missing soil attributes. The producer filled horizon 80051212 with 66.8% sand, 7% clay, 7% organic matter and 55.5% rock. Its notes identify estimated bulk density and Rosetta2 conductivity, field capacity and wilting point. The output records 1.52 g/cm³ and 21.3038 mm/h. GW8 retains about 632 mm of pore capacity over a 1,520 mm profile. The 17 OFEs on eight hills all carry forest specialization.

The [WEPPpy source at 0f916a89a](https://github.com/rogerlew/wepppy/blob/0f916a89a/wepppy/soils/ssurgo/ssurgo.py#L1149-L1180) uses K below 2 µm/s after the first valid layer. It skips a low first layer as a restriction. Here the estimated K also exceeds that threshold. No reported October K in these 14 units is below 2 µm/s. The [7778 writer](https://github.com/rogerlew/wepppy/blob/0f916a89a/wepppy/soils/ssurgo/ssurgo.py#L1608-L1618) raises a final depth below 210 mm to 210 then rounds up by 200 mm. Neither rule can express zero mineral depth. The 61829 producer file ends at 1,600 mm. [D7b preparation](../../20261227_subsurface_hydrology/d7b/cedar.py) restores 1,520 mm and removes the forest K override. The material error persists. The September producer revision is unknown. Its actual outputs and build notes take precedence over later source inspection. The local Rosetta branch at `74df7e3d8` changes only the import in this module.

**Cover stays fixed.** The archived `nlcd/ever_forest/2024` grid has 98.31% forest pixels (41–43), 94.48% on 61829 and 97.14% on 61859. No pixel is class 31. The project records 847 evergreen, two mixed forest, one shrub and 14 woody wetland hills. No OFE carries Armored Bare. The [cover note](../cover.md) retains the exploratory RAP and MRLC comparisons for R1. R0 verifies Cedar NLCD only. Independent terrain matching and the Blackwood comparison remain open.

## Storage and flood attribution

Within each OFE sum the fraction of pixels in each map unit times its October outcrop component share. Multiply that fraction by each original profile capacity and modeled area. Divide by total modeled area. The [three weighting cases](results/storage.csv) distinguish assigned map units (8.361%), overlay on model areas (7.997%) and exact raster weighting (154.0125 ha, 7.997%). The overlay removes 80.245 mm of saturation capacity, 21.853 mm at field capacity, 8.706 mm at wilting point and 58.391 mm of drainable capacity. The historical assignment alone would remove 83.324 mm of saturation capacity. These are zero-mineral-storage sensitivities. Fracture storage, vegetation response and antecedent water remain unresolved.

For each seven-day window use local H.wat RM in mm times estimated rock area. Subtract the corresponding hill-area share of existing surface and lateral exports. Use terminal Q over **full hill area** and terminal latqcc over **terminal OFE area**. Never sum throughflow across OFEs. Preserve positive and negative differences. Convert gauge volume to basin mm over H.wat area. This screen assumes immediate delivery, area-proportional displacement and unchanged groundwater. It cannot capture upstream interception or downstream reinfiltration.

| Basin mm | Observed | GW8 | Signed deficit | Gross | Existing surface | Existing lateral | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oct 24–30, 1994 | 181.24 | 25.02 | 156.22 | 24.76 | 0.73 | 1.01 | 23.02 |
| Nov 22–28, 1999 | 375.28 | 137.16 | 238.12 | 28.46 | 10.35 | 2.96 | 15.16 |
| 23 autumn windows | 4,218.35 | 2,336.75 | 1,881.60 | 410.02 | 141.45 | 59.19 | 209.38 |

Only the week centered on 28 November 1995 had enough gross supply to cover the deficit. The aggregate net screen is 11.13%. [Existing receiver inflow](results/arrivals.csv) includes 60.88 mm on 149/5 and 53.84 mm on 793/2 during November 1999. These are receiver depths. Adding them to the screen would double count water without a paired experiment. Use the contrasting terminal and interior locations to examine connectivity in R1–R2.

## Control histories

- [GW8 Map-f100](../../20261228_groundwater/gw8/methods.md) is primary. The full hill generator is `babcf255` and the final router is `831319f3`. The archived v2 runs use distributed D6, hourly Harder–Pomeroy at 0 °C offset, hourly single-layer pack, albedo 0.5, frost, gridMET ×1.00 and Kcb 0.80. Preserve initial saturation 0.75, per-layer anisotropy and mapped basal K. HBP 3.0 supplies 371 channels with MC4, unchanged R3 and local groundwater return at 100 mm capacity and 30 days turnover. Deep loss is zero.
- Verify the binary pair, prior GW8 manifests and all 864 pass hashes. The [balance](results/balance.csv) compares 237,667,682.555 m³ HBP recharge against 237,667,682.846 m³ from exported Dp and OFE areas. The 0.291 m³ difference is consistent with output precision. Maximum daily basin residual is 0.062 m³. R0 reuses GW8's router ledger and independently reduces daily gauge volume. It does not requalify sediment or regenerate passes.
- [D7b A](../../20261227_subsurface_hydrology/d7b/factorial/README.md) at `ae3db413` and [prior Rust](../../20261228_groundwater/gw01/controls.md) at `e9065ccf` agree on every archived daily discharge. Historical `wepp_260430` comes from the project's recorded executable identity and its separate EBE outlet series. The historical binary digest is unavailable here. Treat these as whole-run comparisons.
- [Daily data](results/daily.csv) cover 8,766 days from 1980–2003. The [USGS 14139700 archive](../../20261214_cedar_calibration/gauge.py) contributes 7,942 comparison days from 1 January 1982 through 29 September 2003 after initialization, including 304 estimated days. Recheck observations and flags against the original daily table and [N5 masks](../../20261226_hourly_snowpack/n5/masks.csv). Estimates remain in the primary fit. They provide seven days across the selected autumn windows.
- Retain [N5 centers](../../20261226_hourly_snowpack/n5/freeze.py). Each pool (1982–94 and 1995 through the observation end) supplies 50 centers by descending discharge, earlier ties first, excluding the first and last three days and spacing centers at least seven days apart. [Windows](results/events.csv) do not overlap. [Event results](results/event_fit.csv) use same-day discharge and best within ±1 day, closest then earlier on ties. Misses fall strictly below half the observed peak. Volumes are m³ for days −3 through +3 and recession days +1 through +3. All rates and MAE are m³/s.
- [Daily scores](results/scores.csv) reproduce GW8 NSE 0.56493, KGE 0.74989 and +2.04% volume bias. GW8 misses 26 of 100 peaks and 12 of 23 autumn peaks. Native misses nine autumn peaks but has a larger autumn volume deficit (49.6% versus 44.6%). The historical inputs differ. The comparison cannot isolate a soil mechanism.

## Reproduction

Use the [project Python](../../../python.md) with the analysis environment. The recorded reduction used Python 3.12.3, pandas 3.1.2, DuckDB 1.5.6 and the scratch additions below. Read the original September SQLite file and WAL only through a temporary copy. Use the October 1 national GeoPackage in immutable mode. The national input is identified by release and the extracted component, horizon and restriction tables in the output digest list. The full 110 GiB GeoPackage is outside the file hash inventory.

```sh
D=docs/work-packages/20261229_rock_outcrop/r0
R=$(mktemp -d /workdir/scratch/cedar-r0.XXXXXXXX)
PY=$PWD/.venv/bin/python
uv pip install --python "$PY" --target "$R/lib" numpy==2.6.0 rasterio==1.5.2 playwright==1.66.1
export PYTHONPATH="$R/lib"
"$PY" -B "$D/inventory.py" /wc1/runs/wa/warming-championship \
  /workdir/scratch/forest-gw8.cUfVUdSA \
  /workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg "$R/results"
diff -qr "$D/results" "$R/results"
(cd "$D" && sha256sum -c evidence.sha256)
(cd "$D/results" && sha256sum -c outputs.sha256)
"$PY" -B "$D/report.py"
"$PY" -B "$D/browser.py" ~/.cache/ms-playwright/chromium_headless_shell-1217/*/chrome-headless-shell "$D/inventory.html"
```

[Reduction](inventory.py) writes the 5,265 original file digests with logical roots `project`, `gw8` and `packages` (this repository's docs/work-packages). The [output hashes](results/outputs.sha256) include that list. [Report generation](report.py) uses only frozen tables and the shared theme. [Browser checks](browser.py) accept a standalone file or served URL and exercise desktop and phone widths, keyboard controls, raster selection, hydrographs and downloads. The full extraction is manual. No project database, configuration or production caller is modified.
