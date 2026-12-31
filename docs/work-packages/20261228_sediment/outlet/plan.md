# Fresh Blackwood outlet calibration protocol

28 December 2026 · [Sediment package](../package.md) · Manual experiment on the staged [GW7 build](../../20261228_groundwater/gw7/README.md)

Regenerate the entire 1980–1992 prefix on the Blackwood Rule deck.
Keep D6, anisotropy 25, hourly Harder–Pomeroy and the single-layer
snowpack, frost, management, the survey restriction rule and Daymet
×1.20. Use the mapped widths. Remove the synthetic channel soil footer
as specified for recharge passes. Begin with empty groundwater and channel sediment stores.
Use all 3,925 measured load days at USGS 10336660, 1 January 1982 to
29 September 1992, with the preceding two years of model state.
This case study does not qualify the groundwater model for release.

## Water first

Use a single shallow layer scenario throughout. The 0.6 m drainable
depth and 10 day turnover are the existing GW6 test values. No mapped
groundwater capacity or local spring measurements were supplied.
Set the regional recession scale independently of sediment. For free
dry recession of a quadratic store, q = a s² and ds/dt = −q, so the
slope of 1/√q against days is √a. Fit a line to daily USGS discharge
in mm/day over the modeled hill area for July 1 to September 29 of
each scored year. Square the median annual slope. This is an effective
summer scale. The gauge mixes pathways, melt and summer recharge.
Do not interpret it as an aquifer measurement.

Screen ordinary local return fractions 0, 0.5 and 1. Overflow can
still enter a channel at zero. Rank using the mean of NSE and KGE on
daily combined discharge over the scored dates, retaining estimated
flows. Check low flows, event water volumes, peaks and regional gains.
Freeze the winning fraction before ranking sediment. Do not tune
water to improve sediment or substitute a different fraction per event.

## Channel calibration

Keep the [earlier three-part log objective](../calibration/plan.md)
unchanged. Check all 36 fixed event windows, the remaining 3,643 days,
daily load errors, the two large 1986 events, event peaks and channel
storage. The daily gauge reports suspended sediment and the simulation
reports total export. Compare directly without area or bedload scaling.

Reproduce the earlier control, doubled erodibility with settling
exponent 4, and doubled erodibility with 0.1 settling area under
the selected water history. Screen higher critical stress with and
without decoupling settling onset from fresh erosion. Refine around
informative cases. Keep one assignment for all reaches, check sediment
balance, verify unchanged water and hill inputs, and report every fit.
The range is an engineering sensitivity study. Neither a unique optimum
nor an independent test of predictive skill is expected.

## Refinement after the 1986 floods

All six first treatments had passed March 1986. K2power4 led in
cumulative storm delivery but already exceeded the entire measured
intervening mass. It supplied only 260 t in the two big floods.
C50mixed retained more storm mass than C50 while moving more material
between storms. Higher thresholds reduced both. Keep the objective fixed.

Isolate K at the original settling law and at exponent 4. At doubled K
check powers 2, 4 and 8 and delay onset for power 8 to 35 Pa to test
storm selectivity. Raise C and H from 50 to 65 Pa in the mixed treatment
to approach the intervening mass. Separately, test K ×3.5 at 19 Pa
and K ×4 at 50 Pa mixed to see whether increasing supply can recover
the total mass. Both exceed the prior K screen and are diagnostic only.
Retain every result and identify the lowest score with and without
these two stress tests. Do not extend the range simply to hit the total.
