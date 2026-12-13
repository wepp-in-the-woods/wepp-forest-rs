# Hillslope support and parity

**In progress.** Replay the [34 stops](../20261213_parity_hillslopes/stops.csv)
against Forest `bebedaa5f1479f811887cfea12086733a0fdda50` with the archived
inputs. Follow the [release audit](../20261212_release_audit/package.md)
controls for irrigation supply, storage, energy, tillage, crop response
and activation dates. Check finite forcing, available soil water and
particle supply independently of agreement. Next, compare the adjusted
conductivity histories and separate native input failures.

## Adjusted conductivity, rock and forcing

[Eleven paired runs](soil.csv) use the soil and forcing change following
Rust `efcfd9a19eaaf4c8500e993ab2163f5165e34dec`. The workspace suite passed.
Forest was built with gfortran from the revision above, including a second
build with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.
Use absolute executable paths from the repository root.

```sh
cargo build --release --locked
python3 -B docs/work-packages/20261213_hillslope_support/replay.py \
  NEW_DIR "$NATIVE" "$NATIVE_WQ" --only 4 5 6 7 8 9 14 26 28 29 30
```

The driver matches every OFE, calendar year and Julian day. Each complete
pair reports Forest WAT Q (mm, seven decimals in scientific notation)
against Rust daily runoff (mm, round-trip decimals), both values at the
largest absolute difference and sums over all keys. Summed OFE depths
are diagnostic, not catchment yield. Native Forest only accepts stock
and soiln here. The three `-water` comparisons disable chemistry on both
sides after recording each original coupled result.

* INFPAR applies cropland adjustment independently of daily or hourly
  balance. All eight previously excluded cases use no simultaneous
  saturation adjustment. Barley daily maximum error was 0.0000053 mm,
  P1319 0.000011 mm. Check the Cook stock runs separately from the
  coupled hydrology controls. Their histories differ.
* SCON floors both rock-scaled limits at 0.01 in P1408 cell 6 and P258
  cell 4. WATBAL and WATBAL_HOURLY set HK to zero there. Retain the
  ordering check on raw limits. Both century runs completed with maximum
  Q differences under 0.0001 mm.
* The single-input 2025 NaN is outside 2020–21. The V7777 daily footer
  supplies anisotropy 10 and bed conductivity 0.46 mm/h. Day one total
  soil water is 297.73633 versus 297.74 mm. Trace the subsequent OFE 2
  divergence through 2020 day 23. P5's 2025-08-25 NaN is inside its
  requested period and remains an error.
