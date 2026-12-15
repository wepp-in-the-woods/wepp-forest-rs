# Lane D review and reproduction notes

[Backlog concept](../20261215-lane-d-multi-ofe-surface-routing.md) · 2026-12-15

The only runs here were an isolated openWEPP module test, a prescribed pulse,
management reader checks and a paired Forest water replay. The Rust executable
still uses Forest routing. No coupled Lane D watershed trial was run.

## Reproduce the checks

Run from the wepp-forest-rs root. Both scripts print the port revision and a
new scratch directory for their outputs. Historical results below use Rust
`76ad74f49b61a13c52efc6d0408770bc8c57ad4f` with Cargo 1.92.0. The scripts
read pinned Git objects, so the adjacent repositories can stay on their
current branches. The probe uses the local Cargo cache for the vendored parser.

```bash
review=docs/backlog/20261215-lane-d-multi-ofe-surface-routing
bash "$review/probe.sh" ../openWEPP
bash "$review/p11.sh" ../wepp-forest
```

The [module probe](probe.sh) extracts openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. The inspected checkout at
`6a5da664d206070706752e6764986eb5347bf91e` had identical `ofe_routing` and
`direct_runtime/laned_active.rs` sources. Other files differ. Use the pin
for line references.

- The four modules `friction`, `kinematic_wave`, `cascade` and `profile` compiled
  together with only the standard library. All 49 release tests passed.
  `profile` supplies instrumentation used by the solver and handoff.
- The complete `ofe_routing` module passed 87 tests including those 49.
  Retain `dval`, `iwagaki_oracle`, `d10b_reconciliation_tests`, `seam` and
  `infiltration` for checks. Case 4 uses Manning friction for comparison with
  the Iwagaki flume. It bypasses the Papanicolaou resistance components.
  The separate Green–Ampt example in `infiltration.rs` would duplicate
  infiltration if run on water already partitioned by Forest.

## Water accounting in the two implementations

