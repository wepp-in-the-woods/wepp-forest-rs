# Shared runoff duration on roads 1601 and 1602

**Corrected in Rust.** Two independent differences changed the duration
that Forest assigns to connected overland flow elements (OFEs). Forest
uses the last contributing OFE's runoff depth divided by its peak rate,
capped at one day. It then divides each OFE's area-adjusted depth by
that duration. A very small outlet flow can therefore control a large
upstream peak.

Compared Rust `3ae608f8518e5dbc311f1f1b8280ef2c5554f022`,
`26369f7e4ebed4b9e90ed0623c7ff5335ebb3465` (growth) and
`d46ef449987d4a8f07024b89846d79e7b5bf866c` (peak threshold)
against Forest `61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e`.
Both decks use hourly balance, soil 9002, KSFLAG 0, management
97.3, the archived sidecars including tc.txt and no chemistry.
Each replay spans 17,532 OFE-days on three planes of 60.96, 4.57 and
39.62 m. Dates below are simulation year and Julian day.

## Why the peak replacement matters

[IRS lines 732–788](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/src/irs.for#L732-L788)
applies this rule in m/s before dividing to get duration.

```fortran
if (peakro(kplane).lt.3.6e-8) peakro(kplane) = 3.63e-8
```

The guard gives a positive denominator for tiny or zero rates. The
reason for the extra 0.83% is undocumented. The two constants were
already present in the [2020 import](https://github.com/wepp-in-the-woods/wepp-forest/commit/c70bad57b704b0b607ee30cc251439b9bbf8d0ed).
CONRUN line 119 and MIXPEAK line 86 use the same pair. FURRUN line
170 uses 3.6e-8 for both. As the input increases across the IRS
threshold, the output drops from 0.13068 to 0.1296 mm/h. We preserve
this discontinuity for compatibility. The comparison supplies no physical
justification for it.

On [1602, Birmingham](../../../diagnostics/hillslopes/roads/roads-daily-erosion_road_cap/p1.run)
(1–16), day 1/256 had 43.6 mm rain. Previous OFE 3 soil water was
84.90 mm in Forest and 84.90311 mm in Rust, with no snow. OFE 3 had
no local return flow. HDRIVE gave **3.62314054e-8 m/s**, inside the
interval where Forest keeps the calculated value. Rust raised it to
3.63e-8 by taking a maximum. Holding the native depth of
6.74661214e-6 m fixed gives 186.208954 s in Forest and about 185.86 s
with the old rule. For the upstream OFE 2 depth of 18.096792 mm,
multiplication by 3600 and division by the shared seconds gives
349.867 mm/h. The full Rust replay moved from 350.52957 to 349.8675
mm/h. The guard itself leaves runoff volume unchanged.

An independent check uses the one-day duration limit. For positive
runoff depth, the smallest rate consistent with this limit is
`depth / 86400 s`. For the Birmingham depth that is 0.0002811 mm/h.
The legacy cutoff is about 461 times as high. The one-day limit alone
cannot explain it. With both depths fixed, moving the outlet rate
from just below the cutoff to exactly the cutoff would drop the
upstream peak from 350.530 to 347.633 mm/h. This is a boundary
experiment, separate from the observed event.

The [matched test](../../../src/event.rs)
`roads_connected_peak_preserves_rates_above_the_irs_threshold`
uses the native excess intervals, origin, length, runoff and coefficient.
It failed with 3.63e-8 on the growth revision. It also checks that
an empty profile retains zero. A separate test covers the cutoff and
both adjacent representable rates.

## Why growth matters

On [1601, McMinnville](../../../diagnostics/hillslopes/roads/roads-broad-site_cap/p1.run)
(2000–2015), day 2009/126 had 35.8 mm rain. Previous OFE 3 soil water
was 254.01 mm in Forest and 254.00575 mm in Rust, with no snow.
The three runoff depths already agreed within 0.000003 mm.

[IRS lines 412–646](https://github.com/wepp-in-the-woods/wepp-forest/blob/61bcd8a83c079102be01b9ae9f0ffd0ee5ee490e/src/irs.for#L412-L646)
computes friction before recession infiltration. Hourly WATBAL calls
PTGRP before IRS repeats FRCFAC and RDAT for 4.38017352 mm of return
flow. OFE 3 canopy height rose from 2.0284946 to 2.94813061 m.
Rill geometry, roughness and cover stayed fixed. Friction rose from
5.52343893 to 6.44307518. At slope 0.25625 the local coefficient
`sqrt(8 * 9.807 * slope / friction)` fell from 1.9078324 to 1.766438.
Rust had reused the earlier height. The correction uses the new height
for return flow and carries the updated coefficient downstream.
MIXPEAK retains the original rainfall surface.

The [matched test](../../../src/continuous/forcing.rs)
`roads_return_flow_uses_growth_between_the_two_friction_calls`
failed on the parent coefficient. With the native forcing, 0.00865471270 m
divided by 8.87478927e-6 m/s gives 975.202026 s. Using that duration
for OFE 1's 30.48841 mm gives 112.549 mm/h.

| 2009/126 | Forest | Rust parent | Rust corrected |
|---|---:|---:|---:|
| OFE 1 peak (mm/h) | 112.549 | 111.32431 | 112.54926 |
| OFE 2 peak (mm/h) | 86.143 | 85.205696 | 86.143265 |
| OFE 3 peak (mm/h) | 31.949 | 31.601507 | 31.949242 |
| OFE 3 sediment (kg/m) | 19.769 | 19.794928 | 19.769240 |

## Full histories

Growth alone changed Rust daily output for 1536, 1601, 1602 and 1603.
With both corrections, 41 histories changed relative to the parent.
Maximum daily peak differences fell in 23 and sediment differences
fell in four. The others held steady. Maximum daily runoff and profile
water differences stayed unchanged throughout. All 1,674 controls kept
their previous statuses. The [replacement rows](roads_impact.csv)
reconstruct the 20,064 metrics over 12,576,520 OFE-days using the
[package order and precision](package.md). The chemistry host used
WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.

| Largest daily gap | Parent | Corrected | OFE and date after | Forest | Rust |
|---|---:|---:|---|---:|---:|
| 1601 peak (mm/h) | 1.22469 | 0.000511 | 1, 2003/79 | 16.726 | 16.726511 |
| 1601 sediment (kg/m) | 0.025928 | 0.001839 | 3, 2012/72 | 0.678 | 0.676161 |
| 1602 peak (mm/h) | 0.66257 | 0.0126 | 2, 2/60 | 954.728 | 954.7406 |
| 1602 sediment (kg/m) | 0.009609 | 0.000543 | 1, 14/5 | 4.003 | 4.003543 |

| OFE 3 period total | Forest | Rust parent | Rust corrected |
|---|---:|---:|---:|
| 1601 runoff (mm) | 8069.599083 | 8069.598789 | 8069.598753 |
| 1601 sediment (kg/m) | 3051.912 | 3051.938557 | 3051.912329 |
| 1602 runoff (mm) | 1771.279608 | 1771.280298 | 1771.279867 |
| 1602 sediment (kg/m) | 2859.844 | 2859.855313 | 2859.845012 |

## Reproduce

From the Rust root, use a Forest clone containing the commit above.
The [script](roads_trace.sh) builds a clean native binary, applies the
[observer](roads_trace.diff) in scratch and verifies byte-identical
WAT and ELEMENT outputs. In each peak.log compare FRC before and after
SURP, the HDRIVE inputs and samples, then UNCLAMPED and GROUP. GROUP
shows the rate and duration before the one-day cap. Both events fall
below that cap.

```bash
pkg=docs/work-packages/20261213_archive_parity
work=$(mktemp -d)
bash "$pkg/roads_trace.sh" "$work/trace" ../wepp-forest
cargo fmt --all --check
cargo test --workspace --locked
cargo build --release --locked
native="$work/trace/native"
python3 -B "$pkg/run.py" "$work/pair" "$native" "$native" \
    target/release/wepp-forest-rs --only 1601 1602
python3 -B "$pkg/compare.py" "$work/pair" --only 1601 1602
diff <(grep -E '^(1601|1602),' "$pkg/roads_impact.csv") <(tail -n +2 "$work/pair/metrics.csv")
```

Repeat with each earlier Rust release binary and a fresh pair directory
to see the two effects separately. All 354 workspace tests passed on
the corrected revision. Rust `e412a222a35c1e33d231441833545261206bc482`
names the legacy values and adds the boundary test. All 355 tests
passed. The release executable's code section and both roads' daily
CSVs remained byte-identical to the corrected revision.
