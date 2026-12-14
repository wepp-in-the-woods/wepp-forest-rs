# Daily hillslope water closure

**Executed on 14 December 2026.** The largest daily differences in
the [eight-case comparison](../20261214_hillslope_balances/package.md)
have two distinct explanations. The comparison left intercepted water
out of storage. Including it accounts for the approximately 2.19 mm
daily gaps in both current models. The April release also lost snowmelt
on the road and returned too much water to thawing soil on Pullman.
Both mechanisms have since been corrected in Forest.

No production code changed. The new calculation uses independently
observed stores. It leaves each simulation's water and sediment exports
unchanged.

## Results

Each model ran from day one for 135 simulation years. The first day
of each case supplies the initial closing stocks. The next 49,303 days
contribute to these statistics. All residuals are in mm of water over
the full hill. A positive residual means inputs exceed outputs and the
measured gain in storage.

| Water residual (mm) | April 260430 | Default Forest | Rust |
|---|---:|---:|---:|
| Maximum absolute daily, original comparison | 27.489328 | 2.186110 | 2.187685 |
| Maximum absolute daily, same outputs plus interception change | 27.937912 | 0.025201 | 0.000221 |
| Maximum absolute daily before text rounding, without interception | 27.487027 | 2.187684 | 2.187680 |
| Maximum absolute daily before text rounding, including interception | 27.935611 | 0.000258 | 0.000232 |
| **Mean absolute daily residual with interception before text rounding** | **0.009667** | **0.000031** | **0.000025** |

The direct calculation puts both current maxima on Dayton, 1993 day 52.
Forest received 1.000000 mm of precipitation, ended with 298.390425 mm
of snow water after opening at 297.390213 mm, and lost 0.422254 mm of
soil water. ET, drainage and lateral flow totaled 0.422301 mm. The
remaining signed discrepancy was −0.000258 mm in Forest and −0.000232 mm
in Rust. This audit does not assign every small remaining difference to
roundoff. The largest absolute signed period residual in either current
model is 0.575 mm over 30 years on Mallorca.

### Water retained on the canopy

Forest's hillslope WAT omits the carried water. Rust's daily CSV omits
it too, but direct H.wat Parquet includes InterceptionStorage. Forest
WATBAL and WATBAL_HOURLY retain plant water in PINTLV after plant
water use. RESINT was zero at the end of every traced day. The Rust
driver records water.carry after plant water use in
[continuous/mod.rs](../../../src/continuous/mod.rs) and publishes it in
[continuous/parquet.rs](../../../src/continuous/parquet.rs).

| Current Forest case and date | Direct residual before carry | Closing minus opening carry | Residual including carry |
|---|---:|---:|---:|
| McMinnville 1600, 2000 day 231 | +2.187684 | +2.187679 | +0.000005 |
| Mallorca 509, synthetic year 15 day 209 | +2.180659 | +2.180725 | −0.000065 |
| Pullman 1414, 1989 day 221 | +2.170721 | +2.170719 | +0.000001 |
| Moscow 1495, 2016 day 283 | +1.644638 | +1.644630 | +0.000008 |
| McKenzie 1500, 2020 day 331 | −0.289214 | −0.289199 | −0.000015 |

On McMinnville, 4.600000 mm of rain supplied 0.655085 mm of ET,
0.004158 mm of drainage, 1.753074 mm of soil storage gain and
2.187679 mm of canopy storage gain. Neither surface nor lateral water
left the hill. Subsequent evaporation or release reduces the canopy stock,
which explains why large omitted terms can cancel in long totals.
McKenzie shows this opposite sign. With carry included, the old and new
measurements of daily closure lead to different conclusions about the
size of the improvement since April.

### McMinnville, January 1, 2009

On the worst April day, minimum temperature was 2.8 °C and rainfall was
102.60 mm. The first overland flow element (OFE) had no snow. In CONTIN,
its bare-ground WARAIN value persisted when WINTER returned liquid from
the snow-covered elements. The following values come from the
[before and after trace](winter.csv), in mm over each OFE.

| April OFE | Opening snow | Closing snow | Liquid before override | Routed liquid |
|---|---:|---:|---:|---:|
| 1 | 0 | 0 | 102.6000 | 102.6000 |
| 2 | 31.4748 | 0 | 134.0748 | 102.6000 |
| 3 | 31.4758 | 0 | 134.0758 | 102.6000 |

Weighting the omitted liquid by 4.57 and 39.62 m of the 49.79 m
profile gives 27.9355 mm over the hill. The independent residual was
+27.935611 mm. Interception fell by 0.448584 mm, partially masking this
loss in the original comparison. On this date the current residual was
+0.000009 mm in Forest and +0.000010 mm in Rust.

