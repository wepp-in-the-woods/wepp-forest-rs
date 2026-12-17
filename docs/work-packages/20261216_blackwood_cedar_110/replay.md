# Reproducing the two basin comparisons

The evaluation used the Linux x86-64 executables from the [build ledger](../../../change-log.md). Put copies named `old` and `new` in a fresh scratch directory. The [driver](replay.py) checks their SHA-256 values.

| File | Source | Build | SHA-256 |
| --- | --- | --- | --- |
| old | `122577e229dd88acdc4f02e86d008949a79e5936` | [1.0.0](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49728527931) | `d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6` |
| new | `0df6466e5848979e24fa58e0e1147c876fa3ca7b` | [1.1.0](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49951855609) | `7061a47f07a0e31bbd78bf25c9221d40e6e1d73dc900aa96d20a983d9644a7db` |

Both references used the same rendered v1 controls and inputs in each basin. Running `replay.inputs_hash` on each staged reference runs directory produced these digests, in sorted filename order. The digest includes each filename, a null byte and the raw SHA-256 digest of its contents.

* Blackwood, 3,532 files, `a007441071559087ab9b3feceabd52277271dd37738ce61041ab6d2240ea870f`.
* Cedar, 5,202 files, `c3e1d55fecfb347a5637db01e5d336213983d95680411bdc463a17fefef19f98`.

## Matched inputs and observations

* [Blackwood Creek, USGS 10336660](../20261214_blackwood_hydrology/observed.csv) uses the [forest assignments](../20261215_blackwood_sources/forest/README.md) and [previous fit](../20261215_channel_sediment_storage/calibration/README.md). It has 586 single-OFE hillslopes, 584 V9002 and two V7778, and 306 channels with corrected widths. Kcb is 0.65, bedrock conductivity is 0.25 times original and baseflow recession is 0.04/day. The reference uses +15% precipitation and 0 °C. The paired hourly passes changed from HBP 2.1 to 2.2. Outlet 892 runs through December 1992. Fit 1982–85 and score later dates from 1 January 1986 through 29 September 1992. Compare [instantaneous peaks](../20261214_blackwood_hydrology/observed_peaks.csv) by October–September water year.
* [Cedar Creek, USGS 14139700](../20261214_cedar_calibration/frost/daily.csv) uses the [frost-enabled base0.12 fit](../20261214_cedar_calibration/frost/README.md) with 864 V7778 hillslopes, 1,904 OFEs, 371 reaches, Kcb 1.1, 0.25 times original bedrock conductivity, 0.12/day recession and −2 °C. The earlier study used Forest source layout, so both Rust binaries use `--forest-sources` and HBP 2.1. This comparison does not cover paired Cedar routing. Outlet 1235 runs through December 2003. Fit 1982–94 and score later dates from 1 January 1995 through 29 September 2003. Gauge discharge matches the archived cubic feet per second times 0.3048³, with no area adjustment.

All runs start on 1 January 1980 with two warm-up years. The evaluation checks outlet ID, continuous dates and finite nonnegative values for 25 Blackwood and six Cedar histories, 171,321 outlet days. Eight interrupted routes restarted at day one using completed passes. All 24,049 complete daily records from the partial files matched the reruns byte for byte.

[Scoring](compare.py) reads the full text precision of `water_events.csv`. Divide volume in m³ by 86,400 s to get daily mean flow. KGE uses the original correlation, standard deviation ratio and mean ratio. Estimated gauge means enter the main score. The measured-only column excludes them. Omitted-year scores remove one calendar year from the metric while retaining the simulated history. The last year is partial. Blackwood [event windows](../20261214_sediment_calibration/10336660.csv) and thresholds come from prior work. The sediment score averages three absolute natural log errors in simulated to observed ratios, using median event error, total load and load outside events. Lower is better. A hit spans 0.5–1.5 times observed event mass.

## Run the profiles

Use the project host with its archived decks and land cover and soil inventories. Run from the repository root. Set `work` to the absolute path containing both executable copies. The scripts require NumPy, pandas, PyArrow and Matplotlib.

