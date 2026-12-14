# Lateral flow and soil anisotropy

**Completed 14 December 2026.** The strongest response came from the
McMinnville road. Raising the horizontal to vertical saturated conductivity
ratio from 1 to 10 redirected about half the annual precipitation into
additional lateral flow. At Dayton the same change mostly displaced deep
drainage and evapotranspiration. Sediment increased there, even though
current Forest and Rust produced slightly less annual surface runoff.

**Check the balance mode before calibrating.** With soil versions 7778,
9002 and 9003 the hourly routine uses the horizon ratios. On the daily
7778 and 9002 decks changing them had no effect. The 2006.2 soil showed
the reverse pattern. All three models agreed on which settings were active.
This is a sensitivity experiment on seven archived hillslopes and one soil
variant. No field observations establish which ratio is realistic.

![Hourly lateral flow, runoff and sediment by ratio for McMinnville and Dayton. Rust overlaps current Forest. Road runoff and erosion fall sharply. Dayton lateral flow levels off and sediment rises.](response.png)

## Magnitude and direction

Each row uses the original balance mode. The first three numbers are mean
annual lateral export with the archived soil. The next three are changes
from uniform 1 to uniform 10. The last two are the corresponding changes in
current Forest runoff and sediment yield. Water is in mm/yr and sediment
in metric t/ha/yr. A positive change means more export at 10.

| ID and deck | April | Forest | Rust | Δ April | Δ Forest | Δ Rust | Δ runoff | Δ yield |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 110 Grand Lake, severe burn | 0.650 | 0.626 | 0.626 | +1.150 | +1.057 | +1.057 | 0 | 0 |
| 1514 Grand Lake, legacy soil | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 748 Dayton, severe burn | 297.900 | 336.103 | 336.103 | +40.382 | +47.276 | +47.276 | −1.850 | +0.8621 |
| 509 Mallorca, grass | 0.023 | 0.023 | 0.023 | +0.200 | +0.196 | +0.196 | −0.080 | −0.0032 |
| 1414 Pullman, crops | 27.777 | 28.286 | 28.286 | +10.040 | +10.427 | +10.427 | +0.004 | 0 |
| 1495 Moscow, daily | 0.028 | 0.028 | 0.028 | 0 | 0 | 0 | 0 | 0 |
| 1500 McKenzie, daily | 1507.855 | 1497.223 | 1497.223 | 0 | 0 | 0 | 0 | 0 |
| 1600 McMinnville, road | 1402.108 | 1402.885 | 1402.885 | +1046.555 | +1045.865 | +1045.865 | −950.058 | −4.0231 |

### Which parts of the slope matter?

**McMinnville.** The original ratio is 10 throughout. Starting instead at
1, set just one overland flow element (OFE) to 10, in all its horizons.
Whole-slope outlet values in current Forest were as follows.

| Ratios in flow order | Lateral mm/yr | Runoff mm/yr | Yield t/ha/yr |
|---|---:|---:|---:|
| 1, 1, 1 | 357.02 | 1188.26 | 5.009 |
| 10, 1, 1 | 363.79 | 1189.34 | 4.557 |
| 1, 10, 1 | 354.32 | 1194.59 | 4.588 |
| 1, 1, 10 | 1357.66 | 269.76 | 1.531 |
| 10, 10, 10 | 1402.88 | 238.20 | 0.986 |

The 39.62 m forested terminal OFE covers 80% of the length and, alone,
reproduced 95.7% of the all-OFE lateral increase. The short upper OFEs
also influence sediment. Their effects do not add linearly. At uniform 10,
ET fell by 91.79 mm/yr and deep drainage by 0.83 mm/yr relative to 1.
Total lateral export rose by 16,733.84 mm over 16 years. The biggest daily
increase was 1.9010 to 19.0104 mm on 2001 day 326.

**Dayton.** Ratios of 10 above 360 mm and 1 below (the archive) raised
Forest lateral flow by 8.400 mm/yr over uniform 1. Reversing the pattern
raised it by 47.276 mm/yr, within 0.00005 mm/yr of the all-10 result.
The 45-year total rose by 2,127.42 mm at uniform 10, with the largest daily
increase on 1993 day 85 (1.622 to 13.175 mm). The number of days with
positive lateral export fell from 16,393 to 8,544. Raising the ratio from
10 to 25 added just 3.14 mm/yr.

