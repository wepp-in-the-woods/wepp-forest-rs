# MR-08 · Surface recession and runon across midnight

**Hourly timed rain verified · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [MR-19](../20261216_mr19_event_state/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation)

**Handoff** — [MR-09](../20261216_mr09_sediment/package.md#connected-histories)
now processes both dry-hour outlets, preserving the water results below.
Keep the analytical controls for MR-03. [MR-19](../20261216_mr19_event_state/package.md#acceptance-review)
remains open for the furrow tail. The measurements below describe the
MR-08 revision. Track thresholds under MR-05–06 and channel timing and
residuals under MR-10–12. Native Forest changes remain deferred.

## Verified hourly routing

Rust [9ddb0ed](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9ddb0edcf615fb7aedc8708e6d40b0feac5e4bc1)
against parent `c960ba7cecd40c527442203010ca9ab2ac65808e`, Linux x86-64,
Rust 1.92.0. The parent and pinned 9eac80c trees
differ only in documentation. The saved release uses the parent tree. The historical probe below reproduced
the failure. The new hourly assertion first failed with 1.333333319 mm
exported in the last minute against 0.058423739 mm expected.

### Water ownership and timing

- [Each OFE](../../../src/continuous/precipitation.rs) keeps 32 equal
  strips with individual Green-Ampt fronts, retained depths and mobile
  depths. A dry interval with no surface water or incoming flow retires
  the local front. Dry weather alone cannot stop the solve. The final
  report includes mean depths and outstanding direct and return transfers.
  The soil column already owns all admitted water. The front adds no stock.
- [The wave](../../../src/continuous/wave.rs) uses local RDAT α and the
  Forest contract below. Following the celerity constraint in openWEPP
  `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`, limit each step to
  Δx / (1.5 α √h_max), bounding depth with remaining rain and any
  displaced retention. Integrate α h^(3/2) over the linear source
  update and limit outflow to remaining mobile water. Each receiving
  strip takes its neighbor's outflow at step close. This upwind method
  has numerical diffusion. The refinement checks below quantify it.
  Adjacent faces share a location, so the link adds no travel length.
- [The hourly solver](../../../src/continuous/hourly.rs) splits the minute
  at forcing changes and arrivals. At each step opening mobile + spill +
  accepted runon equals direct departure + mobile entry to soil + capture
  in depressions + closing mobile. Capture can later enter the soil.
  Rain, retention and mobile water share one entry limit per strip
  from conductivity, suction, remaining pore space and minimum percolation.
  The [driver](../../../src/continuous/mod.rs) uses actual entry for FIN.
  On this path it bypasses ROCHEK's event potential and
  `Partition::connected`'s daily redistribution. The receiving length,
  width and soil govern reinfiltration. No upstream length is solved twice.
- WATBAL_HOURLY adds local saturation overflow at the outlet after the
  hourly soil update. Assign it to the closing hour and timestamp it at
  hour end for the next plane. This is the available time resolution for
  return flow. Only lateral water enters the downstream column directly.
  The legacy negative FIN debit is inactive. Departure depth times producer
  area gives m³. Opening transit + departures equals accepted volume +
  closing transit. A crossing at 86,400 s waits on the receiver until
  second zero. Convert to depth using the receiver's first strip area.
  Transit is outside both OFE storage changes.
- Scope is hourly, snow-free timed rain and subsequent drainage. Ordinary
  untimed runs and daily balance retain their previous solves. Mixed
  winter and irrigation timing remain under MR-02–04. A furrow or
  melt-with-natural-input date bypasses this solve and cannot advance a
  prior timed tail. Lane D and the separate contour control remain open.

### Recession results

The last wet minute, midnight mobile depth and first dry minute match
[the analytical control](#last-wet-minute) at 16, 32 and 64 strips to
the nine decimals shown. The test bounds binary64 error by 24 operations
per strip times machine epsilon times H. The impermeable tail remains
positive after the first dry day. No depth or elapsed-time cutoff clears it.

The [report tests](../../../src/continuous/precipitation.rs) compare each
step and state exactly through drainage with and without a report. The
[hourly tests](../../../src/continuous/hourly.rs) move rain cessation and
runon across midnight by ±1 s, including a second shower during recession.
Direct and return crossings at midnight leave 0.2 m³ pending on the dry
receiver. Every discharge volume matches the uninterrupted schedule.
Times agree within two binary64 roundings of the elapsed seconds and
entry within two REAL roundings for split soil bins. A 0.4 m³ transfer
from 200 to 40 m² tests zero, partial and complete reinfiltration at
K = 0, 10⁻⁶ and 1 m/s. A late arrival leaves earlier hours empty.

At 10 mm suction the old prefix estimate credited the largest loss so
far, 0.177216 mm, even before the end of rain. QINF's terminal estimate
can decrease as excess and end capacity change. Treating each prefix
as a completed event made the earlier credit irreversible. Now the
[MR-07 control](#recession-infiltration) gives these cumulative depths in mm.

| Elapsed min | Soil entry | Excess | Mobile | Discharged | Of entry, from recession |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 30 | 7.230549 | 32.769451 | 0.444381 | 32.325070 | 0 |
| 31 | 7.372723 | 33.960610 | 0.444779 | 33.515831 | 0 |
| 60 | 11.017050 | 68.982950 | 0.451461 | 68.531489 | 0 |
| 61 | 11.102916 | 68.982950 | 0.006823 | 68.890262 | 0.085866 |
| 62 | 11.108026 | 68.982950 | 0 | 68.891974 | 0.090976 |

The Green-Ampt integral independently checks wet entry. Entry + mobile +
departure closes to input at every minute. Final discharge at 16/32/64
strips is 68.888115 / 68.891974 / 68.894001 mm. The 32-strip difference
from unmodified native GRNA/QINF is −0.004193 mm. Refinement changes it
by a comparable amount. Native QINF assumes mean excess and a constant
terminal loss rate. Here both the excess history and dry front evolve.
The variable case alone cannot separate those effects from discretization.

To isolate geometry, supply uniform excess H = 0.08/60 m over 60 s at
α = 1, then drain for H/f seconds with constant f = 10⁻⁶ m/s, zero
suction and no depressions. The Rust analytical reference matches the
pinned native REAL call `qinf(1.5,1.,L,0.,60.,1.e-6,H)` in scratch.
Absolute errors fall under refinement on both branches. Grid size sets
resolution only. No discharge or infiltration coefficient was fitted.

| L (m) | QINF (mm) | Error 16 (mm) | 32 | 64 | 128 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1.27506838 | 0.007046 | 0.003842 | 0.002000 | 0.001031 |
| 20 | 0.90403372 | 0.029673 | 0.015950 | 0.008438 | 0.004300 |
| 80 | 0.33918218 | 0.000954 | 0.000460 | 0.000307 | 0.000111 |

## Connected replays

Use the [two histories below](#connected-controls) and the [executable
tests](../../../tests/timed_rain.rs). Each plane receives 89.2 mm.
The [daily comparison](daily.csv) covers both histories and Grand Lake
from initialization. Match by OFE and year–Julian day. Blank dates denote
zero change. Values are round-trip REAL depths in mm and binary64 sediment
in kg/m. Sum printed daily fluxes, take final stocks and maximum peaks.
The file gives both values at each largest daily difference and both
period statistics. Here and below pairs are parent / revised.

At the start of February 28 both planes have empty surfaces, 0.4740742 mm
interception, K = 0.000011719567 m/s and suction 0.07753443 m.
For 30 minutes the first printed entry difference is on OFE 2 at
84,720 s, 4.859265 / 4.8592654 mm. OFE 1 agrees at printed precision
through initial spill. At 85,500 s the first spilling minute produces
0.004188 / 0.001973 mm direct on OFE 1 and 0.002792 / 0.003887 mm on
OFE 2 in scratch traces of the solver before any legacy connected
allocation. The first upstream crossing is at 85,478.969 s. Local
rain already produces flow on OFE 2 at 85,475.444 s. With 60 minutes
both planes first differ at 82,860 s in entry, 0.8592651 / 0.85926516 mm.
No direct flow occurs that night. The donor return is unchanged. Its
first difference is ownership at midnight, with the receiver's hour 24
runon changing from 23.567715 to zero mm. The small pre-spill changes
reflect strip arithmetic and local parameters.

| Storm | Day | Revised donor out (m³) | Accepted (m³) | Closing transit (m³) | OFE 2 outlet (m³) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30 min | 59 | 1.9621098 | 1.9386737 | 0.0234361 | 2.5976698 |
| 30 min | 60 | 0.4392333 | 0.4626694 | 0 | 0.9421401 |
| 60 min | 59 | 2.3567714 | 0 | 2.3567714 | 1.1783857 |
| 60 min | 60 | 0 | 2.3567714 | 0 | 2.2892792 |

On the short storm, both depressions hold 1.080000 mm at midnight.
Mobile depths are 3.878191 and 7.098780 mm. First dry minute direct
flow changes from zero to 0.897222 and 2.752945 mm respectively. The
first hour captures 1.682025 and 3.183920 mm of mobile water into
depressions. Soil entry totals 2.762025 and 4.263920 mm. OFE 2 direct
flow is 8.541554 mm plus 0.879847 mm return. After the longer storm OFE 2
exports 12.128432 mm in the first dry minute. Its 23.567714 mm of incoming
water supplies 20.837270 mm direct and 2.730444 mm entry, including
2.657672 mm via depressions. Local saturation returns 2.055522 mm.

On days 59–60 the hourly outlet bins for erosion carry water only
in hour 24 and then hour 1. OFE 2 wet-hour outlet in the daily CSV changes from 33.390568 to
25.976698 mm and from 34.860573 to 11.783857 mm respectively. Dry
outlet changes from 0.755064 to 9.421401 mm and zero to 22.892792 mm.
The dry weather gate skips erosion despite these flows. Both mobile
and retained depths and the link drain to zero. For each OFE and date,
opening soil and surface + rain + surface and lateral runon balances
closing soil and surface + outlet + lateral + ET + deep loss. The largest
absolute mismatch is 0.000033 mm or less, within the bound from 24 REAL
updates per layer plus printed terms. Link tests allow eight REAL
roundings for area and depth conversion. Separate tests narrow the
receiver to 4 m, cross day 366 and stop with a final crossing outstanding.

## Grand Lake

Use [MR-19's replay](../20261216_mr19_event_state/replay.py) with the
original P1 geometry, PMET, soil 9003, KSFLAG 0, management 98.4,
hourly balance and dry channel weather. Year 1 receives 89.2 mm. Day 59
opens without surface water. Interception is 2.0034935 mm, K is
0.0000055555556 m/s and suction is 0.017188242 m. At 84,960 s cumulative
spill is 0.004479745 / 0.004479766 mm. The first minute of discharge
gives 0.000000223 / 0.000001096 mm. To reproduce minute comparisons,
difference cumulative runoff at each minute end in scratch copies of
`Timed::solve` before hourly aggregation, tracing year 1 days 59 and 60
from initialization.

At midnight, 40 mm of forcing remains pending. The revised plane holds
10.279448 mm mobile and discharges 3.935926 mm in hour 24 against
8.186259 mm before. Day 60 hour 1 delivers 29.614287 mm to the erosion
chain against 26.465609 mm. Recession entry is 6.445604 mm and the
surface empties. The largest daily runoff change is −4.2503323 mm on
day 59. Year runoff changes from 34.651869 to 33.5502117 mm.

| Routed quantity | Day 59 | Day 60 | Year |
| --- | ---: | ---: | ---: |
| HBP surface (m³) | 758.787354 / 364.822449 | 2453.106934 / 2744.958740 | 3211.894287 / 3109.781189 |
| HBP sediment (kg) | 2113.626932 / 12.402327 | 11674.161317 / 13192.850673 | 13787.788249 / 13205.253000 |
| Outlet sediment (kg) | 523.957496 / 6.271804 | 4116.891598 / 4682.638391 | 4640.849094 / 4688.910196 |
| Channel residual (m³) | +42.692902 / +9.862556 | −63.162094 / −30.331581 | −20.717072 / −20.716832 |

HBP surface prints nine decimals. The table rounds to six. The largest
daily changes in HBP water and mass occur on day 59, outlet mass and
residual on day 60. Element 2 still exports sediment at 23:20, before
the 23:30 start, 97.967598 / 1.189710 kg against zero expected. The
two builds give byte-identical step, bed and budget outputs from the
same revised pass. MR-10–12 still need to explain timing and closure.

## Verification results

Run the [commands below](#verification-and-handoff) from the repository
root with the saved parent binary. Also run the following.

```sh
cargo fmt --all -- --check
cargo test --locked --lib mr08_ -- --nocapture --test-threads=1
cargo test --locked --test timed_rain --test breakpoint -- --nocapture
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$before"
```

Formatting, the six MR-08 routine checks, two midnight ponding checks,
12 executable checks and locked workspace passed (486 passed, three
ignored). The unmodified Forest probe used
`b96bfced25b7388e930100693f5549df93375a99`. Both Grand Lake rain
representations matched across 365 daily, boundary and budget records,
52,560 intervals and 3,650 bed rows. For the [daily comparison](daily.csv),
run the same generated hillslope files through each release with
`run FILE` and retain stdout. Repeat with daily balance. Grand Lake
and both connected daily-mode histories matched byte for byte.

All five [ordinary histories](../20261216_midnight_rollover/package.md#first-increment--mr-19)
matched across four CSV views and HBP for 25,567 OFE-days. Daily maxima
and total differences were zero at printed precision. The additional
[agricultural check](../20261216_mr07_ponding/package.md#verification)
with converted TOMLs passed 25 cases and 83 harvest operations, both
views identical. The pre-existing untimed hourly contour discrepancy
remains separate.

## Historical baseline and acceptance procedure

The observations below describe the pinned solver before MR-08.

## Last wet minute

Run the [probe](probe.sh) from the repository root. It exports Rust
[9eac80c](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/9eac80c3409841bf3df7df490dc53419686615f8)
to scratch, calls the production hourly solver and replays two connected
histories. A successful probe means the observations ran. Keep it pinned
when adding the corrected regressions to the working tree.

```sh
bash docs/work-packages/20261216_mr08_recession/probe.sh
```

Start with a dry, impermeable, uniform plane of length 20 m, no inflow,
interception or depression storage, and discharge per unit width
`q = α h^(3/2)` with α = 1 m½/s. Apply 80 mm/h for 60 s starting at
23:59. The depth H supplied to the solver is 1.333333319 mm after REAL
conversion. The [hourly solver](../../../src/continuous/hourly.rs) exports
the whole depth in hour 24. The next hour receives zero.

For an independent check, let T = 60 s and use metres. While the upstream
boundary has yet to influence the outlet, depth there increases linearly
to H during rain and stays at H for the first dry minute. The characteristic
travels `α √H (T + 1.5 T)` over both minutes, about 5.48 m, short of the
20 m outlet. Integrate q and divide by length L to obtain equivalent depths.

| Checkpoint | Uniform-plane result | Depth (mm) |
| --- | --- | ---: |
| Export from 23:59 to midnight | α H^(3/2) T / (2.5 L) | 0.058423739 |
| Mobile at midnight | H minus wet export | 1.274909581 |
| Export from midnight to 00:01 | α H^(3/2) T / L | 0.146059346 |

Use unrounded inputs in tests. Compare the first minute separately from
the hourly sum. Check convergence under refinement for a numerical routing
scheme. The analytical case tests elapsed travel and storage independently
of soil entry. It prescribes no fixed lag for a real hillslope.

## Recession infiltration

Reproduce the [MR-07 comparison](../20261216_mr07_ponding/package.md#recession-limit)
with the same unit geometry, 10 mm suction, 10⁻⁶ m/s conductivity and
80 mm over 3,600 s. At 9eac80c, Rust gives 68.982950 mm excess and
68.805734 mm runoff. Native Forest gives 68.982959 and 68.896167 mm.
The 0.090433 mm runoff difference persists without a reporting break.

[Ponding::step](../../../src/event/ponding.rs) bounds each discharge
increment by current excess. It assigns the remainder to soil immediately.
That cumulative soil credit reaches 0.177216 mm before midnight. The
[terminal QINF estimate](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/qinf.for#L74-L96)
implies about 0.0868 mm loss at the end. It gives an event volume without
an arrival schedule. Trace soil entry, discharge and mobile water through
drainage. Explain the remaining difference against the
[uniform-plane contract](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/docs/contracts/hillslope-recession-geometry-contract.md#recession-contract).
Never withdraw previously infiltrated water or tune a cutoff to match it.

## Connected controls

The second probe uses the [McKenzie Bridge test deck](../../../tests/timed_rain.rs)
from initialization through 2020–21, 731 days per OFE. Use soil 7777,
KSFLAG 1, management 98.4, no sidecars, hourly balance and the existing
day 1–2 showers. Both OFEs receive 80 mm ending at midnight on February 28,
2020. February 29 is dry. The width is 10 m and the lengths are 20 and
10 m. Multiply `qofe_mm` and `surface_runon_mm` by their own areas and
divide by 1,000. The reported profile `runoff_mm` uses a different area.

| Duration | Julian day | OFE 1 out (m³) | OFE 2 in (m³) | OFE 2 out (m³) | OFE 1 outlet / return (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 min | 59 | 2.3567714 | 2.3567715 | 3.4860573 | 11.783857 / 11.783857 |
| 60 min | 60 | 0 | 0 | 0 | 0 / 0 |
| 30 min | 59 | 2.2477596 | 2.2477596 | 3.3390568 | 11.238798 / 0 |
| 30 min | 60 | 0.0322320 | 0.0322320 | 0.0755064 | 0.161160 / 0.161160 |

Volumes use printed daily REAL depths, rounded here to seven decimals.
The hourly trace identifies the entire 60-minute donor export as saturation
return. The shorter pulse produces direct flow on day 59. Both OFEs' day 60
exports in that case are entirely return flow at trace precision. A positive
dry-day outlet alone cannot demonstrate that a mobile storm tail survived.

## Implementation and acceptance

1. Give mobile water an explicit owner alongside the [MR-19 state](../../../src/continuous/precipitation.rs).
   Separate retained depression water, moving surface water, soil entry,
   saturation return and transfers in transit. A dry interval that retires
   the MR-07 wetting front may still have a mobile tail. Advance it on dry
   steps and report any remainder at simulation end.
2. For each interval reconcile opening mobile water + new spill + surface
   arrivals + local return with recession infiltration + departures +
   closing mobile water. Reconcile opening transit + departures with
   accepted arrivals + closing transit in m³ per connection. Credit soil
   entry once within available capacity. Check the complete OFE water
   balance separately, including depression and soil storage.
3. Run identical steps with and without reporting. Require exact state
   equality across the read, then compare release times, first receiving
   intervals, fluxes and stocks through drainage. Repeat with rain ending
   one second before, at and after midnight, a new shower during recession,
   a dry date, leap day, year end and a final report with water in transit.
   Derive numerical bounds from discretization, precision and conversion.
4. In the [driver](../../../src/continuous/mod.rs), trace the dry-day solve
   gate, ROCHEK, `Partition::connected`, and WATBAL's upstream return debit.
   Keep Forest's connected-plane reinfiltration. Do not rescale arriving
   water into earlier hours or count it again as local rain or lateral input.
   Test zero, partial and complete reinfiltration, unequal contributing
   areas and unequal widths at the transfer boundary. Document how the
   physical travel time was derived and account for it once. The
   [Lane D comparison](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md)
   remains separate.
5. Preserve the single-OFE ponding, storage and dry recovery tests. Check
   daily and ordinary untimed runs independently. Record changes in hourly
   outlet water delivered to erosion. Keep MR-19 open for MR-09 sediment.
   Track pass thresholds under MR-05–06 and channel residuals under MR-10–12.
   The [hourly contour discrepancy](../20261216_mr07_ponding/package.md#verification)
   predates this work. Keep that control separate. Native Forest work is deferred.

## Verification and handoff

```sh
cargo test --locked --lib midnight_ponding -- --nocapture
PATH=/usr/bin:/bin:$PATH bash docs/work-packages/20261216_mr07_ponding/check-grna.sh /workdir/wepp-forest
cargo test --workspace --locked
cargo build --release --locked
python3 docs/work-packages/20261216_mr19_event_state/replay.py
```

At 9eac80c, both scratch probes ran, the locked suite passed 476 tests
with three ignored, and native GRNA reproduced the terminal comparison.
The two Grand Lake rain representations matched through 365 days and
52,560 outlet intervals. Year 1 runoff was 34.651869 mm. The channel water
residual was −20.717072 m³. See the [prior replay](../20261216_mr07_ponding/package.md#full-histories)
for the early sediment and the baseline daily values.

Before changing code, save the 9eac80c release executable as `before`
with an absolute path. After implementation rerun the checks above, the
new regressions, both connected histories and the [five full-history
controls](../20261216_midnight_rollover/package.md#first-increment--mr-19).

```sh
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$PWD/target/release/wepp-forest-rs"
```

Record revisions, inputs, the first differing interval by OFE and date,
both values, units, precision, largest daily differences and period totals.
Explain departures from Forest with the independent balances and timing
checks. Update the campaign board, requirements and MR-19 handoff.
