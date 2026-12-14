# How much did the hillslope balances change since WEPP 260430?

**Comparison complete, 14 December 2026.** Seven archived hillslopes and one
soil variant supplied 135 simulation years, 49,311 hill-days and 60,999
OFE-days per model. Each history ran from day one. This deliberately varied
sample measures sensitivity. It cannot estimate how often changes occur
in production or validate either simulation against field data.

The largest changes in annual averages were on the severely burned Dayton slope.
Current Forest produced **41.90 mm/yr less runoff and 5.35 t/ha/yr less
sediment** than April. The McMinnville road moved the other way. On
Mallorca a small change in total runoff accompanied a large drop in peak
rate and sediment delivery. The two current implementations agreed closely
at the hillslope outlet. Their [road pass events](#what-reaches-the-watershed)
differed.

## Annual outlet results

Q is whole-hillslope surface runoff in mm/yr. Yield is sediment leaving
the profile in metric tonnes per hectare per year. Changes compare current
Forest with April using unrounded table inputs. A dash marks a zero
denominator. Paired Grand Lake rows share weather, terrain and management.

| Archive ID and case | April Q | Forest Q | Rust Q | Δ Q | April yield | Forest yield | Rust yield | Δ yield |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 110 Grand Lake, high severity | 149.285 | 147.063 | 147.063 | −1.5% | 3.08754 | 2.64242 | 2.64242 | −14.4% |
| 1514 Grand Lake, low severity soil | 30.872 | 52.863 | 52.864 | +71.2% | 0 | 0 | 0 | — |
| 748 Dayton, high severity | 306.202 | 264.302 | 264.302 | −13.7% | 34.57219 | 29.21860 | 29.21862 | −15.5% |
| 509 Mallorca, bromegrass | 6.917 | 6.932 | 6.932 | +0.23% | 0.65267 | 0.36698 | 0.36698 | −43.8% |
| 1414 Pullman, wheat and barley | 14.457 | 10.271 | 10.271 | −29.0% | 0.001423 | 0.000257 | 0.000257 | −81.9% |
| 1495 Moscow, corn and soybean | 0 | 0 | 0 | — | 0 | 0 | 0 | — |
| 1500 McKenzie, perennial cover | 5.155 | 4.624 | 4.624 | −10.3% | 0.00246 | 0.00526 | 0.00526 | +113.9% |
| 1600 McMinnville, gravel road | 223.247 | 238.199 | 238.199 | +6.7% | 0.88731 | 0.98605 | 0.98605 | +11.1% |

The large percentages on Pullman and McKenzie represent only −1.17 and
+2.80 **kg/ha/yr**. Dayton lost about 5,354 kg/ha/yr less sediment.
Pooling loads would heavily weight longer or larger hillslopes.

* **Mallorca** received 253.8 mm on synthetic year 18, day 269. April and
  Forest produced 164.1585 and 164.5784 mm of runoff. Peak rate fell from
  48.214 to 24.597 mm/h and sediment from 214.493 to 129.687 kg/m.
  This one event accounts for 81% of the 30-year decline in printed
  sediment. It was the largest daily sediment change in the panel.
* **McMinnville** had the largest daily runoff change. On 2009 day 1,
  April produced 61.46068 mm and Forest 104.33430 mm. On **Pullman**
  1991 day 13, 35.06215 mm fell to zero.
* **Forest versus Rust** had a maximum daily Q difference of 0.000063 mm
  on 1514, 2022 day 61 (7.714103 vs 7.714166). The largest daily sediment
  difference was 0.000536 kg/m on 748, 2003 day 333 (68.059 vs
  68.059536). The largest full-history Q difference was 0.000336 mm on
  1514. These comparisons are limited by text precision.

## Where the water went

All rows had the same printed precipitation totals across runs to 0.01 mm.
The table shows **Forest minus April** over each complete history in mm.
The last three columns show each run's signed water residual, starting on
day two. Positive residual means more input than accounted outflow and
storage gain. Rounding and omitted interception storage contribute to it.

| ID | Δ Q | Δ evapotranspiration | Δ deep drainage | Δ lateral export | April residual | Forest residual | Rust residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| 110 | −6.66 | +9.90 | +4.08 | −0.08 | +0.93 | −0.01 | −0.0001 |
| 1514 | +65.97 | −16.94 | −58.72 | 0 | +1.06 | +0.18 | +0.007 |
| 748 | −1885.50 | +269.88 | +89.01 | +1719.63 | +201.57 | −0.51 | −0.062 |
| 509 | +0.48 | −6.35 | +17.15 | −0.01 | +11.71 | +0.31 | −0.575 |
| 1414 | −62.80 | +45.19 | +33.63 | +7.60 | +19.45 | −0.47 | −0.038 |
| 1495 | 0 | −0.42 | −0.53 | 0 | −0.64 | +0.24 | +0.011 |
| 1500 | −3.19 | +66.53 | −0.12 | −63.78 | +0.11 | +0.24 | −0.022 |
| 1600 | +239.23 | +59.30 | −12.67 | +12.63 | +303.35 | +1.08 | +1.709 |

On the road, the maximum absolute daily residual dropped from 27.49 to
2.19 mm. The cumulative residual shrank substantially on Dayton too.
McKenzie had a slightly larger cumulative residual in current Forest.
April reports less precision for deep drainage, so these diagnostics
alone cannot establish a change in numerical conservation.

### Closure across the panel

The [daily closure follow-up](../20261214_daily_water_closure/package.md)
includes intercepted water and traces two historical winter errors.
The original measurements below use soil and snow storage alone.

The magnitude of the cumulative water residual fell on seven of eight
cases in Forest and all eight in Rust relative to April. Daily errors can
cancel. The pooled mean absolute daily residual changed much less.

| Water residual | April | Forest | Rust |
|---|---:|---:|---:|
| Median across cases of absolute cumulative residual divided by years (mm/yr) | 0.373 | 0.0226 | 0.0024 |
| Mean absolute daily residual over 49,303 days (mm) | 0.0692 | 0.0686 | 0.0651 |
| Largest absolute daily residual (mm) | 27.49 | 2.19 | 2.19 |

Weight each case's mean absolute residual by its day count minus one
to reproduce the pooled daily mean. On Rust PASS surface events, the
largest absolute daily difference between net detachment and exported
sediment was below 5 × 10⁻¹¹ kg. Native output rounding and the different
road event sets limit conclusions about changes in sediment closure.

## What two individual fixes changed

April to current includes all intervening development and build changes.
To isolate effects, we also built two production fixes and their immediate
parents and replayed all eight decks. Each pair changed a single Fortran
source file. Each affected only one case in the reported daily metrics.

| Forest change | Full-history outcome | Largest relevant day |
|---|---|---|
| [FRZNG skips fully frozen cells](../20261213_archive_parity/grand_lake.md), a18d67db0 → 61bcd8a83 | 1514 runoff 168.19546 → 154.29579 mm (−8.26%). ET rose 13.61 mm. Both exported zero sediment. | 2021 day 92 runoff 19.92747 → 16.79530 mm |
| [IRS refreshes peak after return flow](https://github.com/wepp-in-the-woods/wepp-forest/blob/79b90e26e50f97298817ded290939915d37f8205/docs/work-packages/20261211_return_flow_peak_rate/package.md), a2fea4ce3 → 79b90e26e | 1600 runoff rose 0.000052 mm. Sediment export rose from 3399.632 to 3481.200 kg (+2.40%). | 2015 day 351 peak 32.038 → 45.662 mm/h and sediment 3.750 → 4.162 kg/m |

The isolated freeze fix **reduced** runoff while the combined April to
current change **increased** it on the same deck. For future fixes, report
both balances against the immediate parent, the largest affected event,
and at least one unaffected control. Judge practical importance using
absolute units and the affected process. Requiring both totals to move
would exclude the freeze case, and a runoff-volume test alone would miss
the road's peak and erosion response.

## What reaches the watershed

Native PASS and Rust H.pass select surface events separately from daily
outlet reporting. On McMinnville, April PASS recorded 3,179.55 kg detached
and 136.37 kg deposited over 199 events. Current Forest recorded
3,494.82 and 111.96 kg over 211 events. Rust recorded 3,480.40 and
97.54 kg over 206 events. On those respective days detachment less
deposition was 3,043.19, 3,382.86 and 3,382.86 kg. For comparison,
all-day road export was 3,046.96, 3,386.016 and 3,386.016 kg.

[Five dates](unmatched_pass.csv) have a Forest surface event and a Rust
subsurface event. Forest included 6.64664 m³ of surface water and about
14.425 kg each of detachment and deposition on those dates. Daily
outlet Q was below 1 mm on all five. On the first, 2002 day 20, OFE 3,
Forest WAT Q was 0.8364534 mm and Rust 0.83645934 mm. Forest PASS used
12.303 mm over its effective length and recorded 1.7952 m³. Rust PASS
recorded zero surface volume. The other seven hillslopes agreed on all
current surface event dates.

**Next action.** Trace the depth and effective length supplied to the
1 mm event test in Forest WSHPAS and Rust continuous output on 1600.
Check volume and sediment transfer at the watershed boundary before
inferring watershed agreement. This study changed no model code.

## Reproduce

The remote defaults checked on 14 December were Forest
`wepp_260430_negmeltfix_comparator` at
`076cfc22597e92e5ba6fd8151b5cc6797dfd05ba` and wepp-forest-rs `main` at
`93687a36aab36fba91a82f81f704ce1fb09037ac`. The April reference is the
released executable archived in Forest
`dac3c950d8b16cc73774bf5ce2e7e11f80baac70`. [The build script](replay.sh)
checks both April SHA-256 digests. The general and hillslope binaries
produced byte-identical WAT, ELEMENT, LOSS and PASS on every deck.
The current builds used gfortran 13.3 with the Forest makefile and rustc
1.92 with Cargo release settings.

Run from the Rust root with those model sources, these study files, and a
Forest clone containing the five build commits and the April archive.
The Python environment used Python 3.12, NumPy 1.26 and PyArrow 16.1.

```sh
pkg=docs/work-packages/20261214_hillslope_balances
work=$(mktemp -d "$PWD/../balance-study.XXXXXXXX")
PYTHON=../wepppy/.venv/bin/python bash "$pkg/replay.sh" ../wepp-forest "$work/results"
for file in balances differences unmatched_pass; do
    cmp "$pkg/$file.csv" "$work/results/$file.csv"
done
```

[The comparison](study.py) uses the [archive inventory](../../../diagnostics/hillslopes/inventory.csv)
and verifies each input manifest before staging. ID is the one-based data
row at the pinned Rust revision. Four WEPPcloud cases cover contrasting
climates and management. The Forest fixtures add two daily controls.
The three-OFE road exercises downslope routing. The additional Grand Lake
entry changes only the soil file. No spin-up days were discarded.

| ID | Years | Soil version / KSFLAG | Balance | Input detail |
|---|---|---|---|---|
| 110 | 2020–22 | 9003 / 0 | Hourly | Sandy loam, high severity, code 303, Ki 400000, Kr 0.00014 |
| 1514 | 2020–22 | 2006.2 / 1 | Hourly | Low severity sandy loam, restrictive layer record `1 25.0 0.00036` |
| 748 | 1980–2024 | 9002 / 0 | Hourly | Silt loam, saturation adjustment 100 and 0.3, Ki 1000000, Kr 0.00012 |
| 509 | Synthetic 1–30 | 7778 / 0 | Hourly | Leptosol loam, established grass strip |
| 1414 | 1986–2000 | 7778 / 1 | Hourly | Palouse silt loam, MIPA crop aliases |
| 1495 | 2008–24 | 9002 / 0 | Daily | Naff-Thatuna silt loam, no sidecars |
| 1500 | 2020–25 | 7778 / 0 | Daily | Dutchoven-Kinney, minimum soil depth 1800 mm, no sidecars |
| 1600 | 2000–15 | 9002 / 0 | Hourly | Bushvalley sandy loam, three lengths 5.60, 4.57 and 39.62 m |

The hourly runs preserve wepp_ui.txt, pmetpara.txt,
gwcoeff.txt, chan.inp and chntyp.txt. Snow parameters set the rain/snow
threshold to 0 °C on 110, 1514 and 748 and −2 °C on 1600. Cases 509,
1414 and 1600 include tc.txt. All use the archived soil parameters without
further adjustment. Management version is 98.4 except for the 97.3 road.
Chemistry is off, including on 1414 where chemistry files are present.
In native scratch copies only, 1414 names the pass file `.pass.dat` for
ASCII output. Its current Forest WAT, ELEMENT and LOSS matched the original
`.hbp` control byte for byte.

### Reading the evidence

* [Balances](balances.csv) give full-period fluxes, changes in storage,
  annual rates and PASS event totals. The [daily differences](differences.csv)
  give the first largest absolute gap, both values, signed change and
  sum of absolute daily changes for each pair. For a zero maximum the
  first date is a tie. Two runs reproduced all 56 summaries, 560 comparisons
  and five [unmatched current pass events](unmatched_pass.csv) byte for byte.
* Daily WAT and Rust CSV must cover every OFE, calendar year and Julian
  day in order. Translate ELEMENT dates and Rust simulation years from
  each climate start. Missing ELEMENT days contribute zero reported peak
  and export. Use terminal WAT Q directly. Weight terminal lateral depth
  by terminal area divided by total area. Weight precipitation, ET, deep
  drainage, soil water including ice and snow by OFE area. Width is constant
  on these profiles. The daily residual subtracts Q, ET, lateral export,
  deep drainage and the change in soil plus snow water from precipitation.
  The first end-of-day stores provide the starting point. Irrigation and
  tile flow are zero. Internal runon cancels at whole-hill scale.
* Native Q and current deep drainage have seven decimals in scientific
  notation. April drainage and most other water components have 0.01 mm
  resolution. ELEMENT reports to 0.001 kg/m and 0.001 mm/h. Rust daily
  fields use round-trip decimals. For the annual comparison, use native
  LOSS mean annual kg printed to 0.001 kg times years, and Rust summed
  daily kg/m times width. Multiply period kg by 10 and divide by area
  in m² and years for t/ha/yr. This avoids accumulating daily native
  rounding on small exports. The separate SedLeave column sums daily kg/m.
* PASS surface events have their own 1 mm depth test. The native event
  fields have five significant digits. Rust uses direct Parquet.
  Deposition is reported here as a positive magnitude. The event check
  subtracts deposition and same-day outlet load (SedLeave times width)
  from detachment. Rounding limits that check. The event subset excludes
  smaller events and internal redistribution on days without export.
