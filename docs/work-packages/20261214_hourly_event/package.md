# Hourly runoff and sediment on single and multiple OFEs

**Implemented and exercised on 14 December 2026.** In continuous Rust
runs, the presence of `wepp_ui.txt` selects the hourly path for any
supported OFE count. No extra flag is needed. The archive replay, transfer
checks and spatial balances passed. Two findings matter for interpreting
the results. Multi-OFE sediment increased substantially, and a pre-existing
winter water imbalance remains in both Rust and native Forest.

## How the hourly calculation works

* [Water](../../../src/continuous/hourly.rs) keeps the daily Forest
  GRNA, DEPSTO, QINF and ROCHEK volumes. It allocates direct runoff by
  final excess and credits retained water to the soil in the hours of
  remaining supply. CLIGEN rain starts at midnight when a start time is
  unavailable. Melt keeps the winter clock and its gaps. Furrow delivery
  uses the simulated arrival and tail duration within the day.
* A connected OFE receives direct runon and local throughfall. The daily
  equivalent-plane solution lacks an hourly breakdown. The adapter
  preferentially assigns continuing direct inflow and local excess, then
  draws any remainder from other wet hours. Upstream return enters the
  hourly soil balance once. The portion funding negative FIN keeps its
  arrival hours. Any unfunded soil debit uses the existing uniform schedule.
  These allocations are timing assumptions. There is no additional
  travel-time model between OFEs.
* Add the hour's actual surface return to its direct flow. The highest
  hourly mean defines the peak over the cumulative area. Duration in
  ELEMENT is the equivalent rectangle, volume divided by peak. The
  daily peak algorithm runs only with daily water balance. The Forest
  IRS day gate still controls erosion. Water can leave on a dry-weather
  day without starting an erosion event.
* [Erosion](../../../src/continuous/erosion.rs) adapts the
  [pinned openWEPP plan and aggregation](../20261214_hourly_sediment/partition.md).
  It calls the existing continuity kernel for each hour with entering
  or exiting discharge, including full reinfiltration. Rill widths
  advance in time. The next OFE receives each hour's discharge, kg/m,
  five-class composition and terminal shear and transport coefficients.
  The daily composition and enrichment are export-mass weighted.
  Each spatial cell retains gross detachment and deposition separately.
  The peak water hour supplies the hydraulic diagnostics for TCS.
  Management, frost and daily soil state still belong to Forest Rust.
* The default hourly writer uses openWEPP HBP 2.1 with 24 m³ and 24 kg
  values for each admitted EVENT. The watershed inlet distributes water
  within each hour across six 600 s intervals. Channel sediment transport
  still consumes event totals by class. The hourly sediment vector is
  available in HBP. The 1 mm WSHPAS event gate over effective length
  remains in force. Explicit `--forest-sources` selects Forest's different
  2.1 layout, reconstructing storm and return components. Daily mode
  retains the default 2.0 writer.

## Full histories

[Inventory](../../../diagnostics/hillslopes/inventory.csv) IDs count data
rows starting at 1. [Paired results](verified.csv) give the largest
absolute daily change on any OFE, both values and their date, and complete
outlet totals for each control. All runs start at the beginning of their
input history. The table sums per-hill outlet depths and kg/m as diagnostic
checksums. Lengths, widths and record periods differ. These sums have no
watershed interpretation.

| Balance and OFEs | Completed | OFE-days | Prior → new runoff (mm) | Prior → new sediment (kg/m) |
|---|---:|---:|---:|---:|
| Hourly, one | 1,223 | 5,451,588 | 619,777.02 → 748,206.90 | 87,672.62 → 89,664.32 |
| Hourly, multiple | 424 | 7,031,791 | 702,710.39 → 832,695.29 | 21,593.66 → 118,152.75 |
| Daily, one or multiple | 25 | 93,141 | Byte-identical CSV | Byte-identical CSV |

* 1,672 of 1,674 controls completed on both builds. Both rejected 1498
  (daily, unordered slope points) and 1501 (hourly, NaN dewpoint).
  All dated rows matched OFE, year and Julian day. The checks bound
  the hourly peak in mm/h between daily depth divided by 24 and the
  full daily depth, allowing REAL rounding. No dry outlet exported
  sediment. Of 37,828 receiver-days with incoming sediment, 2,581 had
  zero outlet water.
