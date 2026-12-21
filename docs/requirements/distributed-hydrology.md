# Conservative distributed hillslope hydrology

**Proposed Stage 1 specification · 21 December 2026**
[Investigation](../work-packages/20261221_distributed_hydrology/investigation.md) ·
[Implementation and acceptance cases](../work-packages/20261221_distributed_hydrology/package.md)

A receiver can absorb a whole upstream pulse, delay it in surface storage
or discharge it downslope. Every cubic meter must have one destination.
The same rules apply to one overland flow element (OFE) and to a chain of
any supported length. Ten OFEs has no role in the calculation.

## DH-01 · Scope and selection

Extend the continuous hourly [timed storm calculation](../../src/continuous/hourly.rs)
to ordinary CLIGEN rain, breakpoint and specified rain, liquid winter
release, recession, and return flow on otherwise dry days. Route the
connected chain together, including locally dry elements. Do this first
as an explicitly selected trial using existing inputs. Record the chosen
path in run evidence. Keep an unchanged control and leave production
defaults and file formats in place pending evaluation.

Preserve daily balance, irrigation schedules, furrow hydraulics, contour
retry, agricultural state, groundwater and channel behavior as controls.
Exercise existing supported combinations. If a combination cannot yet
use distributed routing, identify it before the trial, including the
affected deck and reason. Never silently switch a wet chain, discard
carried state, or count an unsupported case as a pass. A general rollout
requires those coverage gaps to be resolved.

## DH-02 · Local forcing and geometry

- Use physical flow length L, width W, area A = L W and the local
  slope of each element on the accepted path. Use Forest's existing
  [surface friction](../../src/event.rs) with its management, cover,
  rill, vegetation and roughness updates. Preserve the existing f32
  parameter calculation. Promote once for f64 transport. No additional
  management coefficients or calibration.
- Retain Forest storm shape reconstruction for untimed precipitation.
  Record the midnight origin assumption where start time is absent.
  Respect supplied start times and actual elapsed melt hours, including
  dry gaps. Keep daily interception and winter accounting consistent with
  the [rollover requirements](midnight-rollover.md). Use each OFE's own
  net liquid release once. A melted snow stock is an internal transfer.
  Identify any throughfall without a storm clock separately.
- Use local conductivity, suction, pore space, percolation and depression
  capacity. Avoid the connected-plane averages, cumulative length for
  travel, upstream melt averaging and the daily ROCHEK partition on this
  path. The routing solver determines outflow. Do not prescribe an
  equivalent-plane runoff total and then rescale its hydrograph.
- Split at forcing changes, arrivals, soil updates and reporting boundaries.
  An interval ending at midnight contributes its discharge to the ending
  interval. A boundary transfer at that instant enters the next receiving
  interval. Carry its volume once in transit. Continue drainage into the
  next day and year, retaining unapplied forcing, soil and surface state
  and in-transit water. Account for inventory still present at run end.

## DH-03 · Conservative step

Use the existing [Wave](../../src/continuous/wave.rs) upwind finite-volume
solver as the reference. For mobile depth h in m, dimensionless slope S
and equivalent Darcy–Weisbach friction f, compute unit discharge q in m²/s.

```text
alpha = sqrt(8 g S / f)         g = 9.807 m/s² from Forest RDAT
q = alpha h^(3/2)               c = dq/dh = 1.5 alpha sqrt(h)
dx = L / N                      max(c) dt / dx <= 1
```

Start with the existing 32 equal strips per OFE as a control resolution.
Use a speed bound that includes possible release of retained water and
incoming supply over the proposed step. Advance to the next physical or
clock boundary when dry. Recompute the bound after a new arrival. Positive
step progress and nonnegative inventories are required. Preserve the
existing mean of h^(3/2) over the local source update. Bound discharge
by remaining mobile water before debiting either side of the face.

Each shared face transfers one volume, q integrated over seconds times
the producing width. On a width change divide the received volume by
the receiving strip area when updating depth. Accept only after arrival.
Retain direct and return components for downstream attribution. Aggregate
actual transfers for reports after the solve. Integrating sampled peaks
or using a daily mean as the next boundary loses that history.

