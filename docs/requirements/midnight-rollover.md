# Midnight rollover requirements for WEPP-Forest Rust

**Verified for supported cases · 16 December 2026** · [Reproduction and work status](../work-packages/20261216_midnight_rollover/package.md)

A storm can continue into tomorrow. So can infiltration, runoff and sediment
transport after the rain stops. Closing a daily report must leave the physical
trajectory unchanged. A real change in weather, management or soil state at
midnight still takes effect at its scheduled time.

This register covers day boundaries from hillslope forcing to watershed
output at Rust `0777dce`. The first target is continuous hourly simulation
with paired hourly hillslope binary passes (HBP). Daily and legacy formats
need explicit compatibility tests. The required [wepppyo3 HBP 2.2 import](../work-packages/20261216_wepppyo3_hbp22/package.md#verified-reader)
passed on downstream main at `4a38afa`. The
[integrated repeat](../work-packages/20261216_midnight_acceptance/package.md#hbp-handoff)
passed both APIs. Refresh the packaged py312 reader before distribution.
No Fortran COMMON block changes are required to work through this list in Rust.

Use the MR-01 two-day storm to exercise
[persistent event state (MR-19)](#persistent-event-state) through the first
interval after midnight. Preserve the separate [MR-05–06 inlet checks](../work-packages/20261216_mr05_mr06_pass/package.md#verified-delivery)
when testing downstream timing.

## What must stay true

1. **Keep the clock.** Use elapsed seconds on the simulation calendar. Day D
   owns the half-open interval [0, 86,400). An input starting exactly at the
   boundary belongs to D+1. A rate ending there contributes through the last
   interval of D. Integrate over actual overlap, including gaps. Keep source
   date and receiving date distinct. A shared discharge sample can bound two
   adjacent integration intervals without adding a second volume.
2. **Carry each stock once.** For each overland flow element (OFE), reach
   and interval, opening stock + inputs = closing stock + outputs. Closing
   stock becomes the next opening stock. Include water in transit, snow water
   equivalent (SWE), soil liquid and ice, interception and surface storage.
   Account for ET, drainage and boundary losses. Convert local depths to m³
   using contributing area before canceling internal transfers. Exclude
   pending, unfallen rain from water already in the soil or on the surface.
3. **Keep sediment with its transport.** For every particle class in kg,
   opening mobile mass + arrivals + detachment + remobilization equals
   export + deposition + closing mobile mass. Debit and credit the bed
   separately. Rerouting, deposition and reinfiltration must not duplicate
   material or create a dry export. Track dissolved and attached loads
   separately when chemistry is enabled.
4. **Separate events from dates.** Reset daily sums and extrema once. End
   an event only under a documented physical or input condition. Carry prior
   releases into a dry day and combine them once with new inputs on a wet
   day. At simulation end report outstanding stocks and pending forcing
   separately. Never pull tomorrow's mass into the last record.

## Persistent event state

**MR-19 · [Work package](../work-packages/20261216_mr19_event_state/package.md) verified for the specified hillslope controls.** The [precipitation cursor](../../src/continuous/precipitation.rs)
retains unfinished timed precipitation on each OFE. Hourly timed rain
also carries the [wetting front and depression water](../work-packages/20261216_mr07_ponding/package.md#verified-hourly-path)
and [mobile water and incoming transfers](../work-packages/20261216_mr08_recession/package.md#verified-hourly-routing).
Each receiver owns its unfinished transfer until the next interval opens.
[Five-class transport](../work-packages/20261216_mr09_sediment/package.md#verified-hourly-transport)
uses those arrivals through dry recession. The [daily loop](../../src/continuous/mod.rs)
can discard completed hourly transfers because each OFE retains unfinished
mobile and incoming mass and its bed credits. The [acceptance review](../work-packages/20261216_mr19_event_state/package.md#acceptance-review)
includes the [dry-day furrow tail with sediment](../work-packages/20261216_mr03_mr04_irrigation/package.md#verified-irrigation).
The source OFE retains the paid-in tail independently of pending sprinkler
requests. [MR-02](../work-packages/20261216_mr02_winter/package.md#verified-winter-arrivals)
adds a generated precipitation interval and previous temperature to each
OFE and channel snow state. Unfallen water is excluded from physical
storage. Pass admission and downstream routing have separate gates.

### Ownership and lifetime

| Lifetime | Owner | What survives a reporting boundary |
| --- | --- | --- |
| Simulation | [`PlaneState`](../../src/continuous/mod.rs#L121-L150) and [`ChannelState`](../../src/channel.rs) | Soil, ice, snow, interception, vegetation, rill geometry, reach hydraulics, suspension and bed stocks remain with their existing owners. Event completion cannot clear them. |
| Event | An explicit `EventState` on each OFE, with shared forcing and routed transfers owned once at the appropriate source or connection | Each process retains the information needed to advance its next interval, even across several dates. |
| Reporting | Daily accumulators and output records | Publish sums, extrema and stock snapshots. Reset only the reporting accumulators. Daily work buffers may be discarded once all unfinished work has a persistent owner. |

Use named Rust fields for event memory so tests can inspect the state before
and after each step. Each step borrows that state for the call. Event memory
must remain accessible outside the preparation and routing closures and
own any data it needs after `PreparedDay`, `Daily` and hourly buffers expire.
The governing equations determine the fields needed for each process.

| Component | Minimum information to retain |
| --- | --- |
| Pending forcing (MR-01–04) | Source and destination, remaining time interval in seconds, undelivered precipitation or irrigation depth and progress through the input series. Preserve intensity changes and gaps. Apply shared weather once per intended receiver. |
| Infiltration (MR-07) | Cumulative infiltration depth, ponding status and the time or equivalent state needed to resume infiltration and dry-gap recovery. Keep infiltrated water in the soil balance only once. |
| Depression storage (MR-07) | Retained depth and available capacity. Release or infiltrate the retained water before crediting the same capacity again. |
| Surface routing (MR-03, MR-08) | Remaining recession, surface water and in-transit volume, with source, destination and arrival times. Distinguish direct runoff, return flow and irrigation. |
| Dissolved routing (MR-13) | For each receiving OFE and species, carry kg in incoming direct and return water until the receiving step. Retain mass in moving water and depressions through infiltration, later spill and export. Keep tile and lateral withdrawals distinct. |
| Sediment routing (MR-09–13) | Any undelivered mass by class and source, associated water and arrival interval, plus attached loads when enabled. Keep deposited material in the bed inventory. |

### Advancing an event

1. **Prepare the day.** Preserve the hillslope-wide decision after winter
   and irrigation preparation. Merge due inputs with new forcing in time
   order. A dry weather record cannot suppress an existing recession.
2. **Advance one interval.** Borrow the current OFE mutably, consume each
   incoming transfer once and return outgoing fluxes. A transfer in transit
   remains with one owner until the receiver accepts it. A new storm may
   overlap an older recession without replacing it.
3. **Finish the report.** Read closing stocks and publish the day's fluxes.
   Leave the event clock and pending quantities unchanged. Retire each
   process only when its documented completion or recovery condition holds.
   Rain ending alone cannot retire downstream flow or sediment.

### Acceptance test for MR-19

Run the same timed inputs on the same calculation grid with and without a
report at midnight. Compare state immediately before and after reporting,
then compare the **first receiving interval** and all later fluxes, stocks
and event completion times. For MR-01, 3.6 mm must remain pending at midnight
and arrive once by 00:30. With two OFEs, check each one's assigned rainfall
separately from runon received from its neighbor.
Repeat during ponding and with a dry next day carrying a furrow tail and
sediment. Check that completed events leave no pending transfers and that
stopping mid-event reports the remaining quantities. Apply the numerical
and restart checks in [How to close an item](#how-to-close-an-item).

## Defect register

**Reproduced** means a pinned Rust routine or executable exhibited the
behavior. **Gap** identifies a missing capability or an explicit approximation
in the source. **Investigate** means a failure still needs to be demonstrated.
**Protect** identifies existing behavior with regression evidence.
The [baseline record](../work-packages/20261216_midnight_rollover/package.md)
gives the inputs, observations and limits of each probe.

### First corrections

| ID and status | Current behavior | Required result and first check |
| --- | --- | --- |
| MR-01 · Snow-free rain verified | The [continuous driver](../../src/continuous/mod.rs) accepts date-bounded breakpoints or [start-dated events](../run-files/v1/hillslope.md#timed-rain). Untimed CLIGEN rain retains the midnight assumption and 23.999 h duration cap. | The [paired test](../../src/continuous/precipitation.rs#L316) verifies 3.6 mm on each date, 5.6 mm on D+1 with the shower and no change on reporting. Preserve supplied intensity changes and reject ambiguous forcing before advancing. See MR-02–04 for winter and irrigation. |
| MR-02 · Verified for winter arrivals | [Winter precipitation](../../src/continuous/winter.rs) retains the selected start, whole-hour duration and source trace decision. [Timed hillslope input](../../src/continuous/precipitation.rs) uses exact hourly overlap. Each receiver applies its local temperature and snow threshold at arrival. | Preserve the [reversal and balance checks](../work-packages/20261216_mr02_winter/package.md#verified-winter-arrivals). Slots 23, 24 and next-day 1 receive 1 mm each on bare and snow-covered surfaces. A warm dry day still receives its tail. Channel weather accepts generated storms only. |
| MR-03 · Verified for steady one-OFE furrows | [Recession](../../src/continuous/furrow.rs) retains the original advance, wetted lengths, cutoff and toe hydrograph. [Transport](../../src/continuous/erosion/timed.rs) retains five classes through dry recession. | The [overlap controls](../work-packages/20261216_mr03_mr04_irrigation/package.md#water-and-sediment) deliver 3 mm per date and 0.1 mm in the first dry minute. Preserve independent soil entry and saturation return. Validate the [changed sediment yields](../work-packages/20261216_midnight_acceptance/package.md#matched-furrow-experiments) against field constraints before release. |
| MR-04 · Verified in supported schedules | [Sprinklers](../../src/continuous/irrigation.rs) carry remaining depth, rate, nozzle and source date. One fixed request can interrupt another dose. Depletion waits. Overlong steady furrow supplies are rejected. | The [20 mm control](../work-packages/20261216_mr03_mr04_irrigation/package.md#scheduling) gives 8.64, 8.64 and 2.72 mm. Retain pending depth separately through leap day, year end, interruption and termination. |
| MR-05 · Verified through the inlet | [Terminal discharge](../../src/continuous/mod.rs) and five-class export use actual outlet width independent of the former 1 mm test. [HBP](../../src/continuous/hbp.rs) reports sub-precision omissions and preserves the receiving hours. | [Split controls](../work-packages/20261216_mr05_mr06_pass/package.md#verified-delivery) deliver 1.5 m³ and 3 kg either way, with 0.3 kg per class per half. Retain adjacent depths, contour, partial length, unequal width, dry tail and year-end checks. Preserve MR-10 interval composition in 2.2. |
| MR-06 · Verified through the inlet | [Pass admission](../work-packages/20261216_mr05_mr06_pass/package.md#precision-and-physical-checks) admits lateral and tile volumes independently. Baseflow alone needs no event. | Two 0.006 m³ lateral deliveries match one 0.012 m³ delivery with or without companion pulses. Keep the 0.01 m³ neighbors, separate REAL conversions and [multi-OFE tile check](../work-packages/20261216_mr05_mr06_pass/package.md#tile-histories). Native tile production parity remains open. |

**MR-01 input validation.** Validate the entire breakpoint file before
advancing any event or emitting forcing. Within each date require finite
hours in [0, 24] in strictly increasing order and finite, nonnegative,
nondecreasing cumulative precipitation in mm, starting at zero. A dry gap
requires elapsed time. Reject duplicate or reversed times even when the
depth is unchanged.
Identify the offending line and both times. Never sort, merge, skip or infer
a new date from a backward time. Only a later dated record may reset the
clock. Hour 24 can close one date and hour 0 can open the next. See the
[breakpoint controls](../work-packages/20261216_mr19_event_state/package.md#breakpoint-input-controls).

For MR-02, also test the 0.1 mm winter trace rule. Compare 0.16 mm in one
interval with two 0.08 mm portions spanning midnight. Record any omitted
trace alongside SWE and liquid delivery. A date split must not apply a
second loss to forcing already accepted. For MR-01 and MR-02, distinguish
an observed daily total from an event assigned to its start date. Two wet
CLIGEN days alone do not establish that the same storm continued.

### Follow the same event through the calculation

| ID and status | Risk or limitation | Required result and first check |
| --- | --- | --- |
| MR-07 · Hourly timed rain verified | [The per-OFE state](../../src/event/ponding.rs) carries the front and retained water through reports and below-conductivity intervals. A dry interval without retained or mobile water or incoming flow ends the local episode. Daily mode retains the original solve. | [Fixed-grid and executable checks](../work-packages/20261216_mr07_ponding/package.md#continuity-and-independent-checks) match the uninterrupted timed solve through recovery. Preserve the independent onset, drainage, interval balance and final stock checks. |
| MR-08 · Hourly timed rain verified | [Surface routing](../work-packages/20261216_mr08_recession/package.md#verified-hourly-routing) keeps mobile and retained depths on each OFE. Direct outflow crosses at substep close and saturation return at hour close. The receiver carries a midnight crossing into its first interval in m³. Daily and ordinary untimed solves retain their existing allocation. | Preserve the analytical minutes, refinement and [connected balances](../work-packages/20261216_mr08_recession/package.md#connected-replays) with dry and wet receivers, unequal widths and partial or complete reinfiltration. Keep [Lane D](../backlog/20261215-lane-d-multi-ofe-surface-routing.md) separate. |
| MR-09 · Hourly timed rain verified | [Transient hillslope transport](../work-packages/20261216_mr09_sediment/package.md#connected-histories) advances on MR-08 arrivals even on a dry day. Deposits remain in the soil. Paired HBP recognizes detachment on deposition or export. Parquet preserves gross physical dates. | Preserve the five-class mobile, bed and link budgets, adjusted shear tests, rill widths, source-bound chemistry and zero export without water. Preserve the [MR-03 dry tail](../work-packages/20261216_mr03_mr04_irrigation/package.md#water-and-sediment). |
| MR-10 · Verified on HBP 2.2 | The [interval extension](../work-packages/20261216_mr10_mr12_channel/package.md#mr-10-class-delivery) carries water and five class masses per 600 s. The paired 2.1 fallback retains the daily mixture. | Preserve class order, concentration, dry gaps, coincident sources, the shifted report cut, sparse scratch readback and rejection of inconsistent totals. Regenerate timed passes for subhourly placement. |
| MR-11 · Verified for represented sources | [SRC3](../work-packages/20261216_mr10_mr12_channel/package.md#source-clocks-and-compatibility) retains dated return weights. Daily and SRC3 storm onset is unknown. Slow flow is uniform. | Keep both sampling modes, the first and last hours, adjacent REAL storm volumes, the generated daily and mixed controls and rejection of hourly sediment on daily profiles. |
| MR-12 · Verified on the controlled grid | [MC4](../../src/channel.rs) accepts interval supplies and shared discharge endpoints. Actual soil transfers, suspension and deposited mass persist separately. The [causal reference](../work-packages/20261216_science_110/package.md#mc4-discharge-before-a-later-pulse) must preserve identical prefixes through a change in later inflow and carry the active grid across dates. | Retain [water, soil, bed and origin balances](../work-packages/20261216_mr10_mr12_channel/package.md#mr-12-water-and-sediment), conservative lag, confluence, shifted fixed-grid pulses, dry recovery and terminal stocks. Field calibration remains separate. |
| MR-13 · Verified for hourly timed hillslopes | [Operations, chemistry and thaw](../work-packages/20261216_mr13_operations/package.md#verified-arrivals) carry dissolved loads with direct and return water and attached mass with its mineral source. Local chemistry and management retain their daily order. | Preserve the unequal-area link and terminal stocks, harvest and delayed doses, independent plant and species balances, and hourly P2 thaw. Reconcile both pending loads in kg separately from accepted inventories. |
| MR-14 · [Verified for timed hillslopes and MC4](../work-packages/20261216_mr14_reporting/package.md#verified-reports) | Physical Parquet detachment and deposition include zero-outlet dates. Paired HBP events recognize completed fates and slots without surface export have no mineral payload. Keep hourly means distinct from sampled endpoint peaks. | Preserve the 731/1,096-day prefixes, leap and padding controls, tied maxima, annual and period LOSS, five-class and WQ balances and [terminal inventory](../user-guide.md#reading-a-storm-across-midnight) with diagnostics off. Retain the [ten-file comparison](../work-packages/20261216_wepppyo3_hbp22/package.md#verified-reader) for both daily Python APIs. Reject weighted rewriting of 2.2 even on dry shards. |

At Rust `51efa4f` both regenerated [Grand Lake controls](../work-packages/20261216_mr10_mr12_channel/package.md#full-histories-and-limits)
close within the arithmetic bounds. Annual water residuals are −0.000022
and +0.000059 m³. Element 2 first exports sediment at 23:50 on day 59.
Before the 23:30 onset the parent exported 39.669326 kg, the revised
router with the old hourly pass 24.264637 kg and the 2.2 path zero.

### Protect existing corrections

All 20 [protection tests](../work-packages/20261216_midnight_acceptance/package.md#integrated-protections)
passed at `e8b25b5` with the [designated source](../work-packages/20261216_midnight_acceptance/package.md#source-decision-and-integration)
in the branch. Preserve these cases through review. Native agricultural
event dates and tile volumes still [differ](../work-packages/20261216_midnight_acceptance/package.md#external-fixtures).

| ID | Regression to retain |
| --- | --- |
| MR-15 · Protect | [MC4 routing](../../src/channel_confluence_tests.rs) carries a late pulse, preserves the shared endpoint and counts half an interval for a midnight-only ordinate. Keep [peak tie order and hourly placement](../../src/channel.rs). The historical Forest kinematic-wave defects are [separate from MC4](../replays/regressions.md#forest-channel-defect-regression-coverage). |
| MR-16 · Protect | [Tributary timing](../../src/channel_interval.rs) and [mobile bed inventory](../../src/channel_storage.rs) retain class, reach and source through a dry day. Keep the dry-front and remobilization tests. |
| MR-17 · Protect | Keep [McCall rain and snow](../work-packages/20261215_winter_rain/package.md), [P114's shallow frost front](../work-packages/20261213_archive_parity/p114.md), [early frost shutdown](../work-packages/20261212_frost_daily_exchange/package.md) and [first-hour residual ice](../work-packages/20261212_first_hour_frost_ice/package.md). Check actual ending stocks before the next weather update. |
| MR-18 · Protect | [Pond library](../../src/impoundment.rs) steps stop at inlet shutoff and midnight. Test late inflow, outlet, losses, storage and sediment together when the watershed executable supports ponds. Current coverage is library-only. |

## How to close an item

- Reproduce the first failing interval with entering stocks and forcing.
  Compare against an independent overlap integral, balance or uninterrupted
  solve. Move only the reporting boundary for the continuity test. Moving
  rainfall against real temperatures or management can legitimately change
  the result.
- Include a dry next day, overlapping inputs, consecutive wet days, leap day,
  year end, final day and a storm wholly inside one day. Check just below,
  at and just above every affected time or quantity threshold. Bound roundoff
  from units, arithmetic scale, operation count and serialization precision.
- For MR-14, verify that the [HBP reader](../../src/pass_boundary.rs) skips
  the padding record for day 366 in common years. Carry December 31 stocks
  straight to January 1. On leap years retain the real day 366. If restart
  is supported, compare a resumed run at that boundary with the same
  uninterrupted history, including pending forcing and in-transit water.
- Verify each transfer at the receiving routine and in the executable.
  Compare hourly and daily views of the same run. Keep daily-mode controls
  separate. Replay complete histories from initialization, including a
  single OFE, connected OFEs and a routed watershed.
- In the [work package](../work-packages/20261216_midnight_rollover/package.md)
  record ID, revisions, configuration, first divergent interval, values,
  units, precision, largest daily difference, full-period totals and remaining
  uncertainty. Add a regression, run `cargo test --workspace --locked`,
  rebuild release and replay. Explain any departure from native Forest with
  the independent check. Update this register and the work-package index.
