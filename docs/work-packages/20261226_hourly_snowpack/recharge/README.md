# Where Cedar’s autumn rain goes

26 December 2026 · [Snowpack package](../package.md) · [Prior soil comparison](../rain/README.md) · [Reproduction](#reproduction)

**The flood deficit begins on the hillslopes.** On 27 October 1994, Cedar received 142.4 mm of liquid and stored 139.7 mm in soil. On 25 November 1999 it stored 140.5 of 176.3 mm. Both distributed legacy events opened without snow or soil ice. The hourly pack gave almost the same outlet flows. Keep the snow candidate fixed.

The strongest leads are how the soil files prescribe surface conductivity, how the frost setting modifies it even on warm days and how much of the deep rocky profile is available to store water. The recovered calculations follow the implemented rules. We found no new confirmed code defect.

## The receiving water balance

[Daily delivery and gauge flows](delivery.csv) · [Distributed hillslope profiles](profiles.csv)

| Distributed legacy | 27 Oct 1994 | 25 Nov 1999 |
| --- | ---: | ---: |
| Opening soil water, mm | 438.19 | 808.55 |
| Room to modeled porosity, mm | 711.66 | 341.31 |
| Liquid supply, mm | 142.43 | 176.25 |
| Increase in soil water, mm | 139.72 | 140.53 |
| Surface delivery, mm | 0.15 | 27.18 |
| Lateral delivery, mm | 0.63 | 4.84 |
| Baseflow, mm | 0.91 | 1.40 |
| Total delivered to channels, mm | 1.69 | 33.42 |
| Net channel plane contribution, mm | +0.50 | +0.64 |
| Change in reach storage, mm | +0.08 | +0.80 |
| Outlet depth over modeled hillslopes, mm | 2.11 | 33.26 |
| Modeled daily mean, m³/s | 0.47 | 7.41 |
| USGS 14139700 daily mean, m³/s | 22.12 | 42.76 |

Channel delivery plus plane contribution less the change in reach storage matches routed discharge within 0.000025 mm on all 56 case-days. Moving the peak by one day cannot supply the missing volume. Over the seven days centered on each storm, daily discharge averaged 0.40 versus 5.77 m³/s observed in October and 2.73 versus 11.95 m³/s in November. On 26 October another 124.56 mm of rain had already fallen. The October control was selected from the earlier fitting period for its large response to the soil rule. November is in validation.

## How the upper soil transmits a flood

[Hourly pathways](paths.csv) · [Hill 1 by hour](hours.csv) · [Hill 1 by layer](layers.csv)

These are complete standard legacy histories. The scratch comparison restores only the pre-`f0452aab` interior transfer limit. Values are equivalent mm over all hillslope area. The 200 mm boundary separates the two surface cells from the rest of the profile.

| Depth, mm | Oct current | Oct former | Nov current | Nov former |
| --- | ---: | ---: | ---: | ---: |
| Opening room in top 200 mm | 69.66 | 16.95 | 62.47 | 21.23 |
| Down less up across 200 mm | 141.24 | 41.04 | 135.06 | 37.84 |
| Storage gain at 0–200 mm | 0.57 | 0.37 | 11.44 | 13.43 |
| At 200–1,000 mm | 30.21 | 38.33 | 81.25 | 21.79 |
| At 1,000–1,600 mm | 84.99 | 1.43 | 48.44 | 13.75 |
| At 1,600–1,800 mm | 24.04 | 0.29 | 0.01 | 0.05 |
| Direct surface flow leaving hills | 0.00 | 0.00 | 0.93 | 3.50 |
| Soil return leaving hills | 0.11 | 97.64 | 27.05 | 115.20 |

Most of the old flood was **soil return** after entry. The [former expression](../../20261223_blackwood_diagnosis/lateral/availability/adoption.md) divided the available excess by 24 as well as converting the conductivity. It kept upper cells wetter before the storm and throttled transfer during it. The corrected expression leaves more room for the next hour. Retain the correction.

On hill 1 the second hour in October delivered 57.04 mm after interception. The distributed solve admitted 52.70 mm and moved 30.07 mm down across 200 mm. In hour three it admitted 30.07 mm and moved 45.43 mm down, drawing on existing storage. No surface water left this hill. Standard admitted the entire 57.04 mm in hour two. With the former limit it moved only 2.35 mm across 200 mm and returned 40.25 mm to the surface that hour.

**Track net movement.** The [soil update](../../../../src/continuous/soil.rs) transfers water downward before moving overcapacity water back up. On hill 1 in November the bottom cell received 777.60 mm gross and sent 776.45 mm back up. Deep drainage took 1.15 mm. The cell gained 0.001 mm. Adding gross transfers would repeatedly count the same storage. The storage and transfer rows describe internal movement. Upstream surface return can enter the next OFE, so only terminal exports belong in the channel budget.

Distributed and standard can deliver similar volumes by different paths. Across the same 87 traced hills in November, distributed delivered 25.61 mm direct and 0.54 mm return. Standard delivered 0.42 and 26.63 mm. Distributed constrains entry during routing and restores available space after each hourly update. Standard applies a separate storm calculation before hourly redistribution. This distinction matters when interpreting rapid flow.

## Two soil assumptions to check

### Conductivity at the surface

[Original and processed soil files](sources.csv) · [Paired watershed context](contrast.csv)

The archived WEPPpy forest migration specifies `avke -> 100` for 1,882 OFEs covering 99.25% of Cedar. Map unit 61857 on hill 1 begins with a 32.4 mm/h horizon extending to 330 mm in the original file. The forest file inserts a 100 mm/h surface over the first 200 mm. The [frost-enabled deck](../../20261214_cedar_calibration/frost/README.md) then sets KSFlag to 1. With a thawed surface, [Forest](../../../../src/continuous/frost.rs) adjusts conductivity for sealing, cover, rain and crop before applying wet-layer limits. This effective storm value is separate from the conductivity used to redistribute water between cells.

| Standard legacy, area weighted | Oct 1994 | Nov 1999 |
| --- | ---: | ---: |
| Original first horizon K, mm/h | 54.48 | 54.48 |
| Staged first horizon K, mm/h | 99.66 | 99.66 |
| Effective storm K, mm/h | 316.56 | 367.24 |
| Climate storm peak intensity, mm/h | 50.46 | 42.66 |
| Area where peak exceeds original K | 64.9% | 43.7% |
| Area where peak exceeds staged K | 1.5% | 0.3% |
| Area where peak exceeds effective K | 0.0% | 3.9% |

Compare each OFE before weighting. The original first horizons differ in thickness. None of these comparisons simulates an alternative infiltration rate. Suction, storage, intensity history and runon still matter. The modeled storms used disaggregated daily gridMET inputs with mean durations of 11.52 and 18.45 hours. No local subdaily rainfall record was available in the studied deck to validate those intensities or the assumed storm clock.

### Storage in deep, rocky soil

Forest `b96bfced`, `src/input.for` lines 576–603, adds 200 mm to avoid dropping the last layer and caps depth at 1,800 mm. [Rust follows this rule](../../../../src/continuous/soil.rs). In Cedar, 1,823 OFEs covering 94.57% of modeled area extend from 1,600 to 1,800 mm. The others already specify 1,800 mm. The extension alone gained 24.08 basin mm in October and just 0.007 mm in November. The gain includes only the extended profiles. A shallower run would also alter prior soil moisture and drainage.

Forest `src/scon.for` lines 226–305 derives a fine-earth volume fraction (CPM) from rock mass and density. It scales field capacity and wilting point, while the pore limit uses bulk density and trapped air. As a diagnostic, multiplying each cell’s storage limit by its CPM gives 645 mm across Cedar compared with 1,150 mm in the model. The diagnostic assumes a fine-earth density basis and nonporous fragments. [NRCS guidance on soil properties, sections 618.6–7](https://directives.nrcs.usda.gov/sites/default/files2/1725389482/Part%20618%20Subpart%20A%20%E2%80%93%20General%20Information.pdf#page=13) explains why fragment volume and porosity matter for available water. The calculation here concerns saturation storage. Local fragment porosity, connected pores and the density basis require verification. **Do not subtract 505 mm from the profile or convert it into runoff.**

## What separates the basins?

Use distributed H–P and the hourly pack for this comparison. Select the two largest daily liquid supplies in each basin over 1 January 1995 to 29 September 2003. The selection uses simulated forcing, independent of the gauge error.

| Basin and day | Effective K, mm/h | Opening room, mm | Liquid, mm | Soil gain, mm | Surface + lateral, mm | Observed / modeled m³/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar 6 Feb 1996 | 231 | 97 | 164 | 63 | 90 | 19.40 / 16.54 |
| Cedar 25 Nov 1999 | 352 | 338 | 179 | 142 | 34 | 42.76 / 7.39 |
| Blackwood 17 Nov 1996 | 56 | 475 | 156 | 149 | 4 | 2.01 / 0.65 |
| Blackwood 1 Jan 1997 | 55 | 74 | 267 | 35 | 229 | 56.63 / 69.23 |

Blackwood’s staged V7778 hillslopes all have KSFlag 0. Its modeled soil averages 999 mm deep and holds 582 mm at the pore limit. The January flood already overshoots the daily gauge. Both basins can also absorb most of a large early storm. The storms differ in timing, snow supply and opening water. Four selected days cannot establish the correct storage or conductivity treatment.

## Next decision

1. Verify whether the prepared forest surface K already represents cover and whether the warm rain adjustment was intended for that input. In scratch, separate the adjustment from frost by retaining the thermal state calculation. Compare the archived migration and the original top horizons separately. Check changes in vertical transfer as well as intake. Keep the corrected percolation rule.
2. Independently reconcile fine-earth density, rock mass, fragment pore volume, effective rooting depth and measured soil moisture with the profile limits. Check the 200 mm extension separately. Test one cause at a time over complete histories. Include summer depletion, annual ET and recession in the checks.
3. Require the same scientific rule across basins and the [Blackwood safeguards](../qualification.md#shared-melt-physics-and-blackwood-protection). Hold experiments for review. No new user option, fitting, physics change or sediment comparison is proposed here.

## Reproduction

Use the offline [N5 archive](../n5/methods.md) and the completed [former-limit comparison](../rain/README.md#evidence-and-reproduction). The example paths refer to the study host. To relocate the archive, place the former-limit outputs and its aggregate Parquet under the archive’s `rain` directory. Run from the repository root with the [project Python environment](../../../python.md).

```bash
set -eu
a=docs/work-packages/20261226_hourly_snowpack/recharge
archive=/home/workdir/blackwood.snowpack.1000/n5
source_dir=/wc1/runs/wa/warming-championship/soils
work=$(mktemp -d /workdir/recharge.XXXXXXXX)
py=$PWD/.venv/bin/python
"$py" -B "$a/observe.py" "$work/build"
"$py" -B "$a/observe.py" "$work/former" former
"$py" -B "$a/replay.py" "$archive" "$work" 31 D-legacy S-legacy
"$py" -B "$a/replay.py" "$archive" "$work" 17 former
"$py" -B "$a/basin.py" "$archive" "$work" "$work" 12
"$py" -B "$a/support.py" "$archive" "$work" "$work" "$source_dir" 12
"$py" -B "$a/trace.py" "$archive" "$work" "$work" D-legacy S-legacy former
for file in "$a"/*.csv; do cmp "$file" "$work/${file##*/}"; done
```

* [Observer](observe.py) builds Rust `69ba651b` in scratch and records both days from full 1980–2003 histories. [Replay](replay.py) verified 864 standard passes against N5, 864 against the earlier scratch test and 87 distributed against N5. Distributed hourly detail uses hills 1, 11, …, 861, covering 178 OFEs and 8.81% of modeled area. The systematic sample checks the path on matched hills. Use the complete distributed daily results for basin conclusions.
* [Daily calculations](basin.py) use all 864 distributed hills, including the original −2 °C RST and calibrated bedrock and groundwater coefficients. [Cross-checks](support.py) also read all 601 Blackwood hills through the archived 1980–2025 run. N5 Both retains zero H–P offset, 0.50 albedo, smoothed temperatures and S12 precipitation ×1.20 at Blackwood. Keep the gauge catchment and model areas separate. Cedar’s mapped basin is about 5.9% smaller. No flow rescaling was used.
* [Flux reconstruction](trace.py) subtracts the storage change above each boundary from the soil input immediately after percolation. It recovers upward spill from the bottom up before drainage. Both legacy storm days were unfrozen. The last interface agreed with independently recorded deep drainage within 0.00006 mm per hour. Terminal surface plus return and lateral depths matched the corresponding PASS terms within 0.001 mm. Layer closes precede root uptake. Distributed sample differences from WAT were bounded by reported plant ET plus 0.001 mm. Maximum post-drain difference was 0.281 mm rounded upward. WAT remains authoritative for daily stocks.
* Depths are mm, rates mm/h and percentages on a 0–100 scale. In `paths.csv`, `outlet_` columns use only terminal OFEs normalized by contributing hillslope area. Other fluxes average all local OFEs and can include internal transfers. `extension_` counts only the 1,600 mm inputs. `over_dense` averages positive excesses over the nonporous diagnostic at opening and after drainage. In `hours.csv`, hour 1 begins at midnight and `sat400` is liquid above wilting point divided by capacity above wilting point for the 200–400 mm cell. In `profiles.csv` map-unit export means associate each OFE with its entire hill’s export. They do not partition that export among individual sources. Daily discharge is m³/s. Source and migrated soil file hashes are SHA-256.
