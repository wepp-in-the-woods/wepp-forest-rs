# MR-09 · Sediment continuity across midnight

**Hourly timed rain verified · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Handoff** — Preserve [the interval budgets](intervals.csv) and dry-hour
checks for [MR-03](../20261216_mr03_mr04_irrigation/package.md). [MR-19](../20261216_mr19_event_state/package.md#acceptance-review)
now includes the verified dry furrow tail. Keep the verified MR-05–06 inlet and
[MR-10–12 routed checks](../20261216_mr10_mr12_channel/package.md#verified-channel-routing) together. Native Forest changes
remain deferred.

[MR-14](../20261216_mr14_reporting/package.md#verified-reports) extends
physical Parquet accounting to days with only internal transfers. Paired
HBP slots without surface runoff omit both mineral fields.

## Verified hourly transport

[Rust 96ec80c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/96ec80ce4e994ca575df225734bbfc5768f0400c)
against the saved release at `9662e481bfc7fadb0c5ffa53e74d57c9ad645009`.
Parent `32d3a432ef52173e2f783f91e267279ba3404268` differs from that
baseline only in documentation and probes. The pinned probe reproduced
[the failure](#reproduce-the-first-failure). The new connected assertion
first failed on the missing receiver calculation. Scope is continuous
hourly snow-free timed rain and its recession, including dry dates.

### Physical and numerical decisions

- [The water solver](../../../src/continuous/hourly.rs) supplies its accepted
  history of rain rate, local spill, mobile water and discharge on 32 strips.
  [Transport](../../../src/continuous/erosion/timed.rs) uses those steps
  even with IRS off. A strip receives its neighbor's outflow at step close.
  Direct transfers enter the receiving OFE at the next step opening.
  Saturation return arises at the toe at hour close. It carries no detached
  material from the donor and first contacts erodible soil on the receiver.
  Each acceptance must match water in time and m³. The receiver owns a
  midnight crossing until second zero, with its slope, duration and load.
  No hourly concentration assumption enters this transfer.
- [EventState](../../../src/continuous/precipitation.rs) holds mobile and
  incoming kg by generating OFE, simulation day and class. Internal
  transfers use absolute kg. Divide by the local field width for kg/m.
  Rill and upper widths stay in PlaneState through reporting. SHEART
  updates the upper width at acceptance using discharge per receiving
  rill and donor end slope. Update the hourly Gilley width at hour close
  so an earlier strip cannot see a later discharge. Preserve tillage resets.
- The transient balance extends the pinned routines below. Steady spatial
  ROUTE cannot represent changing suspension. For each strip evaluate
  SHEARS at its local slope and actual discharge, and YALIN capacity
  without a minimum transport floor. Use the receiver's class properties
  for settling and terminal ENRICH. PARAM interrill supply uses adjusted
  Ki, local rain rate, local spill and the delivery ratio. Either zero
  input gives zero supply. With wetted area A, step Δt, suspended kg G
  including splash and capacity C = capacity rate × mobile volume / flow,
  positive excess shear detaches
  `(C − G) × (1 − exp(−Kr × (τ − τc) × A × Δt / C))` for G < C.
  This integrates load inhibition at fixed step hydraulics. Frozen soil
  disables Kr. Zero flow cannot export sediment.
- Above capacity, settle the surplus over each class's YALIN share by
  `1 − exp(−β × fall speed × A × Δt / mobile volume)` with PARAM β of
  0.5 in rain and 1 otherwise. Reinfiltration removes water alone. All
  stranded mass deposits locally. Advect the mixed fraction of remaining
  mass given by outgoing / available mobile volume. Record gross detachment
  and deposition separately. Deposits join soil as in hillslope SLOSS.
  Cumulative bed credits persist and there is no separate remobilization
  term for this hillslope model. These transient choices have balance and
  limiting-case checks. Field validation of predicted yields remains open.
- [Attached chemistry](../../../src/continuous/wq/transport.rs) retains a
  concentration per generating OFE, day and species until the last suspended
  or pending load clears. The daily model uses that concentration across
  the source's classes. Count receiving deposits once and include suspended
  stocks in the budget. The focused test covers nutrient and pesticide
  pools. See the [MR-13 balances](../20261216_mr13_operations/package.md#verified-arrivals)
  for dissolved transport, attached arrivals and the full management histories.

### Independent checks

The [routine tests](../../../src/continuous/erosion/timed/tests.rs) use the
prescribed 0.4 m³ and five masses below. The link distinguishes −1, 0
and +1 s at midnight. All 0.40 kg stays pending at zero until accepted
once, equivalent to 0.04 and 0.10 kg/m. Full infiltration deposits all
five masses in strip one. Partial infiltration splits them between export
and bed. No waterless outlet exports mass. The second mixture reverses the
first during a shower. Read-only snapshots and the uninterrupted steps
agree exactly on class budgets, upper width, stocks, gross cells and
completion. With 0 or 0.4 kg against 1 kg capacity, the representable
shears immediately below and at critical give zero, the successor gives
the analytical small-excess response, and full or excess loading stops
detachment.

[The matched-input probe](check-transport.sh) compiles archived unmodified
Forest routines at `b96bfced25b7388e930100693f5549df93375a99` in scratch.
For 0.002 m³/s per rill, slope 0.1, bare surface, 0.15 m initial width,
1 m spacing and the five specified particle inputs, native REAL / Rust
binary64 give width 0.171905801 / 0.171905801 m, shear 21.4429588 /
21.4429634 Pa and capacity 3.01923060 / 3.01923165 kg/(m s).
Maximum absolute class share difference is below 4.5 × 10⁻⁸. The test
allows the shear iteration tolerance plus 32 REAL roundings per class.
The openWEPP intake and Forest references below establish the common
operands. Neither provides an uninterrupted reference for transient storage.

### Connected histories

Use the [two configurations below](#reproduce-the-first-failure) with
[the executable tests](../../../tests/timed_rain.rs). The same initial
7.2 mm and 2 mm pulses give 89.2 mm per OFE over 2020–21. See [MR-08
entering stocks, water and first spill](../20261216_mr08_recession/package.md#connected-replays).
The surfaces start empty on February 28. Only `sed_leave_kg_m` changes
in either daily CSV. Compare by OFE, calendar year and Julian day. Depths
use round-trip REAL printing and sediment binary64. Pairs are prior / revised.
The first mass difference is hour 24 on day 59 for both short-storm OFEs
and hour 1 on day 60 for the long-storm receiver. Its intake first differs
in hour 24 on day 59.

| Storm and OFE | Day 59 kg/m | Day 60 kg/m | Largest absolute daily change (day), kg/m | Full history kg/m |
| --- | ---: | ---: | ---: | ---: |
| 30 min, 1 | 0.492931 / 0.989238 | 0 / 0.283754 | 0.496307 (59) | 0.492931 / 1.272992 |
| 30 min, 2 | 0.710464 / 1.489386 | 0 / 0.635458 | 0.778922 (59) | 0.710464 / 2.124845 |
| 60 min, 1 | 0 / 0 | 0 / 0 | 0 | 0 / 0 |
| 60 min, 2 | 0 / 0 | 0 / 0.320154 | 0.320154 (60) | 0 / 0.320154 |

[Interval evidence](intervals.csv) gives binary64 kg per OFE and class in
PRTCMP order below. Closing transit belongs to the receiver. The inactive
60-minute donor has a zero row per class on the dry date. The revised
hourly totals are as follows.

| Minutes, day/hour, OFE | Accepted m³ | Opening kg | Accepted kg | Interrill kg | Rill kg | Deposited kg | Exported kg | Closing mobile kg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30, 59/24, 1 | 0 | 0 | 0 | 13.837821 | 0.048657 | 0.067417 | 9.892383 | 3.926677 |
| 30, 59/24, 2 | 1.938674 | 0 | 9.771397 | 6.918910 | 2.361937 | 0.023227 | 14.893862 | 4.135156 |
| 30, 60/1, 1 | 0 | 3.926677 | 0 | 0 | 0.003707 | 1.092847 | 2.837537 | 0 |
| 30, 60/1, 2 | 0.462669 | 4.135156 | 2.958523 | 0 | 0.313179 | 1.052273 | 6.354584 | 0 |
| 60, 59/24, both individually | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 60, 60/1, 2 | 2.356771 | 0 | 0 | 0 | 3.253044 | 0.051507 | 3.201537 | 0 |

At 85,478.969 s the short-storm receiver starts taking direct runoff.
The final 0.0234361 m³ carries 0.120985976 kg into the next morning,
where it joins 2.837537 kg of new departures. Dry maximum shear is
4.158339 and 6.214364 Pa, with maximum capacities 0.497463 and
0.988359 kg/s. The long storm delivers clean return at second zero.
Receiver shear reaches 27.138755 Pa and capacity 11.823155 kg/s.
All exceed adjusted 3.892 Pa where detachment occurs. The 15 cm widths
survive midnight. A separate [250 mm stress test](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/143ac0dd4907dc310ce60d38732b8da8f669731a) on the 30-minute geometry
grows OFE 2 to 0.15012187 m and its upper width to 0.186517372 m.
Both reopen unchanged and persist through the second dry hour.

Moving the storms one hour earlier puts both hours on day 59. For 30 min
the two OFEs export 0.492931 / 1.162393 and 0.710464 / 1.887560 kg/m.
For 60 min the donor stays at zero and the receiver gives 0 / 0.228908
kg/m. The changes within the day arise from local spill, instantaneous
shear, storage and settling in place of a steady hourly load. Moving
the input also changes its relation to the daily soil update. For
example K and suction on OFE 1 change from 11.719567 µm/s and 77.53443 mm
to 6.8026443 µm/s and 1.4709131 mm on day 60 of the short case. Use
fixed inputs and steps for the reporting test.

For each step and class, the production balance allows 16 binary64
roundings per strip and participating source term times mass scale.
The executable tests bound sums by strip and step count, and allow REAL
area conversion and HBP serialization separately. Largest connected
absolute residuals in the saved class rows are 5.33 × 10⁻¹⁵ kg for
mobile mass, 2.23 × 10⁻¹⁶ kg for links and 1.12 × 10⁻¹⁶ kg for the bed.
Both links and mobile stocks clear. Further controls cover 10 and 4 m
widths, day 366 to January 1 and a terminal in-transit report.

### Output compatibility

Daily CSV and element export, EBE gross cell integrals, pass Parquet
gross totals and class concentrations, and admitted paired hourly HBP
exports reconcile in both connected histories. The [paired 2.1 reader](../../../src/pass_store.rs)
requires daily detachment minus deposition to equal hourly export summed
over the day. It rejected physical gross values on Grand Lake day 59
because 2,639.568434 kg remained suspended. Preserve the reader check
and format. On the paired binary path only, verify physical detachment
plus opening mobile and transit minus closing mobile and transit against
deposition plus measured outlet export. Encode the latter sum as recognized
detachment, with physical deposition unchanged. This dates detachment to
final deposition or export in HBP, which can shift daily and annual
totals and excludes unfinished material. Use Parquet for physical gross
detachment. HBP scales gross kg and m³ to 10⁻⁹. The pass retains only a
daily class mixture and hourly total kg. Existing admission limits still apply.

### Grand Lake

[MR-19 replay](../20261216_mr19_event_state/replay.py), [same deck and
forcing as MR-08](../20261216_mr08_recession/package.md#grand-lake).
Only the sediment column changes on the hillslope. Year 1 OFE 1 first
differs on day 59 hour 24, 0.033304 / 1.120175 kg/m, the largest daily
change of 1.086871 kg/m. Annual totals are 35.459863 / 36.664401 kg/m.
The maximum saved class residual is 6.37 × 10⁻¹² kg. Runoff remains
33.5502117 mm and admitted volume 3,109.781189 m³.

| Quantity | Day 59 | Day 60 | Year |
| --- | ---: | ---: | ---: |
| HBP kg | 12.402327 / 417.153080 | 13192.850673 / 13236.669758 | 13205.253000 / 13653.822838 |
| Reach outlet kg | 6.271804 / 101.402450 | 4682.638391 / 4820.473372 | 4688.910196 / 4921.875822 |
| Channel water residual m³, unchanged | 9.862556 | −30.331581 | −20.716832 |

Largest daily HBP and outlet changes occur on days 59 and 60 respectively.
The routed event still first exports sediment at element 2 at 23:20
on day 59, 1.189710 / 19.378601 kg before a 23:30 storm, against zero
expected. The previous router on the revised pass reproduces every step,
bed and budget row. MR-10–12 must resolve within-hour timing, class
reconstruction and the existing water residual separately.

### Verification

Run the commands below plus the following from the repository root.

```sh
bash docs/work-packages/20261216_mr09_sediment/check-transport.sh /workdir/wepp-forest
cargo test --locked --lib mr09_ -- --nocapture
```

Formatting, six MR-08 and five MR-09 routine checks, nine timed rain and
five breakpoint tests passed. The locked workspace passed 493 tests with
three ignored. Rebuilt the locked release. Both Grand Lake rain encodings
matched byte for byte across 365 daily, boundary and budget records,
52,560 outlet intervals and 3,650 bed records. The five ordinary histories
matched in four CSV views and HBP across 25,567 OFE-days. Both connected
histories and Grand Lake in daily mode also matched byte for byte.
Maximum daily and period differences on these controls were zero.

To reproduce the interval file, use `deck` and the durations in
`mr09_classes_across_leap_day_and_outputs` and the events deck in
`replay.py`. Run each release from initialization with `run FILE --trace 1 59`
and again with `--trace 1 60`. Join daily stdout by OFE and calendar date.
Expand the named vectors on stderr's `sediment` lines for each class,
adding the receiver's `transit_kg` and cumulative `bed_kg` from the
corresponding event report. Repeat with daily balance for the controls.

## Reproduce the first failure

Run the [probe](probe.sh) from the repository root. It exports Rust
[9662e48](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9662e481bfc7fadb0c5ffa53e74d57c9ad645009)
to scratch and adds trace output to the existing connected test. The
original water assertions pass while the erosion timing mismatch is
visible. The historical probe stays pinned. The corrected assertions run
in the production test suite.

```sh
bash docs/work-packages/20261216_mr09_sediment/probe.sh
```

The [McKenzie Bridge runs](../20261216_mr08_recession/package.md#connected-replays)
use the complete 2020–21 history, two OFEs 20 and 10 m long, both 10 m
wide, hourly balance, soil 7777, KSFLAG 1, management 98.4 and no sidecars.
Both receive 80 mm ending at midnight on February 28, 2020. February 29
is dry. Only hour 24 and the next hour have outlet flow on these dates.

| Storm | Day / hour | OFE 2 accepted (m³) | Upstream volume used by erosion (m³) | OFE 2 outlet (mm) | OFE 2 sediment out (kg) |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 min | 59 / 24 | 0 | 2.3567713 | 11.783857 | 0 |
| 60 min | 60 / 1 | 2.3567715 | Skipped | 22.892792 | 0 |
| 30 min | 59 / 24 | 1.9386736 | 1.9621099 | 25.976698 | 7.104645 |
| 30 min | 60 / 1 | 0.4626694 | Skipped | 9.421401 | 0 |

Accepted volume uses the printed REAL runon depth times 100 m². The
erosion trace integrates entering m²/s over 3,600 s and 10 m width.
Sediment uses binary64 kg/m times field width. Values above are rounded.

- **60 minutes.** All donor water is saturation return timestamped at
  midnight. The receiver has its own return in hour 24. The entire
  upstream 2.3567714 m³ remains in transit. The donor exported zero
  sediment, so this case establishes premature hydraulic input.
- **30 minutes.** The link still holds 0.0234361 m³ at midnight, yet the
  erosion chain passes all 4.929312 kg to OFE 2 in hour 24. The donor
  exports 0.210642, 2.846133, 1.366574, 0.296373 and 0.209590 kg in
  [class order](../../../third_party/openwepp/erosion/erosion_operands.rs)
  (clay, silt, small aggregates, large aggregates, sand). The probe
  cannot resolve how much mass belongs to the last crossing. Determine
  that from the transport history. Do not infer constant concentration
  from the hourly totals.
- **Dry hour.** Both runs report `routed=true` and `irs=false`. Neither
  invokes hourly erosion. Zero reported sediment leaves the physical
  yield unresolved. Evaluate transport capacity, shear and available
  supply before deciding whether additional detachment occurs.

## Original implementation and acceptance criteria

1. Trace [the driver](../../../src/continuous/mod.rs) from `irs_active`
   through `HourlyChain::route`. Water routing already handles dry dates.
   On the hourly timed path let accepted inflow, local flow and unfinished
   sediment work drive the erosion calculation independently of the weather
   gate. Preserve interception, management, tillage resets and the ordinary
   untimed and daily paths.
2. Use the [MR-08 crossings](../../../src/continuous/wave.rs) and
   [receiving clock](../../../src/continuous/hourly.rs). Direct water
   crosses at substep close and return water at hour close. Admit mass
   once with its water. Resolve each source before aggregating to an hour.
   Document any approximation in distributing an hourly load. Do not copy
   all 24 donor slots across midnight or delay the whole last hour.
3. Give each unfinished quantity one persistent owner under
   [EventState](../../../src/continuous/precipitation.rs). Track mobile
   and in-transit kg by source, class and arrival time, plus the donor
   composition and hydraulic information needed at acceptance. Preserve
   rill width and top width through reports. Convert kg/m to kg at donor
   width and back at receiver width. Keep deposited mass separate.
4. In [erosion](../../../src/continuous/erosion.rs) distinguish interrill
   supply from flow-driven rill detachment. With no local rainfall excess,
   require zero rainfall-driven supply. Check local shear below, at and
   above adjusted critical shear, with and without incoming load. Follow
   deposition through partial and complete reinfiltration. Water entering
   soil cannot silently remove mineral sediment. Require zero export
   without carrier water.
5. For each interval, OFE and class, reconcile opening mobile mass +
   accepted arrivals + detachment + remobilization with deposition +
   export + closing mobile mass. Balance bed changes separately. On each
   link, opening transit + departures = acceptances + closing transit.
   Keep gross detachment and deposition distinct. Bound roundoff from
   numerical operations, mass scale, width conversions and output precision.

### Independent receiving test

Use the [MR-08 0.4 m³ transfer](../20261216_mr08_recession/package.md#recession-results)
with a prescribed, distinguishable five-class load of [0.02, 0.04, 0.06,
0.08, 0.20] kg. This synthetic input tests transport bookkeeping. At a
midnight crossing, all 0.40 kg is pending and none has arrived on D.
The receiver accepts the vector once on D+1. With 10 m and 4 m widths,
the same mass is 0.04 and 0.10 kg/m respectively. Repeat one second
before and after midnight. Check a second pulse with a different mixture,
zero incoming mass, full infiltration, a dry bed and a simultaneous shower.

Run identical forcing and steps with and without a report. Compare state
exactly before and after the read, then the first receiving interval,
all subsequent fluxes, widths, deposits and event completion. Include
year end, day 366 and a final report with mass in transit. Preserve any
outstanding water and sediment separately from unfallen rain. Reconcile
the daily CSV, gross cell balances, Parquet and admitted pass totals.
Keep attached loads with their source when enabled.

## Source references and replay commands

Consult pinned [openWEPP hourly intake](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/direct_runtime/erosion.rs#L748-L802),
Forest [PARAM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/param.for#L526-L557),
[ROUTE](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/route.for)
and [ENRICH](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/enrich.for).
Compare matched hydraulic and sediment inputs where routines overlap.
Use the independent arrival and mass checks for cross-date behavior.
Native Forest changes remain deferred.

Save the 9662e48 release executable as an absolute path in `before`.
Run the new focused regressions and the following checks from the root.

```sh
cargo fmt --all -- --check
cargo test --locked --lib mr08_
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

The baseline passed 486 workspace tests with three ignored. Grand Lake's
two rain representations matched through 52,560 outlet intervals. Annual
runoff was 33.5502117 mm and HBP sediment was 13,205.253 kg. Preserve
[MR-08 balances](../20261216_mr08_recession/package.md#connected-replays)
and compare the five ordinary histories over 25,567 OFE-days. For both
storms record revisions, configuration, first differing interval by OFE,
class budgets, units, precision, daily maxima and full-period totals.
Explain any change to water or an existing within-day result.

Keep pass admission under MR-05–06 and downstream class timing, early
channel sediment and the [water residual](../20261216_mr08_recession/package.md#grand-lake)
under MR-10–12. Update the requirements, board and linked packages. Review
[MR-19 acceptance](../../requirements/midnight-rollover.md#acceptance-test-for-mr-19)
explicitly, including the dry-day furrow tail. Leave any unmet criteria open.
