# Rain over snow and Cedar’s autumn floods

26 December 2026 · [Hourly snowpack](../package.md) · [Earlier timing and canopy screen](../melt/README.md) · [N5 controls](../n5/methods.md)

**Cedar receives much more rain, but Blackwood has the higher fraction falling on snow.** The cumulative depth obscured a serious daily classification error on 25 November 1999. Cedar’s simulated pack was already gone for most of the rain. The large flood deficit persisted with the legacy snow model and on a second storm with no modeled snow. The strongest change between Rust revisions was in how the soil stored and transferred water.

The [hourly soil trace](../recharge/README.md) follows both autumn storms
through the profile and channel network. See the [next decision](../recharge/README.md#next-decision).

## How much rain actually coincided with snow?

[Monthly and whole-period totals](overlap.csv) · [Storm days](storms.csv)

Use the 3,194 common days from 1 January 1995 through 29 September 2003. Depths are sums of daily basin means over all modeled hillslope area, including bare ground. These are simulated inputs. They do not measure rain stored in the pack or flood water produced by melt.

| Measure | Cedar | Blackwood |
| --- | ---: | ---: |
| Precipitation received, mm | 33,393 | 17,982 |
| Rain, mm | 26,046 | 5,551 |
| Rain on days opening with snow, distributed, mm | 10,884 | 3,997 |
| Rain on days opening with snow, standard, mm | 10,884 | 3,997 |
| Subtract rain in hours opening bare on those days, mm | 652 | 45 |
| Add rain in hours opening with snow on days starting bare, mm | 606 | 114 |
| **Rain in hours opening with snow, standard, mm** | **10,838** | **4,066** |
| Share of rain | 41.6% | 73.2% |
| Share of precipitation | 32.5% | 22.6% |
| With at least 10 mm opening SWE, mm | 9,494 | 3,856 |
| With at least 100 mm opening SWE, mm | 6,497 | 3,252 |
| With snow still present at hour close, mm | 10,751 | 4,057 |

Cedar received 1.86 times the precipitation. The model classified 78% as rain at Cedar and 31% at Blackwood. This gives Cedar 4.69 times as much rain and 2.67 times as much rain over existing snow. Thin traces explain little of the total. December through March account for 84% of Cedar’s overlap. October and November account for only 6.8%.

The [earlier screen](../melt/controls.csv) classified an entire day from opening SWE. In the standard replay the net overcount at Cedar was only 46 mm, but the absolute daily basin errors summed to 1,176 mm. On 25 November 1999 the daily rule gave 69.89 mm against 9.58 mm hourly. At Blackwood the largest absolute daily error was an undercount of 28.49 mm on 7 November 2002. Use hourly overlap for storm attribution.

**What the counter measures.** For each OFE, take the liquid fraction of arriving precipitation when SWE was positive immediately before the hourly update. New snowfall on bare ground can qualify later hours. A pack disappearing within the hour still qualifies that hour. We cannot locate melt-out within it. Compute the overlap before area weighting. Wind and dew point weighted by overlapping rain were 6.03 m/s and 1.43 °C at Cedar, 7.22 m/s and 0.59 °C at Blackwood. These are daily climate inputs, without a local check on hourly exposure.

The [column](../../../../src/continuous/snowpack.rs) mixes rain, ice and new snow, exchanges heat and drains the remaining liquid each hour. During hours with positive rain on an existing pack, Cedar had 3,107 mm gross melt and 216 mm gross refreezing. Blackwood had 452 and 238 mm. Rain plus melt less refreezing gives 13,728 and 4,279 mm of release in those hours. This accounting includes all sources of energy. H–P can assign tiny fractions to both phases, so these totals cannot identify how much melt rain caused or how much rain refroze.

## What changed in the flood response?

[Cedar daily and seasonal ledger](cedar.csv) · [First hillslope](hill1.csv) · [Full-history changes](history.csv)

Daily mean discharge at USGS 14139700 in m³/s. Distributed is primary. Both combines hourly H–P with the single-layer pack. The last two columns use standard legacy snow with either one historical soil expression restored in scratch or the original frost-enabled calibration build.

| Date | Gauge | D legacy | D both | S legacy | S both | Former limit | Historical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 27 Oct 1994 | 22.12 | 0.47 | 0.47 | 0.46 | 0.47 | 22.65 | 22.10 |
| 25 Nov 1999 | 42.76 | 7.41 | 7.39 | 7.58 | 7.78 | 28.11 | 28.96 |
| 13 Apr 2002 | 7.33 | 9.47 | 17.25 | 9.86 | 17.37 | 10.78 | 8.44 |

**27 October 1994** was the largest daily discharge difference in the full standard soil comparison. It precedes the validation period and was selected after inspection. The two distributed runs opened and closed with zero SWE and soil ice. Of 142.43 mm liquid input, D-both added 139.71 mm to soil and exported just 0.15 mm as surface runoff. S-legacy exported 0.11 mm versus 97.64 mm under the former limit. This is a useful control for a flood that the simulated snowpack cannot explain.

**25 November 1999** opened with 3.67 mm basin SWE in D-both and closed bare. Even after all of it melted, 141.60 of 179.49 mm of liquid went into soil storage. Surface and lateral delivery were 29.47 and 4.65 mm. In S-legacy, with no snow or soil ice at opening, the effect of the interior transfer rule is clear.

| Basin depth, mm | S legacy | Former limit | Historical |
| --- | ---: | ---: | ---: |
| Opening soil water | 807.59 | 797.89 | 811.82 |
| Liquid input | 176.25 | 176.25 | 176.25 |
| Soil gain | 141.12 | 49.00 | 45.14 |
| Surface export | 27.98 | 118.69 | 121.15 |
| Lateral export | 4.85 | 6.26 | 7.66 |
| Deep drainage | 1.45 | 1.45 | 1.45 |

Restoring the former expression increased daily mean flow by 20.53 m³/s, 96% of the 21.38 m³/s difference between the two revisions. This includes the altered antecedent history. It explains only 58% of the S-legacy shortfall against the gauge. Across 22–30 November the gauge averaged 9.77 m³/s, D-both 2.60 and the former limit 4.91. A one-day shift cannot close the volume gap.

**13 April 2002** had 49.22 mm of rain over snow out of 69.35 mm of rain. D-both lost 32.10 mm SWE from a 352.20 mm opening pack. The daily gauge flow peaked the next day at 15.12 m³/s. Across 11–16 April, D-both averaged 8.56 against 8.01 observed and 5.93 under D-legacy. The candidate improved the storm volume while producing an early, high daily maximum. More melt during rain could worsen that maximum.

## Why keep the corrected calculation?

The [adopted correction](../../20261223_blackwood_diagnosis/lateral/availability/adoption.md) converts effective conductivity K in m/s to an hourly depth before taking the lesser of capacity and available excess V. The old interior expression `min(86400 K, V) / 24` also divided the available water by 24. It could hold water near the surface and promote rapid runoff. Keep `min(3600 K, V)`. The improved flood response from the former expression is evidence of a possible compensating error. Bottom seepage was unchanged.

On hill 1, OFE 1 the runs already diverged on 1 January 1980 with 18.4 mm of liquid. S-legacy ended with 548.850 mm soil water and 0.161 mm lateral export. Both the old build and the isolated change gave 548.861 and 0.149 mm. On 25 November 1999 this hillslope received 147.10 mm liquid and exported 0, 94.21 and 103.16 mm of surface water in S-legacy, former-limit and historical respectively. The difference begins upstream of routing.

Across 8,766 days the isolated change added 2,125 mm of surface delivery and removed 2,119 mm of lateral delivery. Outlet volume differed by just −0.059% from S-legacy. Identical climate files gave the same total received precipitation to within 0.000001 mm. Daily arrivals differed by up to 0.777 mm on 7 December 1993. The [driver](../../../../src/continuous/driver.rs) can enter winter based on soil frost and carry precipitation across midnight. Treat this as a full-history sensitivity. No individual state or within-day arrival sequence was forced to match.

The seasonal problem extends beyond this one rule. Over August–September 1995–2002 D-both averaged 193 mm precipitation, 234 mm ET, 78 mm deep drainage and 56 mm lateral delivery. Soil declined by 174 mm, leaving 436 mm on 1 October. In October–November, soil gained 438 mm. Mean flows were 1.13 m³/s for D-both, 1.16 for D-legacy, 1.18 for S-legacy and 1.27 for the former limit against 2.13 observed. The former rule explains much of the change in individual floods and little of the seasonal shortfall.

## Next decision

1. Start with the snow-free October control and repeat on November 1999. Compare observed and disaggregated storm timing where available. Trace hourly infiltration, layer saturation, vertical transfer, lateral export and return flow on hill 1 and across contributing area. Check profile depth, connected storage, conductivity, summer ET and bedrock drainage against independent constraints. Determine whether rapid delivery is missing even when the water budget closes.
2. Separately examine December–March rain on substantial snow and April 2002. Match hourly precipitation, radiation, wind shelter, humidity, rain heat and changes in cold content in both basins. Seek local phase or storage observations before diagnosing late melt. The [woody cover difference](../melt/README.md) remains a hypothesis.
3. Hold changes for review. This investigation established neither a new implementation defect nor the accuracy of the modeled soil storage. Keep one model and the [Blackwood safeguards](../qualification.md#shared-melt-physics-and-blackwood-protection). No calibration, new melt process or sediment comparison was made.

## Evidence and reproduction

Use [N5](../n5/methods.md) at Rust `69ba651b` with full histories from 1980 through 2003 at Cedar and 2025 at Blackwood. Keep calibrated inputs, including Blackwood precipitation ×1.20, standard and distributed hydrology, smoothed temperatures, archived dew points, zero H–P offset and albedo 0.50. The [historical Cedar archive](../../20261214_cedar_calibration/frost/README.md) is Rust `692970c0`. It predates several changes and is a reference only. The controlled test uses the N5 S-legacy input digest and restores only the former interior transfer expression from the parent of `f0452aab` in scratch.

The distributed ledgers are archived N5 results. Hourly counters come from a separate standard replay of Both. All 864 Cedar and 601 Blackwood HBP hashes matched N5. Daily area-weighted precipitation and snowfall matched the archive within 0.00000001 mm. Maximum absolute OFE differences between the trace and WAT were below 0.00024 mm for SWE and 0.000032 mm for rain on days opening with snow. The distributed daily proxy differed from standard by under 0.42 mm over the period. This does not verify identical hourly states. All 864 historical hillslope passes matched the frost archive byte for byte. Its outlet comes from the archived daily series. The former-limit outlet was routed anew through element 1235.

Use a fresh work directory on a host with the offline inputs and completed N5 outputs. Run from the repository root using the [project environment](../../../python.md). The worker counts can be reduced.

```bash
set -eu
r=docs/work-packages/20261226_hourly_snowpack/rain
archive=/home/workdir/blackwood.snowpack.1000/n5
base=/workdir/cedar-frost-buah7wjg/base0.12
work=$(mktemp -d /workdir/rain.XXXXXXXX)
py=$PWD/.venv/bin/python
"$py" -B "$r/observer.py" "$work/build"
"$py" -B "$r/replay.py" "$archive" "$work" 42 S-both
"$py" -B "$r/overlap.py" "$archive" "$work" 12 S-both
mkdir "$work/old"
git archive 692970c0 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$work/old"
(cd "$work/old" && cargo build --locked --release)
"$py" -B "$r/history.py" "$base" "$work" 15
"$py" -B "$r/counterfactual.py" "$work/pre"
"$py" -B "$r/isolate.py" "$archive" "$work" 41
"$py" -B "$r/ledger.py" "$work" 12
"$py" -B "$r/results.py" "$archive" "$work" "$work"
for f in overlap storms hill1 history cedar; do cmp "$work/$f.csv" "$r/$f.csv"; done
```

The [overlap calculation](overlap.py) uses `daily` for the WAT estimate, `on_open_day` for directly summed rain on those days, and `contact` for hourly overlap. `same_day_pack` is their common rain. The `ge` columns apply diagnostic minimum opening SWE in mm. `wind_rain` and `dew_rain` are weighted sums before dividing by contact. `unmixed` requires exactly zero snowfall in the hour. A zero there reflects fractional partitioning. The monthly rows pool all occurrences of a calendar month. Blank weather means have zero weight.

The [water ledger](ledger.py) uses area-weighted WAT storage and PASS exports. Soil includes ice. The snow remainder is precipitation minus liquid minus SWE change. The hillslope remainder is liquid less changes in soil and interception, ET, deep drainage, surface and lateral exports. Distributed mobile and transit stores are absent from WAT. See the [N5 balance checks](../n5/methods.md#accounting) before interpreting daily remainders. Baseflow draws from groundwater. Outlet daily means use elapsed seconds without rescaling the gauge for Cedar’s approximately 5.9% smaller modeled area. None of the three highlighted gauge days was flagged estimated.

[Results](results.py) use mm for depth, m³/s for daily discharge and m³ for full-period discharge totals. History differences are relative to S-legacy. The largest daily difference retains its sign. A zero series takes the first date. Values are written at ten significant digits from unrounded calculations. Opening stocks on the first day are unavailable.