## DH-04 · Soil exchange and return

1. Apply [Green–Ampt and depression storage](../../src/event/ponding.rs)
   once to local supply, existing storage and accepted surface runon.
   Bound entry by available water, infiltration capacity and remaining
   soil room. Accepted runon can reinfiltrate. Track capture and
   reinfiltration as subsets of other transfers. Wetting-front depth
   records history and contributes no extra storage.
2. Credit the soil once for the area-weighted entry in its hour.
   Reconcile the strip estimate of available room with the actual layer
   update, including frozen water. Account for lateral input, ET,
   percolation, tile losses and changes in layer inventory. Released
   surface water cannot also fund a signed connected-plane FIN debit.
3. For Stage 1 retain the existing hourly return location as a controlled
   assumption. After drainage, debit overflow from the soil and add it at
   that OFE's outlet at hour end. Send it once as surface return to the
   next OFE or terminal export. Send only actual lateral flow to the next
   soil column. A dry day can therefore require surface routing. Record
   whether the soil update generates return after the surface solve.
4. A spatially distributed exfiltration source within the producing OFE
   would alter opportunity time and shear. Treat it as a separate physical
   experiment with an independently justified source distribution. Do
   not spread hourly return uniformly through space or backwards in time.

## DH-05 · Independent conservation checks

Use m³, positive outward fluxes and closing minus opening stocks. For
every interval reconstruct balances from committed depths, layer
inventories, face transfers and consumed inputs. Use actual receiving
records and independent endpoint states. A repeated evaluation of the
outflow assignment cannot verify conservation.

```text
surface residual = net liquid supplied to surface + accepted runon
                 + return from soil - soil entry - outlet volume
                 - change in retained and mobile surface storage

soil residual    = soil entry + direct soil supply + lateral input
                 - ET from soil - drainage below profile - tile export
                 - lateral output - return to surface - change in soil stock

link residual    = donor discharge - accepted volume - change in transit
```

Here outlet volume includes immediate toe return. Apply the same link
accounting to lateral transfers. Direct soil supply includes only water
that bypassed the surface under a documented rule. Include soil ice in
soil stock or account for its phase exchange explicitly. Keep water in
snow, interception, groundwater and pending boundary transfers visible.

Independently sum external precipitation, irrigation and boundary inflows
over the whole hillslope. Subtract terminal water exports, ET, other
external losses and the change in **all** stocks inside the chosen
boundary. Cancel internal transfers. If groundwater is included, count
recharge internally and its exits externally. Report pre-pass export,
pass admission and downstream reception separately. Attribute any
difference to storage, a documented output rule or a failure.

Check per step in focused tests and per OFE, link, day and complete run
in qualification. Derive absolute error bounds in m³ from operand
magnitudes, operation counts, f32 conversions and output rounding.
For n rounded operations a starting bound is n u / (1 − n u) times
the sum of absolute operands, with unit roundoff u for that precision
and n u < 1. Include conversion and nonlinear evaluation errors separately.
Test zero supply and cancellation against absolute bounds. Record signed
residuals, maxima and accumulated drift. Fail on unexplained imbalance,
negative stocks, repeated credits or missing transfers. Never close a
balance with a compensating flux or an unexplained depth threshold.

## DH-06 · Consumers and acceptance

Drive erosion, constituent transport and hillslope passes from the same
accepted flow history. Preserve local receiving area, cumulative-area
runoff, hourly peak definition, six 600 s volumes per hour where
applicable, five sediment classes and existing pass version semantics.
Check dry receivers, deposition with full infiltration, terminal return
and intervals straddling midnight. Compare sediment and solute stocks
and exports separately from the water ledger. Do not reconstruct an
event peak for erosion from a different water solution.

Stage 1 is complete when the [acceptance matrix](../work-packages/20261221_distributed_hydrology/package.md#acceptance-matrix)
has reproducible results, physical checks pass, and changed predictions
and coverage limits are documented. The result is a qualified reference
for Stage 2. Conservation alone cannot establish peak, erosion or field
accuracy. Benchmarking other schemes and any default change require
separate decisions.