* The largest runoff change was watchlist P24 OFE 1 on 1995/010,
  38.463665 → 101.73783 mm. The largest peak change was roads control
  1603 OFE 1, synthetic year 5 day 294, 3299.269 → 7.428544 mm/h.
  A focused 1.30 h storm test holds runoff at 31.425 mm and changes
  the reported peak from 81.420 to 31.406 mm/h when hourly is enabled.
* The [Disturbed comparison](disturbed.csv) covers 60 single-OFE
  2000–2099 histories, 2,191,500 days. Daily export and rill width
  match the earlier hourly trial exactly. Maximum differences in printed
  runoff and peak were 0.000052 mm and 0.0000045 mm/h. Both calculations
  share the continuity kernel.
* The [native comparison](native.csv) covers 18 single and five multi-OFE
  projects from the pinned local replay manifests. Largest differences
  against Forest were 11.23076 → 72.098495 mm at clogging-starch P11
  OFE 1 on 2013/272, 138.019 → 20.941875 mm/h on OFE 3 on 2001/332,
  and 11.979 → 142.779696 kg/m at mdobre-arcane-conformation P1 on
  2009/092. Forest WAT reports Q with seven fractional digits in scientific
  notation. ELEMENT prints peak and delivery to 0.001 and unreported dates
  count as zero reported peak and delivery. Rust CSV uses round-trip
  floating-point output. These histories include changes to entering water
  and width, so differences cannot be assigned solely to erosion.

## Sediment transfer and the large P395 response

[Four reporting runs](delivery.csv) cover McMinnville P1 (3 OFEs),
watchlist P45 (12), mdobre-foursquare-fovea P395 (5) and Disturbed H60
(1), in that order. Across 12,957 EBE rows, the maximum discrepancy
between summed signed spatial loads and delivery was 5.69 × 10⁻¹³ kg/m.
For 12,398 admitted events, gross detachment less deposition matched
five-class concentration times volume within 5.83 × 10⁻¹¹ kg.
The maximum fraction sum error was 4.45 × 10⁻¹⁶. The gate excluded
5.070 kg from the H60 handoff. [Binary regressions](../../../tests/parquet.rs)
decode the hourly arrays and check volume, peak, kg, classes and gross
balance including the 10⁻⁹ HBP scalar precision.

McMinnville on 2000/009 transfers 0.001089167695 kg/m from OFE 2 to
OFE 3 in hour 1. All 0.0469488233 kg deposits there. In a separate
three-year handoff test, three copies of that road feeding the M4 channel
passed 352.288752 kg over 1,096 dates. The largest daily inlet difference
from H.pass was 1.79 × 10⁻¹⁰ kg. The original three single-OFE M4 sediment
case passed 6,553.461903 kg over 1,095 dates. Outlet totals were 352.288766
and 6,553.461890 kg respectively, with zero reported channel exchange.

**Multi-OFE sediment predictions need physical review.** 352 multi-OFE
histories increased, 24 decreased and 48 were unchanged. P395 and
equestrian-bonheur P10 account for 47% of the net increase. For P395 on
2025/352, 133.1 mm precipitation produced the largest daily delivery change
of the archive. Outlet runoff rose from 94.76028 to 100.91804 mm and
peak from 9.20003 to 19.70654 mm/h. Delivery rose from 0.024145 to
1,885.22947 kg/m, about 66.9 t/ha across the whole hill. GRNA storm
runoff was zero. The fifth OFE also routes water via ROCHEK and receives
substantial return flow from above.

The [hourly trace](extreme.csv) checks every water and sediment handoff
against the donor, plus each hour's signed sediment budget. OFE 4 exported
9.34813 kg/m for the day. In hour 2 alone OFE 5 received 2.33574 kg/m,
detached 36,939.546 kg across 107.5 m width and exported 345.95942 kg/m.
It has grades of 0.53–0.72 and a different soil and management prescription.
Changing just its input Kr from 0.0055 to the upstream 0.00008 s/m in a
scratch replay reduced event export to 80.25404 kg/m and six-year delivery
from 32,728.299 to 1,138.230 kg/m. Water, peak and rill width remained
identical throughout. This isolates sensitivity. No parameters were tuned.

## Water audit and unresolved McCall defect

[Daily residuals](balance.csv) include precipitation, irrigation and both
runons less local QOFE, lateral, tile, deep drainage, ET, changes in soil,
snow, canopy and thaw storage, and excluded winter trace. The scratch
observer emits existing storage fields and reproduces all production CSV
columns. Single and multiple OFE mean absolute daily errors were 0.0000500
and 0.0000290 mm. The largest multi-OFE residual was +0.000842 mm on
P45 OFE 4, synthetic year 63 day 71. The 25 hourly water quality decks
yielded 162,875 ledger rows with maximum absolute scaled residual
7.78 × 10⁻¹⁶.

