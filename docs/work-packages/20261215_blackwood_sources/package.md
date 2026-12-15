# Blackwood hillslope sources and flood water

**Completed 15 December 2026. Use the [five-hillslope forest assignment](forest/README.md) with the 0 °C threshold and reference channel parameters for subsequent Blackwood work.** Lowering the rain–snow threshold recovered much of the February 1986 flood. March still lacked water and sediment. The outcrop experiments reduced excess sediment on some days and deepened the deficit in major floods. The only production change is a Forest correction to the end of deposition. Rust already had the sign check.

## What the 586 hillslopes delivered

All 12 Rust histories start in January 1980. The control reproduced the calibrated hillslope HBP files and the corrected-width outlet series byte for byte. Watershed routing uses the daily sediment solver, corrected Bieger widths, K = 10⁻⁶ and critical shear 19 Pa. Each run uses the hourly hillslope calculations. The two phase variants change the rain–snow threshold across the basin for the entire history. The other variants change only the selected outcrops.

The [36 event windows](events.csv) come from the [interval study](../20261215_interval_channel/package.md). Hits use inclusive 0.5–1.5 times USGS suspended load. WEPP predicts total export. Training covers 1982–85 and the later comparison covers 1986 through 29 September 1992. These windows have already informed the investigation. They provide a sensitivity check and cannot independently validate a new fit. Mass is in metric tonnes.

| Treatment | Training hits / 19 | Later hits / 17 | Later low / high | Later events | Later all days | 25 Oct 1991 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Observed | — | — | — | 6,655 | 7,486 | 0.054 |
| Control | 5 | 7 | 6 / 4 | 2,254 | 9,474 | 143.1 |
| Conductivity floor 0.1 mm/h | 5 | 7 | 6 / 4 | 2,248 | 9,439 | 135.8 |
| Disable saturation adjustment | 7 | 6 | 7 / 4 | 2,177 | 8,773 | 1.0 |
| Set first horizon to 60 mm/h | 7 | 6 | 7 / 4 | 2,115 | 8,707 | 116.3 |
| Substitute forest rill erodibility | 5 | 8 | 6 / 3 | 2,087 | 8,938 | 116.9 |
| Substitute H534 management | 7 | 8 | 9 / 0 | 1,381 | 6,690 | 5.6 |
| −1 °C threshold | 6 | 7 | 5 / 5 | 3,110 | 10,408 | 159.9 |
| +1 °C threshold | 3 | 7 | 6 / 4 | 1,718 | 9,047 | 14.1 |

[All treatments](outlet.csv) include the combined conductivity edits, both directions of the soil and management swaps, and V9003 with the floor disabled. The five bare hills supplied 140.5 of the basin's 141.1 t of hillslope sediment on 25 October 1991. This date lies **outside** the event windows. H334 and H535 supplied 106.4 t. Replacing management on the five hills removed all four high misses but left nine low. The two 1986 floods together already accounted for 5,228 t of observed load. Management substitution lowered simulated export for those floods from 603 to 449 t. These controls show why a reduction in total bias or one more hit can be misleading.

[Sediment sources by stream order](orders/README.md) separates the 35 simulated events without observed overlap from all days outside measured events.

## Where the flood water went

![Daily flow and sediment at Blackwood Creek during the February and March 1986 floods](floods.png)

