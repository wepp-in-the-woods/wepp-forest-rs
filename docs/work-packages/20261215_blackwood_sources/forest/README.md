# Blackwood forest assignment on bare volcanic rock

**Use this assignment for subsequent Blackwood studies.** On 15 December 2026 we changed H334, H535, H547, H550 and H556 from Barren Land (31) to Evergreen Forest (42) in a private copy of the calibrated study deck. The [assignment table](assignment.csv) also lists the TOPAZ IDs for a WEPPcloud land-use edit. The archived project, global Disturbed settings and other map units remain unchanged.

Forest represents the working assumption that rock protects much of the ground from erosion. The assignment makes no claim about actual tree cover. The hillslopes contain mixed land cover and the model applies one management to each. To reproduce the treatment, assign the five TOPAZ IDs to Evergreen Forest and rebuild management and Disturbed soils. All seven existing forest slopes on soil 1652136 have identical management files and identical soil files. We used H534 as the template, preserving each recipient's climate, slope, width and routing.

| Input | Original | Forest |
| --- | ---: | ---: |
| Management | GeoWEPP/grass.man | UnDisturbed/Old_Forest.man |
| Surface conductivity (mm/h) | 10 | 60 |
| Saturation adjustment | On | Off |
| Rill erodibility (s/m) | 0.0001 | 0.00008 |
| Input critical shear (Pa) | 2 | 2 |
| Interrill erodibility (kg s/m⁴) | 400,000 | 400,000 |
| Restrictive-layer conductivity (mm/h) | 0.0025 | 0.0025 |

The calibrated Kcb of 0.65, 0 °C snow threshold, 0.25 restrictive-layer multiplier and 0.04/day recession remain in place. Channel settings remain corrected Bieger widths, 19 Pa and K = 10⁻⁶. This treatment uses the project's existing Disturbed forest settings. No historical Tahoe coefficients were imported. Across 1980–92 the five hills delivered 10,791 t originally, 177 t with [management alone](../hills.csv), and 39 t with the full assignment. Their surface runoff changed from 3.57 to 2.27 million m³ with the full assignment. The result includes a hydrologic response and cannot isolate armoring.

## What changed from 1986 through 29 September 1992

| Quantity | Original | Forest | Observed |
| --- | ---: | ---: | ---: |
| Unmatched simulated windows | 35 | 8 | — |
| Five hills on the original 161 unmatched days (t) | 1,177.7 | 1.0 | — |
| Outlet on the same 161 days (t) | 2,174.8 | 976.5 | 205.6 |
| All days outside observed windows (t) | 7,219 | 5,250 | 831 |
| All 17 observed windows (t) | 2,254 | 1,371 | 6,655 |
| February and March 1986 floods alone (t) | 603 | 444 | 5,228 |
| Entire period (t) | 9,474 | 6,621 | 7,486 |
| Event hits within ±50% | 7 | 8 | 17 windows |
| Events low / high | 6 / 4 | 9 / 0 | — |
| Combined discharge (million m³) | 116.87 | 116.46 | 153.41 |
| Daily discharge KGE | 0.570 | 0.567 | — |

![Comparison of simulated and observed sediment on fixed event dates](windows.png)

The [event comparisons](events.csv) show that all four high misses moved into the band, while events 30, 34 and 35 fell below it. The [period scores](scores.csv) show 5 to 7 hits among 19 training events. These data have informed scenario selection. They cannot provide independent validation. USGS 10336660 measures suspended sediment and WEPP reports total export.

We applied the [same event definition](../orders/README.md) independently to each run. Daily export of at least 8,346.10 kg qualifies, with one day added on each side and contiguous windows merged. An unmatched window has no overlap with an observed window. The [window table](unmatched.csv) separates fixed original dates from newly detected windows. Below-threshold observations can still include sediment.

**Residual sources.** The eight remaining windows cover 52 days. Modeled export was 749.7 t against 107.3 t measured. The channels detached 486.2 t (64.8%) and dominated three windows. The largest, 27 May–17 June 1991, contributed 285.6 t of channel detachment. Orders 1–4 supplied 50.7, 148.4, 126.6 and 160.3 t respectively. The [hillslope contributions](sources.csv) total 263.5 t, including 168.4 t on Melody–Rock outcrop complexes (1652105–1652107). Leave those mixed soils unchanged pending evidence about erodible cover. Check the spring channel contribution separately from the winter flood deficit.

## Replay

Rust revision `fa2d8a371cdccb4abfd1366c36e5608a3b18e50b`. The full 1980–92 replay regenerated all 586 hourly HBP histories. Every pass and all three daily watershed output files matched the prior [forest_deck sensitivity run](../outlet.csv) byte for byte. See the [native comparison](../native.csv) for the five changed hills. The outlet's largest absolute daily export change occurred on 11 January 1980 (406,339 to 135,797 kg). The largest daily volume change occurred on 27 May 1982 (476,915 to 451,037 m³). The [group totals](groups.csv) include the full 4,749-day history. Volumes labeled five or hills refer to surface delivery. Outlet volumes include all flow paths.

The separate trace matched the uninstrumented route byte for byte. After accounting for inter-reach mass transfer rounding, the maximum daily network residual was 0.093 kg on 25 October 1982 and the signed full-period residual was −0.231 kg. CSV values use 12 significant digits. Blank order fields for the original run refer to the [earlier order analysis](../orders/summary.csv).

Use the [calibration directory](../../20261215_blackwood_calibration/run.sh) as CAL and the [order replay directory](../orders/replay.py) as ORDER_WORK. NEW_RUN must be a fresh path. The resulting runs, output and routed directories form the new study reference.

```sh
bash docs/work-packages/20261215_blackwood_sources/forest/run.sh "$CAL" "$ORDER_WORK" "$NEW_RUN"
/workdir/wepppy/.venv/bin/python -B docs/work-packages/20261215_blackwood_sources/forest/plot.py "$NEW_RUN/report"
```
