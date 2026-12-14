# Full archive parity

**Active.** [Mdobre P580](p580.md#corrected-replay) now uses
current upstream moisture in Forest GRNA. The repair restores
0.549210 mm of storage. No other record changed in two replays.

[Mallorca P32](p32.md) now locates deposition from
the load at the last supported point. The largest daily gap fell
from 0.440369 to 0.000494 kg/m on 519. P14 and P35 agree at
ELEMENT precision on the same storm. Two complete replays agree
on 1,674 outcomes and 20,064 metrics.

[Mallorca P56](p56.md) now carries sediment through
short reaches with active rill detachment. The largest daily gap on
543 fell from 0.515889 to 0.000441 kg/m. Only sediment metrics
changed in that replay.

[P126 daily residue cover](p126.md) now matches Forest's
separately rounded rill weight. On 726 the largest daily profile
gap fell from 0.0213 to 0.00505 mm and the runoff gap fell from
0.000335 to 0.000005 mm. Two archive replays matched on 1,674
outcomes and 20,064 metrics. The largest remaining daily profile
gap across the 1,642 water-only histories is 0.0122 mm on 636.

[P12 bottom thaw](p12.md#corrected-replay) is corrected
in Forest. The largest daily runoff gap fell from 0.0086785 to
0.00000773 mm. Two full replays agree on all 1,674 outcomes and
20,064 metrics.

The [McCall snow density correction](mccall.md)
reduced the largest daily profile gaps on 87 and 53 from 0.7534
and 0.36318 mm to 0.005 mm each. On 71 the daily runoff maximum
fell from 0.012547 to 0.000006 mm. All 1,642 water-only histories
then had maximum daily profile gaps at or below 0.0213 mm.

The [Barred Pro P28](p28.md) dry-canopy fix
reduced the largest daily runoff gap on 419 from 0.01826 to
0.000006 mm. [Hoytville 1605](hoytville.md) now matches all
1,826 native tile withdrawals before output rounding. Preserving the
stored soil air correction reduced the largest daily profile gap
from 0.71175 to 0.00505 mm. Two full replays of the combined
corrections agree on all 1,674 outcomes and 20,064 metrics.

[P33 uptake stress](p33.md#corrected-replay)
is corrected in both models. Its largest daily soil water gap fell
from 1.00498 to 0.00544 mm. Both passes reproduced all 1,674 outcomes
and 20,064 metrics. Fifteen histories changed.

[P114 frost retirement](p114.md#corrected-replay)
is corrected in both models. The largest daily runoff gap on P114
fell from 0.029986 to 0.000094 mm. Both full archive passes agree
on all 1,674 controls and 20,064 metrics.

[Partial thaw and the Rust freezing front](palouse.md#corrected-replay)
are corrected. The largest daily runoff gap on Palouse 223 P2 fell
from 0.01854907 to 0.0007067 mm. The two full passes agreed on
all 1,674 controls and 20,064 metrics. Annual and daily results
changed materially on some frozen soils. See the event and total
comparisons before reusing the old baseline.

[Uniform melt](barred.md#corrected-replay) is
corrected in Forest and Rust. The largest daily runoff gaps on
413 and 728 fell to 0.000028 and 0.000073 mm. The two corrected
archive passes reproduced all 1,674 statuses and 20,064 metrics.

Forest now clears the [annual harvest index and peak
after harvest](p21.md#corrected-replay). On P21 the largest daily
runoff and deep percolation gaps fell to 0.000021 and 0.00005102 mm.
All 1,674 outcomes held. Rust already reset the stand and its daily
outputs are unchanged.

[Grand Lake 1526 and 1503](skid.md) now include
the thawed soil above the last frozen cell in the heat path. The
maximum daily Q gap on skid sandy loam fell to 0.000007 mm.
Bed 36 profile water differences fell to 0.00499 mm. All 1,674
outcomes held.

Rust now checks [melt across the hillslope](p43.md)
before local interception. Maximum daily Q differences on Tahoe
P43, P45 and P49 fell to 0.000010, 0.000017 and 0.000012 mm.
All 1,674 outcomes held.

[Pullman 733 and 738](bottom_freeze.md#corrected-replay)
now skip fully frozen cells on entry to bottom freezing. Maximum daily
runoff gaps fell to 0.0000186 and 0.000024 mm. All 1,674 outcomes held.

[Solar forcing on 1412](solar.md) now matches
Forest over 17,544 hourly checks. Maximum daily profile water and
deep percolation differences fell to 0.005 and 0.000070 mm.
All 1,674 outcomes held.

[P351, archive 1099](p351.md) now uses the stored
air correction when computing drainage. The maximum daily runoff
gap fell from 0.267797 to 0.000010 mm. All 1,674 outcomes held.

[Symptomatic Plenty 1458 and 1467](plenty.md)
now use each layer's own ice for conductivity. The maximum daily
runoff gaps fell to 0.000048 and 0.0001833 mm. All 1,674 archive
outcomes held.

[P144, archive 744](p144.md) now preserves the
frozen-zone reserve at thaw-through. The maximum daily runoff
gap fell from 0.90757954 to 0.004317 mm. The paired archive replay
preserved every outcome.

[Pullman 1429](pullman.md) now respects available pore space in both
models. Its maximum daily runoff gap fell from 0.79836 to 0.0011054 mm.
Rust also preserves a thawed surface when pond refreezing consumes
the full hour on regional tile P2. All 1,674 outcomes were retained.

Rust now carries [surface thaw](thaw.md) past cells
with trace ice and follows the surface flag above deeper frost.
The maximum daily runoff gap on Grand Lake 1502 fell from
1.428807 to 0.002029 mm. Some histories diverged further, including
tall grass sandy loam 1530.

[Roads 1601 and 1602](roads.md) now use the
post-growth friction for return flow and preserve calculated peak
rates at the Forest cutoff. The largest daily peak gaps fell from
1.22469 to 0.000511 and 0.66257 to 0.0126 mm/h respectively.

[Grand Lake P23](grand_lake.md) is corrected in
Forest and verified in Rust. Its maximum daily runoff gap fell from
3.122803 to 0.012133 mm. All 1,674 controls have been replayed.

[Tahoe return-flow timing](tahoe.md) is corrected
in Rust. Reconstruct the latest comparison by replacing rows of
[metrics.csv](metrics.csv) by ID and field, in order from
[rain timing](rain_impact.csv), [Charleston heat recovery](heat_impact.csv),
[return flow](return_impact.csv), [Grand Lake](freeze_impact.csv),
[roads](roads_impact.csv), [surface thaw](thaw_impact.csv),
[thaw capacity and refreezing](melt_impact.csv),
[empty thaw cells](empty_impact.csv),
[local conductivity](frsoil_impact.csv),
[drainage thresholds](air_impact.csv), [solar forcing](solar_impact.csv),
[bottom freezing](bottom_impact.csv),
[hillslope melt interception](p43_impact.csv),
[surface thaw resistance](skid_impact.csv),
[annual harvest index](hia_impact.csv),
[uniform melt](uniform_impact.csv),
[partial thaw](retreat_impact.csv),
[active surface frost](front_impact.csv),
[uptake stress](stress_impact.csv),
[canopy storage](canopy_impact.csv),
[daily Penman ET](penman_impact.csv),
[Hoytville soil, residue and winter precision](hoytville_impact.csv),
[McCall snow density and lateral flow](mccall_impact.csv),
[P12 bottom thaw](p12_impact.csv),
[P126 residue cover](p126_impact.csv),
[Mallorca short reaches](p56_impact.csv),
[Mallorca deposition onset](p32_impact.csv) and
[Mdobre opening moisture](p580_impact.csv).
The [nutrient stress comparison](stress/README.md)
traces the large coupled runoff and sediment gaps to crop feedback
across 30 histories. Production chemistry stays unchanged.

P93 was corrected and replayed in both models. The
[post-fix comparison](p93.md) covers all 1,674 controls. The original
[status](status.csv) and [metrics](metrics.csv) below are the baseline
before correcting the Forest timing defect. Numerical work remains.

## Baseline coverage and results

The [inventory](../../../diagnostics/hillslopes/inventory.csv) contains 1,674
controls. Each run used independently staged inputs, including the original
soil version, overrides, water balance mode and sidecars. [Status](status.csv)
records every attempt. IDs are one-based inventory row numbers.

* 1,669 paired histories completed as configured, including 30 coupled runs.
* Rust also completed three coupled Cook runs (1482, 1484, 1486). The Forest
  WQ host rejected their denitrification option. Each has a second row with
  a blank config. Only that water-only pair enters the numerical comparison.
* Both models rejected the [two malformed inputs](../20261213_hillslope_support/package.md#expected-input-failures)
  for P26 and P5. The pinned native build trapped with SIGFPE.

[Metrics](metrics.csv) covers 12,576,520 OFE-days across 1,672 histories at
Rust `64c4ffd3d3a51e01073721059dbee52aaf5f1dba`, Forest
`a6db5c9ebe281fb085a58c83e64923de2bd8f5c2` and WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Each row gives the first
largest absolute difference, both values on that date and both full-period
sums across OFEs. The sums of stocks and rates are diagnostic checksums.
Summing OFE depths or sediment includes water or sediment routed more than
once. Use outlet values for delivery.

| Daily difference | Runs over 0.1 | Runs over 1 | Largest | ID |
|---|---:|---:|---:|---:|
| Runoff (mm) | 48 | 14 | 9.4174 | 1628 |
| Peak (mm/h) | 62 | 24 | 515.6941 | 1604 |
| Sediment leaving OFE (kg/m) | 34 | 8 | 8.8516 | 841 |
| Total soil water (mm) | 142 | 54 | 27.088 | 1604 |
| Deep percolation (mm) | 41 | 0 | 0.47604 | 1623 |
| Tile drainage (mm) | 2 | 2 | 2.1451 | 1612 |
| Irrigation applied (mm) | 0 | 0 | 0.004944 | 1577 |

These thresholds rank investigations. They do not establish physical
acceptance. The comparison requires every expected OFE, calendar year and
Julian day in sequence and finite values for all 12 fields. Forest WAT
prints Q, QOFE and Dp with seven decimal places in scientific notation,
other compared depths to 0.01 mm. Rust evaporation combines Es and Er.
ELEMENT reports peak and sediment to 0.001. Missing event days contribute
zero, as do disabled irrigation and tile columns. Rust CSV values retain
their printed precision.

## Rust correction

The parent `6ccee3f10f313172a8b38b05f61d8bdc5a048e55` used the legacy
anisotropy footer to decide which wet layers count towards lateral flow
depth. Forest WATBAL lines 560–595 count disconnected wet layers only
for soil version 2006. V7777 uses the legacy footer and requires a wet
surface. Keep the conductivity average over all wet layers.

On [1412](../../../diagnostics/hillslopes/cloud/si/single-input-acceptance-20260925/wepp/runs/p1.run)
(daily, V7777, anisotropy 10, bed conductivity 0.46 mm/h), OFE 1 on
2020 day 3 first drained 0.15278402 mm in Rust against 0.00 mm in Forest.
On day 23 OFE 2 runoff reached 10.20943 mm in Forest and 3.0594728 mm
in the parent. The maximum daily gap fell from 7.1499572 to 0.000017 mm
over 2020–21. Forest summed 67.164568 mm against 35.41633052 before
and 67.16462948 after. Maximum lateral and profile storage gaps are now
0.004994 and 0.005 mm.

The focused test `daily_7777_requires_wet_surface_even_with_legacy_anisotropy`
failed on the parent with 0.0047761793 m below a dry surface. It now checks
zero loss, positive drainage on rewetting, and conservation. The separate
2006 test retains disconnected drainage. All 347 workspace tests passed,
as did formatting. Both archive passes returned identical statuses.
Only 1412 changed when comparing all Rust daily CSVs byte for byte.

## Reproduce

For this baseline, use Rust source 64c4ffd with the scripts from a4e06ab.
From the repository root, use the [build block](../20261213_hillslope_support/performance.md#reproduce)
through `build_wepp_wq_pair.sh` to set up a fresh scratch directory
and both native executables. Allow about 9 GiB for one pass.

```bash
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
pkg=docs/work-packages/20261213_archive_parity
python3 -B "$pkg/run.py" "$work/archive" "$work/src/wepp_hill" \
    "$work/binary/wepp_hill" target/release/wepp-forest-rs --jobs 24
python3 -B "$pkg/compare.py" "$work/archive"
cmp "$pkg/status.csv" "$work/archive/status.csv"
cmp "$pkg/metrics.csv" "$work/archive/metrics.csv"
```

For the current comparison use Rust `bc8cf3d9d5721a15b685034092423dc759daccf5`,
Forest `076cfc22597e92e5ba6fd8151b5cc6797dfd05ba` and WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Use the same run
and comparison commands through the status check. Replace the
baseline metrics comparison with
`python3 -B "$pkg/verify_metrics.py" "$work/archive"`. It checks
all statuses and applies the metric updates above in order.

For a focused replay, use a fresh output directory and append
`--only 841 1412` to both Python commands. Use a separate release binary
from the parent to repeat the before measurement. The archive is diagnostic
and stays outside the unit tests.

## Remaining work

1. Trace [P580 equivalent alpha](p580.md#next-action) at QINF entry
   with matched lengths and local coefficients on 1328.
   For water balance, 636 on 1993/123 has 625.65 versus 625.6378 mm
   of profile water. Keep 666,
   [tile 1608](bottom_freeze.md#corrected-replay), B2, alfalfa,
   1530 and smaller residuals open.
2. For chemistry, compare root-accessible nitrate by layer on
   [Palouse 1639](stress/README.md) through day 151. Watershed
   routing needs separate checks. The archive does not exercise
   furrow surge or cutback. Keep P181 and the accepted warm-start
   delta closed.

## Mallorca P56 sediment

The [P56 deck](../../../diagnostics/hillslopes/cloud/de/declassified-ruse/wepp/runs/p56.run)
uses Palma de Mallorca forcing, a single 291.3 m OFE, V7778
Leptosol loam, KSFLAG 0, saturation 0.75, footer `1 10000.0 0.915`,
management 98.4 with Tah_4899, hourly balance and no chemistry.
Keep wepp_ui.txt, tc.txt, pmetpara.txt, gwcoeff.txt, chan.inp and
chntyp.txt. There is no snow override. Use the current comparison
above with `--only 543` from year 1 through 30, all 10,957 days.

The following measurements are from Rust `bfff222` before
the [short reach correction](p56.md). On year 18 day 269
(26 September), 253.8 mm of rain produces
177.2393 versus 177.23935 mm runoff. The peak is 11.859 versus
11.859059 mm/h. Yet sediment leaving OFE 1 is 8.953 versus
8.437111495 kg/m, the maximum daily gap of 0.515888505 kg/m.
The sums are 10.236 versus 9.651915062 kg/m. The maximum runoff
gap of 0.00005 mm is on the same date, with totals 268.6996394
versus 268.69968516 mm. The sediment maximum and sums match the
pre-P126 replay. The
[earlier routing experiment](../20261213_sediment_precision/package.md#mallorca-event-and-history)
used shared hillslope inputs.

## Mdobre P580 event duration

[Archive 1328](../../../diagnostics/hillslopes/cloud/md/mdobre-foursquare-fovea/wepp/runs/p580.run)
uses Leaburg 1 SW OR, 2020–2025, five OFEs, V7778, KSFLAG 0,
footer `1 10000.0 0.001`, management 98.4 and hourly balance.
Retain snow.txt, wepp_ui.txt, tc.txt, pmetpara.txt, gwcoeff.txt,
chan.inp and chntyp.txt. Replay all 10,960 OFE-days with
`--only 1328`. No chemistry is enabled.

Before the [Forest storage repair](p580.md#corrected-replay),
at Rust `5ff4f55`, all three maxima below occur on OFE 5,
2025/352 (simulation year 6, 18 December). The sums cover all
OFE-days and do not represent outlet totals.

| Field | Forest | Rust | Gap | Forest sum | Rust sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Runoff (mm) | 91.48168 | 91.48166 | 0.00002 | 13897.4234441 | 13897.4235475 |
| Peak (mm/h) | 57.868 | 58.326077 | 0.458077 | 2559.196 | 2561.25397308 |
| Sediment (kg/m) | 28.076 | 27.997398324 | 0.078601676 | 480.381 | 480.207000803 |

The peak difference is already present on OFE 1 (42.973 versus
43.31333 mm/h) and has a similar relative size on every OFE.
Forest ELEMENT prints 1.581 hours for all five. The Rust ratios
of runoff to peak imply about 1.568 hours. The [storage probe](p580.md) explains part of the difference.
