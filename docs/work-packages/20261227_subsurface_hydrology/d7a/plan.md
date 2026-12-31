# D7a · Blackwood selection and protection protocol

28 December 2026 UTC · [Package](../package.md) · [N5 controls and masks](../../20261226_hourly_snowpack/n5/plan.md)

The operator requested full-record calibration during the initial hillslope runs, before any new outlet scores. This supersedes the split in `cf77f672`. Use January 1980 through December 2025, 601 hills, 2,335 OFEs and 315 channels. Regenerate passes and route MC4 to element 916 with corrected widths. Use the production distributed D6 driver at `6097e7f5` and previous distributed driver at `dc39d2d6`. Match standard at the inherited Kcb for both anisotropies. Track archived N5 distributed “both” and S12 wepp_260430 separately. Differences between the two distributed revisions include geometry, drainage and thaw. Contrasting the previous solver at 25 and 0.95 with N5 also changes input hydraulics, frost and profile preparation.

## Calibration question

Can distributed D6 reach the previous distributed model's observed discharge fit with the same calibration opportunities? Keep the inherited 25 and 0.95 case primary. In each distributed revision test **all four** combinations of horizontal to vertical conductivity ratio (10, 25) and Kcb (0.80, 0.95). Keep 1:1 layers isotropic. The [source restoration](../../20261226_hourly_snowpack/roots/README.md) supplies 10, the [S12 comparison](../../20261223_blackwood_diagnosis/lateral/availability/calibration.md) supplies 25. Assign Kcb uniformly to the same 40 vegetation records in hills and channels. The [paired uptake study](../../20261226_hourly_snowpack/kcb/README.md) motivates 0.80 as a lower-demand contrast to the Blackwood setting. Do not infer species-specific values. These discrete alternatives bound this experiment only. An edge winner cannot establish an optimum outside this set.

Keep S12 precipitation ×1.20, smoothed air, hourly Harder–Pomeroy at zero offset with the hourly pack, snow density 100 kg/m³, unit compaction, albedo 0.50, active hillslope frost, original management, bedrock, initial water, recession 0.04/day, channel planes and channel geometry fixed. Restore source hydraulic properties at the prepared 200 mm treatment boundary and unround the retained SSURGO bottom. Let each solver discretize that same profile. No precipitation, phase, melt, temperature or routing calibration. No sediment fitting.

* Use all 16,802 daily means from January 1980 through December 2025, including initialization, with no holdout. Maximize half the sum of daily NSE and original KGE separately for each solver, following the [S8 objective](../../20261222_s8_blackwood/calibration/design.md). Ties favor the inherited case, then Kcb 0.95, then ratio 25. Report both individual metrics and components. Never use snow, timing or seasonal scores to choose the winner. If any run fails, report the failure and restrict the paired search to the common completed settings.
* Report 1982–2025 for direct comparison with S12 and N5 without refitting. Both periods are in-sample. USGS 10336660 daily discharge in m³/s, absolute volume divided by 86,400 s, no area correction. Retain estimated days, then apply the N5 measured and clean masks. Use 552 equally weighted monthly means (528 on the shorter window). Retain 50 observed peak windows per N5 pool, five half-hour records, ASO flown dates and the S13 station proxies. Use paired calendar-year resampling with 10,000 draws and seed 20261226 on fixed selections. Conditional intervals omit selection, gauge and forcing uncertainties.
* Report headroom as best full-record objective minus inherited objective, the change on the S12 window, and D6 minus previous at each solver's own choice. A high baseline can leave little improvement available. A lower attainable score and a smaller improvement are different findings.

## Consequence screens

Apply to D6 against the matching previous control at 25 and 0.95, then to the separately selected cases. Also compare with N5 as an input-sensitive historical reference. Flag **increases in absolute error** above the following amounts. Retain individual event flags even when aggregate fit improves.