**Stop on the native defect.** [McCall P25](../../../diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs/p25.run)
(ID 51, V9002, KSFLAG 0, original snow.txt with rain/snow threshold 32)
has no opening snow on synthetic year 4 day 143. Tmin is −0.0 °C.
Native Forest `src/contin.for` saves warm rain at line 819, invokes
WINTER at TMin ≤ 0 and restores full rain at line 899. WAT shows 28.70 mm
precipitation, 28.70 mm liquid and 21.63 mm new snow. On day 144 zero
precipitation supplies a further 21.63 mm liquid. This violates conservation
of precipitation. Parent and hourly Rust both give 28.7 mm liquid and
21.630064 mm closing snow on day 143. The new full residual is −21.630073
mm. Nine single-OFE decks exceed 1 mm absolute daily error. The native
investigation stopped at the reproducible case. Neither model's winter
logic changed.

## Reproduction and next action

Rust parent `911211cb69a78e3b01c6ff0db097057118678f30`, Forest
`23918d27f54dde8e45ee55b244080f1091fec517`, openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. The integrated release
executable had SHA-256 `8450ec627394b246858ed0ebf9325fca20fa51a26281f9ae1767a76fbbe88a55`.
Workspace tests passed, 430 passed and three external-fixture tests ignored.
[Replay](replay.sh) uses the [Disturbed](../20261214_disturbed_equifinality/package.md)
and [hourly trial](../20261214_hourly_sediment/package.md) workspaces.
Use Linux, Cargo, gfortran and Python with NumPy, pandas and PyArrow.

```sh
pkg=docs/work-packages/20261214_hourly_event
bash "$pkg/replay.sh" "$new_scratch" "$forest_checkout" "$disturbed_workspace" "$trial_workspace"
bin=$(realpath target/release/wepp-forest-rs)
"$bin" run "$new_scratch/final/1143/runs/p395.run" --trace 6 352 >/dev/null
"$bin" run "$new_scratch/final/51/runs/p25.run" --trace 4 143 >/dev/null
(cd "$new_scratch/final/51/runs" && sed 's/.pass.dat/.hbp/' p25.run | "$new_scratch/ref/src/wepp_hill")
```

Next, resolve the McCall rain and snow overlap in a dedicated Forest and
Rust correction. For P395, check whether the modeled return discharge
actually reaches exposed rills under 99.9% modeled rill cover, and verify
the change in soil and management at the last OFE before calibration.

## Forest port follow-up and HBP interoperability

The results above refer to 850538e. The Forest port exposed two distinct
loads at the same deposition endpoint on Tahoe P45, simulation year 52
day 49, OFE 12 hour 21. For the captured Forest transfer the no-source
grid load is 1.41745495e-5. The old Rust scalar is 1.41782890665e-5
after converting DU with DEPC. Native Forest returned 1.41782193e-5.
Both now use the bounded grid load on exact coordinate coincidence and
keep the analytic derivative. Run `cargo test --locked p45_deposition`.
P45 completes 100 years in both models. The new release build reproduced
the 850538e daily CSV bytes on all 1,672 accepted inventory histories.
IDs 1498 and 1501 still have invalid slope order and NaN dew point.

The hourly writer now labels the producer `wepp-forest-rs/hourly-v1`
and derives peak and equivalent duration from the serialized water
volumes. This implements SC-INFILE-HBP-001 section 8.5, including
dry-weather return. `--forest-sources` writes `wepp-forest-rs/sources-v1`
with storm duration and Forest's signed deposition. Compare the magnitude
of deposition across historical files. Hourly records use positive gross
masses and export equals detachment minus deposition. Daily 2.0 is unchanged.

The parser recognizes both Forest profiles and both earlier Rust layouts.
Legacy Rust wrote the same producer name for both. The old 26-state
registry leaves exactly 408 bytes after particle fractions and before
the snapshots for hourly events, or 17/233 for source events. Reject
mixed layouts within a shard. Named producers take precedence over the
command-line fallback. The Forest work package of the same name includes
the paired inventory, cross-reader procedure and remaining differences.
Use wepppyo3 488137c or newer for WEPPpy reporting. The native module
must be rebuilt and deployed before switching consumers.
