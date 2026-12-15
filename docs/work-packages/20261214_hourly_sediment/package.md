# Hourly runoff and sediment

**Investigated 2026-12-14.** Keep the [hourly runoff candidate](../20261214_hourly_runoff_trial/package.md).
Calculate sediment hour by hour for the next test. Using one daily peak
to represent every litre of runoff substantially increases erosion in
this sample. Routing soil return over the hillslope has a much smaller
effect. The main unresolved question is how much saturation return
actually concentrates into erosive rills.

![Hourly flow and sediment for Hill 60 and cumulative delivery across 60 profiles](sediment.png)

## What changed

The 60 distinct single-OFE Disturbed profiles share 100 years of synthetic
McKenzie weather (2000–2099), 87.9 m length and 102.4 m width. We kept
the 9002 soils, hourly balance sidecars, management, Ki, Kr and critical
shear inputs unchanged. Each run covers all 2,191,500 slope-days.
Delivery sums kg per metre of hillslope width across the 60 histories.
These totals measure model sensitivity. The sample has no observed
hydrographs or sediment yields and represents no watershed.

| Run | Delivery (kg/m) | Days with delivery across slopes | Change from hourly runoff with daily erosion |
| --- | ---: | ---: | ---: |
| October 261010 | 73,726 | 23,740 | |
| Default Rust | 71,243 | 23,687 | |
| Hourly runoff with daily erosion (`day`) | 128,175 | 44,994 | — |
| Route soil return and keep daily erosion (`travel`) | 125,876 | 42,952 | −1.8% |
| Hourly erosion (`byhour`) | 100,602 | 44,959 | −21.5% |
| Hourly erosion and route soil return (`both`) | 97,693 | 42,912 | −23.8% |

Each [history](histories.csv) carries its own final rill width into
the next day. Compared with `day`, hourly erosion alone removed only
35 positive slope-days. Its main effect was less mass per event.
With travel added, delivery was still **32.5% above October**.
[Reference totals](../20261214_hourly_runoff_trial/histories.csv) use
printed precision for Forest. Small positive values can round to zero.

[By profile](profiles.csv), adding both changes lowered delivery from
`day` on 57 slopes. The other three stayed at zero. Only 33 of 60
exceeded October. The 12 severity-3 profiles account for 16,623 of the
23,967 kg/m net increase over October (69%). Even among those,
clay-loam forest H4 rose from 6,934 to 11,095 kg/m while sandy-loam
forest H44 fell from 3,540 to 1,743 kg/m. A single adjustment to
erodibility would obscure this difference.

## Why delivery stays high

For the following checks we reused each day's entering state from
`day` and evaluated all alternatives before advancing the day. Holding
width feedback fixed gives 97,620 kg/m with both changes, within 0.08%
of the independently evolving result. Repeating the test over a
separate history with uniform hourly soil input (daily FIN divided by
24) gives 56,757 kg/m. The timed soil input alone makes a large
difference even with hourly erosion. See [fixed comparisons](fixed.csv).

On [112,729 slope-days](common.csv) both default Rust and the timed
candidate produced saturation return with zero final direct runoff.
October delivered 31,379 kg/m on these dates, the timed candidate
85,610 kg/m with daily erosion, and 64,076 kg/m with hourly erosion
and travel. That last difference from October exceeds the entire net
increase across all dates. Other dates offset part of it. The winter
branch accounts for 43,596 kg/m of the 64,076. Its flag identifies the
forcing path and cannot establish the origin of each litre.

* Suppressing only rill detachment in the daily solve left 271 kg/m
  on these dates, a 99.7% reduction. Suppressing only interrill input
  left 85,340 kg/m. These independent tests change transport and
  deposition, so their results need not add to the original total.
  [Source groups](sources.csv) use the timed run alone and include
  all 116,190 return-only dates.