Going from 1 to 10 reduced deep drainage by 34.99 mm/yr and ET by
8.60 mm/yr in Forest. April runoff **rose** 6.17 mm/yr while current
runoff **fell** 1.85 mm/yr. Sediment rose in both (+1.073 and +0.862
t/ha/yr). [The event comparisons](dayton.csv) show why annual runoff alone
is a poor predictor. Forest gained 49.43 t/ha on days with more sediment
and lost 10.63 t/ha on days with less across 45 years. On 1993 day 123,
both runs received 38.6 mm of precipitation. Opening soil water differed
(544.26 vs 229.60 mm), peak runoff rose from 4.882 to 13.000 mm/h and
sediment rose from 0.971 to 4.282 t/ha. These runs have different prior
states. The event does not isolate a change in erosion physics.

## Water balance mode and mechanism

The controlled mode tests only add or remove the empty `wepp_ui.txt`.
Compare ratios **within** each mode. Switching the file also changes the
water balance algorithm. These are lateral mm/yr at uniform 1 and 10.

| Deck and mode | WEPP 260430 | Forest | Rust |
|---|---:|---:|---:|
| Dayton daily | 104.87 → 104.87 | 113.48 → 113.48 | 113.48 → 113.48 |
| Dayton hourly | 294.34 → 334.73 | 327.70 → 374.98 | 327.70 → 374.98 |
| McKenzie daily | 1507.86 → 1507.86 | 1497.22 → 1497.22 | 1497.22 → 1497.22 |
| McKenzie hourly | 1701.88 → 1732.74 | 1688.74 → 1718.86 | 1688.74 → 1718.86 |
| Legacy Grand Lake daily | 1.18 → 6.59 | 1.76 → 8.71 | 1.76 → 8.71 |
| Legacy Grand Lake hourly | 0 → 0 | 0 → 0 | 0 → 0 |

* Forest `src/input.for` reads column four of measured horizons. It
  thickness-weights conductivity times ratio to form `ui_ssh1` for hourly
  use. The scalar `anisrt` stays at 1. The second footer value of 10000
  is bed thickness. It was left intact. `src/watbal.for` uses `ssc` and
  the scalar, so measured horizon ratios drop out of daily drainage.
* For this 2006.2 soil the restrictive-layer footer supplies the scalar.
  Its texture-based horizons supply no measured horizontal conductivity
  to `ui_ssh`. The hourly path yielded zero lateral flow even at 25.
  Daily export at 25 was 10.87 mm/yr in April and 13.04 in Forest and Rust.
  The intended treatment of these two mode differences needs a model
  decision before changing either implementation.
* `src/watbal_hourly.for` uses horizontal conductivity, wet depth, slope
  and length. An interior layer needs saturated soil below it. Supply is
  limited by drainable water. Stocks evolve after withdrawal, so increasing
  the ratio tenfold need not multiply annual export by ten. Rust mirrors
  the two paths in [soil.rs](../../../src/continuous/soil.rs) in
  `drain_daily` and `drain_hourly`.

## What changed in Forest?

