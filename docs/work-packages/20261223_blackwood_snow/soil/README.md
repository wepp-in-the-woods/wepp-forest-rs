# S13 · Where liquid goes on four hills

December 23, 2026 · [Blackwood package](../package.md) · [S12 methods](../../20261223_blackwood_diagnosis/drainage/methods.md)

**The shallow hills often deliver more water during wetting even with comparable
liquid supply.** Antecedent water can reverse the ranking. No observation here
measures individual hill discharge. These contrasts establish sensitivity and
locate stored water, without identifying a faulty conductivity or validating
either profile.

## How close are the matches?

The [centroids](../../../../tests/fixtures/blackwood_snow/hills.csv),
[cover and soils](../../20261223_blackwood_diagnosis/drainage/conductivity/inputs.csv)
and [terminal layers](../../20261223_blackwood_diagnosis/drainage/audit.csv)
show why H14/H16 are the better terrain match. They are about 85 m apart.
The higher pair contrasts storm responses at very different exposures.
Length is OFE count × individual length. Slope is the terminal gradient.

| Hill | Elevation m / aspect ° | Length m / slope | Forest OFEs, rest shrub | Source → modeled depth mm | Bed / bottom lateral K mm/h |
|---|---|---|---|---|---|
| 14 | 2218 / 174 | 8 × 61.55 / 0.063 | 7 of 8 | 400 → 600 | 0 / 11,250 |
| 16 | 2216 / 170 | 11 × 61.13 / 0.082 | 9 of 11 | 1000 → 1200 | 0.00076 / 100.8 |
| 417 | 2335 / 119 | 2 × 61.80 / 0.278 | 1 of 2 | 400 → 600 | 0 / 11,250 |
| 572 | 2387 / 9 | 1 × 10.40 / 0.577 | 1 of 1 | 800 → 1000 | 0.0018 / 100.8 |

Use [all matched dates](matched.csv) on which distributed (D) H14 and
H16 both began bare and **every** OFE on both hills had the same positive
WAT rain plus melt (RM) at reported precision. In November–March of calendar
1982–2025 these are 68 dates in 28 water years. This removes much of the
melt season and selects small supplies (maximum 7.44 mm). Use those same
dates for standard (S), retaining its own RM and states. Amounts throughout
are mm over each hill's own area unless stated otherwise.

- First unequal terminal lateral export in this set was November 16, 1987.
  With 1.337143 RM, H14/H16 opened at 41.992/99.607 soil water, exported
  0.340222/0 laterally and changed soil by −0.474/−0.052. S also gave
  0.340222/0. The largest absolute difference in D delivery was March 20,
  2007, 14.664/0.291 from 7.44 RM. H14 drew down 7.642 of soil water.
- Across the 68 dates, both received 215.132. H14/H16 changed by −40.51/+69.56
  in soil, exported 163.95/31.48 laterally, 0/15.50 at the surface and
  0/0.89 as baseflow. **Total delivery was 163.95/47.87 in D and
  161.18/46.73 in S.** H14 lateral exceeded H16 on 33 dates, fell below on
  22 and tied on 13. Summing delivery differences by water year gave 18
  positive years of 28, median +0.65, range −6.65 to +20.94.
- [Totals](totals.csv) include the 26 matches followed by two jointly
  RM-free days and the 11 followed by seven. On those two-day tails D
  delivered 129.92/18.19, on the seven-day tails 31.03/27.96. The samples
  differ. On the separate [45 S12 spells](../../20261223_blackwood_diagnosis/drainage/spells.csv)
  with basin-wide seven-day liquid recessions outside observed top-20
  weeks, last-input RM summed to 299.48/298.09, day-zero delivery to
  151.39/2.80, days 1–2 to 298.09/5.92 and days 1–7 to 752.00/20.92.
  Water released on zero-RM days comes from earlier storage.
- Across all 2,556 November–December days outside those weeks, D received
  8,872.44/8,872.05 but delivered 6,177.08/257.74. Soil gains summed over
  disjoint dates were 240.29/5,764.30. These gains can subsequently leave
  during other seasons or events.

## Event attribution

[Both modes and all follow-up windows](events.csv) · [Five distributed storms](trace.csv) · [November 2002 hourly reductions](intake.csv)

