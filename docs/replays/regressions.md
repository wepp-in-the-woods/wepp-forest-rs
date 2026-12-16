# Forest regression checks

[Comparison index](README.md) · [Current CLI](../user-guide.md)

These results apply to the revisions identified below. Run commands from the repository root.

- [Forest channel defect regression coverage](#forest-channel-defect-regression-coverage)
- [Hourly lateral flow on disturbed hillslopes](#hourly-lateral-flow-on-disturbed-hillslopes)
- [Roads deposition endpoint](#roads-deposition-endpoint)
- [Roads deposition between negative endpoint rates](#roads-deposition-between-negative-endpoint-rates)
- [Return flow and the approximate peak](#return-flow-and-the-approximate-peak)
- [McMinnville rainfall intensity at the GRNA entry test](#mcminnville-rainfall-intensity-at-the-grna-entry-test)
- [McMinnville perennial soil consolidation and runoff](#mcminnville-perennial-soil-consolidation-and-runoff)
- [Interrill sediment before the first routing grid point](#interrill-sediment-before-the-first-routing-grid-point)

## Forest channel defect regression coverage

The following tests cover the December 10 Forest work packages through `9a5d097fc` on the Rust watershed executable’s supported path (parabolic MC4, 600-second intervals). Run them with `cargo test --workspace --locked`. [Forest work packages and native reproduction drivers](https://github.com/wepp-in-the-woods/wepp-forest/tree/9a5d097fc/docs/work-packages)

| Forest correction | Rust regression and observation |
| --- | --- |
| Channel GRNA soil storage and drainage (`c020c3be8`) | `channel_storage_limits_match_forest_grna_control` checks 15 mm of surface excess at two contributing lengths. |
| Parabolic Manning cache, trace-flow convergence, perimeter and wave speed (`36cd464a6`, `6927a5116`, `414a79d98`, `710bda6dd`) | `manning_cache_tracks_exact_discharge_and_geometry` replays the three element 160 calls. `parabolic_trace_depth_and_perimeter_match_forest_controls` checks rating closure down to the smallest positive binary32 discharge. `parabolic_celerity_matches_manning_rating_curve` checks the derivative. |
| Water-surface width for the fixed-reference Cunge coefficient (`ec1cf4471`) | `native_parabolic_mc4_routes_late_pulse_through_midnight` compares the parabolic equivalent against native WSHCHR at six outlet samples and checks volume for all six days. The Forest work package also exercises a trapezoidal reach. |
| Initially undersaturated sediment in positive lateral inflow (`3e2f2bf3a`) | `top_fed_residual_events_at_matched_water` checks the corrected outlet sediment for two events. |
| Substep storm, partial final recession, and shallow exponential recession (`ec6e8af0f`, `81fa7c9ee`, `9a5d097fc`) | `interval_averages_preserve_event_support_and_return_flow` and `slow_interval_averages_match_native_forest` check delivered volume, sample timing and midnight handling. |

Six work packages address paths outside the Rust executable. Straight-bank depth (`a4b6caa2f`) and dry triangular wave speed (`48e9bf901`) need other cross sections. Dry-node storage (`5399a7214`), midnight peak (`22f588993`), and conservative cell storage and outlet publication (`67da34c4b`) address kinematic-wave routing. Rust checks the shared outlet convention for MC4 in `midnight_only_mc4_export_counts_half_an_interval` and `peak_time_preserves_the_wshchr_endpoint_tie_order`. The impoundment-to-channel handoff (`bfcf5b06d`) requires an impoundment release hydrograph.

For a hillslope feeding a pond directly, the Rust library adds lateral subsurface and tile drainage to inlet water and derives sediment mass from surface runoff. It also computes channel-fed pond inlet volume and peak, including trace flows and minute-sampled SCS hydrograph superposition. It also computes the five incoming sediment fractions and representative
diameters for channel-fed ponds using Forest's corrected WSHIMP calculation
(`f10a09592`). The regression `channel_order_preserves_clay_and_sand_loads`
covers swapped channels, an unequal third inflow and clear water. The library accumulates pond releases over accepted hydraulic steps and limits proposed steps at inlet shutoff and midnight. It also computes sediment-fill
markers and retains each pond’s first fill date. The watershed
executable still rejects impoundment decks pending pond hydraulic and settling
routing.

On the three-year M4 sediment deck (P1/P2/P23), both source modes produced 1,095 daily outlet records. The largest volume change from the prior Rust run occurred at element 4, simulation year 2, day 87. Point sampling changed from 0.26612094 to 0.21228656 m³ and interval averaging from 0.26704857 to 0.21321419 m³ with the same three HBP inputs. Use the M4 sediment replay above to assemble the deck.

MC4 daily storage now carries the sum of cell storage changes on the current routing grid. The native parabolic 100 m³ pulse test checks storage at midnight and export on the next day. Across the 1,095-day M4 sediment replay, the largest absolute printed water-balance residual fell from 0.61 to 0.30 m³ in point mode and from 0.69 to 0.20 m³ in interval-average mode. The outlet discharge and event files matched Rust revision `1a45796` byte for byte.

MC4 outlet transfer includes positive trace samples and accounts for the signed raw outlet and available storage before publishing the daily hydrograph. On the six-metre control, the 71.9999 mL pulse now transfers 31.7711 mL on day 2 and 40.2288 mL on day 3. The regression integrates the downstream samples and checks midnight continuity. On the M4 sediment replay the largest change from `0b28458` was at element 4, year 1, day 231. Outflow changed from 3.0930662 to 2.8893151 m³ in point mode and from 3.0727084 to 2.8686395 m³ in interval-average mode.

## Hourly lateral flow on disturbed hillslopes

Hourly drainage debits layers that contributed drainable water under Forest's
saturated-lateral-flow rule. On P59 (moderately burned tall grass, sandy loam),
OFE 1, 2000 day 11 hour 13, only the bottom layer qualifies. Forest and Rust
previously debited layer 2. The common-input regression reconstructs the six
layer stocks and checks that layer 6 supplies 0.007607 mm while the other five
retain their water. The existing frozen-layer regression checks the case where
an upper layer has saturated support and supplies the flow first.

In the 2000–2099 WEPPpy P59 replay, Rust runoff rose from 11579.596 to
11661.735 mm (parent `4af3d4e`). The largest daily change was +4.296195 mm
on January 1, 2011. Corrected Forest produced 11661.702 mm over the same
36,525 days and 28.66488 mm on that date. The captured deck and native
regression are in Forest's `20261211_hourly_lateral_donors` work-package.

## Roads deposition endpoint

The decreasing-flow solver in the hillslope sediment route bisects the interval
when its first trial has already crossed from deposition to detachment. On the
16-year Roads erosion-road-cap deck (year 8, day 352, OFE 2, segment 2), the
native first trial was x=0.0001. The crossing was x=0.0000466522652. The native
regression checks adjacent single-precision coordinates against an independent
high-precision rate equation. With matched coefficients, the Rust regression
checks the location and exported load against the native result.

Rust parent `a00d819` stopped on a class-supply deficit. The corrected run
completes all 17,532 OFE-days. On that day OFE 2 exports 0.00709597 kg/m in
Rust and 0.007 kg/m in Forest's three-decimal ELEMENT field. On the last OFE
the largest difference across printed ELEMENT dates is 11.001 kg/m (simulation
year 12, day 305, Forest 33.181 and Rust 22.18039). See Forest's
`20261211_roads_deposition_endpoint` work-package for the full-history inputs.

## Roads deposition between negative endpoint rates

On March 13, 2002, OFE 3 of the McMinnville generated-soil Roads fixture
entered a depositing segment with negative rates at both ends. The rate was
positive inside. The hourly replay uses the interior maximum of the
integrating-factor-weighted rate to bracket the first crossing. With the
captured native coefficients the first crossing is at x=0.00012001816 and
the outgoing nondimensional load is 0.00626309, within available supply.
Rust parent `3a5fa40` stopped in the class-supply check on this deck. The
corrected executable completes all 17,532 OFE-days. Across the 825 printed
outlet ELEMENT dates, Forest sediment sums to 78.870 kg/m and Rust to
72.58416 kg/m. See Forest's `20261211_roads_interior_endpoint` work-package.

## Return flow and the approximate peak

When hourly return flow augments an existing storm, the approximate peak and
the excess profile passed downslope now use the maximum augmented interval
rate. The regression replays the native inputs for McMinnville OFE 3 on
November 28, 2001 and December 17, 2015. The matched-input peaks are 60.383
and 45.662 mm/h. In the full 16-year replay Rust produces 60.382 and 6.508
mm/h on those dates. The second event enters peak routing with a different
profile in Rust. Forest's `20261211_return_flow_peak_rate` work-package
contains the native interval series and full-history comparison.

## McMinnville rainfall intensity at the GRNA entry test

On December 17, 2015 (day 351), the McMinnville road received 97.8 mm in
10.3 hours with a CLIGEN peak-to-average ratio of 5.3. Forest STMGET
multiplies this ratio by the mean rain rate before DISAG constructs the
intervals. IRS compared that peak (1.39789663e-5 m/s) with the equivalent
conductivity on OFE 3 (1.38297519e-5 m/s) and ran GRNA. Rust parent
`e936933` compared the largest interval-average intensity with conductivity
and skipped GRNA. The continuous rain branch now uses the STMGET peak
with native REAL rounding. Interval averages still drive infiltration after
the entry test.

Use the three-OFE input archive and staging commands in Forest
`79b90e26e`'s `20261211_return_flow_peak_rate` work-package. Replay the
release executable from day one with `run "$scratch/runs/p1.run" --trace 16 351`.
Over 17,532 OFE-days, the largest outlet peak and sediment changes both
occur on December 17, 2015. Rust peak changes from 6.507708 to 45.662415 mm/h
and sediment from 0.608964 to 4.162326 kg/m. Forest prints 45.662 mm/h and
4.162 kg/m. On the 825 matching outlet ELEMENT dates the sediment totals are
75.004899 kg/m for the Rust parent, 78.558261 for the correction and 80.762
for Forest. Runoff totals are 3811.093981, 3811.165103 and 3809.712 mm
respectively. The largest remaining daily outlet peak and sediment differences
are on January 29, 2004. Forest prints 69.325 mm/h and 0.860 kg/m against
28.040852 mm/h and 0.460024 kg/m in Rust. The P4, P59 and P60 100-year
control CSVs are byte-identical across the two Rust revisions.

## McMinnville perennial soil consolidation and runoff

The daily SOIL consolidation update applies to established perennial cropland
even on days without tillage. Rust parent `6fcc5a4` updated roughness on that
path but used the original layer porosity in INFPAR. The continuous driver now
uses the existing two-layer SoilState update for both perennial and annual
cropland. On November 12, 2008 (day 317), the McMinnville outlet's entering
top-layer stocks agreed to 1e−9 m. Its equivalent-plane suction was
0.00190517970 m in Forest and 0.0019042353 m in the Rust parent. The shared
update gives 0.0019051797 m in Rust and restores the active excess duration
from 632.04614 s to 631.85815 s (Forest 631.85791 s).

Use the three-OFE generated-soil Roads deck and full-history replay commands
in Forest `273fb50d0`'s `20261211_grna_continued_ponding` work-package.
Match WAT by OFE, calendar year and Julian day, and peaks on the outlet dates
printed by ELEMENT. Rust simulation year 1 is 2000.

| Outlet result | Forest | Rust parent | Shared soil update |
|---|---:|---:|---:|
| November 12, 2008 peak (mm/h) | 106.242 | 106.21321 | 106.24189 |
| November 22, 2001 runoff (mm) | 37.656970 | 37.656357 | 37.656963 |
| Total runoff over 5,844 days (mm) | 3811.184650 | 3811.177510 | 3811.184300 |

The largest remaining outlet depth difference is 0.000071 mm on December 8,
2004 (Forest 7.226702, Rust 7.226631). On the 835 printed outlet dates the
largest peak difference is 0.000566 mm/h on December 31, 2005 (Forest 1.244,
Rust 1.2434343). Forest prints peaks to 0.001 mm/h. Rust reports zero outlet
peak on all other dates. Across the 100-year P4 control, the maximum daily
runoff difference falls from 0.331120 mm to 0.000129 mm. P59 and P60 retain
maximum differences of 0.000351 and 0.000188 mm.

The focused test `established_perennial_consolidates_before_the_first_storm`
starts the bundled perennial example with loose soil and a warm first storm.
Both models receive the same management and rain. Forest prints 31.730 mm
of runoff and an 82.668 mm/h peak. The Rust parent gave 36.940 mm and
76.357 mm/h. The corrected executable matches both native printed values.

## Interrill sediment before the first routing grid point

On May 14, 2034 (year 35, day 134), the single-OFE P4 disturbed hillslope
had zero incoming sediment. The first slope segment crossed critical shear
at relative distance 0.00877123605, before the first output point at 0.01.
Below critical shear, the load increases at the interrill supply rate until
it reaches transport capacity. Forest EROD returned dimensionless load
0.0000447099337 at the crossing. Rust parent `14d1da7` returned zero because
the interval contained no grid point. Rust now carries this load into the
next interval, including when capacity is reached before the next grid point.
The bounded regression checks the native P4 inputs and a capacity crossing
inside an interval whose endpoints both support the incoming supply.

Stage P4 (high-severity burned forest on clay loam), P59 and P60 with WEPPpy
`06a458221`'s disturbed matrix. Use the 2000–2099 McKenzie climate, generated
V9002 soils, original management, pmetpara.txt and hourly balance sidecar.
Build with `cargo build --release --locked`. Replay each native and Rust
hillslope from day one. Compare ELEMENT SedLeave, printed to 0.001 kg/m, with
daily CSV sed_leave_kg_m by OFE, calendar year and Julian day (year 1 is
2000). Forest reference is `273fb50d0`.

| P4 sediment (kg/m) | Forest | Rust parent | Corrected Rust |
|---|---:|---:|---:|
| May 14, 2034 | 29.310 | 29.163562 | 29.309530 |
| Sum on all 5,769 printed dates | 6859.791 | 6859.470250 | 6859.765208 |

The largest remaining P4 difference is 0.005131 kg/m on December 31, 2060
(Forest 16.753, Rust 16.747869). The largest P59 difference is 0.000391
kg/m. P60 and the three-OFE McMinnville Roads deck agree to Forest's printed
precision on all matched sediment rows. On McMinnville's 835 printed outlet
dates Forest sums to 78.555 kg/m and Rust to 78.552332 kg/m.