The [existing Forest fix](https://github.com/wepp-in-the-woods/wepp-forest/blob/4213306872bb84ae3ff1f3cefe355776e41dcb9a/docs/work-packages/20261211_local_winter_release/package.md)
resets WARAIN per element. The immediate parent and fix had identical
opening snow and pre-override liquid on the two snowy OFEs. The fix
retained both local releases. Across 16 years, measured liquid removed
by the override on the parent totaled 235.54943 mm. The signed residual
fell from +235.65120 to +0.10155 mm. Other changes between April and
the parent account for additional differences in those histories.

| Isolated patch impact | Parent 522319df2 | Fix 421330687 |
|---|---:|---:|
| January 1, 2009 residual (mm) | +27.935614 | −0.000024 |
| January 1, 2009 Q (mm), largest daily Q response | 61.45699 | 101.85460 |
| January 2, 2009 sediment (kg/m), largest daily sediment response | 0.594 | 0.649 |
| Full-period Q (mm) | 3569.59807 | 3656.23617 |
| Full-period sediment from annual LOSS (kg) | 3074.352 | 3077.152 |

The runoff increase of 86.64 mm and sediment increase of 2.80 kg
belong to this parent/fix pair. The longer April-to-default comparison
includes other changes. Internal transfers did not explain the large
gap. Across both current implementations, adjacent surface and lateral
outflow and runon agreed within 0.0000022 mm on a whole-hill basis.
The largest discrepancy between the sum of local OFE balances and the
external balance was also below 0.0000022 mm. This checks the hillslope
only. The [five unmatched watershed PASS dates](../20261214_hillslope_balances/unmatched_pass.csv)
remain a separate issue.

### Pullman, January 17, 1998

The largest April discrepancy remaining outside the road was −3.752914 mm
after interception. There was no snowpack. The profile gained 8.232419 mm
on 6.100000 mm precipitation and 1.620495 mm ET. The WINTER call released
0.713311 mm held at its boundaries overnight. Accounting for that store
left −3.039602 mm.

At hour 10, MLTTP returned 0.888090 mm of held water. The thaw front
retreated 1.711393 mm but the cell already had open pore space. Its
total open thickness was 7.568831 mm. Multiplying the measured change in
volumetric water content by the full open thickness gives 3.927680 mm
added, **3.039590 mm more than supplied**.

A [scratch control](pullman.py) changed only the divisor on that
transfer to the open thickness used by the
[existing thaw fix](https://github.com/wepp-in-the-woods/wepp-forest/blob/79b8dd9cd861b83749926383387aca35a8d8105b/docs/work-packages/20261211_thaw_held_water/package.md).
It verified identical preceding daily records and inputs to the transfer.
The measured addition was 0.888090 mm and the day closed to −0.000004 mm
including overnight holds. This isolates one historical event. Current
Forest and Rust had different prior frost histories and residuals of
−0.000022 and +0.000008 mm on that date.

## Measurement and replay

Use Rust `271aaed4cb71762a97e8965d6f6c530947b97abd` and these
diagnostics. Its executables have the same sources as study revision
`93687a36aab36fba91a82f81f704ce1fb09037ac`. The native sources are
April `dac3c950d8b16cc73774bf5ce2e7e11f80baac70`, default
`076cfc22597e92e5ba6fd8151b5cc6797dfd05ba`, winter parent
`522319df24a55be2165d30ac6bfe10a52636af41` and fix
`4213306872bb84ae3ff1f3cefe355776e41dcb9a`. Use the
[original panel, settings and environment](../20261214_hillslope_balances/package.md#reproduce).
All cases retain their archived soil, climate, management and balance
mode. Chemistry, irrigation and tile drainage are inactive.

From the Rust root supply a local Forest clone and a new scratch path.

```sh
pkg=docs/work-packages/20261214_daily_water_closure
work=$(mktemp -d "$PWD/../daily-water.XXXXXXXX")
export PYTHON=../wepppy/.venv/bin/python
bash "$pkg/replay.sh" ../wepp-forest "$work/results"
for file in "$pkg"/*.csv; do
    cmp "$file" "$work/results/trace/$(basename "$file")"
done
```

Two executions reproduced all six CSV files byte for byte using the
same original panel outputs and separate native builds and runs.
To reuse a completed original replay, pass its results directory as the
third argument to [replay.sh](replay.sh). The [build](build.sh) adds
[trace writes](trace.py) to scratch copies only. The [runner](run_panel.py)
uses the earlier manifest checks and stages fresh copies. WAT, ELEMENT
and LOSS must match clean runs byte for byte, including the April release.
The [analysis](closure.py) verifies the original cumulative, maximum and
mean absolute residual for each case, and matches OFE, year and Julian day.
It accumulates the native single-precision trace in double precision.
Rust uses Parquet directly. Values before text rounding retain the
model's arithmetic precision.

For these constant-width profiles, weight all stocks and local fluxes by
OFE length. Subtract ET, deep drainage, surface runoff at the outlet,
terminal lateral export and the changes in soil water including ice, snow
water and interception from precipitation. Native local runoff volume
per unit width is runoff depth times effective length. Rust Q already
uses cumulative area. Compare each transfer to the next OFE's local
runon separately. The panel-wide calculation uses the named daily stocks.
The extra thaw boundary holds are checked separately for Pullman.

* [Closure statistics](closure.csv) distinguish the original study method
  (`published`), direct measurements (`direct`) and each with measured
  interception change (`_with_carry`). Each row gives the signed period
  sum and first largest absolute daily value with date and sign. Pooled
  daily means weight each case by the number of evaluated days.
* [Event balances](events.csv) compare the same dates across models for
  the union of all four methods' maximum absolute residual dates. The
  stock and flux columns are direct measurements in mm.
* [Road transfers](road.csv), [winter release](winter.csv),
  [parent/fix impacts](impact.csv) and [Pullman thaw](pullman.csv)
  retain the independent checks. Daily sediment is printed to 0.001 kg/m
  and mean annual LOSS to 0.001 kg. The Rust mass uses daily output.

**Next action.** Include the change in interception storage in future
daily closure reports where available. Keep a separate label for
soil-plus-snow residuals from legacy WAT. If extending the investigation,
trace the small persistent Mallorca residual (−0.574 mm in Forest over
30 years) before assigning a cause. No new default-model defect was
established by the large daily residuals.
