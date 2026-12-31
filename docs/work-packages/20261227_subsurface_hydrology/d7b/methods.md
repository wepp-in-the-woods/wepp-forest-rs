# D7b · Two tests of the lower soil boundary

28 December 2026 UTC · [Work package](../package.md) · [Protocol](plan.md) · [Interpretation](README.md) · [Interactive report](boundary.html)

## Isolate conductivity

The opt-in Forest-RS producer in WEPPpy `0ec9a204c` and ADR-0194 at `fb9a338fa` convert survey conductivity from µm/s to mm/h once, by multiplication by 3.6. The prior producer divided that result by 1,000 and rounded to five decimals. Where no restriction is mapped, the new default is 0.10 mm/h. The prior fallback was 0.01. A mapped zero remains zero. This default is a drainage assumption at the bottom of the profile. It does not imply that a survey measured the bedrock permeability.

This experiment substitutes the resulting terminal conductivity in V7778 hillslope profiles. It isolates that parameter from other changes to the soil producer. It does not exercise the entire NoDb to YAML path. No changes to archived projects, channel planes, management, climate, native WEPP or the Forest-RS solver are required. Explicit specialization and project overrides still take precedence. No new user setting is involved.

| Input | Blackwood Creek | Cedar Creek |
|---|---|---|
| Distributed solver | Forest-RS ae3db413 D6 | Same |
| Histories from 1 January 1980 | 46 years, 16,802 days | 24 years, 8,766 days |
| Hills / OFEs / reaches | 601 / 2,335 / 315 | 864 / 1,904 / 371 |
| Hillslope area / outlet element | 26.579114487 km² / 916 | 19.25814332 km² / 1235 |
| Weather | D25 archived Daymet, precipitation ×1.20 | N5 archived project weather |
| Kcb / anisotropy on anisotropic layers | 0.95 / 25 | 0.80 / 10 |
| Initial groundwater / deep loss | 0 mm / 0 | 0 mm / 0 |
| Recession / admission threshold | 0.04/day / 1 ha | 0.12/day / 1 ha |
| Reference terminal K | D25 and D7a1 Survey | Project map ×0.25 |
| Counterpart | Survey K or 0.10 | Remove project map, 0.10 throughout |

Both use smoothed temperature, hourly Harder–Pomeroy at zero offset, the single-layer hourly pack, 100 kg/m³ fresh snow, unit compaction, 0.50 albedo, active frost and the source OFEs. Retain isotropic layers. Run full histories, including initialization, with the same vegetation demand within each watershed. This addresses a producer question at fixed D6. The earlier [solver and standard hydrology contrasts](../d7a/README.md) are separate.

### Blackwood

Start with the [D25 inputs](../d7a/inputs.json) and [28 audited soil units](../d7a1/soils.csv). The [D7a1 Survey run](../d7a1/methods.md) already used direct conductivity on mapped restrictions, with 0.01 otherwise. Reconstruct each expected Survey soil file from D25 before accepting it. All profiles on each hill fall in a single conductivity class. The old footer uniquely identifies that class here. Do not invert a rounded conductivity to find the original survey value on other projects.

[Stage the rule](run_case.py) in a new directory. Check the remaining inputs, including groundwater coefficients, for equality. Compare each prepared soil file byte for byte with the earlier D7a1 runs. Reuse whole completed histories for 488 Survey hills and eight members of the uniform 0.10 panel (4, 22, 234, 298, 363, 378, 571 and 592). Recompute 105 hills. Route all 601 together through the D7a corrected-width network. The gauge observer captures ten specific dates without changing routing. The [hills table](blackwood/hills.csv) identifies the history and pass hashes for every hill.

### Cedar

The archived [N5 Cedar D-both deck](../../20261226_hourly_snowpack/n5/inputs.csv) contains 4,337 files. Its 864 hills all carry explicit map overrides. Verify that every footer equals the archived hill map value divided by four and all [nine source units](sources.csv) have no identified restriction. This leaves **no automatic change** on the existing project. Removing the map also removes its multiplier. The contrast therefore tests replacing the calibrated overlay with an unadjusted fallback. It cannot isolate the difference between 0.01 and 0.10 on an unconfigured Cedar project.