```bash
set -eu
pkg=docs/work-packages/20261216_blackwood_cedar_110
py=/workdir/wepppy/.venv/bin/python
forest=docs/work-packages/20261215_blackwood_sources/forest
"$py" -B "$forest/assign.py" /workdir/bwhydro.gH3C9m6C/full/rock25 "$work/forest"
cmp "$forest/assignment.csv" "$work/forest/assignment.csv"
ln -s /workdir/cedar-frost-buah7wjg/base0.12 "$work/cedar"
for site in black cedar
do
    for name in old-ref new-ref new-bridge
    do
        "$py" -B "$pkg/replay.py" "$work" "$site" "$name" 8
    done
done
for name in u100 u105 u110 u120 cold110 cold115 cold120 \
    t05p110 t05p115 t1p110 t1p115 t1p120 t15p115 t15p120 \
    t2p110 t2p115 s01 s1 r01 r1 sr k25
do
    "$py" -B "$pkg/replay.py" "$work" black "new-$name" 8
done
for name in rock1250 rock625 kcb105
do
    "$py" -B "$pkg/replay.py" "$work" cedar "new-$name" 8
done
"$py" -B "$pkg/hills.py" "$work"/runs/black/{old-ref,new-ref,new-t05p115,new-t1p115,new-t1p120,new-t15p115,new-t15p120,new-t2p115}
"$py" -B "$pkg/compare.py" "$work" "$work/results"
"$py" -B "$pkg/diagnose.py" "$work" "$work/results"
"$py" -B "$pkg/plot.py" "$work" "$work/results"
"$py" -B "$pkg/cedar298.py" "$work"
```

`new-bridge` routes old passes in 1.1.0. The other trials use 1.1.0 throughout. Blackwood `u` sets a uniform percentage of original daily precipitation. `cold` applies it only where daily minimum temperature is at most 0 °C, a proxy that includes mixed days. `t15p120` means −1.5 °C with 120% of original precipitation. Every climate change covers the 586 hillslopes and watershed. Daily storm durations and relative intensity stay fixed. The [hillslope audit](hills.py) independently recomputes daily states over 26.660 km². Liquid input includes melt. Entering snow is the previous day's final stock.

The six storage cases reuse the new Blackwood reference passes. From settling 0.1 and remobilization share 0.5, vary settling to 0.01 or 1, share to 0.1 or 1, or both to 1 and 0.1 respectively. The sixth quarters channel K from 10⁻⁶ on all reaches at 19 Pa. Daily volume and peak remain identical. Cedar `rock1250` and `rock625` mean 0.125 and 0.0625 times original restrictive-layer conductivity. `kcb105` sets all five basal crop coefficients to 1.05 at the reference conductivity.

## Cedar hillslope 298

**Reproduced in 1.1.0 and [corrected in 1.1.1](cedar-298.md).** Setting all five Kcb values to 1.0 stops 1.1.0 on OFE 3 at hour 17 on 26 November 1990 (day 330). [The reproducer](cedar298.py) reruns that hill from 1980. Version 1.0.0 completes all five settings. Version 1.1.0 completes 0.99, 1.01, 1.05 and 1.10. The 1.10 passes match each reference byte for byte. The failed 1.1.0 trial has no basin score. The follow-up records its first complete run separately.

A scratch build at `0df6466` printed the operands immediately after division in [erosion_transport_coefficients](../../../third_party/openwepp/erosion/erosion_operands.rs). Average and end shear were 0.03160940994 and 0.00362399831 Pa. The calculated coefficients were 2.12441586 × 10⁻⁴ and 1.06866920 × 10⁻¹⁶. Their positive ratio, 5.03041434 × 10⁻¹³, failed the [continuity minimum](../../../third_party/openwepp/erosion/erosion_continuity.rs) of 10⁻¹². Incoming water and sediment were zero and depth was 0.00024821237 m.

Check the physical limit as transport approaches zero, then test class conservation on either side of this input. The transport operand and continuity modules and the value of the minimum are identical in both releases. Trace the upstream hydraulic state before changing the guard. No guard, coefficients or production sources were modified for scoring.
