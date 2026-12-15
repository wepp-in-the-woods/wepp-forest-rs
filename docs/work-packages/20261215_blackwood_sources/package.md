# Blackwood hillslope sources and flood water

**Paused at a reproducible native Forest failure, 15 December 2026.** The archived V9002 controls completed for all twelve volcanic outcrop hillslopes. On H535 the experimental V9003 conductivity floor case stopped in the native hillslope solver before the investigation reached watershed comparisons. No production inputs or model code changed.

## First failure and invariant

Replay H535 from 1 January 1980. On **21 October 1989, Julian day 294, OFE 1, segment 2**, the model receives 28.7 mm precipitation. Native WAT reports 28.70 mm liquid and 18.06357 mm runoff. Rust produces 18.063566 mm runoff, reports 46.40654 kg/m sediment leaving the OFE and completes all 13 years. The native failure prevents a same-day sediment comparison on this variant.

The native path is `contin.for:1075` → `hourly_route.for:99` → `route.for:490` → `enrich.for:278–282`. After DEPOS, ROUTE passes the downstream load to ENRICH. In a deposition region, downstream mass cannot exceed incoming mass plus lateral supply summed across the five particle classes.

| Nondimensional load | Value |
| --- | ---: |
| Routed downstream | 0.000859880995 |
| Sum of five available class supplies | 0.0003055227962 |
| Excess | 0.0005543581988 |

The [native diagnostic](failure.txt) shows 2.81446 times available supply. Forest correctly stops instead of reporting an infeasible allocation. The first incorrect upstream operation remains unisolated. Rust completion alone does not prove its segment result is correct. Do not relax the supply check.

The [calibration](../20261215_blackwood_calibration/package.md) supplies the rock25 run with Kcb 0.65, 0 °C rain–snow threshold, one-quarter bedrock conductivity, groundwater recession 0.04/day, hourly PM, HBP 2.1 and original frost flags. For this probe only, replace the V9002 version and policy row in p535.sol with `9003` and `1 'bare' 0 'sand loam' 0.1`. The archived bare sand loam lookup lists 0.1 mm/h. V9002 does not read this lower limit. See Forest `input.for:472–483`, `infpar.for:623–678` and Rust [soil.rs](../../../src/continuous/soil.rs). This is a controlled variant, not the archived soil. Two independent builds of Forest `a5f02931ca89433b8d3fd4cb1b79784edaabffb1` using the WQ builder with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` returned the same values and exit code 1. Rust was `52ebd9c2c0b48c85e15b1c668d958ac11a90e250`.

Run [reproduce.sh](reproduce.sh) from the Rust root. It recreates the inputs from the mounted `/wc1/runs/th/throbbing-sylvan` archive, checks [all eleven files](inputs.sha256) and expects the exact error. It accepts a calibration scratch root containing `bw/` and an optional `FOREST_HILL` executable. The runner prints the scratch directory first.

```sh
bash docs/work-packages/20261215_blackwood_sources/reproduce.sh
```

## Evidence available before the stop

The [hillslope table](hills.csv) reports Rust OFE 1 histories from January 1980 through December 1992, including the largest daily change against each hill's own reference. It uses unrounded Parquet output, displayed to 12 significant digits. Mass is gross detachment less deposition. A blank event field means no ELEMENT row. The native column records completion status, not parity. Cases not started when the suite stopped are marked separately.

* H334 and H535 both use soil map unit 1652136, volcanic rock outcrop, disturbed bare sand loam and perennial bromegrass management. The archived 30 m subcatchment, NLCD and soil rasters align. Only 29 of 56 cells on H334 and 88 of 157 on H535 have land-cover code 31. Just 28 and 70 respectively have both code 31 and the modeled outcrop soil. The single-OFE inputs apply the dominant classes across each hillslope.
* On 25 October 1991 both started without snow. H334 received 74.9 mm precipitation, retained 18.725 mm as snow and had 56.175 mm liquid input. H535 received 71.4 mm as liquid. Effective conductivity was about 0.056 mm/h on both despite a 10 mm/h first horizon. The native ELEMENT rows report 51.936 and 62.733 mm runoff, 99.900% and 91.866% rill cover and 232.106 and 238.340 kg/m delivery. Rust reported 232.1066 and 238.3397 kg/m, or 31.4 and 75.0 t across their widths.
* On all five bare hills together, disabling only the saturation adjustment eliminated 25 October runoff and sediment. Across all 13 years sediment fell from 10,791 to 9,186 t. Substituting the neighboring H534 forest management file alone reduced delivery to 176.8 t over 13 years with 3.21 versus 3.57 million m³ of surface runoff. The same storm still generated 50.95 and 62.93 mm runoff on H334 and H535. Changing only the baseline rill erodibility to the forest value gave 8,728 t. Management affects multiple plant, residue and hydraulic inputs. The comparisons do not justify assigning forest to mapped rock or identify a unique cover correction.
* The Rust-only 0.1 mm/h floor trial gave 10,681 t. Treat this as provisional given the native failure. The V9003 control with no floor reproduced the V9002 aggregate. An attempted zero baseline hillslope Kr is outside the Rust SCON input domain and is excluded.

## Resume

The [study driver](replay.py) takes the calibration scratch `bw` directory, a fresh workspace and the native hill binary. First use the calibration package's `widths.py` to create `WORK/corrected`. Run the driver with trailing arguments `cool warm` for the separate −1 and +1 °C phase histories and with the remaining case names for the source study. The [summary script](evidence.py) reads the resulting workspace. The source driver propagates native failures. Phase runs completed but their flood balances have not been assessed. The full source network comparisons at 19 Pa with corrected widths remain pending.

**Next action.** Once authorized for Forest, capture the failing hourly call and segment inputs on the pinned H535 history, reproduce them in the production routines and compare Rust under identical inputs. Check whether the defect persists on the remote default branch. Resume the source and flood comparisons after resolving that discrepancy. Scratch evidence from this run is under `/home/workdir/forevent.KSbzKoLP/wscompare/outcrop`.
