# Groundwater return, channel sediment and HBP 3.0

**29 December 2026 · [GW8](gw8/README.md) complete · Awaiting operator review**

**[HBP 3.0 read-ahead](read_ahead/README.md)** · Pre-merge follow-up at `a5f9c2bc`. Both watershed commands accept `--pass-read-ahead`. Annual reads remain the 3.0 default. On Blackwood Rule, a 4 GiB pass budget reduced HBP opens from 27,646 to 601 with identical model output. The GW8 report below retains its original revisions.

**[Interactive qualification report](qualification.html)** · [Methods](gw8/methods.md) · [Timing evidence](gw8/results/runtime.csv) · [New-project contract](../../run-files/recharge.md)

Recommend the revised 3.0 return for new eligible projects. All eight speed tests passed and 37,867,830 common hill-days matched. Daily discharge responses depend on the lower boundary and evaluation period. All 15 Blackwood comparisons miss the observed events of at least 100 tonnes. This change preserves the groundwater contribution to channel hydraulics. It does not resolve sediment delivery.

[Campaign board](../../../ROADMAP.md) · [Groundwater equations and ownership](../../requirements/groundwater.md) · [HBP 3.0 contract](../../requirements/hbp-recharge.md) · [Watershed runtime budget](../../requirements/groundwater.md#watershed-runtime-budget) · [Sediment investigation](../20261228_sediment/package.md)

**[Connected groundwater and sediment event patterns](valley/valley.html)** · [Pilot decision](valley/README.md) · [Reproduction](valley/replay.md)

Eleven isolated histories retain the original R3 settings. Moving shallow water downstream changes the location and volume of spill. A spring acting at every reach leaves little additional transmission delay. Hold the prototype and retain GW7a for review.

**Current boundary** · [GW7a](gw7a/README.md) credits deep seepage to the deep aquifer without any return to the gauge. Shallow baseflow and capacity spill enter the local reach. GW0–7 remain historical, including the published regional gain and its contracts.

The [GW7a Blackwood calibration](../20261228_sediment/fit/README.md) gives nearly equal daily scores at 98% and 100% local return. The best sediment fit still misses most flood sediment. Keep it experimental.

[Fresh Blackwood outlet calibration](../20261228_sediment/outlet/README.md) uses the staged GW7 pair in a separate observation-period pilot. The [capacity follow-up](../20261228_sediment/storage/README.md) finds strong sensitivity to storage location and summer bias. Keep the original sediment parameters for GW8.

## What decision are we trying to make?

Where does groundwater resurface, and which water actually acts on
the channel bed? The operator supports watershed ownership of groundwater
on physical grounds regardless of the sign of the GW1 sediment response.
The location experiment tests consequences and identifies risks. It
cannot determine how much groundwater should emerge at each reach.

The [Blackwood calibration](../20261228_sediment/calibration/README.md)
raised storm delivery from 562 to 4,708 t against 13,238 t observed. Fresh
channel detachment rose nineteenfold. [First admission to the network](../20261228_sediment/groundwater/README.md)
during those storms amounted to 0.25% of terminal flow in D10 and 27.75%
in Rule. Those ratios describe different hillslope inputs. The paired test
below holds each set of inputs fixed.

**[Interactive GW1 comparison](return.html)** · [Findings](gw01/README.md) · [Frozen controls and terminal cell](gw01/controls.md) · [Reproduction](gw01/methods.md)

With Blackwood survey conductivity, bypassing every channel reduced
46-year export by 35.6% while combined water delivery changed by 0.072%.
It reduced storm loads that were already too small. The result is very
different with D10's restrictive boundary. Keep the evidence separate
from parameter selection. The historical dry-runon branch has
a finite jump at zero local baseflow. The [GW6 tests](gw6/dry-limit.csv)
show that using incoming water to activate intake removes this jump on
the connected path.

**Next action** — Review the [GW8 evidence](gw8/README.md) and companion WEPPpy branch `feat/forest-gw7a-default` at `8b20cc79f` before opening integration PRs. The operator selected HBP 3.0 for new eligible projects. See the [migration contract](../../run-files/recharge.md). Keep existing v1 controls and approved installations reproducible. Preserve prior stage decisions below as historical evidence.

## Sequence and dependencies

| Stage | Work | Depends on | Exit evidence |
|---|---|---|---|
| GW0 | [Freeze controls](#gw0) | Available archives | Reproduced admissions, benchmark manifests and scientific decision criteria |
| GW1 | [Isolate return location](#gw1) | GW0 | Paired routes, intake limit and source diagnosis. Review before implementing stores |
| GW2 | [Freeze the contracts](#gw2) | GW1 review | [Frozen fixtures and interface IDs](gw2/README.md) for all consumer suites |
| GW3 | [Qualify readers](#gw3) | GW2 | [All 48 pass cases and six network scenarios](gw3/README.md) |
| GW4 | [Verify the groundwater calculation](#gw4) | GW2, following GW3 | [Conservation, hourly debit, timing contrasts and year-end restart](gw4/README.md) |
| GW5 | [Produce recharge passes](#gw5) | GW3 | [Verified hill debits and preserved water and class arrivals](gw5/README.md) |
| GW6 | [Connect the watershed](#gw6) | GW4 and GW5 | [Verified exchange, dilution, replay and runtime](gw6/README.md) |
| GW7 | [Integrate WEPPpy](#gw7) | GW6 | [Staged migration, pass reuse and exact rollback](gw7/README.md) |
| GW7a | [One-way deep recharge](gw7a/README.md) | GW7 | Verified watershed v3 and paired WEPPpy migration |
| GW8 | [Qualify science and cost](#gw8) | GW7a integration | Paired full histories, transfer evidence and runtime decision for review |

The [D7 handoff](../20261227_subsurface_hydrology/package.md#current-handoff)
still applies. D8 remains waived. Defer further hydrology fitting, Cedar
storm attribution, fire effects and [S14–S16](../20261223_blackwood_snow/package.md).
Reopen [U6–U8](../20261227_subsurface_hydrology/coupling.md#execution-sequence)
only for a specific timing question.

## GW0

### Freeze controls and decide what would matter

- Start from the [admission replay](../20261228_sediment/groundwater/README.md#reproduction).
  Reproduce all 16 rows and verify the [sediment archive](../20261228_sediment/package.md#reproduction).
  Identify historical runs by their own revisions. Pin a clean pre-change
  build for new comparisons on `feature/distributed-hillslope-hydrology`.
  Record differences between its replay and archived `ae3db413` before
  interpreting a treatment.
- Preserve distributed D6, hourly Harder–Pomeroy with pack, frost, weather,
  precipitation adjustments, lower boundaries, management and channel
  parameters within each control. Retain Blackwood D10, D25 and Rule
  (1980–2025) and Cedar A with the Map override (1980–2003). Retain
  wepp_260430 as the historical Blackwood reference.
- Record executable, deck, pass and observation hashes, hill-to-reach map,
  calendar, startup state, output profile and reproduction commands. Pin
  the four [performance decks](../../requirements/groundwater.md#watershed-runtime-budget),
  host configuration and pre-change release binary. Measure baseline
  spread. Keep that binary for fresh paired runs throughout.
- Before viewing candidate results, record how observation uncertainty and
  management decisions bound meaningful differences in flow, storm and
  intervening loads, bed change and event ranking. Document missing evidence
  and choose an independent sediment basin for transfer assessment. Keep
  unsupported tolerances open for review.

## GW1

### Change only where existing baseflow enters

Use an isolated diagnostic at [first admission](../../../src/channel.rs)
after legacy forwarding and before weather preparation or routing. For
each admitted volume A, send `p A` into the local reach and credit
`A − p A` once below the terminal reach on the same day, with the same
uniform time support. Preserve inputs, stores and existing channel footer.
Use the same local amount in the weather and hydraulic paths.

| Local share p | Purpose |
|---:|---|
| 1 | Reproduce unchanged water, peaks, losses, bed, suspension and class exports |
| 0.5 | Check intermediate response and changes in source attribution |
| 0 | Measure the full effect of bypassing the network and returning at the gauge |

This split acts on legacy withdrawals. The later shallow return fraction
acts on drainage from a finite store. Never convert one into the other.
Exclude new reservoirs, new pass formats and parameter fitting in GW1.

1. Start with Blackwood D10 and Rule from January 1980 through December
   1992 to cover all [36 windows](../20261214_blackwood_negative_sediment/windows.csv).
   Check elapsed time and balance before expanding to all four full controls.
   Keep continuous antecedent bed and water storage. Report routed and
   gauge series separately, including changes in water left in the network.
2. On a matched dry reach compare zero and successively smaller positive
   admissions at fixed runon, weather and opening states. Trace
   [WSHIRS](../../../src/continuous/channel_water.rs) with each branch
   held fixed in scratch. Separate the change in intake algorithm from the
   physical effect of added water. A finite branch jump needs a bounded
   reproducer and review before interpreting the zero endpoint.
3. In parallel pursue the [source investigation](../20261228_sediment/spatial/README.md#decision)
   at 739 and 759 for windows 22, 23 and 26. Compare the actual preceding
   bed histories with matched opening-state replays. Follow gross pickup,
   fresh erosion, redeposition, capacity rejection, substrate and export
   by source and class. Keep the earlier K2power4 contrast separate.
   Check the grade at 821 and the October 1982 peak independently.

**Decision.** Retain the physically motivated recharge proposal. Do not
fit the bypass fraction to sediment or interpret the zero endpoint as
a new channel law. Keep the paired switch test as a GW6 requirement.
The [source comparison](gw01/README.md#sediment-sources) identifies a
separate sensitivity to the interaction of pickup and settling.

## GW2

### Frozen contracts for implementation

[GW2 results and reproduction](gw2/README.md) · [Shared manifest](gw2/manifest.json) · [Decoded expectations](gw2/expected.json)

All 48 reference files reproduced byte for byte. The independent check
accepted four recharge histories, including one entirely dry network.
The historical parser accepted eight legacy files and rejected the
obsolete 2.3 prototype and every 3.0 file. The year-end example preserves
10.484 m³ of pending spill across the padding slot. No deployed role
advertises recharge support. Use these same files in each GW3 suite.

### Scope

Use [HBP 3.0](../../requirements/hbp-recharge.md) exclusively for the new
boundary. Resolve outstanding wire digest values, concrete run-file and
channel schema IDs, field units, restart identity and reporting versions.
Check reserved identifiers against all participating repositories. Record
the agreement and fixture hashes in one manifest consumed by every suite.

- Produce independent reference bytes and decoded expectations for wet,
  recharge-only, SUBEVENT and dry histories, leap and common years, padding,
  restart boundaries and five distinct sediment class masses. Include
  malformed files with valid checksums and a mixed final hill.
- Specify one source for each setting. Pin the channel definition and
  aquifer table together. Define how the producer omits the artificial
  channel restriction while preserving hillslope restrictions. Reject
  ambiguous configurations at their owning boundary.
- Freeze the daily recharge projection, watershed ledger, gauge fields,
  receipt, cache and restart keys. Include legacy fixtures and the rejected
  [2.3 prototype](../20261219_hbp23/package.md#file-format). No reuse of
  any published version or hidden upgrade of historical files.

## GW3

### Reader qualification complete

[Results, revisions and reproduction](gw3/README.md) · [Installed reader and publication checks](gw3/qualify.py)

All three consumers agreed on the frozen expectations. The historical
Python reporting path now consumes tagged 1.1 hourly arrays correctly.
New readers retain the exact bottom drainage on physical days, including
dry days. Mixed, stale and corrupted generations failed without replacing
published output. The actual CLI correctly failed recharge preflight.
Positive writer and router declarations were synthetic. No deployed
binary changed. The full WEPPpy preflight remains an environment check
for release.

### Consumer responsibilities

| Owner | Implementation and checks |
|---|---|
| Forest-RS | Extend the [parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs), day validator, [network reader](../../../src/pass_boundary.rs) and [annual reader](../../../src/pass_store.rs). Prove direct, streamed and annual reads agree on GW2 bytes. |
| wepppyo3 | Update `wepp_interchange` path and byte readers. Verify the installed extension against independent daily expectations, embedded identity and the complete fixture matrix. |
| WEPPpy | Exercise capability negotiation, generation receipts, daily conversion and publication using fixtures. Reject incomplete support before launching hills. Preserve the last published generation on failure. |

Require exact profile agreement even on dry files. Test older binaries,
wrong day encodings, registry 300, stale receipts, damaged payloads and
unavailable reporting support. Verify legacy profiles still work unchanged.
Keep the producer disabled and withhold advertised end-to-end support.

## GW4

### Isolated stores verified

[Results and reproduction](gw4/README.md) · [Timing figure](gw4/timing.png) · [Balances](gw4/timing.csv) · [Channel soil check](gw4/bed.csv)

The [candidate](../../../src/groundwater.rs) at `c0526141` passed the
worked example, shared aquifer, bounded bed withdrawal, subdivision and
restart checks. All four hillslope histories from `5caff6c2` reproduced
their archived 2.2 passes. Daily storage and fluxes agreed with an
independent 60-digit calculation within 1.3 × 10⁻¹² m³ across 51,136
reach-days including nonbinding capacity controls.

With the illustrative 0.6 m storage depth, holding recharge until midnight
shifted local return by up to 126.16 m³ in a day at Blackwood reach 261
and 12.00 m³ at Cedar reach 371. The nonbinding controls reduced mean
absolute differences substantially. Retain the daily calculation for the
first connection. Carry the [spill onset examples](gw4/midnight.csv) into
the intake and sediment review. No gauge, sediment or runtime qualification
is implied. The isolated module is only compiled by tests and diagnostics.

### Verification scope

Implement the [daily update](../../requirements/groundwater.md#4-daily-conservative-update)
as a bounded state transition independent of pass parsing. Start with one
reach and a shared aquifer, then use two tributaries. Check empty and full
stores, zero and full local return, sustained recharge, exact fill, partial
acceptance, queued overflow, dry recession and restart over December 31.
Compare against independent analytical calculations and the worked example.

Verify hourly channel bottom acceptance precedes soil withdrawal. Future
spring release cannot free space early. Test the final spill and unavailable
storage explicitly. Compare matched linear and quadratic recession offline.
Use actual hourly recharge around midnight to quantify daily timing error.
Keep these diagnostic alternatives outside the run file. Check proportional
reach subdivision, deterministic sums and precision-derived closure.

## GW5

**Complete in isolation.** [Methods and findings](gw5/README.md) · [Paired results](gw5/results.csv) · [Reproduction](gw5/replay.sh)

Across 19,726 hill-days both readers agreed with the new recharge
projection. The terminal bottom drained once and only final-face lateral
water left the hill. Reconstructing the historical reservoir reproduced
all stocks and withdrawals. Event payloads and shared states were
unchanged. The isolated 2.2 watershed recheck had a +1.65% median
wall-time change on D2. GW8 still needs the connected 3.0 comparison.
The new writer remains outside production.

### Publish recharge from the hillslope in an isolated build

After GW3, wire the [hill driver](../../../src/continuous/driver.rs),
[pass writer](../../../src/continuous/hbp.rs) and batch and streamed paths.
Emit the actual accepted bottom volume once per real day. Remove the hill
reservoir and withdrawals only for the new profile. Compare independent
OFE debits with both decoders. Include a wet terminal bottom supplied
by an unequal-area donor. Reconcile its restrictive-layer drainage,
retention and lateral exit separately against the [GW0 check](gw01/controls.md). Reconstruct the legacy recurrence separately
using the recorded timing to check handoff on the same hillslope physics.

Require unchanged event classification, surface, lateral and tile volumes,
interval water and sediment by class. Check a dry hill, a wet long hill,
padding and worker determinism. Record writer time, RSS and pass size.
Recheck the 2.2 benchmark early. Keep the new profile out of deployment.

## GW6

**Complete in an isolated build.** [Connected study and replay](gw6/README.md) · [Water balances](gw6/balances.csv) · [Source accounting](gw6/sources.csv) · [Timing](gw6/timing.csv) · [Runtime samples](gw6/samples.csv)

A full shallow store blocked all 24 potential bed debits without
generating spill. The pulse case carried 18.133 m³ across New Year and
admitted it once. Changing initial regional storage alone reduced
first-day gauge concentration from 0.428 to 0.167 mg/L with identical
routed water, bed histories and five-class sediment exports.

The 1,000-hill, 400-reach D2 comparisons met the median wall-time
target. Legacy changed by −0.07% and regenerated recharge by −2.61%.
Year-boundary restart currently replays the original prefix. Daily release
delayed spill at onset and extended it after supply fell. Retain this
timing contrast for GW8. Neither synthetic test establishes basin fit.

### Verification scope

Use GW4's distinction between potential and realized bed debit. Advance
the receiver even on zero-potential hours. Check actual channel soil area
and stock precision when converting depth to volume. Retain a separate
timing comparison for spill onset before interpreting sediment effects.

Repeat the [dry-runon limit](gw01/dry.csv) at identical opening state.
Resolve how the receiving channel handles runon when local spring flow
approaches zero before interpreting a fit change. Retain a fixed-branch
contrast and avoid a fitted minimum spring flux.

### Connect the watershed and reports

Start on a connected deck with two tributaries and one terminal reach.
Map hills exactly once. Admit the spring and queued spill before channel
intake, credit accepted soil drainage once and add regional gain only
after terminal routing. Preserve both R3 updates on the same accepted MC4
interval. Verify gauge-only gain changes dilution without adding sediment
or upstream shear.

Integrate the [run-file reader](../../../src/runfile.rs), groundwater states,
[soil boundary](../../../src/continuous/soil.rs), channel water, routing,
restart and [reporting](../../run-files/v1/reporting.md). Reconcile every
internal debit and credit. Test day and year boundaries,
worker counts, restarts, dry channels, rejection paths and legacy outputs.
Report gauge and routed peaks separately. Confirm a blocked bottom debit
cannot generate spill. Verify source, class and substrate accounting.

Run the connected benchmark for both legacy and recharge paths before
moving to large decks. Investigate any regression against the fixed GW0
control immediately. Keep paired archived-footer tests diagnostic only.

## GW7

### Integrate the producer and prove rollback

**Passed in isolation.** The [prepared-project replay](gw7/README.md)
used the merged GW3 reader, installed wepppyo3 and a private pair with
verified [sidecars](../../../tools/release_sidecars.py). All eight hills
regenerated from the first day. Clean and migrated projects matched.
A mixed final hill and an incompatible gauge report each stopped
publication. Changing only the regional initial storage reused all eight
passes. Rollback and a fresh legacy run recovered all 82 original files.

The [evidence](gw7/evidence.json) records hashes and totals. Use the
[manual replay](gw7/replay.sh) for the staged path. The production
writer, approved pair, public job flow and deployment remain unchanged.

## GW8

### Qualify science, transfer and execution cost

[Interactive comparison](qualification.html) · [Methods and replay](gw8/methods.md) · [Evidence and decision](gw8/README.md)

The Rule pilot improves daily flow and the summer low week. Advancing guaranteed spill to the next hour leaves the event count unchanged. The original channel sediment settings still miss all 15 observed events of at least 100 t. The full histories and all 96 timed watershed calls are complete. See the [paired results](gw8/README.md#paired-watershed-results) and [speed decision](gw8/README.md#speed-decision). The requirements below record the original plan.

### Deferred decisions

- Keep the [valley experiment](valley/README.md) and fitted settling response out of this release. Before promoting parameters, test discharge-conditioned loads and constrain spring locations independently.
- When more Tahoe records are available, evaluate [channel storage and flushing](../20261228_sediment/tahoe/README.md) with consistent monitoring periods, event distributions and supply at comparable flows.
- Keep the [D7 deferrals](../20261227_subsurface_hydrology/package.md#current-handoff) separate. Record any future explanation of the small [duration effect](gw8/results/overlap.csv). Public binaries, deployment and historical migrations require separate decisions.

### Original qualification plan

Run the full GW0 histories. Separate storage ownership, routing location,
daily timing and channel footer effects in matched comparisons. Evaluate
local fractions 0, 0.5 and 1 at fixed turnover and capacity. Count deep
seepage once as deep storage, with no flow back to the gauge. Use independently supported bounds for parameter perturbations.
Freeze groundwater assumptions from water evidence before assessing sediment.
Preserve each basin's existing R3 settings.

Report annual and seasonal balance, observed recession, seven-day minima,
flood timing and peaks, reach gains and losses, spill, recycling and final
stocks. Include storm and intervening loads, peak dates, bed inventories
and source attribution. Distinguish measured suspended load from total
modeled export. Cedar supplies a water check. Require independent sediment
evidence before claiming transfer to another basin.

Apply the [runtime protocol](../../requirements/groundwater.md#watershed-runtime-budget)
on the connected 1,000-hill deck, Blackwood D10 and Rule, and Cedar Map.
Measure legacy and recharge paths separately against the same frozen
control. Use five alternating pairs per comparison after warm-up, including
validation and mandatory publication. **Target +2% wall time. A median
above +5% on any deck or either path blocks adoption.** Report every pair,
CPU, peak RSS, pass sizes and output identity or conservation evidence.
Keep manual full histories and timings out of routine CI.

Publish a reproducible comparison, interactive report and decision record.
At each checkpoint update the package, index and board with the revision,
commands, measured results, outstanding limitations and next action.
Follow [release test governance](../../release-test-governance.md) for
small deterministic regressions and run the locked workspace tests for
production changes.

**Stop for operator review.** Decide whether the simplest verified model
warrants adoption. Keep defaults, publication, deployment, additional
calibration, pollutant transport and unrelated hydrology changes separate.