| Window and threshold | Starting SWE (mm) | SWE gain (mm) | Liquid input (mm) | Surface / lateral (mm) | Outlet / observed (million m³) | Export / observed (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| February, 0 °C | 467 | 490 | 131 | 38 / 42 | 2.15 / 6.00 | 398 / 2,374 |
| February, −1 °C | 279 | 347 | 275 | 124 / 89 | 5.72 / 6.00 | 1,193 / 2,374 |
| March, 0 °C | 930 | 133 | 110 | 33 / 28 | 1.63 / 4.48 | 205 / 2,854 |
| March, −1 °C | 568 | 80 | 162 | 57 / 49 | 2.85 / 4.48 | 471 / 2,854 |

The [water audit](floods.csv) weights OFE 1 by slope length times width across 26.66 km² of hillslopes. Precipitation stayed at 622 and 242 mm. The lower threshold reduced modeled net snow storage gain by 143 and 53 mm. Both trials still accumulated snow over both windows. Prior snow and soil stocks also differed by the start of each storm. The [daily series](days.csv) shows the flow maximum a day early in both trials. On 8 March the gauge reached a daily mean of 26.05 m³/s. The −1 °C run peaked at 11.61 m³/s on 7 March.

At −1 °C, February export **barely** entered the band at 50.25% of observed. March reached only 16.52%. Events 21, 22 and 25 became hits while 28, 30 and 33 left the band. [Daily discharge KGE](flow.csv) improved from 0.570 to 0.627 in the later period but fell from 0.557 to 0.500 during training. The later volume remained 23% low.

**Next action.** Check February and March precipitation phase and antecedent SWE against independent elevation-specific observations before selecting a threshold. Use the forest assignment for the five bare outcrops and examine spring channel detachment in the eight remaining unmatched windows. Keep channel parameters unchanged through those checks.

## Forest H535 failure and correction

Replay H535 from 1 January 1980. On **21 October 1989, Julian day 294, OFE 1, segment 2**, the model receives 28.7 mm precipitation. Native WAT reports 28.70 mm liquid and 18.06357 mm runoff. Rust produces 18.063566 mm runoff, reports 46.40654 kg/m sediment leaving the OFE and completes all 13 years. The parent stops before completing this day.

The native path is `contin.for:1075` → `hourly_route.for:99` → `route.for:490` → `enrich.for:278–282`. After DEPOS, ROUTE passes the downstream load to ENRICH. In a deposition region, downstream mass cannot exceed incoming mass plus lateral supply summed across the five particle classes.

| Nondimensional load | Value |
| --- | ---: |
| Routed downstream | 0.000859880995 |
| Sum of five available class supplies | 0.0003055227962 |
| Excess | 0.0005543581988 |

The [native diagnostic](failure.txt) shows 2.81446 times available supply. Forest correctly stops instead of reporting an infeasible allocation. The parent accepted a residual of −0.00046812 at x = 0.01 in hour 8. EROD restarted deposition and DEPOS carried it past the true exit, creating sediment on a subcritical segment. [Forest 34e0283d4](https://github.com/wepp-in-the-woods/wepp-forest/blob/34e0283d4494c29e029390b901684aee96f7c162/docs/work-packages/20261215_h535_deposition/package.md) now refines this negative residual on the existing bracket. ENRICH and the tolerance are unchanged. The bounded Forest driver and [Rust regression](../../../third_party/openwepp/erosion/erosion_continuity.rs) check the zero-inflow analytic exit at 0.0139761326094 and end load of 0.000304592138282. The corrected native load is 0.000304592162. Rust already applied the sign check.

All [59 paired histories](native.csv) completed. On the previously failing day the HBP 2.1 hourly surface payloads sum to 2,552.712891 m³ in both models and 14,599.4783 kg in Forest versus 14,599.4972 kg in Rust. All 406 outputs of the 58 other native histories were byte-identical before and after the patch. Across the paired histories, Rust totals differed from corrected Forest by at most 0.016% for surface volume and 0.025% for sediment. We matched by hill, calendar year and day, using the single OFE and zero surface export on non-event days. The table reports both totals and both values on each maximum absolute difference date to 12 significant digits.

The largest daily differences occurred on H535 on **26 October 1991**. Control surface volume was 6,563.68 m³ in Forest and 6,375.33 m³ in Rust. With adjustment off, sediment was 4,883.53 versus 5,456.57 kg. The [ELEMENT comparison](storm.csv) shows control day 298 agreeing to native precision on runoff and soil water. Day 299 received 60.9 mm in both models. Rust ended with 1.33 mm more soil water and 1.33 mm less runoff. With adjustment off, peak runoff differed by 0.148 mm/h. These differences also occur on the parent. Trace infiltration and hourly surface storage before attributing the residual to sediment routing.

The [calibration](../20261215_blackwood_calibration/package.md) supplies the rock25 run with Kcb 0.65, 0 °C rain–snow threshold, one-quarter bedrock conductivity, groundwater recession 0.04/day, hourly PM, HBP 2.1 and original frost flags. For this probe only, replace the V9002 version and policy row in p535.sol with `9003` and `1 'bare' 0 'sand loam' 0.1`. The archived bare sand loam lookup lists 0.1 mm/h. V9002 does not read this lower limit. See Forest `input.for:472–483`, `infpar.for:623–678` and Rust [soil.rs](../../../src/continuous/soil.rs). This is a controlled variant, not the archived soil. Two independent builds of Forest `a5f02931ca89433b8d3fd4cb1b79784edaabffb1` using the WQ builder with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` returned the same values and exit code 1. Rust was `52ebd9c2c0b48c85e15b1c668d958ac11a90e250`.

Run [reproduce.sh](reproduce.sh) from the Rust root. It recreates the inputs from the mounted `/wc1/runs/th/throbbing-sylvan` archive, checks [all twelve files](inputs.sha256) and expects the exact error. It accepts a calibration scratch root containing `bw/` and an optional `FOREST_HILL` executable. The runner prints the scratch directory first.

```sh
bash docs/work-packages/20261215_blackwood_sources/reproduce.sh
```

## Outcrop inputs and responses

The [hillslope table](hills.csv) reports Rust OFE 1 histories from January 1980 through December 1992, including the largest daily change against each hill's own reference. It uses unrounded Parquet output, displayed to 12 significant digits. Mass is gross detachment less deposition. A blank event field means no ELEMENT row. The native column records completion status. The HBP comparison above measures parity.

* H334 and H535 both use soil map unit 1652136, volcanic rock outcrop, disturbed bare sand loam and perennial bromegrass management. The archived 30 m subcatchment, NLCD and soil rasters align. Only 29 of 56 cells on H334 and 88 of 157 on H535 have land-cover code 31. Just 28 and 70 respectively have both code 31 and the modeled outcrop soil. The single-OFE inputs apply the dominant classes across each hillslope.
* On 25 October 1991 both started without snow. H334 received 74.9 mm precipitation, retained 18.725 mm as snow and had 56.175 mm liquid input. H535 received 71.4 mm as liquid. Effective conductivity was about 0.056 mm/h on both despite a 10 mm/h first horizon. The native ELEMENT rows report 51.936 and 62.733 mm runoff, 99.900% and 91.866% rill cover and 232.106 and 238.340 kg/m delivery. Rust reported 232.1066 and 238.3397 kg/m, or 31.4 and 75.0 t across their widths.
* On all five bare hills together, disabling only the saturation adjustment eliminated 25 October runoff and sediment. Across all 13 years sediment fell from 10,791 to 9,186 t. Substituting the neighboring H534 forest management file alone reduced delivery to 176.8 t over 13 years with 3.21 versus 3.57 million m³ of surface runoff. The same storm still generated 50.95 and 62.93 mm runoff on H334 and H535. Changing only the baseline rill erodibility to the forest value gave 8,728 t. Management affects multiple plant, residue and hydraulic inputs. The comparisons do not justify assigning forest to mapped rock or identify a unique cover correction.
* The 0.1 mm/h floor trial gave 10,681 t. The V9003 control with no floor reproduced the V9002 aggregate. An attempted zero baseline hillslope Kr is outside the Rust SCON input domain and is excluded.

## Reproduction and verification

Use the [calibration runner](../20261215_blackwood_calibration/run.sh) to generate CAL with `bw/`, `inputs.csv`, `check` and `widths/k1_s19/`. The same archive, Python environment and WQ source are required. Use the corrected Forest checkout for FOREST and a fresh location for WORK. From the Rust root run

```sh
pkg=docs/work-packages/20261215_blackwood_sources
py=/workdir/wepppy/.venv/bin/python
cargo test --workspace --locked
cargo build --release --locked
env -u WQ_RESEARCH_REV bash "$FOREST/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$WORK/bin"
"$py" -B "$pkg/../20261215_blackwood_calibration/widths.py" "$CAL/bw" "$WORK/corrected"
"$py" -B "$pkg/replay.py" "$CAL/bw" "$WORK" "$WORK/bin/wepp_hill"
"$py" -B "$pkg/evidence.py" "$WORK"
"$py" -B "$pkg/compare.py" "$WORK" "$CAL"
"$py" -B "$pkg/floods.py" "$WORK" "$CAL"
"$py" -B "$pkg/plot.py" "$WORK/report"
```

The native study uses the five bare hills and seven forested outcrop controls. Only the changed hills are regenerated in each source variant. H534 supplies forest management or soil and management together, and H334 supplies the reverse swap on seven forested hills. The two basin-wide phase sweeps are Rust only. The HBP reader comes from the [watershed review](../20261215_watershed_hourly_review/check.rs). The archive is supplementary to the standalone Forest case in `docs/work-packages/20261215_h535_deposition`.

This continuation reused the completed Rust histories and ran the missing routes, all corrected native cases and the 58 successful parent controls separately. The [parent reproducer](reproduce.sh) checks the expected failure. Rust source at `e6e59996705540a4d1dc1f0fd8537015b0c411c9` plus the test-only change built the same release SHA-256 `87806bf9107455f6725d15027849e5a5f5e57980d9bf245c72582114945a4e2e`. The corrected WQ hill SHA-256 was `99681d8b8937babc247dc8360ee871a4515a96ec4c4034f9de4fb6a580f79a6c`. The Rust workspace passed 443 tests with three opt-in agricultural and tile replay tests ignored.
