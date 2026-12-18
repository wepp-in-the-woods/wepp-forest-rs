# Minimum channel routing gradient · 18 December 2026

**Implemented in Rust on channel-geometry** from `3d6396baa7679169d769c1ff4d01d5f37255f17b`.
The [geometry study](../20261218_channel_geometry/package.md) identified a
jump at zero. This follow-up supersedes its decision to pass every positive
grade through to routing. The original deck stays unchanged.

## Numerical contract

Let S be the station-weighted mean in m/m. [channel_slopes](../../../src/channel.rs)
still sums trapezoids in reverse binary32 order and divides by the last station.
Apply the bound once to that mean, leaving every ordinate and length intact.

| Use | S ≤ 0 | 0 < S < 0.0001 | S ≥ 0.0001 |
| --- | ---: | ---: | ---: |
| Shared routing geometry | 0.0001 | 0.0001 | S |
| Channel soil and WSHTC | 0.000001 | S | S |

Preserve the existing value at zero and every grade from 0.0001 upward.
Require the hydraulic grade to be nondecreasing with input grade. Both
endpoints of the intervening interval map to 0.0001, so every interior
point must also map to 0.0001. This removes the discontinuity without
selecting a threshold from sediment yield. The magnitude comes from
native Forest's flat-channel rule. Its original physical basis is unknown.

The bound applies before constructing Geometry. Manning depth, MC4, R3
and the older spatial sediment path all receive that geometry. The soil
and time-of-concentration formulas retain the profile grade. Routed water,
reportable days and downstream timing can still change. There is no deck
rewrite, new setting or change in R3 calibration. Replay affected watersheds
from day one. A genuinely gentle reach can experience too much modeled
shear and too little attenuation under this convention.

Pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` retains the
ordinates in `network_frame.rs`. The [native driver](../20261218_channel_geometry/native.py)
uses Forest `3ac8e81ff53378a364ec7f3ea62eea3f53829688`,
`input.for` lines 406–414 and 425–433 and `profil.for` lines 37–51.
The intentional Rust departure concerns only the middle routing cell
above. This checks the input routines. The watershed histories use Rust.

## Controlled Blackwood replay

[Methods and builds](methods.md) · [Events and totals](budgets.csv) ·
[Daily extremes](extremes.csv) · [Interval flows](waves.csv)

Across all 325 original reaches the minimum changes no grade. All 625
regenerated passes and all four archived-deck reports were byte-identical.
Restoring Peridot's two 0.0000101351970443 m/m ordinates at 910
(TOPAZ 424, 30 m long and 5 m wide) gives a second pair. Its only routing
change is at 910. The soil grade stays at the positive producer value in
both halves of that pair. Compare complete histories from 1 January 1980
through 31 December 1986.

| Quantity | Archived zero, both builds | Restored, parent | Restored, minimum |
| --- | ---: | ---: | ---: |
| Outlet water (m³) | 195,043,529.064 | 195,043,516.253 | 195,043,528.753 |
| Largest peak (m³/s) | 36.300995 | 36.301003 | 36.300995 |
| Hillslope sediment in (kg) | 1,385,415.749 | 1,385,415.749 | 1,385,415.749 |
| Fresh channel erosion (kg) | 1,063,951.621 | 1,117,335.521 | 1,063,951.621 |
| Closing loose bed (kg) | 1,843,931.457 | 2,191,563.395 | 1,843,931.456 |
| Closing suspension (kg) | 0.833 | 0.636 | 0.833 |
| Outlet sediment (kg) | 605,435.081 | 311,187.239 | 605,435.081 |

With the restored deck, the largest daily export change was on 18 June
1982 (day 169), from 1,999.943 to 7,335.174 kg. The largest daily volume
change was +84.789 m³ on 9 March 1986. The largest peak difference was
+0.037794 m³/s on 11 March 1986. The period maximum occurred on 25 October
1982 in all cases. With the minimum, archived and restored sediment totals
still differ by 0.000105 kg. The profile calculation distinguishes them.

### Flow and sediment accounting

The largest 600 s outlet difference was 4.525061 to 4.590943 m³/s
on 12 January 1980 at 6,000 s. Peak times differed on 202 days. The
largest WSHTC difference was 2.838315 to 2.851370 hours on 10 November
1985. The downstream calculation also uses discharge and duration.

At 910 the same 731,056.526 kg arrived. Maximum effective shear rose
from 0.183 to 1.421 Pa, still below the 19 Pa erosion threshold. Fresh
cut and pickup stayed zero. Less material deposited as capacity rejection
(629,865.948 to 271,138.567 kg) and by settling (39,815.613 to
33,043.952 kg). The reach finished with 365,499.042 kg less loose bed.
[Downstream storage](displacement.csv) increased by 17,867.104 kg in
aggregate, most at 933 (+4,800.432 kg) and 912 (+3,349.089 kg).
The daily comparisons found no changes outside the downstream path.

Across the network the 347,631.939 kg reduction in closing bed accounts
for the 294,247.842 kg increase in export, the 53,383.900 kg reduction in
fresh erosion and 0.196 kg more suspended material, within rounding.
Gross pickup and redeposition are internal transfers. Outlet export on
25 October 1982 changed from 1,839.581 to 6,324.440 kg. The 1986
February, March and June windows changed from 485.919, 432.364 and
24,062.210 kg to 662.628, 504.767 and 52,483.487 kg respectively.

The [checks](checks.csv) and [five classes by source](classes.csv) cover
2,557 days × 325 reaches per history. Maximum absolute daily water
residuals were below 0.120 m³ per reach and 0.403 m³ network-wide.
The restored pair had period residuals of 0.590 and 0.583 m³. Interval
volumes matched daily totals within 0.032 m³. Daily sediment residuals
by reach or network, source and class stayed below 3 × 10⁻⁹ kg.
Observed reports matched the clean builds. All archived reach records
matched the original observer byte for byte. Against the native driver,
all soil grades and all routing grades except the restored 910 matched.

## Controls and limits

The parent failed at the binary32 predecessor of 0.0001 and at a mixed
profile with positive mean 1.4901161 × 10⁻⁸. Rust tests now cover the
predecessor, exact boundary, successor, a flat first ordinate, cancellation,
and the 0.0011 control from reach 858. They re-rate the calculated parabolic
depth with Manning's equation at 1 m³/s and require equal depth and stress
across the plateau, then falling depth and increasing stress. The existing
Mallorca depth control remains. Its 5 × 10⁻⁷ positive test now expects the
hydraulic minimum while preserving the original soil grade.

The 30-year declassified-ruse comparison with flat element 78 and original
one-year Grand Lake comparison at 0.03 m/m were byte-identical. The
[synthetic Grand Lake control](low-grade.sh) also matched exactly at the
boundary. At 5 × 10⁻⁷ m/m, with identical interval supplies, year 1 day 1
at 1,800 s had the highest 600 s mean flow, 0.141826 versus 1.413049 m³/s.
Day 3 had the largest absolute volume difference, 161.106 m³. Each run
totaled 8,562.354 m³ for the year. Export rose from zero
to 16.278 kg. All 53 shared timing rows matched exactly. The parent
reported 115 days and the minimum 53 because reporting depends on routed
volume. This is an imposed grade on a real deck, with no measured energy
slope for validation.

Formatting, the focused channel and flat tests, 11 run-file and Parquet
tests, 574 workspace tests (four ignored), four profile checks and the
locked release build passed.

**Next action.** Preserve upstream grade provenance and flag erased means.
Check actual depth, water-surface fall and discharge on surveyed low-gradient
reaches before interpreting the bound as a physical slope or adopting a
backwater treatment. See the [geometry study](../20261218_channel_geometry/package.md)
for the remaining terrain and survey questions.
