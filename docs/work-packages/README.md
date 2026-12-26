# Rust work packages

See the [backlog tracker](../backlog/TRACKER.md) for deferred concepts,
including the [sediment recovery studies](../backlog/20261222-sediment-recovery.md).

| Status | Assignment | Next action |
| --- | --- | --- |
| Qualified locally | [Linux development qualification and Forest comparison](20261224_linux_development/package.md) | Measure sustained throughput on both hosts before assigning large batches by speed. |
| Verified locally | [Climate Parquet v2 and v3](20261225_climate_v2/package.md) | Review the [six-airport comparison](20261225_climate_v2/hourly/README.md) and [spring thaw error](20261225_climate_v2/hourly/seasons.csv) alongside the [Blackwood station results](20261223_blackwood_snow/air/README.md). Keep [smoothed](20261225_climate_v2/daily/README.md) for daily inputs. [Earlier timing study](20261225_climate_v2/timing/timing.html) · [Localized correction](20261225_climate_v2/localized/temperature.html). |
| S14 · Operator review | [S13–S16 Blackwood snow and seasonal discharge](20261223_blackwood_snow/package.md) | [Observed outflow and temperature](20261223_blackwood_snow/outflow/outflow.html) · [Field evidence](20261223_blackwood_snow/outflow/README.md) · [Surface melt and refreezing](20261223_blackwood_snow/conduction/conduction.html) · [Matched hourly evidence](20261223_blackwood_snow/conduction/README.md) · [Continuous single-layer temperature](20261223_blackwood_snow/enthalpy/enthalpy.html) · [Winter evidence](20261223_blackwood_snow/enthalpy/README.md) · [Hourly melt and release](20261223_blackwood_snow/melt/melt.html) · [Single-layer findings](20261223_blackwood_snow/melt/README.md) · [Continuous surface layers](20261223_blackwood_snow/surface/surface.html) · [Dry-spell losses](20261223_blackwood_snow/surface/README.md) · [Fresh snow and dry spells](20261223_blackwood_snow/mixing/mixing.html) · [Matched loads](20261223_blackwood_snow/mixing/README.md) · [Snow load and settling](20261223_blackwood_snow/load/load.html) · [Findings and controls](20261223_blackwood_snow/load/README.md) · [Tracked ice temperature](20261223_blackwood_snow/compaction/compaction.html) · [Hourly drainage](20261223_blackwood_snow/storage/storage.html) · [Fitted watershed comparison](20261223_blackwood_snow/watershed/watershed.html). Review the proposed replay at Col de Porte. Hold adoption and fitting. |
| S12 · Baseline complete | [S9–S12 Blackwood flood performance and discharge attribution](20261223_blackwood_diagnosis/package.md) | Keep the three matched controls for [S13](20261223_blackwood_snow/package.md). [Internal anisotropy](../backlog/20261223-internal-anisotropy.md) is deferred. |
| Baseline complete | [S8 Blackwood calibration and flood routing](20261222_s8_blackwood/package.md) | Use the [archived controls](20261222_s8_blackwood/calibration/README.md) for S9–S12. |
| Implemented | [Work-package viewer and report styling](20261223_pages_viewer/package.md) | Keep report provenance alongside each experiment. |
| Integrated · Opt-in | [S7 Wave-1 qualification](20261222_s7_wave1/package.md) | Use the [S8 integration findings](20261222_s8_blackwood/calibration/design.md) when qualifying later changes. |
| Budgets passed in scratch | [S6 Wave-1 station cost](20261222_s6_station/package.md) | [See the integrated results and TOC decision.](20261222_s7_wave1/package.md#timing-report-and-handoff) |
| Measured in scratch | [S5 coupled Wave-1](20261222_s5_coupled/package.md) | [See the optimization and connected timing results.](20261222_s6_station/package.md) |
| Verified in scratch | [S4 Wave-1 transfers and storage](20261222_s4_transfers/package.md) | [See coupled consumer checks.](20261222_s5_coupled/package.md#consumer-checks) |
| Comparison complete | [S3 Wave-1 interval reduction](20261222_s3_reduction/package.md) | [See the timing and supply corrections.](20261222_s4_transfers/package.md) |
| Comparison complete | [S2 Wave-1 interval refinement](20261222_s2_wave1/package.md) | [See the interval reduction results.](20261222_s3_reduction/package.md) |
| Baseline complete | [S1 hourly Wave-1](20261222_s1_wave1/package.md) | [See the refinement results.](20261222_s2_wave1/package.md) |
| Passed | [S0 water performance](20261222_s0_water/package.md) | [See the hourly sediment comparison.](20261222_s1_wave1/package.md) |
| Integrated | [Green–Ampt depth reuse](20261222_depth/package.md) | [See the P11 profile.](20261222_s5_coupled/package.md#p11) |
| Trial verified | [Repeated ponded infiltration solves](20261222_ponding/package.md) | [See the production replay.](20261222_depth/package.md) |
| Measured | [Exact reuse between strips](20261222_reuse/package.md) | [See the deck 1 trial.](20261222_ponding/package.md) |
| Verified | [Strip shear and shared Yalin terms](20261222_shear/package.md) | [See the repeated-input comparison.](20261222_reuse/package.md) |
| Profile complete | [Stage 2A.4 performance baseline](20261222_profile/package.md) | [See the first optimization.](20261222_shear/package.md) |
| Reference verified | [Eight corrected hillslope controls](20261222_controls/package.md) | [Use the paired timings and profiles.](20261222_profile/package.md) |
| Verified after fix | [Outlet time refinement](20261222_outlet_clock/package.md) | [Use the refreshed controls.](20261222_controls/package.md) |
| Three layouts passed | [Head and side inflows](20261222_side_inflows/package.md) | [See the corrected outlet comparison.](20261222_outlet_clock/package.md) |
| Corrected | [Distributed interrill runoff and melt](20261222_interrill/package.md) | [See the regenerated passes.](20261222_side_inflows/package.md) |
| Initial diagnosis | [Kamloops hill 45](20261222_hill45/package.md) | [Use the corrected results.](20261222_interrill/package.md) |
| Intact watershed passed | [Kamloops at 2 m](20261222_kamloops/package.md) | [Review the side inflow check.](20261222_side_inflows/package.md) |
| Two networks passed | [Distributed tributaries at a confluence](20261222_confluence/package.md) | [Review the intact Kamloops replay.](20261222_kamloops/package.md) |
| One reach passed | [Connected routing at 2 m](20261222_connected_routing/package.md) | [Follow the confluence results.](20261222_confluence/package.md) |
| Functional · Opt-in | [Distributed hourly hillslopes](20261222_functional_hydrology/package.md) | Continue connected routing checks. Defer optimization. |
| Bounded check passed | [Time refinement at 2 m](20261222_time_refinement/package.md) | [Keep the original hydraulic step. Carry the timing cases into routing checks.](20261222_time_refinement/decision.md) |
| Development mesh selected · A06 held | [Stage 2A.3 spatial convergence](20261221_spatial_convergence/package.md) | [Keep the spatial comparisons for qualification.](20261221_spatial_convergence/decision.md#sediment-stability) |
| Diagnostic | [Two pulses with ponding](20261222_coupled_pulses/package.md) | [Retain the timing control for regression checks.](20261222_coupled_pulses/decision.md#next-decision) |
| Selection held | [Moving front and rewetting](20261222_moving_front/package.md) | [Review the coupled pulse comparison.](20261222_coupled_pulses/decision.md) |
| Selection held | [Contact and settling](20261222_contact_settling/package.md) | [Review moving-front results](20261222_moving_front/decision.md) and measure P11 work during rain. |
| Selection held | [Hillslope study](20261221_hillslope_study/package.md) | [Review contact and P11 results. Seek synchronized toe timing.](20261222_contact_settling/decision.md) |
| Selection held | [Smooth-wave propagation](20261221_wave_propagation/package.md) | [Review the isolated shock and fan tests.](20261221_hillslope_study/decision.md) |
| Selection held | [Rectangular admission and propagation](20261221_boundary_admission/package.md) | [Follow the wet and dry comparison](20261221_wave_propagation/decision.md) and seek independent return timing. |
| Selection held | [Analytical front and return timing](20261221_front_exposure/package.md) | [Separate intake from propagation and obtain independent toe timing.](20261221_front_exposure/decision.md#next-action) |
| Selection held | [Controlled boundary experiment](20261221_boundary_experiment/package.md) | [Resolve downstream exposure and toe-return timing.](20261221_boundary_experiment/decision.md#next-decision) |
| 2A.2 complete · A06 held | [Stage 2A.2 conservative water state](20261221_conservative_water_state/package.md) | [Carry the corrected water state into 2A.3 spatial convergence. Keep P11 optimization for 2A.4.](20261221_conservative_water_state/decision.md) |
| H08 complete · A06 held | [Stage 2A.1 hydrology hardening](20261221_hydrology_hardening/package.md) | [Resolve water precision, mesh sensitivity and P11 cost before freezing a candidate.](20261221_hydrology_hardening/decision.md) |
| A06 held | [Stage 2A distributed hydrology architecture](20261221_hydrology_architecture/package.md) | Resolve [water precision and erosion sensitivity](20261221_hydrology_architecture/decision.md) before freezing a candidate. |
| Partial qualification | [Stage 1 distributed hillslope hydrology](20261221_distributed_hydrology/package.md) | Keep the [stopped histories](20261221_distributed_hydrology/qualification.md) separate from final candidate verification in [Stage 2A](20261221_hydrology_architecture/package.md). |
| Verified locally | [Snow albedo](20261221_snow_albedo/package.md) | Optional fixed fraction in both TOML controls. |
| Verified locally | [TotalWatSed3 performance](20261220_totalwatsed3/package.md) | [Replay results](20261220_totalwatsed3/package.md#scale-and-artifacts) for 36, 1,740 and 24,218 hillslopes. |
| Public downloads verified | [1.3.3 sediment capability declarations](20261220_sediment_capabilities/package.md) | [Qualification evidence](20261220_sediment_capabilities/package.md#qualification-results) and [notes](../../release/wepp_forest_rs_261222_release_notes.md). [Version DOI](https://doi.org/10.5281/zenodo.25460665). |
| Native checks complete | [Optional hillslope tracing](20261220_optional_hillslope_tracing/tracker.md) | [Measured default costs and generated-file parity](20261220_optional_hillslope_tracing/results.md). |
| Native trials complete | [Hillslope event tracking threshold](20261219_hillslope_event_threshold/package.md) | Evaluate 10 and 100 kg against exact tracking on the 46-year archive. |
| Native implementation verified | [Default watershed sediment reports](20261219_watershed_sediment_outputs/package.md) | See [worker sizing and measured default costs](20261219_watershed_sediment_outputs/results.md). |
| [1.3.2 verified](20261220_release_framework/tracker.md) | [Public releases and vendored source](20261220_release_framework/package.md) · [Specification and compliance matrix](../requirements/release-framework.md) | [Withdrawal complete](20261220_release_framework/withdrawal.md). Use the [verified 1.3.2 record](../../release/records/wepp_forest_rs_261221.json) for the separate WEPPpy handoff. |
| [1.3.1 verified](20261219_hbp_read_ahead/tracker.md#release-131) | [HBP read-ahead](20261219_hbp_read_ahead/package.md) · [Specification](../requirements/hbp-read-ahead.md) | Check cold storage, constrained local runs and openWEPP worker headroom. |
| [1.3.1 native checks](20261219_hbp_read_ahead/tracker.md#release-131) | [Watershed routing on extensional-deepness](20261219_extensional_routing/package.md) | Compact R3 bed storage and independent mass checks. Full 46-year native replay in 8m42.35s. All 13 tables, manifest and terminal stock comparisons passed. |
| Native builds verified | [1.3.0 reissue](20261219_release_130/package.md) · [Hill 77](20261213_hillslope_support/p77.md) | Install the matching 261219 pair and check worker behavior. |
| Reader and writer verified | [HBP 2.3](20261219_hbp23/package.md) | Use 2.3 for configured hourly panels only. |
| Implemented in Rust | [Hillslope pollutant delivery](20261219_pollutants/package.md) | Keep WEPPpy input selection and reports in a separate package. |
| Verified | [Routine test scope and Python tools](20261219_release_tests/package.md) | Use [release test governance](../release-test-governance.md) to select studies and review sustained increases in CI time. |
| Native builds verified | [1.2.2 reissue](20261218_release_122/package.md) | Check space, worker count and recovery before deployment. |
| Verified on Forest | [Long hillslope batches](20261218_hillslope_batch_performance/package.md) | Review per-worker memory and scratch demand before integration. |
| Native candidate verified, report approved | [1.2.1 qualification](20261218_release_121/package.md) | Keep the [approved report](../release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.0.pdf) with the tested pair. Assess launcher readiness separately. |
| Reader rechecked | [Native reporting](20261218_native_reporting/package.md) | Keep the [verified reader pair](20261218_release_121/package.md) together and test the intended worker. |
| Verified locally | [Native hillslope execution](20261218_native_execution/package.md) | Qualify the [supervisor contract](../run-files/v1/batch.md) inside the intended worker environment. |
| Verified in Rust | [Daily hillslope WQ](20261218_water_quality/package.md) | Qualify consumers against the [native schema](../run-files/v1/water-quality.md) before release. |
| Verified in Rust | [Channel routing minimum](20261218_channel_routing_minimum/package.md) · [Paired replay](20261218_channel_routing_minimum/methods.md) | Check measured depth and discharge on genuinely low grades. |
| Historical comparison | [Channel geometry](20261218_channel_geometry/package.md) · [Manual replay](20261218_channel_geometry/methods.md) | Flag erased means upstream and seek junction and water-surface surveys before selecting replacement grades. |
| Verified in Rust | [Production CLI and environment governance](20261218_production_cli/package.md) | Migrate external launchers before release, especially environment-only chemistry runs. |
| Reach and plot checks complete | [Short-storm peak accuracy](20261218_short_storm_peaks/package.md) · [Cell limit and measured runoff](20261218_short_storm_peaks/field-and-spacing.md) | Check the 10 s diagnostic against synchronized rainfall and discharge on a mapped watershed, including recession and tied peaks. |
| Verified at 600 s | [Hydrograph routing](20261218_hydrograph_routing/package.md) | Use the [short-storm comparison](20261218_short_storm_peaks/package.md) and check measured departures. |
| Verified in Rust | [1.0.0 comparison follow-up](20261217_defects_100/package.md) | Native DEPEND defect confirmed. Await authorization for a separate Forest repair. |
| Default for interval routing | [R3 channel exchange](20261217_default_r3/package.md) · [Parameter guide](../usersum/channel-parameterization.md) | Revisit the process when independent bed inventories or sediment source measurements are available. |
| Native bundles verified | [1.2.0 and historical comparisons](../release-notes/wepp_forest_rs_261218/README.md) | Record the owner decision on the scientific draft separately. |
| Default report | [P6b five-minute direct peaks](20261217_peakflow_suite/integration.md) | Compare reported peaks with observed short-interval outlet discharge, especially where losses and overnight water matter. |
| Manual only | [Rolling five-minute peak candidates](20261217_peakflow_suite/candidates.md) · [Methods](20261217_peakflow_suite/methods.md) | Check the screened alternatives against measured storm discharge and sediment. Keep the candidate branches separate. |
| Manual only | [Paired 30-year hillslope suite](20261217_peakflow_suite/package.md) · [Builder](20261217_peakflow_suite/suite.py) | [Event activity and gaps](20261217_peakflow_suite/package.md#five-minute-erosion-activity). Check interrupted detachment and continuing sediment export against observations. Exclude this suite from broad tests and CI. |
| Diagnostic available | [Five-minute runoff and erosion](20261217_five_minute/package.md) · [Run one hillslope](../subhourly.md) · [Clock review](20261217_five_minute/review.md) | Check routed peaks against observed discharge and test whether short intervals preserve rain and runoff timing on independent storms. |
| Evaluated | [Blackwood and Cedar after midnight rollover](20261216_blackwood_cedar_110/package.md) | Check snow partition and bedrock conductivity against field data. Review the [1.1.1 repair](20261216_blackwood_cedar_110/cedar-298.md) and trace the outstanding sediment difference. |
| Merged in PR 4 | [Channel timing and furrow transport](20261216_science_110/package.md) | Keep mixed as the default. Retain the field limitations in the [approved report](../release-notes/wepp_forest_rs_261216/README.md). Binary publication is separate. |
| Independently reviewed | [Midnight rollover compared with 1.0.0](20261216_midnight_review/package.md) · [Figures](20261216_midnight_review/midnight-rollover.pdf) | Retain the timing controls and [follow-up experiments](20261216_science_110/package.md). |
| Merged in PR 3 | [Midnight rollover final integration and acceptance](20261216_midnight_acceptance/package.md) | Review the [handoff](20261216_midnight_acceptance/package.md#review-handoff) against designated source `122577e`. Keep native parity and furrow field validation open. |
| Verified on wepppyo3 main | [wepppyo3 HBP 2.2 reporting](20261216_wepppyo3_hbp22/package.md#verified-reader) | Keep both APIs, all ten passes and rejection of lossy weighted routing in the compatibility checks. |
| Verified for timed hillslopes and MC4 | [MR-14 report dates, peaks and final stocks](20261216_mr14_reporting/package.md#verified-reports) | Retain the zero-outlet deposition, tied peak, year-end stocks and chemical link controls. |
| Verified for timed hillslopes | [MR-13 operations, chemistry and thaw](20261216_mr13_operations/package.md#verified-arrivals) | Retain the receiving interval, harvest, species budgets and hourly ice checks. Keep pending link kg separate from local kg/ha. |
| Verified on the 600 s grid | [MR-10–12 channel timing and conservation](20261216_mr10_mr12_channel/package.md) | Retain HBP 2.2 timing, source compatibility and the independent outlet and stock checks. |
| Verified through the reach inlet | [MR-05 and MR-06 pass admission](20261216_mr05_mr06_pass/package.md) | Preserve split deliveries and independent tile checks. Track native tile discrepancies separately. |
| Verified for winter arrivals | [MR-02 winter precipitation](20261216_mr02_winter/package.md#verified-winter-arrivals) | Preserve the reversal, trace and frozen-channel controls. Keep the routed winter balance with the channel regressions. |
| Verified in supported schedules | [MR-03 and MR-04 irrigation](20261216_mr03_mr04_irrigation/package.md#verified-irrigation) | Preserve the P2 and terminal controls. Review the [furrow yield sensitivity](../backlog/20261216-furrow-sediment-validation.md). |
| Verified for hillslope acceptance cases | [MR-19 persistent event state](20261216_mr19_event_state/package.md#acceptance-review) | Retain the uninterrupted, read-only and terminal comparisons. |
| Verified for supported cases | [Midnight rollover](20261216_midnight_rollover/package.md) | Preserve MR-15–18 and both HBP readers. Refresh packaged py312 before distribution. |
| Hourly timed rain verified | [MR-09 sediment continuity](20261216_mr09_sediment/package.md) | Preserve interval class balances and the MR-14 physical and completed dates. |
| Hourly timed rain verified | [MR-08 recession and runon](20261216_mr08_recession/package.md) | Preserve the analytical and connected water balances. |
| Hourly timed rain verified | [MR-07 ponding and depression storage](20261216_mr07_ponding/package.md) | Keep the independent front and storage checks with MR-08. |
| Verified | [1.0.0 candidate builds](20261215_release_builds/package.md) | Use the [approved retrospective](../release-notes/wepp_forest_rs_261215/README.md) as the comparison record. Track [remaining investigations](../backlog/20261217-release-comparison.md) separately. |
| Corrected in both sources | [Grand Lake MC4 water balance](20261216_grand_lake_balance/package.md) | Trace the independent 0.05 m³ day 3 transmission loss difference. |
| Implemented and verified | [Versioned TOML run files](20261215_toml_run_files/package.md) | Integrate [release-based run-file selection](../run-files/v1/README.md#release-metadata-and-wepppy) in WEPPpy. |
| Enabled for paired hourly passes | [Channel sediment storage and remobilization](20261215_channel_sediment_storage/package.md) | [Blackwood precipitation and sediment calibration](20261215_channel_sediment_storage/calibration/README.md) follows the [initial exchange study](20261215_channel_sediment_storage/report.md). |
| Evaluated | [Channel armoring by normalized shear](20261215_channel_armoring/package.md) | See the [flow distributions](20261215_channel_armoring/flow/README.md). Check sharp hillslope pulses and sustained spring channel erosion separately. |
| Evaluated | [Blackwood channel transport](20261215_blackwood_transport/package.md) | Keep combined discharge. Check June melt timing and mobile sediment supply after bed depletion. |
| Evaluated | [Blackwood hillslope sources and flood water](20261215_blackwood_sources/package.md) | Use the [forest assignment](20261215_blackwood_sources/forest/README.md) on five bare outcrops. Check spring channel detachment and winter storm phase. |
| Evaluated | [Blackwood channel calibration](20261215_blackwood_calibration/package.md) | Retain 19 Pa and K = 10⁻⁶. See the [source and flood audit](20261215_blackwood_sources/package.md). |
| Implemented and tested | [Interval channel sediment](20261215_interval_channel/package.md) | Keep daily as default. See the [May trace and calibration](20261215_blackwood_calibration/package.md). |
| Investigated | [Hourly watershed processing in openWEPP and Rust](20261215_watershed_hourly_review/package.md) | See the [Blackwood interval comparison](20261215_interval_channel/package.md). |
| Resolved | [Winter rain and new snow](20261215_winter_rain/package.md) | Keep the precipitation and channel controls. Investigate the existing coupled Pullman differences separately. |
| Implemented with findings | [Hourly sediment on single and multiple OFEs](20261214_hourly_event/package.md) | Check the large P395 export against field constraints and see the [McCall fix](20261215_winter_rain/package.md). |
| Investigated | [Hourly runoff and sediment](20261214_hourly_sediment/package.md) | See the [hourly integration and verification](20261214_hourly_event/package.md). Check how soil return reaches rills. |
| Investigated | [Hourly runoff trial](20261214_hourly_runoff_trial/package.md) | Keep hourly runoff as the candidate. See the [sediment and return-flow trials](20261214_hourly_sediment/package.md) against 261010. |
| Investigated | [Legacy peak exceedance and openWEPP](20261214_disturbed_hourly_peak/package.md) | See the [full Rust trial](20261214_hourly_runoff_trial/package.md) against October MIXPEAK. |
| Investigated | [Disturbed peak timing](20261214_disturbed_equifinality/timing.md) | Test time-varying soil input and routing of hourly return separately. See [peak distributions](20261214_disturbed_equifinality/peaks.md). |
| Completed | [Disturbed erodibility equifinality](20261214_disturbed_equifinality/package.md) | Keep current parameters pending independent storm observations. |
| Investigated | [Blackwood 1986 flood sediment supply](20261214_blackwood_floods/package.md) | Check winter precipitation phase and peak timing. Legacy peak substitution only raises supply by 2.5%. |
| Completed | [Blackwood critical shear by area and order](20261214_blackwood_shear/package.md) | Check water and hillslope delivery in the two 1986 floods. Retain uniform 19 Pa as the reference. |
| Completed | [Blackwood erodibility by stream order and area](20261214_blackwood_erodibility/package.md) | See the [critical shear experiment](20261214_blackwood_shear/package.md) for the fixed-K comparison. |
| Completed | [Blackwood corrected Bieger widths](20261214_blackwood_widths/package.md) | Retain corrected widths and 19 Pa. Check effective eroding width and mobile bed material against field geometry. |
| Investigated | [Blackwood channel sediment budget](20261214_blackwood_channel/package.md) | Check reach-specific bed material and armoring. A uniform tenfold erodibility reduction lost nine successful events. |
| Completed | [Blackwood sediment after streamflow calibration](20261214_blackwood_sediment/package.md) | See the [reach budgets](20261214_blackwood_channel/package.md) for the excess between storms. |
| Calibrated | [Blackwood hydrology](20261214_blackwood_hydrology/package.md) | Daily validation KGE rose from 0.427 to 0.569. Check snow storage and precipitation phase in winter 1985–86. |
| Fixed and verified | [Blackwood negative sediment](20261214_blackwood_negative_sediment/package.md) | Both 10 Pa trials pass. Check runoff on the largest missed storms before further fitting. |
| Calibration tested | [Sediment event calibration](20261214_sediment_calibration/package.md) | Retain the original settings. See the [corrected fit](20261214_blackwood_negative_sediment/package.md#effect-on-calibration) after the Blackwood routing fix. |
| Validated with mixed results | [Residue release and observed floods](20261214_residue_validation/package.md) | Keep even release experimental. Trace the March 1986 Blackwood and November 1985 Bull Run storms. |
| Investigated | [Topanga residue water timing](20261214_topanga_residue_timing/package.md) | [Three-watershed validation](20261214_residue_validation/package.md) found lower Cedar peak errors and larger annual peak errors elsewhere. |
| Fixed and verified | [Topanga cover responses](20261214_topanga_cover/package.md) | Hourly residue return explains most undisturbed reversals. Trace the mixed peak on Hill 114, 1995 day 3. |
| Verified | [Topanga mutation study](20261214_topanga_mutations/package.md) | [Cover follow-up](20261214_topanga_cover/package.md#burned-hill-78) resolved the Hill 78 runoff discrepancy. |
| Verified | [Topanga fire study](20261214_topanga/package.md) | Both scenarios complete. Trace undisturbed inflow to element 201 on 29 December 2003 for closer low-flow agreement. |
| Fixed and verified | [Cedar P296 sediment compatibility](20261214_cedar_p296/package.md) | Trace storm and return runoff on OFE 1 with frost on 1991 day 339. |
| Calibrated | [Cedar Creek calibration](20261214_cedar_calibration/package.md) | Validation KGE 0.813 with [hillslope frost on](20261214_cedar_calibration/frost/README.md) or off. Trace April 1990 sediment. |
| Compared | [Lateral flow and anisotropy](20261214_anisotropy/package.md) | Confirm how daily balance should use measured horizon ratios and how hourly balance should handle legacy soils. |
| Verified | [Daily water closure](20261214_daily_water_closure/package.md) | Include interception storage in daily audits. Largest current residual below 0.0003 mm across eight cases. |
| Compared | [Hillslope balances since WEPP 260430](20261214_hillslope_balances/package.md) | Eight cases and two isolated fixes replayed. All five missing McMinnville PASS events were restored in the [Cedar replay](20261214_cedar_calibration/patches.md). |
| Draft ready | [Release documentation](20261214_release_docs/package.md) | Verify packaged role metadata and notes on each release target. |
| Implemented and verified | [Watershed runner at production scale](20261214_watershed_scale/package.md) | 1,349-hill archive byte-identical at 8 and 16 workers. Synthetic 50,000-hill peak 0.79 GB. Repeat with multi-year production passes. |
| Implemented and verified | [Direct watershed timing](20261214_watershed_tc/package.md) | WSHTC matched with shared inputs. Trace winter and water balance differences on M4. |
| Implemented and verified | [Direct watershed LOSS](20261214_watershed_loss/package.md) | Eight summaries read by WEPPpy. Retain the daily water and sediment checks. |
| Implemented and verified | [Direct WEPPpy Parquet](20261214_direct_parquet/package.md) | Original eleven schemas verified on M4 and P11. Repeat the consumer check on schema changes. |
| Active | [Full archive parity](20261213_archive_parity/package.md) | [P580 storage corrected](20261213_archive_parity/p580.md#corrected-replay). Trace [P580 equivalent alpha](20261213_archive_parity/p580.md#next-action) or resume Palouse 1639 nitrate. |
| In progress | [Hillslope support and parity](20261213_hillslope_support/package.md) | [Runner time and peak memory measured](20261213_hillslope_support/performance.md). [RAP and V9005 replayed](20261213_hillslope_support/rap_parity.md). [Both models fail on P26 and P5 as expected](20261213_hillslope_support/package.md#expected-input-failures). |
| Captured | [Diagnostic hillslope inputs](20261213_parity_hillslopes/package.md) | Use the [inventory](../../diagnostics/hillslopes/README.md) for manual replay. |
| Connected tile supply repaired | [Layer boundary and donor excess](20261213_hourly_tile/package.md) | Trace the independent B2 winter and percolation histories. Matched-input DRAIN checks pass. |
| Mallorca replayed | [Sediment units and π](20261213_sediment_precision/package.md) | See the [B2 follow-up](20261213_hourly_tile/package.md). |
| Dry runon repaired | [Channel water balance](20261212_dry_channel_runon/package.md) | Trace the remaining Grand Lake losses and sediment delivery separately. |
| Repaired in both models | [Channel sediment units](20261212_channel_sediment_units/package.md) | Retain the no-exchange tests and 11-network comparison. |
| Flat channel repaired | [Watershed parity and validation](20261212_watershed_validation/package.md) | See the sediment and dry runon corrections above. |
| Closed | [Hillslope chemistry audit](20261212_fresh_mineralization/package.md) | Retain rotation, donor, stress, spray and tile checks. Nitrogen histories differ. Watershed chemistry remains deferred. |
| Investigated | [Harvest, root turnover and burial](20261212_dry_residue/package.md) | See the [matched fresh N check](20261212_fresh_mineralization/package.md). |
| Investigated | [Pullman nitrogen fixation](20261212_wq_fixation/package.md) | See the [dry residue checks](20261212_dry_residue/package.md). |
| Audited | [First release feature audit](20261212_release_audit/package.md) | Watersheds first. Later agricultural ports are limited to mature routines already in the Forest fork. |
| Investigated | [Hillslope chemistry across rotations](20261212_wq_rotation/package.md) | Retain harvest, stress, spray and budget checks. Full production histories differ. |
| P release repaired | [Hillslope chemistry parity](20261212_wq_parity/package.md) | See the [rotation comparison](20261212_wq_rotation/package.md) for N and P carryover. |
| Closed | [Tile drainage and watershed inputs](20261212_tile_inlet/package.md) | Matched on the original revisions. See the [connected donor repair and remaining discrepancies](20261213_hourly_tile/package.md). |
| Verified in isolation | [Hillslope WQ baseline and Forest preparation](20261212_wq_baseline/package.md) | Historical experimental evidence. No further Forest development planned. |
| Investigated | [Soil and surface N competition](20261212_surface_competition/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Investigated | [Surface N recycling before soil uptake](20261212_surface_recycling/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Investigated | [Surface establishment and soil-derived N](20261212_surface_establishment/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Investigated | [Seasonal exchange and microbial N retention](20261212_surface_retention/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Investigated | [Surface field check and crop competition](20261212_surface_field/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Tested in Rust | [Experimental surface residue model](20261212_surface_implementation/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Tested in isolation | [Surface residue C and N](20261212_surface_residue/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Rust and local Forest backport | [Coupled N and C calibration](20261212_coupled_calibration/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Tested | [Nitrate isotope dilution](20261212_nitrate_dilution/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Tested in isolation | [Pre-incubation, dissolved N and tracer turnover](20261212_preincubation/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Tested in isolation | [Litter supply and microbial turnover](20261212_litter_supply/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Constraint identified | [Residue C and mineral N constraints](20261212_residue_carbon/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Experimental | [Coupled microbial nitrogen](20261212_coupled_n/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Straw treatments evaluated | [Hillslope WQ inventory hunt](20261212_wq_hunt/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Implemented and replayed | [Continuous WEPP-WQ](20261212_wq/package.md) | See the [hillslope baseline](20261212_wq_baseline/package.md). |
| Repaired and verified | [Daily agricultural water balance](20261212_daily_balance/package.md) | Keep bottom thaw and winter entry regressions. All daily differences below 0.01 mm on 19,349 days. |
| Repaired and verified | [Cropland interrill sediment delivery](20261212_sediment_delivery/package.md) | All ten exports checked with matched runoff. Preserve the five-class pass regression. |
| Repaired and verified | [Applied roughness, peak flow and sediment](20261212_ag_peaks/package.md) | All 213 peak events within 0.01 mm/h. Use AVSOLE for total profile export. |
| Repaired and verified | [Thaw retains pre-melt conductivity after mixing](20261212_thaw_mixing/package.md) | All 28 qualifying crossings match. The remaining peak runoff gap is 0.0085482 mm on year 5 day 343. |
| Repaired and verified | [Frost exchange drops small daily water changes](20261212_frost_water_transfer/package.md) | All 553 qualifying changes reached the mesh. Trace the remaining 0.112930 mm runoff gap on year 5 day 348. |
| Repaired and verified | [Surface thaw carries the initial half-cell resistance](20261212_surface_thaw/package.md) | The largest remaining five-year runoff difference is 0.111846 mm at OFE 1, year 5, day 348. |
| Repaired and verified | [Freezing resistance at cell crossings](20261212_alfalfa_exchange/package.md) | Forest and Rust match the bounded heat budgets. Year 5/day 362 runoff gap is 0.1564794 mm. |
| Repaired and verified | [Shallow ice omitted from profile water](20261212_alfalfa_frost/package.md) | Both balance modes include shallow ice. Year 5/day 362 runoff remains open. |
| Repaired and verified | [Residual ice lost at first active frost hour](20261212_first_hour_frost_ice/package.md) | Forest and Rust conserve the year 5/day 5/hour 3 stock. Five-year replay verified. |
| Fixed in Forest and Rust | [Daily frost exchange skipped after early last active hour](20261212_frost_daily_exchange/package.md) | Verified the early shutdown, inactive day and already published controls. Year 5/day 362 runoff gap is 0.115182 mm. |
| Fixed in Forest and Rust | [Shallow frost reset changes stored profile water](20261212_shallow_frost_reset/package.md) | Verified cell and profile conservation. Year 5/day 362 has a residual runoff difference of 0.152466 mm. |
| Fixed in Forest and Rust | [Grazing leaves live shoot mass above total shoot mass](20261212_grazing_live_mass/package.md) | Both implementations debit live forage, with zero-herd, mixed-stock and exhaustion controls. |
| Fixed in Forest and Rust | [Future pasture area changes first-cycle grazing](20261212_grazing_cycle_area/package.md) | Both grazing intervals verified. Year 5 replant/cutting runoff difference remains open. |
| Closed | [Established annual roots exceed RDMAX on initialization](20261212_annual_initial_root_depth/package.md) | Both models apply the crop and soil depth limits before partitioning the initial live roots. Production probes and full-year replays verified. |
| Closed | [Initial live canopy omitted from interception](20261212_initial_live_canopy/package.md) | First-event interception verified for initialized shoots, including the bare-canopy control and perennial water balance. |
| Closed | [Perennial growth exceeds crop rooting-depth limit](20261212_perennial_root_depth_limit/package.md) | Forest and Rust now bound incremental root depth before layer partitioning. Seven-year rotation replay verified. |
| Closed | [Perennial stop leaves live rooting depth](20261212_perennial_stop_root_depth/package.md) | Retain the live-root checks through cutting, dormancy, termination and the preplant interval. |
| Closed | [Winter wheat regrowth after a spring burn](20261212_winter_burn_regrowth/package.md) | Retain the spring and autumn burn checks through dormancy, harvest and replanting. |
| Closed | [Preplant residue burn](20261212_preplant_residue_burn/package.md) | Retain the preplant, in-season and postharvest controls and the two burn-fraction record layouts. |
| Closed | [Zero-intensity ordinary tillage](20261212_zero_intensity_tillage/package.md) | Retain the paired rotation and independent ridge/rill incorporation regressions. |
| Closed | [Standing residue source after flat addition](20261211_standing_residue_source/package.md) | Forest and Rust retain the standing crop through flat amendments. Paired two-year replays verified. |
| Completed | [Disturbed residue addition](20261211_disturbed_residue_addition/package.md) | Retain the spatial-stock, cohort-order and same-day pickup checks. |
| Completed | [Disturbed residue removal](20261211_disturbed_residue_removal/package.md) | Retain the per-cohort export and burial checks and the three rotation replays. |
| Completed | [Standing residue cut](20261211_standing_residue_cut/package.md) | Retain the cohort-specific transfer checks and paired rotation. |
| Completed | [Winter wheat after silage](20261211_winter_silage_replant/package.md) | Retain the winter replant and summer post-cut regressions. |
| Completed | [Annual silage cutter height](20261211_silage_cut_height/package.md) | Retain the same-input PTGRA regression and paired two-year soybean cuts. |
| Completed | [Senescent canopy mass](20261211_senescent_canopy_mass/package.md) | Retain the soybean shedding regression and the wet-day interception check. |
| Completed | [Mixed residue decay](20261211_mixed_residue_decay/package.md) | Retain the DECOMP/RESUP regression and the mixed-rotation replay. |
| Completed | [Alfalfa cut interception](20261211_alfalfa_cut_interception/package.md) | Retain the paired live-stock regression and forage replay. |
| Completed | [Same-day chisel operations](20261211_ag_chisel_schedule/package.md) | Use the native stock regression and the 25-deck replay for future tillage changes. |
| Completed | [Agricultural management coverage](20261211_agricultural_management/package.md) | Use the 25-deck replay when changing agricultural growth, tillage or runoff. |

Create a dated directory for each assignment and link its package here. Give the implementing agent the objective, scope, starting revisions, reproduction command, acceptance checks and next action. Preserve measured baselines when adding results. Update this index and the package when work starts or closes.