**Forest.** In the [pinned Fortran tree](https://github.com/wepp-in-the-woods/wepp-forest/tree/b96bfced25b7388e930100693f5549df93375a99/src),
follow `irs.for` lines 328–535 and 665–790, `rochek.for` 96–127,
`watbal_hourly.for` 353–380, 465–510 and 932–970, then `wshpas.for` 170–245.
The preceding OFE feeds the next one. A connected group accumulates effective
length and length-weighted conductivity, suction and depression storage.
ROCHEK compares upstream volume plus local supply with potential infiltration
when local excess vanishes. A group may end before the last OFE. The native
peak calculation uses the group's terminal plane and shares duration. The
watershed pass uses the last OFE.

In [Rust](../../../src/continuous/mod.rs#L1138), the hourly storm contribution
to soil input is `FIN = throughfall + (upstream storm − outgoing storm) / length`.
The storm terms are m² per unit width. Hourly upstream lateral water and
saturation return arrive separately, scaled to receiving area. When FIN is
negative, upstream return funds the debit in its arrival hours before the
remaining debit is drawn from storage. See lines 1254–1429 and
[Partition::connected](../../../src/continuous/hourly.rs#L230).
The upstream return must leave this soil input if it joins routed surface water.
Removing only ROCHEK would leave the connected storm calculation, the
[length-weighted melt profile](../../../src/continuous/forcing.rs#L71)
and the return transfer intact.

Hourly Rust uses the largest hourly mean over cumulative area for peak flow.
The [hourly erosion chain](../../../src/continuous/erosion.rs#L467) carries
water, sediment classes and hydraulic state downstream while retaining local
rain and excess for interrill detachment. The [pass writer](../../../src/continuous/mod.rs#L2025)
normalizes hourly water to an admitted daily volume. Check both quantities
independently. The [1 mm event gate](../../../src/continuous/hbp.rs#L67)
uses effective length. Its rationale is unresolved. Test just below, at and
above it if changing the depth basis. Keep the paired hourly HBP 2.1 arrays
(24 m³ and 24 kg entries) distinct from the Forest `--forest-sources` layout.

**Lane D.** Under [the pinned hillslope orchestrator](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src),
the older module header still describes shadow mode. Follow the active caller.

| Source | What matters for a port |
| --- | --- |
| `direct_runtime/03_executor.rs` 447–605, 750–780, 1109–1196 | First advance hydrology across all OFEs with surface transfer suppressed and hourly lateral flow intact. Then route the shared window in slope order and pass each outlet to its immediate neighbor. |
| `direct_runtime/runoff.rs` 714–750, 1435–1455 and `laned_active.rs` 623–708 | Local runoff includes infiltration excess and saturation return. Their hourly weights distribute the local total. Check source reconstruction, keep melt on its supply clock, and never add the same melt again. |
| `direct_runtime/laned_active.rs` 817–1015 | Use post-growth LAI and canopy height, mean gradient, width and length. Convert soil depth by soil area divided by mesh plan area, then to m/s. Use actual rainfall intensity separately for skin resistance. Rust's `Flow.rain` can include melt. |
| `ofe_routing/cascade.rs` 165–275 | Call `route_single_ofe` with forcing breakpoints at each hour. The diagnostic `run_cascade` passes none. Transfer integrated outlet bins, their actual spans and width via `UpstreamHandoff`. Point samples describe shape. Width conversion preserves total discharge. |
| `direct_runtime/laned_active.rs` 714–765, 1016–1210 and `erosion.rs` 738–788 | The active adapter folds late bins into the last erosion hour and normalizes the weights for a wet local source. With no outlet it can use the local source shape. The erosion planner multiplies weights by daily depth and checks incoming flow separately. Trace through-flow on a locally dry OFE instead of assuming weights equal routed volumes. |

The solver advances `∂h/∂t + ∂q/∂x = local supply` with unit-width discharge
`q = sqrt(8 g S / f) h^(3/2)`. Skin, form, wave and vegetation resistance vary
with the flow and surface. The TVD MacCormack predictor and corrector use
adaptive steps with a target Courant number of 0.9 and conservative flux
limiting. The active defaults target 5 m cells, round the count up, use at
least 10 and reject more than 4,096. The maximum step is 300 s and the
handoff bin is 900 s. These are donor settings to evaluate.

### Why midnight needs a decision

[Probe inputs](probe.rs) use a dry 100 m × 10 m plane, 20 cells, 5% slope,
LAI 1, canopy height 0.5 m, no upstream flow and the flat native management
example below. The last hour receives prescribed rain of 20 mm/h and runoff
of 10 mm/h. Rain affects resistance. Only the prescribed 10 m³ enters storage
and discharge. Integrating 15-minute bins across the 30-hour window gave

| Quantity | m³ |
| --- | ---: |
| Discharge before midnight | 7.2347765524817484 |
| Discharge during the six-hour tail | 2.4567868169087173 |
| Water still on the mesh | 0.3084366306095581 |
| Positivity correction | 0 |
| Input less both exports and storage | −2.38 × 10⁻¹⁴ |

The donor starts a fresh dry solver for each OFE and day. Its shared window
ends six hours after the last active source hour. It accounts for end storage
in the closure summary. That check alone cannot establish next-day continuity.
Separate actual calendar-day outflow from the normalized erosion shape.
Check opening storage, injection, numerical correction, terminal export and
closing storage independently, including dry days and year boundaries.

An [earlier Rust trial](../../work-packages/20261214_hourly_sediment/package.md)
used persistent storage, fixed daily Forest friction and an upwind Heun
solver for saturation return alone. Across 60 single-OFE histories, adding
that travel time to hourly erosion changed summed delivery from 100,602 to
97,693 kg/m. Those synthetic profiles cannot decide the multi-OFE question.

## Management changes

The [WEPPpy Disturbed table](https://github.com/rogerlew/wepppy/blob/e5da0e331c2f545ba8f883e4d42e3e86827478f3/wepppy/nodb/mods/disturbed/route_coefficients.py)
defines operator-calibrated class defaults shared across textures. See
[WEPPpy ADR-0014](https://github.com/rogerlew/wepppy/blob/e5da0e331c2f545ba8f883e4d42e3e86827478f3/docs/adrs/ADR-0014-disturbed-openwepp-route-coefficients.md).
The producer uses `disturbed.openwepp_native_managements_enabled` and
`build_openwepp_native_management` in `wepppy/nodb/core/wepp_prep_service.py`.
These examples show the exact flat record order.

| YAML key | Physical meaning | Forest | Forest moderate severity fire |
| --- | --- | ---: | ---: |
| `k_o` | Laminar skin coefficient | 410 | 490 |
| `form_c_d` | Form drag coefficient | 0.95 | 0.40 |
| `d_r_m` | Roughness element tip height, m | 0.060 | 0.016 |
| `lambda` | Roughness concentration, fraction | 0.200 | 0.050 |
| `vegetation_c_d` | Vegetation drag coefficient | 0.75 | 0.20 |

The [flat bridge fixture](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/tests/fixtures/disturbed_native_route_coefficients/p1.man)
uses datver `ow-lanuse-1`, native cropland code 4 and this plant extension.

```text
routing_coefficients
490.00000 0.40000 0.01600 0.05000 0.20000
```

The [canonical management format](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/wepp-input-files/specs/management-yaml.spec.md)
is a complete YAML management document with `format: openwepp-management-yaml`,
`schema_version: 1` and `datver: ow-lanuse-1`. Each plant's
`routing_coefficients.authority` records source, version, checksum and
disturbed class. Use explicit coefficients in management. A sidecar or
inference from row geometry, roughness, cover or residue would make activation
ambiguous. The [vendored schema](../../../third_party/openwepp/crates/openwepp-management-schema/src/lib.rs#L762)
checks these fields and physical domains.

The [runner](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-runner/src/hillslope/direct_publication/day_input_and_helpers/00_builders_and_authority.rs#L856)
requires consistent coefficients across scheduled crop slots within each OFE.
Under default selection, complete coverage enables active routing, absent
coverage retains the legacy path and mixed coverage fails. Explicit
`OPENWEPP_LANED_ACTIVE=1`, `OPENWEPP_LANED_ACTIVE_DISABLE=1` and
`OPENWEPP_LANED_SHADOW=1` are openWEPP selectors. The port has none of them.

The [vendored readers](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/management.rs#L651)
were checked on three files. Legacy `examples/delicate-game/p1.man` (98.4,
cropland 1) has no coefficients. The native flat fixture returned the five
values above. The native forest YAML fixture (code 3) returned all five via
`parse_management_document_from_path`. The current continuous driver calls
`parse_management_from_path`, which treated `format:` as an unsupported
datver. Switching readers alone leaves the cropland-only initial condition,
rotation and plant matches at [lines 383–426](../../../src/continuous/mod.rs#L383).
Native forest also requires matching the forest class to disturbed soil
policy in openWEPP's `runtime_inputs/08_forest_lanuse_reconciliation.rs`.
The native cropland bridge offers a way to isolate routing from vegetation changes.

## P11 water replay

[Water-only replay](p11.sh) uses Forest `b96bfced25b7388e930100693f5549df93375a99`,
`release/wepp_261207_hill` and `tests/fixtures/mofe_coefficient_ownership/default`.
Keep the experimental soil assignment, P11 climate and management,
`wepp_ui.txt`, `pmetpara.txt`, `snow.txt` and `gwcoeff.txt` together.
Rust uses the converted hourly TOML. Each OFE measures 3.6 × 33.8 m.
All 17,532 OFE-days matched by OFE, calendar year and Julian day. Rust
simulation year 1 is 2000. Forest WAT prints seven fractional digits in
scientific notation for these fields. Rust CSV prints round-trip values.

All entries are mm over the local OFE area. Daily columns show the largest
absolute difference for that row. Sums cover 2000–2015 and are rounded here.
Never sum the three outflows as watershed export.

| OFE and field | Year/day | Forest daily | Rust daily | Absolute gap | Forest sum | Rust sum |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 outflow | 2013/272 | 11.51905 | 72.098495 | 60.579445 | 126.787890 | 1522.910737 |
| 2 runon | 2013/272 | 11.51905 | 72.098495 | 60.579445 | 126.787890 | 1522.910737 |
| 2 outflow | 2015/342 | 0 | 98.19396 | 98.19396 | 468.660432 | 3199.746696 |
| 3 runon | 2015/342 | 0 | 98.19396 | 98.19396 | 468.660402 | 3199.746696 |
| 3 outflow | 2012/075 | 0 | 142.62596 | 142.62596 | 1110.439513 | 5428.654647 |

On 2014/290, precipitation was 19.7 mm. OFE 1 exported 1.139633 mm in
Forest and 1.0820209 mm in Rust. OFE 2 received exactly those amounts and
exported zero. OFE 3 received zero. Both models already allow this outcome.
The large full-history differences above predate any Lane D experiment.
Compare entering soil stocks, forcing and local generation before assigning
a difference to routing.

The broader `tools/replay_m3.py` reproduced both daily files byte for byte,
then stopped at its existing 2013/271 OFE 1 sediment assertion. Forest ELEMENT
printed 0.012 kg/m and Rust produced 0.012756180961631263 kg/m. This review
left that check unchanged. Use the water-only script for the table.

## What openWEPP validated

These are historical records. No continuous Lane D comparison with gauged
outlet discharge and sediment was located in the reviewed campaigns.

| Record | Demonstrated scope |
| --- | --- |
| [W6 scaling](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260702-wshedw6-publication-large-watershed-scaling-001/artifacts/scaling-matrix-evidence.md) | Before Lane D activation, onshore-xenophobia ran 1,305 hillslope jobs with 100-year inputs and a 544-channel network. Carnivorous-adobo ran 32 hillslopes. All 14 serialized products matched across worker counts. |
| [H2637](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260710-laned-router-h2637-34yr-negativeoutletbin-defect-closure-001/artifacts/final-disposition.md) | The 1987–2020 multi-OFE hillslope routed 10,744 of 12,419 days after correction of a negative outlet flux during recession. Keep the dry-front and 19-OFE conservation checks. |
| [Integrated validation](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260713-integrated-validation-campaign-001/artifacts/final-conservation-and-consumer-evidence.md) | A separate 731-day H2637 run closed to a relative residual of 8.87 × 10⁻¹⁵ including end-window storage. P102 checked routed sediment publication. Two-channel tests checked timing, class transfer and counting baseflow once. |
| [W11E](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260711-wshedw11e-hourly-routing-sanity-rerun-001/artifacts/disposition.md) | The channel kinematic-wave spike peak changed roughly twofold and late storage changed from 65.47 to 110.26 m³ between 3,600 and 600 s. This finding concerns the channel solver. Keep channel settings fixed during hillslope trials. |
| [September throughput study](https://github.com/rogerlew/openWEPP/blob/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/docs/work-packages/20260901-stage3-native-vegetation-laned-watershed-throughput-recovery-001/artifacts/final-disposition.md) | Separate archived branch. Bounded runtime checks passed while release and performance qualification remained on hold. |

The pinned [watershed supervisor](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-runner/src/watershed_supervisor.rs#L506)
retains the latest event state from each hillslope pass for dispatch. The
100-year hillslope input duration therefore cannot establish 100 years of
continuous channel storage and export. Preserve the Rust channel history
and use measured outlet records for the proposed three-way comparison.