* In [Rust's erosion routine](../../../src/continuous/erosion.rs),
  rate times effective length times rill spacing supplies rill
  discharge. The trial still assigns all soil return to that hydraulic
  path. The [continuity calculation](../../../third_party/openwepp/erosion/erosion_continuity.rs)
  then uses cover, soil shear and adjusted critical shear along the
  profile. Travel changes when water arrives. It leaves the assumed
  connection to the rill intact.

### Event checks

On **H60, 2065-04-12**, all 109.712 mm came from soil return.
A peak of 19.090 mm/h gives 5.75 equivalent hours at the peak.
Mean-slope shear was 11.139 Pa and adjusted critical shear was
3.428 Pa. Daily erosion delivered 39.622 kg/m. Travel lowered the
crest to 18.814 mm/h and daily delivery to 39.494 kg/m. Only 8
of 13 wet hours exported sediment. Hourly erosion gave 26.694 kg/m,
or 26.141 with travel. October and default Rust both gave zero.
H42 peaked at 19.098 mm/h the same day and exported zero in all
four trials. The shear comparison at the mean slope alone cannot
predict the trajectory along the full profile.

On **H93, 2088-02-10**, final direct flow was zero yet suppressing
rill detachment left 1.368 of 2.045 kg/m in the daily solve. Its
intensity uses positive GRNA excess intervals before QINF adjusts
the final direct volume. Interrill detachment then uses total runoff.
The hourly trial requires final direct excess for new interrill
supply and retained 0.311 kg/m, or 0.214 with travel. This change
in eligibility is part of the hourly result. [Six events](examples.csv)
and their [hourly inputs and exports](hours.csv) use fixed entering
states.

## Experiment and verification

1. Use only the concurrent sum of direct flow and soil return in each
   hour. Its largest hourly mean sets the reported peak. The daily
   solve uses depth divided by that peak as its duration. The
   [hourly solve](study.rs) uses each positive hour's depth over
   3,600 s, carries rill width, and sums delivered masses. Soil,
   cover and frost are daily. Rainfall uses net liquid after interception
   in direct-excess hours. The winter branch suppresses interrill supply.
2. The [travel experiment](wave.rs) distributes only saturation return
   uniformly over the equivalent plane, using Forest `src/hdrive.for`
   hydraulics and Rust's daily friction in `q = alpha h^(3/2)`.
   A conservative upwind scheme uses Heun time integration and Courant
   limit 0.9. Storage persists across day and year boundaries. Add
   the outlet depth to the original direct flow. This test assumes
   no second infiltration, no change to the contributing length and
   no separate diffuse pathway.
3. Retain the existing IRS activation and positive runoff requirement.
   On inactive days the routed outlet still passed 10,905 mm cumulatively
   (0.61%). A [separate test](carry.csv) applied daily peak hydraulics
   and rill detachment alone to those flows. This added 1.780 kg/m on
   47 slope-days.
4. [Grid checks](grid.csv) at 8, 16 and 32 cells yielded 97,510,
   97,620 and 97,676 kg/m using the same entering states. The initial
   Euler implementation failed the rising-limb accuracy check. With
   Heun, errors in integrated outflow versus the analytic rising limb
   fell from 7.02% to 1.89%, 0.50% and 0.13% at 8, 16, 32 and 64 cells.
   Steady storage and midnight recession tests passed. All 309 scratch
   library tests passed.
5. Runoff summed to 1,778,532.328 mm for `day` and 1,778,532.277 mm
   for `both`. The largest absolute daily water residual including
   storage and winter trace was 0.000417 mm. The largest absolute
   signed 100-year residual per slope was 2.834 mm. The added travel
   balance closed within 2.50 × 10⁻¹³ mm at 16 cells. Detachment less
   deposition and export closed within 5.7 × 10⁻¹⁴ kg/m.
6. [Largest daily differences](largest.csv) compare each evolving
   history with October, default Rust and `day`. From `day` to `both`,
   H80 on 2020-11-13 went from 82.428 to 46.884 kg/m, H49 on
   2054-12-17 from 93.354 to 90.895 mm and H9 on 2004-04-12 from
   27.237 to 22.268 mm/h.

## Reproduction

Use the completed [hourly runoff](../20261214_hourly_runoff_trial/package.md)
and [Disturbed](../20261214_disturbed_hourly_peak/package.md) workspaces,
in that order. The second supplies the canonical decks and case map.

```sh
bash docs/work-packages/20261214_hourly_sediment/replay.sh "$hourly_workspace" "$disturbed_workspace"
```

The [script](replay.sh) applies the preceding trial and [instrumentation](probe.patch)
to a scratch archive of Rust `911211cb69a78e3b01c6ff0db097057118678f30`.
The [runner](run.py) checks the previous daily outputs exactly for
the unchanged histories. [Analysis](analyze.py) uses the diagnostic
ledger for experimental sediment and matches single OFE, calendar year
and Julian day. Native ELEMENT records use 0.001 mm, mm/h and kg/m,
with omitted event rows treated as zero. [Plot script](plot.py)
rebuilds the figure. All eight sets of 60 histories completed.

The Disturbed harness used wepppy `32d8efa320e54a017a879e7b6a1c09d670e8b478`.
October 261010 is Forest `7471bb5e981d14d0b8c1cdb88a16af305aed1b67`.
Current Forest reference source is `23918d27f54dde8e45ee55b244080f1091fec517`.
The [openWEPP integration check](partition.md) describes the hourly
solver and what remains to bring it into Rust.

**Next action.** Test the hourly event solver on single-OFE profiles
with spatial sediment accounting. Check observed subdaily rain and
winter discharge and constrain where return water emerges and enters
rills before changing Ki, Kr or critical shear. Production defaults
are unchanged.
