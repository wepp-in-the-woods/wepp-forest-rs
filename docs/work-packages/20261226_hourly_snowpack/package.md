# Hourly single-layer snowpack

**28 December 2026 UTC · N5 “both” selected as the branch default**
Branch `feature/distributed-hillslope-hydrology` · Baseline Forest `07c65f88`

[Snow and streamflow report](n5/transfer.html) · [N5 findings](n5/README.md) · [Interflow research review](interflow/README.md) · [Nine-station report](n4/stations.html) · [N4 results and reproduction](n4/README.md) · [N3 integration evidence](n3/README.md) · [Radiation and albedo report](reflectivity/radiation.html) · [N2 evidence](n2/README.md) · [Reflectivity experiment](reflectivity/README.md) · [N1 verification](n1/README.md) · [Calibration controls](controls.md) · [Station and watershed qualification](qualification.md) · [Blackwood S13–S16](../20261223_blackwood_snow/package.md)

Use one hourly snowpack across climates with fixed parameters. **Before adding another physical process, assess the
frozen candidate across a wider SNOTEL network and multiple gauged
watersheds.** Include failures, even where the aggregate score improves.

## Current handoff

**28 December 2026 UTC · Branch decision.** From `e2b06c0a`, hillslopes and channel planes default to hourly Harder–Pomeroy and the single-layer hourly pack (“both”). Harder–Pomeroy always uses this pack. For historical RST runs and earlier factorial experiments see the [migration guide](../../run-files/v1/README.md#snow-migration). The [default checks](../20261227_subsurface_hydrology/integration/defaults.md) establish equivalence to the explicit settings. D7 will evaluate routed Blackwood and Cedar with distributed D6. The prior findings below refer to their original revisions.

**27 December 2026 UTC · Subsurface hydrology handoff.** Continue the drainage investigation in the [D1–D8 work package](../20261227_subsurface_hydrology/package.md). Start with the [control ledger](../20261227_subsurface_hydrology/controls.md#first-checks). Keep the N5 snowpack decision, hill 180 numerical review and prior experiment records here. No production change or calibration is implied.

**27 December 2026 UTC · Surface routing and soil clock.** The [paired runs and contact tests](surface/README.md) trace Blackwood's January runoff change to greater December drainage on the finer soil grid. Refining the surface grid alone had little effect. The October Cedar replay shows a 0.43 mm jump in lateral export between 60 and 30 seconds when the receiving layer can force full vertical conductivity. Test that trigger with coupled histories and the same rule in both climates. Retain all calibration and production defaults.

**27 December 2026 UTC · ET and management boundaries.** The [coupled ET study](invariance/README.md) found that 54 of 60 OFE count changes exceeded 0.1% when the soil column count changed with them. Mapping equivalent management to the same physical cells before simulation preserved ET to roundoff, including unequal reporting units. Retain the proposed 0.1% check for equivalent representations. Allow physical refinement to resolve different root-zone conditions. Test spatial and time convergence separately before selecting a grid or drainage law. No production or calibration changes.

**27 December 2026 UTC · Physical spacing and OFEs.** The [interactive profiles](spacing/spacing.html) and [methods and results](spacing/README.md) cover 72 full uniform-slope histories and 258 independent storm tests. At fixed Cedar Kcb 0.80 and Blackwood 0.95, moving from one to forty soil columns on the same 80 m plane raised annual Room delivery by 20.29 and 88.14 mm respectively. Regrouping fixed cells preserved the independent event calculation. All 44 sampled Cedar hills gained October delivery, while three hills accounted for 60% of the absolute November change. Test a coupled physical soil grid independent of management, including uptake, surface returns and winter timing. Hold adoption and calibration.

**27 December 2026 UTC · Drainage at Cedar Kcb 0.80.** The [interactive report](drainage/drainage.html), [findings](drainage/README.md) and [reproduction](drainage/methods.md) compare 900 complete hillslope histories. The operator retained Cedar 0.80 for investigation. Keep Blackwood at S12 including Kcb 0.95 and precipitation ×1.20. Allowing unsaturated soil beneath donors accounted for most of the October delivery gain. Shared drainage bounded by receiving space raised Cedar October delivery from 7.45 to 12.63 mm and lowered November from 54.17 to 47.78 mm. The receiving constraint prevented a large artificial shift from lateral to surface flow at Blackwood. Test sensitivity to OFE length and connectivity at fixed physical resolution. Hold adoption.

**27 December 2026 UTC · Basal crop coefficient.** The [interactive Kcb report](kcb/kcb.html) and [budgets and reproduction](kcb/README.md) compare 636 new hillslope histories with 152 archived controls. At Cedar, lowering Kcb from 1.10 to 0.80 left 52.5 mm more deep water before the October 1994 flood. Delivery increased by 3.88 mm over two days, by 23.45 mm on the wet November 1999 day and by 240 mm per year. Blackwood’s 0.95 to 0.80 test added 63 mm per year. The drainage follow-up uses the operator-selected Cedar 0.80. Check vegetation assignments, independent ET and soil moisture and uptake under subdivision before considering a routed comparison.

**27 December 2026 UTC · Seasonal root uptake.** The [depth budgets and paired source soils](roots/README.md) show a median 313 mm summer decline in the 600–1,400 mm interval across sampled Cedar hills. Hill 1 roots reached the profile bottom under a 2 m maximum. The October 1994 deficit persisted without land-use hydraulic overrides, while Blackwood January 1997 delivery increased by 5.04 mm. Check five Cedar forest management discrepancies, root uptake under subdivision and concurrent layer drainage before introducing parameters. Keep production, calibration and fire treatments on hold.

**27 December 2026 UTC · Soil contacts.** The [hourly ledger, time-step tests and analytical controls](contacts/README.md) found no decrease in saturated vertical conductivity between retained source horizons in 75 sampled Cedar OFEs. Preparation introduced one at 200 mm on 72.76% of sampled area. On hill 1, upward redistribution from the 200–400 mm cell fell from 12.81 mm to zero at 15-minute steps. Lateral export fell as well. Check the surface treatment and pre-storm storage by depth before changing donor eligibility. Blackwood hill 1 was sensitive to time step during the January 1997 flood. Hold calibration and production changes.

**27 December 2026 UTC · Donor and transfer timing.** The [matched pulse, 32 uniform histories and 450 field histories](donor/README.md) show that weighting withdrawals by transmissivity changes their source depth. Neither weighting nor a one-hour boundary delay explains Cedar’s October flood deficit. Check for water perched above conductivity contrasts and trace summer uptake under subdivision. The [standard precision check](donor/README.md#standard-mode-numerical-finding) reproduced a positive lateral export without a representable stock change in an isolated long recession. Establish its impact under actual forcing separately. Production and calibration are unchanged.

**27 December 2026 UTC · Lateral transfer.** [Paired histories, uniform slopes and a depth step](lateral/README.md) test true lateral withdrawals entering the corresponding solver layer or the deepest available layer. Only 0.48 mm crossed Cedar’s internal OFE boundaries over 26–27 October 1994. Two-day delivery increased by 0.026 mm. All 103 sampled links have equal profile depths, so the shallow fallback was tested separately. Changing segmentation still alters runoff and ET. Review the discontinuity in donor support and the order of within-hour transfers before adoption. Production and calibration remain unchanged.

**27 December 2026 UTC · Partial-depth investigation.** The [450 paired histories](partial/README.md) remove producer rounding and the extra Forest cell in scratch. Keep the [200 mm surface treatment boundary](storage/horizons.md). Partial depth preserves mapped intervals up to the existing ceiling. It leaves 140.20 of 142.28 mm in Cedar soil on 27 October 1994 and adds 24.42 mm of Blackwood delivery on 1 January 1997. April ASO comparisons are unchanged. Direct whole-soil retention has little annual ET effect. Excluding rock volume from storage sharply reduces summer uptake and amplifies the wet November flood. Trace the 26–27 October storm sequence and seek independent soil and ET constraints before adoption. Production inputs and defaults remain unchanged.

[N5](n5/README.md) compared four frozen treatments in two gauged
watersheds and both hydrology modes. H–P plus the hourly pack raised
Blackwood daily KGE from 0.787 to 0.876 but lowered Cedar validation
KGE from 0.771 to 0.746. On 9 April 2022, ASO measured 291.1 mm SWE.
The combined model held 59.9 mm. The [interactive report](n5/transfer.html)
shows the outlet, storage and timing tradeoffs alongside the repaired
nine-station panel. At the time of N5 the hourly pack was opt-in.
Review the [limits and next decision](n5/README.md#limits-and-next-decision)
before any calibration or new process.

**Numerical qualification.** The release rejected one minute in
Blackwood distributed legacy, hill 180, OFE 11, 20 February 1986.
The [precision study](n5/precision.md) documents the full-history
scratch replay used only for that sensitivity. Standard reproduced the
direction of the discharge changes. Production code is unchanged.

The [six-airport phase report](phase/phase.html) and [reproduction notes](phase/README.md)
compare H–P and RST on identical wet spells and hours. At −1.5 °C,
RST missed 396 of 845 observed snow events. H–P missed 105 but raised
false snow alarms from 2 to 44. The observed rain bias makes compensating
errors plausible at Cedar. Local phase and storage remain unverified.

The [Cedar timing and canopy screen](melt/README.md) found an autumn
flow deficit even under legacy with very little net snow storage.
Mapped woody cover differs much more between basins than reported
plant cover. The [hourly rain and flood audit](rain/README.md) found
only 9.58 mm of rain over snow on 25 November 1999 against a daily
estimate of 69.89 mm. The corrected soil transfer rule accounts for
most of the simulated flood change between revisions. The autumn
volume deficit persists under both rules. The [hourly soil trace](recharge/README.md)
locates the deficit on the hillslopes. On 27 October 1994, soil gained
139.7 of 142.4 mm of liquid. The former rule generated almost all the
old surface response through soil return. In the [frost and conductivity
screen](conductivity/README.md), removing the rain term changed Cedar
sample delivery by at most 0.052 mm/day over 24 years. Switching on frost
at Blackwood changed one sampled storm day by −6.07 mm and shifted one
of 50 peak dates. The [depth replay and soil survey audit](storage/README.md)
kept the internal 200 mm break. Removing Forest’s extra bottom layer
added 2.09 mm of Cedar delivery on 25 November 1999 and 18.98 mm at
Blackwood on 1 January 1997. Cedar stored more water than the estimated
fine-earth pores could hold on 73.5% of sampled area-days. Check the
volume basis and fragment storage before changing soil or snow physics.
The effect on routed Blackwood discharge remains open.
Keep any new physics or parameter trials on hold for review.
Apply the [shared melt criteria](qualification.md#shared-melt-physics-and-blackwood-protection)
to any proposed change. Use one formulation across basins and protect
Blackwood snow storage and streamflow even if Cedar scores improve.

## WEPPpy integration and remaining checks

The hydrology branch includes [Forest-owned specialization](storage/resolver.md) at 962f6446. See the [implemented YAML](../../run-files/v1/soil.md) and [Cedar file](../../run-files/v1/cedar.soil.yaml). [WEPPpy PR 897](https://github.com/rogerlew/wepppy/pull/897) and [wepppyo3 PR 10](https://github.com/wepp-in-the-woods/wepppyo3/pull/10) merged. The development extension is installed. The companion executable and production image dependencies still need release qualification.

The opt-in disturbed-rs preset selects its own management map with frost and KSFlag enabled. The legacy map and presets remain unchanged. Check an actual generated project for the selected map, KSFlag 1 and active frost in cold weather. The [run file’s frost input](../../run-files/v1/README.md) supplies parameters. Its presence alone does not activate frost. Use the [surface conductivity comparison](conductivity/README.md#cedar) to verify what cover effects the mapped values already include before changing any hydraulic parameter.

## Earlier stages

The [N1 column](../../../src/continuous/snowpack.rs) at `435a325b`
reproduced all four direct hourly treatments in both water precisions
for SWE, depth, temperature, melt, refreezing and delivery.
[Checks and balances](n1/README.md) document two heat rounding
differences. N1 left the production WINTER path unchanged.

The [N2 estimator](n2/README.md) at `1d99fd99` uses supplied daily
sunlight, hourly air and daily dew point. At fixed albedo 0.50 the
estimated longwave reduced Col de Porte survey SWE MAE from 169.88 to
63.33 mm against matched empirical longwave. Wet-hour longwave is low
at both sites. Spring drainage and storm recession remain concerns.

A separate [reflectivity experiment](reflectivity/README.md) found
aging improved absorbed sunlight MAE over a fitted constant by
1.55 W/m² in the later French winters. The Swiss winter mean exceeded
the assumed fresh endpoint. Keep this diagnostic outside the pack.

[N3 integration](n3/README.md) at `3fe2067c` enables
`snowpack_model = "single_layer_hourly"` in both roles. Omitted and
explicit legacy settings reproduced the parent on 46 years of
Blackwood hillslope 14 and two connected controls. Changing the
pack at fixed RST reduced peak SWE on this hillslope. Adding H–P
reversed the direction. This is a sensitivity check only.

[N4](n4/README.md) ran the frozen nine-station comparison. Tahoe
peak-date MAE fell from 21.6 to 10.0 days with both changes. Daily
SWE MAE barely changed there and rose at every expansion station in
standard mode. Both complete distributed expansion comparisons also
worsened. Of 112 histories, 12 distributed runs stopped on a water
gain during frost exchange at CSS Lab, Niwot or Snowbird.

[N4 frost investigation](frost/README.md) traced all 12 gains to
unmet withdrawals discarded at the bottom of the frost mesh.
Native FRWATC gained 0.01011906 mm on the captured Niwot transfer
with no external flux. The [Rust repair and repeat](frost/repair.md)
at `69ba651b` completed all 112 histories. The five expansion sites
now have a complete distributed comparison. Their daily SWE MAE rose
from 135.7 to 238.0 mm with both changes. The native defect remains
open. [N5 inputs and masks](n5/plan.md) were frozen at `777062bb`.

## Decision and evidence

The [coupled Col de Porte study](../20261223_blackwood_snow/coupled/README.md)
replayed 103,968 hours. With recorded rain and snowfall, mean absolute
SWE error at 297 surveys was 181.97 mm with empirical radiation, 87.89
with observed incoming longwave, 123.16 with observed solar absorption
and 46.86 with both. All 18 winters improved with both. The analytic
longwave approximation changed the combined survey error by 0.06 mm
relative to the finer fourth-power check.

The best result uses measured reflectivity and observed snow presence.
It is a diagnostic benchmark. The operational trial must rely only on
the supplied climate, site and run inputs. The same diagnostic ran too
cold relative to buried probes, made the pack too deep and released
excess water near the start of rain events. Carry these discrepancies
into qualification. Defer the previously suggested conductive surface
test, additional layers, liquid storage or delay, albedo aging, new
vapor exchange and further settling processes.

## Implementation sequence

| Stage | Deliverable | Evidence before moving on |
|---|---|---|
| N0 · Design recorded | Single-layer contract, [four controls](controls.md), observation inventory and qualification plan | Review the proposed key names and the radiation input boundary. No new run-file fields ship at this stage. |
| N1 · [Verified](n1/README.md) | Port the analytic column with an explicit hourly forcing interface. Keep it independent of run-file parsing, observation files and hydrologic routing. | Verify the [one-hour examples](controls.md#one-hour-checks), conservation and continuous Col de Porte histories with supplied fluxes. |
| N2 · [Verified in isolation](n2/README.md) | Specify and verify one deterministic estimate of incoming longwave from available climate. Supply shortwave at the snow surface, then apply fixed albedo once. | Compare estimated and measured radiation before changing any settings. Run the same column with observation inputs removed. Record the residuals by weather, season and station. |
| N3 · [Verified](n3/README.md) | Wire the candidate into both roles and precisions with the [run-file contract](controls.md#run-file-contract). | Pass compatibility, clock, balance and full-deck checks. Freeze code revision, forcing, controls, evaluation samples and metrics before seeing transfer scores. |
| N4 · Replayed | [Nine-station comparison](n4/README.md) and [interactive histories](n4/stations.html). | Keep the first results alongside the [verified Rust repeat](frost/repair.md). |
| N5 · Review | [Two watersheds and nine stations](n5/transfer.html) · [Results](n5/README.md) · [Reproduction](n5/methods.md). | Operator reviews transfer and the numerical sensitivity before selecting further work. |


N1–N3 are implementation and verification. N4–N5 are manual scientific
studies. No production change, fitted parameter, new watershed run or
default promotion is part of the N0 record. Preserve S12 and hold S15.

## Hourly contract

Use the [existing phase solver](../../../src/continuous/phase.rs) and
[station column](../20261223_blackwood_snow/col_de_porte/column.rs) as
separate owners. The column accepts **already partitioned** snow and
rain in water equivalent. The reference candidate pairs it with hourly
Harder–Pomeroy (H–P). Allow fixed legacy RST comparisons to distinguish
changes in accumulation from changes in melt.

1. Carry ice water equivalent, physical depth and a single bulk ice
   temperature per OFE or channel plane across days and years. Derive
   density and cold content from these stocks. Keep one authoritative
   water stock. Empty ice gives zero depth and no stored heat. Preserve
   initial Forest depth and its separate 100 kg/m³ density. For an
   existing initial pack with no temperature input, start at 0 °C and
   record this assumption in the warmup check.
2. Evaluate [load-dependent creep](../20261223_blackwood_snow/load/creep.rs)
   from the opening stock and temperature. Add fresh volume by mass
   and density. Treat precipitation and rain sensible heat as arrivals
   at hour start. Fresh ice enters at the colder of air and 0 °C.
   Bare rain bypasses snow. New ice can melt in its arrival hour.
3. Use the [whole-pack enthalpy calculation](../20261223_blackwood_snow/enthalpy/phase.rs).
   In melt-equivalent units, enthalpy is liquid plus
   `(2.1 / 333.4) × ice × temperature_c`. Equilibrate arrivals,
   then integrate signed hourly atmospheric exchange analytically.
   Cold ice follows `C dT/dt = q₀ − kT`. Solve the first crossing
   with the exponential solution. At freezing, melt remaining ice
   or refreeze liquid before cooling. Stop exchange when ice is gone.
   Account for excess rain heat and unused atmospheric energy separately.
4. Update volume for ice loss and refreezing, respecting the specific
   volume of pure ice at 917 kg/m³. Release all remaining liquid in
   that hour. No persistent liquid, daily mean temperature switch
   inside the column, density-triggered release or internal substeps.
   Preserve the rain-origin flag as bookkeeping.
5. Reconcile ice change with snowfall plus freezing less melting and
   delivery with rain plus melting less freezing. Independently sum
   the signed heat terms and exported enthalpy. Check hourly, event,
   winter and terminal balances in both water precisions. Track changes
   in soil and routing stores independently downstream.

### Radiation boundary

Use W/m² with heat into snow positive. Form absorbed sunlight once as
`(1 − albedo) × incident shortwave` after terrain and cover effects.
Use incoming longwave at the same surface. With K = 273.15 K, outgoing
flux is `σ K⁴ + 4 σ K³ T`, where T is the modeled bulk temperature
in °C and σ = 5.670374419 × 10⁻⁸ W m⁻² K⁻⁴. Retain unit emissivity,
the existing atmospheric wind and rain heat terms and the reference
latent heat 333.4 kJ/kg. Keep units and time conversion at the forcing
boundary. Exclude the legacy empirical net radiation terms when these
fluxes are used. Document cover treatment explicitly for forested decks.

The [scratch runner](../20261223_blackwood_snow/coupled/run.rs) uses
measured fluxes for diagnosis. Keep that path available to a standalone
test harness. Text, v2 and v3 climate support must describe what the
files actually supply. Embedded hourly air alone does not supply
longwave. No runtime fetch or silent substitution of observed snow.
Select the estimation method in N2 using radiation evidence, including
dry nights, daylight and rain. Document the air, humidity, cloud and
wind inputs separately for phase and heat. Preserve ET and frost forcing.
Hold a free longwave correction out of the calibration interface.

## Verification and integration

* Reproduce the [four radiation treatments](../20261223_blackwood_snow/coupled/README.md#reproduction)
  using the exact archived forcing and observation masks. Retain the
  original fallback on missing reflectivity for that replay only.
  Compare hourly stocks, temperature, depth, melt, refreezing and
  delivery across full winters. Record the first and largest divergence
  with entering state and units. Use independent physical checks for
  bare rain, cold snowfall, mixed precipitation, partial freeze, warming,
  simultaneous arrival and depletion, and complete melt.
* Integrate at [WINTER](../../../src/continuous/winter.rs) for both
  [hillslopes](../../../src/continuous/driver.rs) and [channel planes](../../../src/continuous/channel_water.rs).
  Preserve the outer winter dispatch, arrival and midnight tail rules,
  prior temperature, trace handling, frost callback order and downstream
  release timing. A changed pack can change subsequent dispatch.
  Compare fixed arrival sequences first, then report actual dispatch
  and arrival differences in connected replays. Never restore a bare
  rain hyetograph over an hour with snowfall or retained water.
* Run reader and migration checks in both roles. Test omitted, explicit,
  invalid, duplicate and legacy alias inputs, inherited environment,
  obsolete flags, pass isolation and worker-count invariance. Keep the
  CLI operational only. Update callers, capabilities where applicable,
  [run-file documentation](../../run-files/v1/README.md#snow-and-precipitation-phase)
  and migration examples with implementation.
* Run `cargo test --workspace --locked`, rebuild the release CLI and
  compare parent and omitted or explicit legacy full decks before the
  opt-in studies. Include both phase modes, daily and embedded hourly
  air, a real snow deck and a connected winter event. Keep large
  studies out of CI. Measure verification cost and apply the
  [release test rules](../../release-test-governance.md).