| Quantity | Increase requiring review |
| --- | --- |
| Mean annual outlet volume | 25 mm/year over modeled hillslope area |
| Mean seasonal volume, Nov–Mar, Apr–Jul or Aug–Oct | 15 mm per season |
| August–October low flow, daily tenth percentile | 0.02 m³/s |
| April–July centroid and half-volume date, mean absolute error | 2 days |
| Observed flood windows | 10% of observed daily or half-hour peak, seven-day or three-day recession volume, 1 day in daily arrival or 3 hours in half-hour arrival |
| ASO common support per flight | 10 mm SWE or 0.05 m depth |
| Station annual peak SWE and melt-out, average absolute error per site | 25 mm or 5 days |
| Modeled change without a direct observation | Review 15 mm seasonal liquid release, ET or average September soil water change separately from observed error |

These are operator-review screens chosen for this study, not confidence limits. At 26.58 km², 25 mm is about 0.66 million m³, roughly 2% of a typical year's flow. A 15 mm shift is about 0.40 million m³, large enough to affect interpretation of a season despite interannual variability. Low flow is small enough to need an absolute limit. Two days exceeds daily timestamp resolution. A tenth of a flood and three hours matter for peak and recession interpretation given estimated daily means and short observed windows. Ten mm is already consequential against the April ASO shortfall. Five cm depth at 200 kg/m³ has the same water equivalent. Use coarser point-site screens for remote proxy and elevation mismatch. Check survey dates, annual spread and gauge flags alongside every interpretation. Do not treat a screen pass as proof of equivalence.

Require finite nonnegative physical stocks, solver water checks, consistency of pass and outlet volumes, and separate reporting of unresolved storage, routing residuals and omitted water. The N5 snow equations retain their internal mass and energy checks. Do not infer a basin energy balance from daily SWE. Keep the original D6 layer and fixed-geometry tests as supporting evidence. No automatic adoption or Cedar run.

## Added forcing comparison · 28 December UTC, before outlet scoring

The operator requested CLIGEN-RS climate Parquet v2 with spatially interpolated PRISM daily weather at **the same ×1.20**. Use the available 1981–2025 record only. Compare D6 at 25 and 0.95 with its archived-weather counterpart on the 16,436 common dates. Keep the common-window fit for every other history too. The original histories retain their 1980 initialization and primary selection period. The PRISM run starts fresh in 1981. Include both initializations in the interpretation and compare 1982–2025 separately.

Bilinearly interpolate the PRISM 800 m daily grids to hillslope and watershed centroids. Keep the original GridMET wind series, Tahoe donor and unshifted provider dates. Daily precipitation has its strongest correlation with the existing deck at a one-day offset. Review the lag and event timing before interpreting a volume or fit difference as evidence for precipitation calibration. Do not optimize the calendar or precipitation adjustment here.

The original linear VPD option failed in the first pilot on hill 1 at noon on October 15, 1985. The operator selected the [H4 reconstruction](../../20261225_climate_v2/humidity/README.md) for the basin. Use the PRISM cold and warm endpoint deficits to compute maximum and minimum RH. If raw deficits are reversed or implied humidity is nonpositive or out of order, use the daily mean dew point to derive both bounds, limiting supersaturation to 100%. Preserve daily mean dew point unchanged in both files. Retain the direct VPD set as a diagnostic. Verify equivalent nonhumidity fields, reproducibility, and Forest reads. Record every exceptional date and its water weight. This comparison includes forcing, calendar, climate producer and storm generation differences.

## Shared correction and restart · 28 December UTC

The original P25 hill 44 failed conservation during refreezing. The operator requested a patch and replay after the first six full treatments had finished. Use ae3db413 for both D6 and standard. Apply only its shared frost transfer correction to dc39d2d6 to preserve the previous drainage comparison. Restart all eleven conditions from their respective initial dates with identical deck hashes. Retain the [failure, cause and replay](methods.md#refreezing-failure-and-correction). No changes to the parameter grid, scoring rule, periods or consequence screens.