[Prepare both cases](cedar.py) by restoring saturated conductivity and anisotropy from the unmodified soil horizons, preserving retention, rock, initial saturation and the 200 mm treatment boundary. Recover the final recorded depth, including the two fixed-width rows in which the printed 152.0 cm depth touches the next field. Verify each depth against the rounded source profile. Set all five vegetation coefficients to 0.80 in both cases. Confirm byte equality of the control with the earlier 44 D-room hills. The previous N5 1.1 Kcb runs are unsuitable as a matched baseline. Keep the full archived channel plane inputs in both cases.

## Flow accounting and observations

[Reduce](reduce.py) daily WAT and PASS volumes with the [N5 readers](../../20261226_hourly_snowpack/n5/hills.py). Verify dates, OFE order, fixed areas, accepted HBP file identity, zero tile/seepage and all five solver checks. Use only terminal surface and lateral volumes. Sum evaporation of intercepted water, soil evaporation and plant uptake as ET. Soil storage already includes ice. Recompute recharge from layer drainage times the driver's single-precision OFE area. Reconstruct groundwater release independently as today's recharge times b plus yesterday's release times (1 − b). Closing groundwater is release times (1/b − 1). Inspect per-hill errors and integrated discrepancies at both the hillslope and channel boundaries.

Divide total volume by modeled hillslope area for equivalent depths. The channel balance is hill delivery plus net plane exchange less the change in reach storage and routed discharge. For storage terms with unknown opening values start differencing on day two. The reconstructed hillslope remainder also includes unreported surface and thaw stores. Report signed routing residuals separately from unmet withdrawal. Unmet demand is water the solver could not remove. It is not a mass imbalance. CPU times in the closure files sum all contributing histories, including reused ones. Concurrent host load and different levels of instrumentation preclude runtime rankings.