**April 7–8, 2018** separates supply from soil response. The first two hills
had similar opening snow water (318.81/304.03), snow loss (33.75/34.59)
and gross soil entry. H16 kept most of its entry in the profile. H417
released stored water while H572 entered with only 28.06 mm soil water.

| Hill | RM | Interception | Entry | Soil return | Opening soil | Δsoil | Lateral | Surface | D / S delivery |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 14 | 57.39 | 1.55 | 53.68 | 6.96 | 143.43 | +16.16 | 26.29 | 4.73 | 31.02 / 34.65 |
| 16 | 57.99 | 1.50 | 56.49 | 0 | 503.55 | +47.68 | 4.44 | 0 | 4.48 / 4.46 |
| 417 | 75.81 | 1.20 | 74.61 | 0 | 92.09 | −25.36 | 96.14 | 0 | 96.14 / 95.51 |
| 572 | 63.72 | 1.67 | 62.04 | 0 | 28.06 | +59.24 | 0.04 | 0 | 0.07 / 0.05 |

D H14/H16 delivered 53.79/6.45 over the following two days and
145.32/29.93 over the following seven. The week added 94.50/96.48 RM.
These are follow-up windows with continued input.

**November 6–12, 2002** gives a dry follow-up week. H14/H16 received
216.00/212.28 and delivered 97.97/0.23 during the storm, 34.05/0.17 in
the next two days and 79.73/0.58 in the next seven. H417/H572 received
326.28/363.72. The archived hourly inputs give gross infiltration
294.41/328.48 (S 297.05/328.94), inferred net interception 16.49/19.03
and zero soil return. H417/H572 delivered 290.84/163.65 during the week
but only 6.54/50.46 over the next two days and 6.54/116.64 over the
next seven. Profile and travel distance affect which dates show a contrast.

**Counterexamples.** On January 1–2, 1997 H16 delivered more than H14
(126.46 versus 113.17) with 121.11 versus 87.53 at the surface. On
January 8, 2017 none of these hills received RM, yet their deliveries
ranged from 2.40 to 8.07. On December 31, 2005–January 1, 2006 H417
received 153.75 and delivered 266.02 while soil fell 114.32. The
[S9 schedule comparison](../../20261223_blackwood_diagnosis/storm/README.md)
reduced that storm's 48-hour outlet RMSE from 41.67 to 12.91 m³/s while
worsening its seven-day volume bias. In April 2018 the same timing
comparison only moved RMSE from 12.50 to 11.74.

## What the archive can resolve