We isolated the [hourly donor correction](https://github.com/wepp-in-the-woods/wepp-forest/blob/adac8996a6384dfd2a3f421870d41e504868d8fd/docs/work-packages/20261211_hourly_lateral_donors/package.md)
on three wet profiles. It restricts withdrawals to layers eligible to supply
the flux. These changes compare the fix with its immediate parent. All
runs here are hourly, including the McKenzie mode experiment.

| Profile | Δ lateral mm/yr | Δ runoff mm/yr | Δ yield t/ha/yr |
|---|---:|---:|---:|
| Dayton archived | +3.247 | −4.492 | −0.4610 |
| Dayton uniform 1 | +2.130 | −3.479 | −0.4138 |
| Dayton uniform 10 | +6.575 | −8.576 | −0.8454 |
| Dayton uniform 25 | +7.174 | −9.288 | −0.8934 |
| Pullman archived | −0.016 | +0.0004 | 0 |
| McKenzie archived ratios | −15.745 | +6.693 | +0.0018 |

On Dayton this one patch changed the runoff response to 1 → 10 from
+2.51 to −2.58 mm/yr. On the archived profile its lateral effect was
146.10 mm over 45 years, compared with +1,719.14 mm between April and
current Forest. It explains only part of the difference. Effects measured
at different revisions can interact.

The two historical builds stopped on the archived road in `ENRICH` with
a class supply deficit on OFE 3, segment 2 (parent 2003 day 2, fix 2002
day 72). We excluded the road from this patch estimate. To reproduce the
stops include 1600 in `models()` in a scratch copy of the runner. All
three requested models completed every road treatment.

## Agreement, timing and closure

Across 81 input combinations, the largest Forest–Rust difference in annual
lateral export was below 0.00001 mm/yr. The largest daily difference came
on 2015 day 19 on the road with just OFE 3 set to 10 (16.047704 vs
16.047683 mm). Annual runoff differed by less than 0.00011 mm/yr and
yield by less than 0.000062 t/ha/yr.

Between April and Forest the largest daily lateral difference on the
original panel occurred on McKenzie, 2022 day 20 (66.977 vs 0 mm).
Across six years the net change was −63.79 mm but the absolute daily
differences summed to 2,594.68 mm. This timing shift cannot be explained
by the horizon ratios because the archived run uses daily balance.

The largest absolute whole-hillslope daily residual across all settings
was **27.93570 mm in April**, on the road on 2009 day 1 with only OFE 1
at 10. The [previous closure study](../20261214_daily_water_closure/package.md)
traced the archived event to winter accounting. Current maxima were
**0.0006561 mm for Forest and 0.0006333 mm for Rust**, both on McKenzie
in hourly mode on 2024 day 30 (ratios 1 and 0.5 respectively). No large
current closure error emerged under the sweep.

## Evidence and reproduction

We reused the [original panel and sidecars](../20261214_hillslope_balances/package.md)
including the native Pullman ASCII PASS filename adjustment. Each requested
model ran 81 full histories, 1,416 simulation years and 517,221 hill-days.
The two intermediate builds each ran 22 histories. Each case starts from
the verified archived inputs. Only the ratio tokens and the specified mode
switch change. Conductivities, restrictive layer, KSFLAG, overrides, slope,
management and weather stay fixed. Chemistry is off.

* [Inputs](inputs.csv) lists the version, KSFLAG, mode, ratios in OFE and
  horizon order and final soil SHA-256. Ratios 1, 10 and 25 recur in the
  archive. We added 2 and 5 to sample the response and 0.5 to test lower
  horizontal than vertical conductivity. Rust rejected a zero horizon
  ratio on 110 with SOL-E-005. All reported ratios are positive.
* [Totals](totals.csv) uses full histories for fluxes and counts positive
  outlet days. Native water traces preserve single precision and must match
  the clean WAT, ELEMENT and LOSS files byte for byte. Rust uses direct
  Parquet. We align OFE, calendar year and Julian day. Terminal lateral
  depth is scaled by terminal area over total area. Internal transfers are
  checked separately. The [budget](../20261214_daily_water_closure/closure.py)
  subtracts ET, deep drainage, surface and lateral export and changes in
  soil including ice, snow and interception from precipitation. Storage
  changes and residuals start on day two. All 24 original residual sums
  matched the previous audit at 12 significant digits.
* [Daily comparisons](daily.csv) gives the first largest absolute daily
  difference with both values, signed change (B minus A), period sum and
  sum of absolute differences. The zero case ties on every date. Daily
  sediment uses terminal ELEMENT kg/m at 0.001 precision times width,
  with zero for absent events. Peaks have 0.001 mm/h precision. Native
  total export uses LOSS annual kg at 0.001 precision times years to
  avoid accumulated daily rounding. Rust uses round-trip daily CSV.
  Export is at the hillslope outlet, before watershed routing.
* Two independent stages and replays produced identical tables and figure.

| Label | Executable or source revision |
|---|---|
| old | `release/wepp_260430` at `dac3c950d8b16cc73774bf5ce2e7e11f80baac70`, SHA-256 `b11c94d8ba19deb941e4221977c4ec3437f41f612a2b816beacaca1b15563292` |
| forest | Remote default `wepp_260430_negmeltfix_comparator` at `076cfc22597e92e5ba6fd8151b5cc6797dfd05ba` |
| rs | Rust release build from `c5fb26ad5c3eaf1cfa97a1db9fab1e02ffe026e1` |
| parent | Forest `9bcf1004893393a006dc737eeb196ae15f478291` |
| donor | Forest `adac8996a6384dfd2a3f421870d41e504868d8fd` |

Run from this repository with the model sources above, GNU Fortran, Make,
Cargo, Python 3.12, NumPy, PyArrow and Matplotlib. Use a fresh directory
with at least 4 GB free. The build extracts native sources into scratch.

```bash
set -e
pkg=docs/work-packages/20261214_anisotropy
work=$(mktemp -d "$PWD/../anisotropy-XXXXXXXX")/run
bash "$pkg/build.sh" ../wepp-forest "$work"
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1
for script in sweep measure events_dayton plot; do
    python3 -B "$pkg/$script.py" "$work"
done
for table in inputs totals daily dayton; do
    cmp "$pkg/$table.csv" "$work/$table.csv"
done
```

**Next action.** Confirm the intended daily treatment of measured horizon
ratios and the hourly treatment of 2006.2 soils before recommending
calibration changes. Use the Dayton and McKenzie mode pairs and the
Grand Lake legacy deck as controls. No production routine changed.