[Score](evaluate.py) elapsed daily outlet volume divided by 86,400 against USGS 10336660 and 14139700, without area scaling. Preserve [N5 masks and events](../../20261226_hourly_snowpack/n5/methods.md#observation-support). Compare all and unestimated days. Use equally weighted eligible monthly means for monthly scores. The joint score averages daily NSE and the original KGE. Draw 10,000 common calendar-year samples with replacement, seed 20261226, including the last partial Cedar year. Report 2.5th and 97.5th percentiles of paired differences. These intervals describe year sensitivity given the inputs. They exclude gauge bias, forcing errors, soil and model uncertainty. Both watersheds informed development.

Use complete calendar years for mean volumes, storage and spring timing. Pool November through March within those years. Use zero-based days since April 1 for centroid and half-volume timing. Fit scores include all eligible dates through September 29, 2003 on Cedar. The later Cedar annual and seasonal results end in 2002. The October–December 2003 simulation has no corresponding gauge support. Grouped hillslope contributions use 1989–2005 on Blackwood and 1982–2002 on Cedar. Divide each group's summed volume by total hillslope area. Local depths in the hill tables use the individual hill area.

Repeat the [D7a1 dry-week diagnostic](../d7a1/README.md) within each gauge period. Select August and September days with seven preceding days in the same month, eight measured gauge values and zero liquid supply in D25 or Cedar Map on the seven days following the opening reading. Report the median of closing flow, and the median ratio of closing to opening flow where the latter is positive. Overlapping windows share days. The retention statistic includes all routed pathways.

Apply the [D7a physical screens](../d7a/plan.md#consequence-screens) to the full Blackwood period and both Cedar periods. Retain all-cause flags even when other measures improve. Compare observed flood dates to the highest simulated daily mean within one day, preferring the center and then earlier date on ties. Track lag, the centered seven-day volume and the three following days. For five Blackwood storms compare 96 consecutive half-hour means per storm. Verify the integral against the two elapsed daily volumes. Seasonal flood pools overlap the main Blackwood pool and are omitted from flag counts.

[Check snow](snow_check.py) on the S13 ASO common footprint at each survey close and on the original SNOTEL proxy hills over matched complete water years. Use the earlier area-spaced 36-hill D7a1 panel for a separate depth diagnostic because production WAT omits depth. Repeat each full history with the pinned D7a snow observer. Require identical pass bytes and daily SWE, liquid, recharge, surface, lateral and groundwater series. Restrict the ASO depth mean to terrain cells in those hills. Full-footprint SWE and sample depth have different spatial support. This sample cannot qualify depth over the unsampled area. The producer experiment leaves the snow equations fixed. Soil ice can affect the hours when winter processing runs.

After seeing the Blackwood result, [repeat NSE scoring](influence.py) without the largest observed day, its centered week and the union of 50 fixed flood weeks. This is a post hoc influence check. All simulations, primary scores and review limits remain unchanged. Each reduced score recomputes the mean on retained observations.

### A second historical comparison

[Dobre et al. (2022), Table 3](https://doi.org/10.1016/j.jhydrol.2022.127776) reports 0.04/day recession and zero deep loss. The [archived inputs and outputs](https://doi.org/10.4211/hs.12fce010911045f5b879730ad1f38388) provide an independent check on how survey values were used. The executable revision of the archive is unknown. [Read](archive.py) 681 soil files, verify direct conversion on 528 mapped profiles and last-horizon conductivity (25.2–558 mm/h) on 153 others. Parse each dated EVENT, SUBEVENT and NO EVENT record including continuation lines. Sum terminal surface, lateral and groundwater volumes. Annualize each sum by 365.25 divided by elapsed days and divide by each simulation’s own area. Use the same dates in D6 without resetting the prior decade. The archive starts in 1990 with 100 mm of groundwater. The [derived shares](blackwood/archive.csv) are an analysis of these archived simulations. The paper does not provide those fractions. The [Brooks comparison](../d7a1/plan.md) uses a different period, modeled yield and drainage area.

## Manual reproduction

From the repository root use the [project Python environment](../../../python.md), the [D7a release and observer builds](../d7a/methods.md), and completed [D7a1 cases](../d7a1/methods.md). Use the archived D6 and N5 decks above, including the original SSURGO caches, the D-room comparison, S13 terrain, ASO grids, station series and SNODAS cache. All path-specific readers are local diagnostics. Keep the historical archives read-only.

```sh
uv sync --locked --group analysis
P=$PWD/.venv/bin/python
D=docs/work-packages/20261227_subsurface_hydrology/d7b
W=/workdir/scratch/forest-d7a.ice44
R=/workdir/scratch/blackwood-d7a1-1000-e7a69f53
U=$(mktemp -d /workdir/scratch/d7b.XXXXXXXX)
"$P" -B "$D/run_case.py" "$W" "$R" "$U" blackwood 23
"$P" -B "$D/run_case.py" "$W" "$R" "$U" map 21
"$P" -B "$D/run_case.py" "$W" "$R" "$U" fallback 22
"$P" -B "$D/reduce.py" "$W" "$U" D25 blackwood map fallback
"$P" -B "$D/evaluate.py" "$R" "$U" blackwood cedar
"$P" -B "$D/snow_check.py" "$W" "$U" observe 4
uv run --isolated --locked --group geo --group analysis python -B "$D/snow_check.py" "$W" "$U" /tmp/blackwood-check-1vK10b
"$P" -B "$D/archive.py" "$U" "$R/dobre/model.zip"
"$P" -B "$D/influence.py"
"$P" -B "$D/report.py"
"$P" -B "$D/verify.py"
```

For the last archive step use HydroShare’s `lt_202012_62_Blackwood_Creek_CurCond.zip` with MD5 `6212b8a820946c2e880f39f0287812b3`. The published scratch directory is `/workdir/scratch/forest-d7b-83519a07`. To work with completed results, skip the three simulation commands and the depth observer command and use that directory as U. To verify the committed evidence without any model archives run only the report and verification commands. The [browser test](browser.py) accepts a screenshot directory and an optional report URL under the [project preview](../../20261223_pages_viewer/package.md#local-verification). Use Chromium with Playwright, for example `uv run --no-project --with playwright python -B "$D/browser.py" "$U"`.