Run [compare.py](compare.py) from the repository root in the
[analysis environment](../../../python.md). This reads the completed
[S12 runs](../../20261223_blackwood_diagnosis/calibrated/methods.md) at
`fd748085` with unchanged ×1.20 forcing and hourly settings. It uses
the [S9.3 traces](../../20261223_blackwood_diagnosis/storm/methods.md)
at `41cb7ccf` only for the original generated schedule. Both use the
[equivalent model sources](../../20261223_blackwood_diagnosis/package.md#reproducing-the-model-revisions).
No simulation is required. The full archives are external.

```sh
s=docs/work-packages/20261223_blackwood_snow/soil
out=$(mktemp -d)
.venv/bin/python -B "$s/compare.py" /home/workdir/blackwood-three-TOsLHmyQ/P25/full \
    /home/workdir/s93-1mMmBWLE "$out"
for f in "$s"/*.csv; do cmp "$f" "$out/${f##*/}"; done
```

1. Check each year, Julian day, hill, OFE and area from January 1980.
   Weight depths by area, difference continuous stocks before filtering,
   sum ET as Ep + Es + Er and check for zero ice, irrigation, seepage and
   tile. Columns ending in 0 give entering stocks (mean daily opening in
   totals). Prefix `d_` means closing minus opening. The event `length`
   distinguishes overlapping one- and two-day windows. Days 1–2 are
   included in days 1–7. Never add overlapping windows.
2. Cancel internal transfers. Check SubRIn against preceding latqcc volumes
   and final latqcc and Q against PASS with S12's 32 single-precision
   epsilon budget. Report internal lateral separately. Delivery counts only
   PASS surface + lateral + base at the toe. Deep feeds the groundwater
   reservoir. With the [driver](../../../../src/continuous/driver.rs)
   subtracting yesterday's release at today's update, post-release stock
   equals base × (1/0.04 − 1). The largest absolute daily deep − base −
   Δgroundwater over scored dates is 1.58 × 10⁻⁷ mm or less.
3. [Audit](audit.csv) gives the signed largest daily partial residual,
   dates, sums over 1982–2025 and sums from January 2, 1980 onward, plus
   D's archived internal hill maximum in m³ (year, Julian day, terminal OFE).
   The partial residual is RM − ET − Δinterception carry − Δsoil − lateral
   − surface − deep. It includes changes in **unreported** surface and
   transit stores as well as rounding. D H16 on January 1, 1997 gives
   +15.672889. The trace resolves +2.519858 mobile, +12.791518 retained,
   +0.361510 in transit. The discrepancy is +0.0000038 mm. Over scored
   dates H16 sums to −11.17, but including spin-up from day two gives
   +0.00045. S daily partial residuals stay below 0.000246 mm in magnitude.
4. The S9 [verifier](../../20261223_blackwood_diagnosis/storm/verify.py)
   matches all 80 original daily payloads byte for byte against D's full
   passes. For each hill and day, sum recorded model entry (includes
   reinfiltration), soil return and mobile, retained and transit changes.
   Use only terminal surface and lateral flows. Net capture is RM less
   throughfall. The trace's signed soil ET term equals total ET plus
   Δcarry less capture. It can be negative when unused residue water
   enters topsoil in the [evaporation step](../../../../src/continuous/uptake.rs).
   Surface error is throughfall − entry + return − Δsurface stores −
   Δtransit − surface export. Soil error is entry − soil ET − deep −
   return − Δsoil − lateral. Maxima in absolute value are 1.82 × 10⁻¹²
   and 3.32 × 10⁻¹³ mm respectively. Removing the three stock changes
   from WAT residual leaves at most 0.000017 mm on these days.
5. Elsewhere WAT alone cannot separate gross capture and infiltration.
   Bound net capture below by Δcarry and above by available RM capped
   per OFE by the [interception equation](../../../../src/event.rs) at
   complete cover and 8,000 kg/ha for each of canopy and residue (omit
   residue under closing snow). Subtract the two bounds in reverse
   order from RM − surface − partial residual to bracket entry **net
   of soil return** at reporting precision. In November 2002 subtract
   internal lateral runon from [hourly inputs](../../20261223_blackwood_diagnosis/drainage/hours.csv)
   independently. The inferred capture includes reporting error. The
   largest excursion past a bracket is 0.000119 mm on a zero-input S day.
   Tables use up to 12 significant digits.

## Ward field context and next discriminating measurements

[Seasonal coverage](ward.csv) · [Storm records with flags](sensors.csv) · [NRCS AWDB sources](../../../../tests/fixtures/blackwood_snow/observations/sources.csv)

Use reported dates as labeled for soil context. Key by element and sensor
depth and preserve missing dates. On November–March dates from November
2003 through December 2025, STN was below freezing on 100/3,209, 14/3,269
and 0/3,270 available days at 2, 8 and 20 inches. Keeping only QC V gives
96/3,067, 14/3,141 and 0/3,125, with another 443, 84 and 0 exactly at
freezing. STN reports whole °F. Median co-observed V moisture at 2 inches
was 10.05% below freezing versus 28.9% above. A sensor response during
freezing cannot quantify ice or infiltration.

On January 8, 2017 temperatures were 0, 0.56 and 1.67 °C with moisture
40.4%, 41.0% and 42.2%. On April 7, 2018 they were 0.56, 0.56 and
1.67 °C with moisture 36.1%, 40.7% and 41.3%. October 24, 2021 temperatures
are absent and all three moisture values carry E. Ward is outside the
basin and cannot validate profile stocks or frost on the donors. Keep
hillslope frost off and channel settings unchanged.

Seek matched in-basin depth, initial moisture, soil temperature and lateral
response across shallow and deep profiles, including recession after
April-like pulses. Check whether earlier soil storage can sustain the
inferred return flows before considering a parameter trial. The
[S12 conductivity controls](../../20261223_blackwood_diagnosis/drainage/conductivity/README.md)
already show surface replacement of delayed lateral flow and poorer flood
volumes. Retain those settings and keep anisotropy deferred.
