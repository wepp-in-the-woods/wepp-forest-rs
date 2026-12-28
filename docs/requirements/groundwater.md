# Groundwater storage, channel exchange and outlet baseflow

**Draft specification for review · 28 December 2026 · Contract review at `8cda1aaa` · Archived Forest-RS runs `ae3db413`**

This proposal moves groundwater calculations to the watershed executable.
It leaves the [closed D6–D7 studies](../work-packages/20261227_subsurface_hydrology/package.md),
their inputs and the released file formats unchanged. The field names and
equations below describe a candidate for testing.

**Implementation gates.** Use a new [HBP 3.0 recharge contract](hbp-recharge.md)
across Forest-RS, wepppyo3 and WEPPpy. Keep the [watershed wall-time
increase](#watershed-runtime-budget) within 5% on each benchmark.

**Keep groundwater below the bed until it resurfaces.** A hillslope can
recharge groundwater without sustaining flow in the nearest channel.
Only water that emerges in a modeled reach can affect its shear, sediment
pickup and deposition. Water emerging below the last reach contributes to
gauge discharge and dilution. Never subtract an estimated baseflow from
water already routed through MC4 or give R3 a separate effective discharge.

The design asks three questions. How much water can the shallow material
store? How quickly does it drain? Where does that drainage emerge? Use
mapped storage, a drainage time and a local return fraction. Estimate the
slower regional recession separately from low flows. Keep these decisions
independent of the channel erosion fit.

### Why this matters for sediment

In the [Blackwood calibration](../work-packages/20261228_sediment/calibration/README.md),
the best score required nineteen times the original fresh detachment.
It delivered 36% of measured storm mass and 382% outside the windows.
Doubling erodibility and changing the settling response together produced
that result. This motivates testing the water supplied to the channels
before assigning new sediment parameters to another watershed.

[Archived first admissions](../work-packages/20261228_sediment/groundwater/README.md)
show how much the boundary can matter. The percentages compare the volume
entering the network as baseflow with the volume leaving the terminal reach.

| Blackwood control | 36 storms | Other scored days | Reach-days with positive admission, all years |
|---|---:|---:|---:|
| D10, archived soils | 0.25% | 1.60% | 78.4% |
| D25, archived soils | 0.24% | 1.54% | 78.4% |
| Rule, D25 with survey boundary | 27.75% | 57.28% | 94.9% |

Small daily gains can keep headwaters wet across many days. Conversely, the
small D10 storm volume gives little support to a direct volumetric explanation
of its missing flood sediment. Test effects on the preceding bed inventory
and channel intake separately. Rule gives much more leverage for testing
return location. Changing the hillslope boundary also changed runoff, ET
and interflow, so compare each case with its own unchanged passes.

## 1. What happens to water below the soil?

Each hillslope reports the water that crosses the bottom of its modeled soil.
The receiving reach owns a finite shallow groundwater store. It drains into
the stream locally and leaks into one aquifer shared by the watershed.
**Deep seepage is the transfer from shallow groundwater to that aquifer.**
The aquifer receives the transfer immediately and releases water gradually
at the basin outlet.

```text
Hillslope bottom drainage → daily PASS ──┐
Accepted channel soil drainage ──────────┴─► Shallow groundwater
                                               ├─ spring + spill → local reach
                                               └─ deep seepage   → shared aquifer

Hillslope runoff, soil return and lateral flow ──► Local reach → MC4 → gauge
                                                     ↑   │               ↑
                                      soil overflow  │   ↓ infiltration  │
                                                  Channel soil           │
Shared aquifer ─────────────────────── regional baseflow ─────────────────┘
```

The shallow store represents drainable water in weathered rock and valley
fill connected to a reach. The aquifer represents a slower regional system.
This first design assumes one groundwater catchment coincident with the
surface basin, one outlet and no external groundwater loss. It has no
groundwater pumping, direct root uptake below the soil, interbasin flow or
feedback on the hillslope water table. Those assumptions need review in
basins with persistent unexplained gains or losses.

### Why change ownership?

[Srivastava et al. (2013)](https://doi.org/10.13031/2013.42691) showed the
value of a linear baseflow reservoir in forest WEPP. In Forest-RS the
[hillslope driver](../../src/continuous/driver.rs) sums bottom drainage
over OFEs, then calculates daily baseflow and seepage on each hill.
The [pass writer](../../src/continuous/hbp.rs) supplies those withdrawals.
The [watershed driver](../../src/channel.rs) uses `bftharea` to forward
baseflow downstream until admission. Forwarding alone adds no storage.

Moving identical linear stores into one larger store cannot by itself
change total generated baseflow. Summing the hillslope equations gives the
same recurrence when the coefficients, initialization and recharge timing
match. Location of admission can still change channel losses and timing.
The proposed mechanisms that can change the response are finite local
storage, variation in drainage time and delayed release from a common stock.

Recharge constrains the entire calculation. In the
[Blackwood D7a1 comparison](../work-packages/20261227_subsurface_hydrology/d7a1/README.md),
groundwater supplied 0.9% of delivery with archived D25 soils and 34.7%
with a uniform 0.115 mm/h lower boundary over 1989–2005.
[Brooks et al. (2016), Table 4](https://research.fs.usda.gov/download/treesearch/50802.pdf#page=9)
reported 39.9% from a model. That fraction is a comparison point. A gauge
measures combined flow and cannot uniquely identify these pathways. Keep
the [D7b hillslope boundary](../work-packages/20261227_subsurface_hydrology/d7b/README.md)
fixed. Test the channel boundary change separately.

## 2. Is a one-way return physically reasonable?

**Use a one-way outlet for a freely draining spring or seep. Keep channel
infiltration active.** This approximates a seep face that drains to the
stream above normal stage. Flow approaches zero as drainable storage
empties. A flood cannot push water backward through this outlet. The
[USGS drain boundary](https://water.usgs.gov/nrp/gwsoftware/ModelMuse/Help/drn_drain_package_pane.html)
illustrates this distinction. The proposed store has no resolved groundwater
head and makes the stronger assumption that stage never submerges the seep.

The existing [channel soil calculation](../../src/continuous/channel_water.rs)
already permits transmission losses. In `step_on_grid`, the WSHIRS branch
limits withdrawal by arrivals, local excess and available intake. When
WSHIRS is off, arrivals enter the column for soil accounting. Rejected
water stays in its supplying interval and additional return from soil stock
enters at hour close. MC4 receives the signed interval exchange. Therefore
`loss_m3 = taken - returned` is a **net surface exchange**. It can include
storage changes and cannot be used as groundwater recharge.

### Replace the artificial lower boundary beneath channel soil

The [WEPPpy 7778 channel producer](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/nodb/core/wepp.py#L2648-L2680)
assigns every reach the same 400 mm soil, saturated conductivity of 0.5 mm/h
and restrictive footer `1 10000 0.0001`. The footer places 10 m of material
with conductivity 0.0001 mm/h under the soil. The
[bottom resistance calculation](../../src/continuous/soil.rs#L118-L137)
therefore limits recharge even when water readily enters the bed.

The [D7b archived runs](../work-packages/20261227_subsurface_hydrology/d7b/methods.md)
show the difference between surface intake and water reaching the bottom.
These are baseline simulations, before connecting the shallow store.

| Control | Reaches | Median effective surface K (mm/h) | Bottom drainage (m³/year) | Equivalent basin depth (mm/year) |
|---|---:|---:|---:|---:|
| Blackwood Rule, 1980–2025 | 315 | 0.21465 | 65.92 | 0.00248 |
| Cedar Map, 1980–2003 | 371 | 0.21463 | 61.40 | 0.00319 |

To reproduce, use the `blackwood` and `map` watershed outputs. Take the
median of `Keff` over all reach-days in `interchange/soil_pw0.parquet`.
In `interchange/chnwb.parquet`, sum `Dp (mm) × Area (m^2) / 1000` over
all rows and divide by 46 or 24 years. Convert the annual volumes to depth
using the D7b hillslope areas of 26.579114487 and 19.25814332 km².

For the new contract, WEPPpy must omit the artificial restriction or write
the format's explicit unrestricted footer for channel profiles. Reject an
active channel footer paired with the new boundary so a mapped restriction
cannot silently disappear. Preserve historical decks and all hillslope
restrictions. Retain the channel soil profile, intake, frost, evaporation,
lateral drainage and overflow. The reach's shallow store now receives the
bottom flux. Its capacity excludes the water already held in channel soil.

The [hourly percolation calculation](../../src/continuous/soil.rs#L710-L755)
first computes potential drainage from the bottom layer using available
liquid and its own frost-adjusted conductivity. Limit the actual debit to
the shallow store's remaining capacity **before withdrawing water from the
soil**. Water that cannot drain stays in the column and can subsequently
evaporate, move laterally or return through the existing overflow path.
As the column wets, less pore space remains for further infiltration.
A full shallow store can still underlie unsaturated channel soil. Allow
that soil to accept water until its own intake or storage limit binds.
Apply no additional saturation switch or multiplier to surface intake.

### Limits of the one-way outlet

Water discharged by a seep can subsequently infiltrate through the bed.
Report both gross fluxes so recycling is visible. A field test for the
assumption is whether stream stage rises above adjacent groundwater head
and banks subsequently drain after the crest. Such reversals are well
documented by [Winter et al. (1998)](https://pubs.usgs.gov/circ/circ1139/htdocs/natural_processes_of_ground.htm).
The proposed model cannot resolve that bank storage cycle.

If paired head and stage records show consequential reversals across the
same connected bed, evaluate a signed exchange
`Q = conductance × (groundwater head − stage)` on a common elevation datum.
Bound either direction by donor water and receiver acceptance. Replace the
overlapping bed pathway in that experiment. Adding a second stream loss
to the existing withdrawal would count the same interface twice.

## 3. Inputs and ownership

The [GW2 control contract](../work-packages/20261228_groundwater/gw2/README.md#configuration-ownership)
fixes the v2 schemas, channel identity and validation boundaries for testing.
The [reporting tables](../work-packages/20261228_groundwater/gw2/README.md#reporting)
and restart keys travel with the same contract.

| Owner | Required information and responsibility |
|---|---|
| Hillslope solver | Compute actual bottom drainage once using the soil and restrictive layer. Preserve D6 lateral, tile, surface, snow, ET and sediment calculations. |
| Watershed structure | Map each hill once to its local reach. Preserve tributary connections and the single terminal reach. |
| Channel soil solver | Compute infiltration and hourly drainage potential. Debit only the volume accepted by the shallow store. Return soil overflow through the existing MC4 exchange. |
| Channel definition | Own shallow capacity, turnover time, local return fraction and initial fill for each reach. Resolve current slope-file geometry once at load time. |
| Watershed run file | Select one versioned channel definition through `inputs.channel`. Own regional aquifer initialization and recession under the v2 `inputs.aquifer` table. |
| Watershed executable | Own all groundwater states, accepted transfers, outlet gain, restart and reporting. |

### Pass boundary

**Require HBP 3.0 for recharge.** The [producer and consumer contract](hbp-recharge.md)
reserves a new major, a unique producer tag and an exact day layout.
Freeze 2.x for historical withdrawals. Never repurpose a version, reuse
state 300 or infer compatibility from a filename, major or minor alone.
The location-only diagnostic in section 6 can still route original 2.2
withdrawals. It cannot exercise the new recharge path.

The hillslope supplies one finite, nonnegative
`bottom_drainage_m3` (`f64`) for every real hillslope day, including
days without a surface event. Sum the actual accepted OFE bottom depths
in metres times their areas in m². Preserve the existing area convention.
Exclude lateral transfers, tile flow and water rejected at the lower
boundary. Calendar padding carries zero flux and advances no state.

This includes the bottom of the last OFE. D6 calculates both losses
there even without a downslope neighbor. Retain the accepted downward
flux, including any contribution from lateral runon, and send the
surviving lateral export directly to the reach. The resulting recharge
is available before serialization. Baseflow is the later release from
groundwater storage. Only historical 2.x calculates that release on the hill.

Replace the legacy groundwater withdrawals in this payload. Never infer
recharge by adding baseflow and seepage because storage also changes.
Validate the layout, hill IDs, dates, units and complete coverage at the
reader boundary. Reject mixed generations and legacy groundwater settings
with the new contract. Preserve historical replay through the old contract.
Regenerate passes from day one. Changing only channel groundwater parameters
then requires only a watershed replay.

### Shallow parameters in the channel definition

Version the [channel input](../run-files/v1/watershed.md) explicitly.
Keep native 99.1 parsing intact. A producer can assign shared parameters
by mapped material class and expand them into one record per reach. Avoid
independent tuning of thousands of reaches.

| Quantity | Units and range | Interpretation |
|---|---|---|
| `drainable_depth_m` | m, positive | Effective drainable volume per unit reference channel area |
| `shallow_turnover_days` | d, positive | Time T for opening water to fall to 1/e of its initial volume during free recession |
| `local_return_fraction` | dimensionless, 0 to 1 | Fraction f of ordinary shallow drainage that emerges locally. The remaining 1 − f enters the regional aquifer |
| `initial_shallow_fraction` | 0 to 1 | Fraction of capacity occupied at the initial boundary |

Start with one common T and f across the network. Allow a different
assignment only for a hydrogeologic class supported by independent mapping
or observed gains. Initial fill describes a starting condition. Use a
common warm-up or a measured restart instead of fitting initial stocks
against a storm. The first experiments specify every value explicitly.

Use the resolved reach length `L` and mapped reference width `W` in metres.
Capacity is `C = L W drainable_depth_m` in m³. Use a fixed mapped footprint
independent of simulated stage. With mapped valley width `B`, active
thickness `D` and specific yield `Sy`, a producer can supply
`drainable_depth_m = Sy D B/W`. Channel width alone cannot establish
aquifer width or porosity. Do not change hydraulic width to tune storage.
Reject missing or degenerate geometry and invalid or nonfinite parameters.

Local storage produces a distributed delay. Once water enters the stream,
the remaining distance, slope and channel geometry act through MC4. Avoid
applying a second hillslope-to-outlet delay to the same water.
[McGuire et al. (2005)](https://doi.org/10.1029/2004WR003657) found an
association between tracer residence time and terrain paths to the stream
network. That result motivates testing distance and relief to the receiving
stream as predictors of the local response time. It supplies neither a
hydraulic gradient nor a universal delay law. This proposal has no separate
subsurface advection between reaches.

### Separating return location from timing

The equivalent first-order rates are
`k_spring = f/T` and `k_deep = (1 − f)/T`. These are derived quantities.
Accept only T and f. With the same opening storage, changing f leaves the
total shallow withdrawal unchanged. Changing T changes that withdrawal
without changing the split. Subsequent storage can differ through bed
infiltration, the timing of free capacity and spill.

| Condition | Water exposed to local channel processes |
|---|---|
| f = 0, no overflow | None from the shallow store. Ordinary drainage goes entirely to the aquifer. |
| f = 0, full store with excess hillslope recharge | Only the queued excess resurfaces locally on the following day. |
| 0 < f < 1 | The spring share of ordinary drainage plus queued excess. |
| f = 1 | All ordinary drainage plus queued excess. The aquifer may still release its initial water. |

The fraction applies to a release, never to stream discharge, sediment
load or incoming recharge. It is neither a target baseflow index nor a
fraction of the hillslope area. Water can return from a full store even
where persistent spring flow is absent. Diagnose this explicitly by
reporting how much local return came from spill.

### Common aquifer

Require finite `initial_storage_mm` ≥ 0 and `recession_per_mm_day` > 0
in mm⁻¹ d⁻¹. For this contract use `A` in m² equal to the sum of unique mapped
hill areas from the passes. Treat channel footprints as lying within this
catchment for depth normalization. Do not add channel soil areas again.
Keep storage and
transfers in m³ internally. No additional aquifer transit time applies.
The legacy `igwstrd`, `bfcoeff`, `dscoeff` and `bftharea` have no automatic
conversion. In particular, a daily withdrawal fraction and a continuous
rate have different meanings. Provide no duplicate flag or sidecar overrides.
For communication, report the time to halve an opening depth s > 0 in a
dry recession as `1/(a s)` days with `a = recession_per_mm_day`. Quote
the depth alongside the time. The same coefficient implies a longer
half-life when the aquifer is drier.

## 4. Daily conservative update

Calculate recession once per reach per real day and once for the common
aquifer. Check shallow storage acceptance within the existing hourly channel
soil loop. No additional surface routing steps are required.
This first timing convention prevents drainage generated late in a storm
from contributing to an earlier peak. Its cost is a delay at the day
boundary. Quantify that delay before adoption.

1. Open each reach with shallow storage `S` and queued spill `P` from
   the preceding close. Initialize `S = C × initial_shallow_fraction` and
   `P = 0` on a cold start. Set `dt = 1 day`.
2. Drain opening storage analytically. Compute
   `V = S × (−expm1(−dt/T))`. The spring receives `G = f V` and deep
   seepage receives `D = (1 − f) V`. Compute the smaller share directly
   and the other by subtraction from V. Debit `D` immediately
   and credit the common aquifer in this step. Release `G` over the day.
3. Distribute `G + P` uniformly as local groundwater inflow over the
   day's accepted 600 s MC4 intervals. Reconcile the final interval to the
   daily volume. Admit it once as a reach source before channel intake.
   Use the same admitted volume in the weather and routing paths. Retain
   the existing channel soil and R3 water history. Keep spill separately
   identifiable from recession flow and from hillslope saturation return.
4. At each hourly soil update, let `G_h` be cumulative spring release
   through that hour, excluding queued spill. Let `J_prev` be the channel
   recharge already accepted today. For channel soil area `A_c` in m² and
   potential bottom drainage `p_h` in metres, compute
   `free_h = C − (S − D − G_h + J_prev)` and
   `J_h = min(p_h × A_c, max(0, free_h))`. Debit `J_h / A_c` metres from
   the bottom layer and credit the same volume in m³ to shallow storage.
   Use the realized debit at the soil solver's precision. Deep seepage
   frees capacity immediately. Future spring releases cannot free capacity
   early. Accumulate `J = sum(J_h)` for the day.
   At close add the local hillslope PASS volume `R`, which has already
   left the hillslopes. Set `U = S − V + J + R`, `S_next = min(C,U)`
   and `P_next = U − S_next`. Only this final hillslope admission can
   produce new spill. Carry spill across year and restart boundaries.
   Today's recharge first participates in recession tomorrow.
5. For opening common storage `B`, set `s = 1000 B/A` in mm. The proposed
   recession law is `ds/dt = −a s²`, with `a = recession_per_mm_day`.
   The exact release from opening storage is
   `F = B × (a s dt)/(1 + a s dt)` in m³. Close with
   `B_next = (B − F) + sum(D)`. Today's seepage is on today's balance
   and first participates in the next recession update.
6. Add `F` once as a uniform gain **downstream of the last modeled reach**
   at the gauge. Retain both the routed series and the combined series.
   Recompute outlet peaks and concentrations from the combined intervals.
   This gain cannot change modeled reach shear or upstream sediment transport.

The quadratic law gives a faster fractional recession when the aquifer
is full. [Wittenberg and Sivapalan (1999)](https://doi.org/10.1016/S0022-1694(99)00040-2)
provide evidence for nonlinear storage–discharge relationships in shallow
unconfined groundwater. The exponent two and its use for a regional aquifer
are hypotheses here. Test a matched linear recession as a diagnostic.
The terminal gain assumes groundwater emerges near the gauge. Check that
assumption against reach gains and low-flow sediment transport before use.

### Worked water balance

Suppose a reach starts with 100 m³ in a 120 m³ store and no queued spill.
Let `T = 10 days` and `f = 0.8`. In one day it supplies 7.613 m³
to the stream and 1.903 m³ to the aquifer. With 40 m³ of new hillslope
drainage, it closes at capacity with 10.484 m³ queued. That queued water
must appear in closing storage even on the last day of a simulation.

Repeat with f = 0. All 9.516 m³ now enter the aquifer. With the same
40 m³ recharge and no channel bottom drainage in either example, closing
storage and the 10.484 m³ queued spill are unchanged. Tomorrow the spill
will enter the channel even though today's spring flow was zero. These
numbers illustrate the equations and carry no default status.

For a separate hourly example, suppose the channel soil could drain 3 mm
over 1,000 m² but the shallow store has only 1 m³ free. The soil loses
1 mm, the store gains 1 m³ and the other 2 mm remain in the soil at that
step. No groundwater spill or second channel withdrawal occurs.

### What sediment sees

A spring or spill joins local arrivals before channel soil exchange.
Use the accepted MC4 history for both [R3 updates](../usersum/channel-parameterization.md)
in each water interval. A resurfacing volume brings zero sediment and can
mobilize existing deposits or fresh substrate. Suspended sediment already
in the channel retains its source and class. Keep groundwater out of local
rainfall, raindrop detachment and the hillslope sediment supply.

At the terminal boundary record routed interval volume `W_i`, regional
gain `F_i` and exported mass `M_i` in kg. Sum the gains to F exactly at
the reporting precision. Gauge volume is `W_i + F_i`. Gauge sediment mass
is still `M_i`. Compute concentration in mg/L as
`1000 M_i / (W_i + F_i)` for a positive volume in m³. Report concentration
as unavailable at zero volume and flag positive mass without water.
Aggregate mass and volume before dividing. Use the same discharge support
as the original peak calculation when adding the uniform regional rate.
Never send gauge-adjusted water back through the terminal reach.

The current [channel intake decision](../../src/continuous/channel_water.rs)
runs WSHIRS when warm rain, melt or positive admitted baseflow is present.
In a dry reach, arbitrarily small spring flow can therefore change the
algorithm applied to a large upstream arrival. A recession can also remain
positive for years. Verify the limit as local admission approaches zero
with the same opening soil, routed stock, upstream flow and weather.
Compare both intake branches on those inputs in diagnostics. A finite
jump in intake, discharge or sediment attributable solely to the switch
blocks adoption. Do not hide it with a new minimum-flow cutoff.

## 5. Accounting and consumer contracts

For each day, check the following identities in m³ before presentation
rounding. Sum in fixed reach order for reproducibility across worker counts.

```text
channel soil bottom debit (m³) = J = sum(J_h)
S + P + R + J      = S_next + P_next + (G + P) + D
B + sum(D)         = B_next + F
gauge volume       = terminal MC4 export + F
```

In the full basin ledger, cancel all internal transfers once. Include
channel soil, routed water, groundwater and queued spill in storage.
Retain evaporation and any existing external exports. Document precision
at legacy soil and routing boundaries. Never use a balance residual as a
source of recharge or a correction to outlet flow.

- Publish reach opening and closing stocks, hillslope and channel recharge,
  gross spring flow, spill admitted and queued, deep seepage, channel intake
  and channel soil return. Publish basin aquifer stocks, recharge, outlet
  gain, routed volume, gauge volume and residuals. Distinguish generated
  groundwater from the portion surviving channel processing. A source
  fraction at the gauge requires source tracking through losses and storage.
- Version [TotalWatSed and interchange reporting](../run-files/v1/reporting.md).
  Hillslope-only summaries can report recharge. Watershed baseflow requires
  the accepted watershed ledger. Never run the old independent recurrence or
  assign shared aquifer discharge to an arbitrary subset of hills.
- Keep water and constituent accounting separate. Spring, spill and terminal
  gain add no eroded particles at entry. Check dilution and transport on
  accepted water intervals. Require a defined groundwater solute mass
  contract before allowing pollutant runs with this layout.
- Restart from reach storage, pending spill, common storage, the existing
  channel states and the next physical date. Bind the restart to the same
  topology, parameters, passes and calendar.

## 6. How to test whether the change transfers

**First isolate location with the passes already available.** In a diagnostic
reroute, intercept each legacy groundwater admission once, before either
weather preparation or routing. Preserve its day and volume. Compare the
unchanged control with the same groundwater delivered entirely below the
last reach. Include the intermediate half split to check direction. Hold
the channel soil footer, weather, geometry, recharge generation and R3
parameters fixed. Route from the original start date. Record pre-routing
admission, channel losses, routing stocks and terminal gain separately.
The total supplied water is fixed. Outlet volumes may differ through
channel exchange and storage. This diagnostic bypasses the proposed
stores and requires no new production option.

Then introduce recharge passes and the two stores, initially retaining
the archived channel soil restriction in an isolated diagnostic. Separate
the effect of removing that restriction in a paired replay. At fixed T,
capacity and regional recession, compare f = 0, 0.5 and 1. Track spill
and channel recycling before interpreting changes in sediment. These are
sensitivity contrasts for the investigation only. Use the location test to diagnose
R3 and intake sensitivity. Its sediment response alone cannot decide
whether groundwater should resurface locally or at the outlet.

| Evidence | Decision it can support |
|---|---|
| Valley geometry, drainable thickness and specific yield | Bound storage independently of channel width calibration. |
| Paired low-flow gaugings, mapped springs, dry and perennial reaches | Constrain where water resurfaces and the local fraction. Avoid treating a dry channel as proof of zero recharge. |
| Recession following recharge, then prolonged dry periods | Constrain shallow turnover and regional recession. Compare the linear and quadratic tails with the same opening water and initial discharge. |
| Outlet hydrograph alone | Check combined timing and volume. Leave unresolved splits as ranges. |
| Sediment loads, bed inventories and particle sizes | Test the resulting hydraulic history and sources after freezing the water parameters. |

For Blackwood use D10 as the calibration reference, D25 to isolate
anisotropy and Rule to test substantial groundwater supply. For Cedar
retain the existing Map override. Keep one sediment parameterization
across the groundwater contrasts in each basin and preserve documented
site properties. Check transfer to a further independent basin with
measured sediment before making a general claim. Cedar water results
alone cannot validate sediment delivery.

- Compare storm and intervening loads, peak dates, concentration, dry days,
  gross pickup, fresh detachment, redeposition and net bed change by reach.
  Include Blackwood windows 22, 23 and 26, reaches 739 and 759 and the
  sink at 821. Trace class and source balances and remaining substrate.
- Compare nearby physically supported input values on either side of the
  selected set. Record signed differences in tonnes and as a share of
  measured mass, including zero-load days. Check both the groundwater
  controls and the existing erodibility, shear and settling assumptions.
  A small hydrologic change should not systematically reverse the ranking
  of comparable storms or create a large compensating source elsewhere.
  Trace any sharp response on matched intervals before accepting it.
- Set meaningful tolerances from measurement uncertainty and intended
  management decisions before evaluating alternatives. Hold if a better
  outlet fit relies on excess intervening load, unexplained bed growth,
  lost low flows or site-specific sediment retuning. Retain the simpler
  calculation if the extra stores do not improve independent predictions.

## 7. What would justify adoption?

1. **Check the handoff.** Replay archived withdrawals with the original
   linear recurrence and admission rule in a diagnostic reader. Compare
   each hill, day, pre-routing aggregate and outlet. Include dry days with
   recharge, leap years, padding, a delayed threshold admission and restart.
2. **Check conservation independently.** Test empty stores, zero leakage,
   pure recession, sustained recharge, exact fill, overspill across midnight,
   multiple tributaries and a losing channel with subsequent soil return.
   Test an empty, partly full and full receiver with identical wet bed
   soil. Verify zero bottom transfer at zero free capacity, exact partial
   acceptance, recovery as the spring drains and continued intake into
   unsaturated soil. Check that a blocked debit creates no phantom spill.
   Verify analytical solutions, nonnegative stocks, deterministic reductions
   and roundoff bounds derived from the operations and storage precision.
   Splitting a homogeneous footprint proportionally in area, initial water
   and recharge must preserve summed groundwater fluxes before routing.
3. **Isolate timing and exchange.** Compare daily timing against a diagnostic
   using actual hourly bottom fluxes around midnight and during flood
   recession. Quantify the effect of admitting hillslope recharge last by
   comparing with hourly admission in the diagnostic. Measure the effects
   of queued spill and uniform admission on
   peak, lag and sediment. Check the existing WSHIRS activation at zero and
   small positive groundwater admission. Test whether recycled channel water
   dominates apparent gains. Compare reach exchange against independent
   seepage runs, stage and well records where available.
4. **Separate supply from routing.** Replay complete Blackwood 1980–2025 and
   Cedar 1980–2003 controls with fixed forcing, hillslope soils and management.
   Compare linear pooling, finite reach storage and the common nonlinear
   release offline. In matched watershed replays, isolate the change from
   the archived channel footer to the capacity-limited boundary. Track gross
   infiltration, bottom drainage, soil return, shallow discharge and spill.
   Evaluate annual closure, seasonal timing, observed dry-weather
   recession, seven-day minima, floods, sediment and ending storage. Report
   sensitivity to initialization. Compare groundwater fractions on matching
   periods and at matching boundaries. Avoid fitting all storage, recession
   and leakage terms to the outlet hydrograph alone.
5. **Check practical cost.** Apply the [watershed runtime budget](#watershed-runtime-budget)
   below. Check hillslope pass production separately on a demanding wet
   hillslope. Keep additional live groundwater state proportional to reach
   count and retain the [bounded annual pass reader](hbp-read-ahead.md).
   Keep subdaily diagnostics out of the production path.

Review the observed effects of daily timing, return location and parameter
identifiability before approving any schema, defaults or calibration.

### Watershed runtime budget

**Target ≤1.02× and require ≤1.05× the control wall time on each deck.**
This is one cumulative allowance for reading and validating passes,
groundwater exchange, routing, sediment and all required outputs. The
proposed daily update and hourly capacity check add no MC4 steps or
network iterations. A material increase in per-interval work would defeat
that design. Keep the 5% ceiling fixed through the campaign.

Measure the entire `watershed` command in wall-clock seconds on these
manual release benchmarks. Historical times illustrate scale only.

| Deck | Hills / reaches | History | Threads / pass MiB | Historical wall s | 5% allowance at that time |
|---|---:|---|---:|---:|---:|
| [Connected hourly benchmark, D2](../work-packages/20261219_watershed_sediment_outputs/comparison.md) | 1,000 / 400 | Three years | 8 / 512 | 17.40 median | 0.87 s |
| [Blackwood D10](../work-packages/20261227_subsurface_hydrology/d7a/closure.csv) | 601 / 315 | 1980–2025 | 10 / 4,096 | 338.69 single run | 16.93 s |
| [Blackwood Rule](../work-packages/20261227_subsurface_hydrology/d7b/blackwood/closure.csv) | 601 / 315 | 1980–2025 | 10 / 4,096 | Remeasure | 5% of paired baseline |
| [Cedar Map](../work-packages/20261227_subsurface_hydrology/d7b/cedar/closure.csv) | 864 / 371 | 1980–2003 | 10 / 4,096 | Remeasure | 5% of paired baseline |

1. Pin the last accepted pre-change revision, release toolchain, build
   options, hardware and input manifests before implementation. Run fresh
   controls on the same host. Never reset the baseline to a slower
   intermediate build. Use matched CPU affinity, local storage, cache
   preparation, worker count and pass-memory limit. No concurrent jobs.
2. Compare the candidate reading unmodified 2.2 against the control
   reading the same bytes. Separately compare the complete 3.0 route
   against the same control. Apply the ceiling to both comparisons.
   Generate matched passes from the same hillslope inputs and histories.
   Check unchanged non-groundwater fluxes and class arrays. For the
   connected benchmark prepare a matched pair from the original generating
   inputs with active recharge. Never synthesize recharge from withdrawals.
   Preserve forcing, geometry, MC4, R3 and ordinary reporting. Include all
   mandatory new ledgers. Keep other process experiments out of timing pairs.
3. Follow the [alternating benchmark method](../work-packages/20261219_watershed_sediment_outputs/methods.md)
   with separate input roots for each profile. Warm each build once.
   Alternate execution order over five measured pairs per comparison
   using fresh output directories. Time from process launch through
   successful publication and exit, including startup, validation, all
   reads, computation and writes. Exclude builds, staging, hill generation
   and external verification. Do not hide routing overhead in hill time.
4. Score the median of within-pair candidate/control elapsed ratios
   separately for each deck and comparison. Publish all samples, ratios,
   worst pair, CPU seconds, peak RSS, pass and output sizes, checksums and
   balance results. Verify legacy output parity and candidate physical
   checks. Incomplete or incorrect runs cannot qualify. Repeat a complete
   series if contention obscures the decision and retain both series.
   A median above 1.05 on any deck blocks adoption. Profile and simplify
   before repeating. No averaging across basins or trading time for
   suppressed validation, sediment or reporting.

## References

Brooks, E. S., Dobre, M., Elliot, W. J., Wu, J. Q., & Boll, J. (2016). Watershed-scale evaluation of the Water Erosion Prediction Project (WEPP) model in the Lake Tahoe basin. *Journal of Hydrology, 533*, 389–402. [https://doi.org/10.1016/j.jhydrol.2015.12.004](https://doi.org/10.1016/j.jhydrol.2015.12.004)

McGuire, K. J., McDonnell, J. J., Weiler, M., Kendall, C., McGlynn, B. L., Welker, J. M., & Seibert, J. (2005). The role of topography on catchment-scale water residence time. *Water Resources Research, 41*(5), W05002. [https://doi.org/10.1029/2004WR003657](https://doi.org/10.1029/2004WR003657)

Srivastava, A., Dobre, M., Wu, J. Q., Elliot, W. J., Bruner, E. A., Dun, S., Brooks, E. S., & Miller, I. S. (2013). Modifying WEPP to improve streamflow simulation in a Pacific Northwest watershed. *Transactions of the ASABE, 56*(2), 603–611. [https://doi.org/10.13031/2013.42691](https://doi.org/10.13031/2013.42691)

U.S. Geological Survey. (n.d.). [DRN: Drain package pane](https://water.usgs.gov/nrp/gwsoftware/ModelMuse/Help/drn_drain_package_pane.html). *ModelMuse help*.

Winter, T. C., Harvey, J. W., Franke, O. L., & Alley, W. M. (1998). *Ground water and surface water: A single resource* (U.S. Geological Survey Circular 1139). U.S. Geological Survey. [https://doi.org/10.3133/cir1139](https://doi.org/10.3133/cir1139)

Wittenberg, H., & Sivapalan, M. (1999). Watershed groundwater balance estimation using streamflow recession analysis and baseflow separation. *Journal of Hydrology, 219*(1–2), 20–33. [https://doi.org/10.1016/S0022-1694(99)00040-2](https://doi.org/10.1016/S0022-1694%2899%2900040-2)
