# Blackwood channel delivery calibration protocol

28 December 2026 · [Parent sediment study](../package.md) · Experimental channel-only fit

Use archived Forest-RS D10, with 601 fixed hillslope passes, 315 channels and unchanged Daymet ×1.20, snowpack, frost and hydrology. Start every route with empty inventories on January 1, 1980 and finish on December 31, 1992. Preserve the 36 [sediment windows](../../20261214_blackwood_negative_sediment/windows.csv) and all 3,925 scored days from January 1982 through September 29, 1992. No holdout. Use the same total-export versus suspended-load comparison as the baseline. Retain native Forest as a historical reference. No adjustments for drainage area or bedload.

## Objective before inspecting trial results

Minimize the average of three natural-log errors, each with one third of the weight.

1. Mean absolute log ratio of simulated to observed event mass, giving each window equal weight.
2. Absolute log ratio of total mass across event windows. This gives the largest floods a voice.
3. Absolute log ratio of total mass outside the windows. This penalizes replacing missing storm sediment with year-round erosion.

Zero simulated mass against positive measured mass gives infinite error. Also report the count within 50–150%, bias for all days, daily timing, separate early and late results, the two 1986 floods and channel stocks. A lower score alone does not establish physically credible source attribution.

## Search

Hold geometry, roughness, erodible depth, thresholds for all other processes and the R3 equations fixed. Begin with the [previous Blackwood ranges](../../20261215_blackwood_calibration/package.md) for channel erodibility and critical shear, the [existing R3 controls](../../../usersum/channel-parameterization.md) and the earlier sensitivity treatments at a250ab36 in 20261217_depletion and 20261217_accumulation. Use individual contrasts and paired changes. The limit treatment is an extreme sensitivity check. Refine around informative settings, keeping levels sparse. Compare full channel balances and discharge against the unaltered route. Make no change to defaults or project files.

### Second batch

The first batch through July 1986 showed the strongest response to settling. The extreme treatment delivered 27% of measured event load and 278% outside windows. Isolate the settling exponent at 2 and 4. Delay onset from one to two times 19 Pa with exponent 4. Test 50 and 100 Pa at twice the original erodibility and exponent 4 to see whether suppressing low-shear erosion can help separate storms from other days. At each higher threshold also test 0.1 times the original settling factor. Include zero gravitational settling as a diagnostic only. Keep all other settings fixed and retain every completed case.

### Final contrasts

With the second batch through March 1986 the 50 and 100 Pa mixed treatments bracketed the outside mass, so add 70 Pa. Complete the 19–35–50 Pa contrast at K ×2 and power 4. Pair K ×2 with the 0.1 settling factor on its own, and check 0.03 at original K to approach the zero-settling diagnostic without disabling settling. Stop there and assess the joint tradeoff. Rank the unchanged control, screen and refinement cases together. Report the limit and noSettle stress cases separately.
