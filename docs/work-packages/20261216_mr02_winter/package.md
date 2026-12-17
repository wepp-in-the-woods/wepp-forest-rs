# MR-02 · Winter precipitation across midnight

**Verified for winter arrivals · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#first-corrections) · [State ownership](../../requirements/midnight-rollover.md#persistent-event-state)

**Handoff** — Preserve the [verified controls](#verified-winter-arrivals).
Preserve [MR-05–06 inlet delivery](../20261216_mr05_mr06_pass/package.md#verified-delivery)
and the [MR-12 routed winter checks](../20261216_mr10_mr12_channel/package.md#full-histories-and-limits). Leave native Forest unchanged. Review
[furrow validation](../../backlog/20261216-furrow-sediment-validation.md)
separately. The assignment and parent results below are historical.

## Reproduce the parent

Rust `e387b0249cec75b52715fd63e5f863bf98c1ffeb` on `midnight-rollover`
passed 501 workspace tests with three ignored. From the clean scaffold
at `c20bdf2`, save the release executable in scratch. Run these
commands from the revised checkout.

```sh
pkg=docs/work-packages/20261216_mr02_winter
work=$(mktemp -d)
mkdir "$work/base"
git archive c20bdf2 | tar -x -C "$work/base"
(cd "$work/base" && cargo build --release --locked)
cp "$work/base/target/release/wepp-forest-rs" "$work/before"
bash "$pkg/native.sh" /workdir/wepp-forest
python3 "$pkg/replay.py" "$work/parent" --binary "$work/before"
bash "$pkg/channel-parent.sh"
```

The [replay](replay.py) saves the generated inputs, full daily CSVs,
hourly traces and unmodified McCall history. Six of seven generated
storms disagree with the overlap check. The revised verification also
requires the new trace fields. The [channel probe](channel-parent.sh)
runs the pinned production preparation in a scratch archive. It prints
observations for two days without advancing reach hydraulics.

### Measured reversal

Use [Grand Lake P1](../../../examples/run-files/p1.run.toml), hourly,
one OFE, soil 9003, KSFLAG 0, management 98.4, original slope and PMET,
no groundwater sidecar. Replace weather for the full synthetic year.
Use RST −1 °C, fresh density 100 and settling density 250 kg/m³.
A 2 mm snowfall on day 23 creates the pack control. The bare control
starts dry. Constant −0.5 °C gives rain and −2 °C gives snow. Both keep
the daily mean below the melt gate, isolating phase from melt.

On day 24 the [generator](../../../src/continuous/solar.rs) selects
one-based slot 23. For 3 mm in three hours the interval is 22:00–01:00.
The parent uses slots 21–23. Each intended slot receives 1 mm.
Both production paths give the following results rounded to whole mm.
SWE means snow water equivalent. Changes are relative to the initial pack.

| Weather on days 24 → 25 | Parent liquid by date | Required liquid by date | Parent final SWE change | Required final SWE change |
| --- | --- | --- | ---: | ---: |
| −0.5 → −2 °C | 3, 0 | 2, 0 | 0 | +1 |
| −2 → −0.5 °C | 0, 0 | 0, 1 | +3 | +2 |

At midnight **1 mm is still unfallen** in all four cases. Closing SWE
increases by 0 or 2 mm respectively. In the 2 mm, two-hour control the
parent wets slots 22 and 23. Require 23 and 24 with zero pending water.

The cold 0.16 mm control in one hour adds 0.16 mm SWE. The same depth
over four hours currently adds it all on day 24. Require 0.08 mm on
each date. This is one accepted source. Two independent wet CLIGEN
records cannot establish that a storm crossed midnight. The separate
23:00 timed input was rejected on the parent by the [snow-free weather check](../../../src/continuous/precipitation.rs)
on day 24. The replay reports this capability separately.

## Implementation and acceptance

1. Check pinned [openWEPP](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/hydrology)
   before translating. Compare matched inputs with Forest
   [WINTER](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/winter.for#L226-L235)
   and [STMTIM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/stmtim.for#L43-L74)
   in scratch. Isolate start selection from the backward shift. Preserve
   the generated whole-hour duration convention and full-day control.
   Use exact overlap for supplied clocks. Document support for timed
   inputs and breakpoints. Keep explicit rejection before state advances
   for unsupported combinations. Never silently reinterpret daily totals.
2. Give each OFE and channel one owner for pending depth, source, interval
   and progress. Keep temperature history and snow and frost stocks with
   their existing owners. Advance a due tail even if the new day is warm
   and dry. Merge it once with new inputs. Test two OFEs and channels
   with different opening packs and thresholds in both preparation orders.
   Check channel weather planning and WSHIRS eligibility after preparation.
3. Apply the winter trace rule once per source. Check adjacent binary32
   values around 0.1 mm and RST, including equality. Inspect downstream
   trace and melt gates for repeated loss. Test a varying temperature
   profile through first-hour smoothing, rain on snow, melt, refreezing
   where modeled and a frozen column. Preserve hourly frost exchange order.
   Trace temperature, radiation, wind, rain heat and melt terms against an
   uninterrupted calculation. Guard against restoring the full bare-ground
   storm after a partial release.
4. For each interval reconcile opening pending + new source with arrivals,
   omitted trace and closing pending. Reconcile opening SWE + arrivals
   with closing SWE and liquid release, then follow liquid through
   interception, soil, ice, runoff and losses. Count precipitation once.
   Inspect hourly phase separately from melt. Compare with and without
   reporting on the same grid through recovery. Check dry and overlapping
   days, a contained storm, either side of midnight, leap day, year end
   and a terminal pending tail. Follow the [closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item)
   for precision, restart and reporting.

## Full histories and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib winter
cargo test --locked --lib channel_water
cargo test --locked --test timed_rain --test breakpoint
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/replay.py" "$work/revised" --verify
python3 docs/work-packages/20261216_mr19_event_state/replay.py "$work/before"
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs"
```

Add permanent channel assertions for the table. The pinned probe always
runs the parent. The generated checks require exact wet slots and allow
binary32 roundoff in depths. Verify terminal state and report fields
separately. Include an executable routed winter case alongside the
snow-free Grand Lake comparison.

Replay [McCall P25](../20261215_winter_rain/package.md#mccall-p25)
from initialization with its archived parameters and groundwater file.
Year 1 day 17 has 5.1 mm in 14.86 h. With slot 16 and 15 rounded hours,
3.06 mm falls today and 2.04 mm overlaps the next date, which has a new
5.7 mm input. Parent day 17 liquid and closing SWE are 8.444823 and
111.94291 mm. Also protect the year 4 day 143–144 single-release check
and all [MR-17 controls](../../requirements/midnight-rollover.md#protect-existing-corrections).
Separate changes in entering state from same-input differences.

The five-history comparison stops at the first byte difference. If winter
timing changes a history, retain both outputs in scratch and finish all
five comparisons. Record revisions, settings, first changed hour, largest
daily differences and period totals by OFE or reach with units and precision.
Explain changed histories with an independent balance. Update this package,
the requirements, index, campaign and board with verified scope and
remaining limitations. Commit and push to `midnight-rollover`.

## Verified winter arrivals

Rust `9cff319aee7db3b7778d77e449ff00563c12fb1e` against the saved
`c20bdf2baf0fcfcc9a38c1f9b8316c7a3eecd3a2` release. The three new
snow, channel and executable regressions failed on the parent. The
revised build passed formatting, the focused commands above and 511
workspace tests with three ignored. No Forest files were edited.
[The scratch probe](native.sh) runs the generator statements from
pinned WINTER and calls production STMTIM. With the same day 24,
10,800 seconds, 0.003 m, −0.5 °C and RST −1 °C it prints selected 23,
then 21 and 0.00100000005 m in slots 21–23. Pinned
[openWEPP](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/runtime_inputs/06_simimpl28_hourly_forcing.rs#L871-L910)
also backs up the start. The reason for excluding slot 24 is unknown.
The independent intersection of [22:00, 01:00) with each date gives
two hours and one hour. No tuning or native full-deck comparison was
used to choose the new timing.

### Ownership and limits

- Each [snow state](../../../src/continuous/winter.rs) owns the previous
  hourly air temperature and any generated remainder, including source
  year, Julian day, start slot, duration, depth, admission and remaining
  hours. Its remaining interval starts at the next midnight. A full day
  still starts in slot 1. Partial storms cannot restore a whole bare-ground
  storm. Contained snow-free bare rain retains the original hyetograph
  when eligible. Winter processing on a warm tail day includes any new
  CLIGEN source in that day's generated schedule.
- The [per-OFE cursor](../../../src/continuous/precipitation.rs) owns
  supplied clocks. Hourly overlap uses binary64 endpoints before storm
  shape conversion. A start-dated event has one admission decision.
  Breakpoint segments share their date's cumulative observation.
  Distinct dated observations have independent trace tests. A warm
  admitted source stays admitted through cooling. When any connected
  OFE needs winter processing, all integrate the clock before local
  phase. The winter solver resolves phase, melt and release hourly.
  The hourly wave receives local hourly liquid with dry gaps intact
  when timed routing or an existing wave is active. Ordinary generated
  inputs retain the existing event and water balance paths.
- The strict winter test compares binary32 **source metres** with
  0.0001 m before splitting. Equality is omitted. Screening the converted
  daily mm after multiplying by 0.001 in binary32 can move equality up
  one representable value. Gross arrivals include omitted trace. The
  trace log and existing winter trace column where present separate
  this loss. Released rain can start IRS or WSHIRS below that threshold.
  The existing pure-melt activation rule remains. Channel plans read
  local history and combine eligibility only after preparation.
- Watershed climate remains non-breakpoint. Invalid clocks, overlapping
  untimed climate inputs and fixed irrigation conflicts fail preflight.
  A depletion application depends on live stocks and is checked when
  calculated. Simultaneous timed irrigation and mixed irrigation with
  winter liquid remain unsupported. No persisted restart format exists.
  Terminal diagnostics report outstanding water on stderr without
  flushing it to snow, runoff or the pass.

### Physical checks

All ten [executable cases](replay.py) passed. The reversal table now
matches the required columns for bare and 2 mm opening SWE on both
paths. The exact-end case wets 23 and 24 only. The 0.16 mm generated and
timed sources each add 0.08 mm per date. At equality the 0.1 mm source
omits 0.05 mm per date. A warm 3 °C dry day on bare ground receives the
last 1 mm in slot 1. For each date the checks compare opening unfallen
water plus new sources with gross arrivals and closing unfallen water.
Opening SWE plus gross arrivals equals closing SWE, liquid and omitted
trace within the binary32 operation bounds in the checks.

The [hourly checks](../../../src/continuous/winter.rs) include adjacent
binary32 values at RST and the trace threshold, the full-day exception
and an absolute 72-hour overlap integral with two receivers, reversed
order and diagnostics on and off. A −12 °C last hour changes the first
phase under smoothing despite positive raw air. The callback checks
opening SWE before each update. On saturated deep snow, binary64 sums
of radiation, temperature, wind and rain heat predict hourly release.
The bound scales with the absolute heat terms and 32 binary32 rounding
steps. Negative energy alone creates no water. Refreezing is covered
in the frost column. No new snow refreezing process was introduced.
[Channel tests](../../../src/continuous/channel_water.rs) cover distinct
packs and RST values, read-only planning, subthreshold released rain and
both orders. [CLI tests](../../../tests/timed_rain.rs) match breakpoint
and event reports through recovery and carry two OFEs over February 29,
December 31 and a terminal 3 mm per OFE. The final report and a trace
on day 366 give identical daily CSVs.

### Complete histories

The strict comparison stops at McCall daily line 18. All 25 comparisons
differ, including daily, element, outlet, boundary and HBP on each deck.
To retain them and check each history from initialization, continue in
the shell above with the revised release executable.

```sh
compare=docs/work-packages/20261216_midnight_rollover/compare-ownership.sh
bash "$compare" "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/five"
python3 "$pkg/histories.py" "$work/five" > "$work/history.csv"
cmp "$pkg/histories.csv" "$work/history.csv"
python3 "$pkg/balance.py" "$work/five"
/workdir/wepppy/.venv/bin/python "$pkg/routed.py" "$work/routed" "$work/before"
```

[Daily extrema and totals](histories.csv) pair OFE, climate year and
Julian day, with separate outlet rows. The first change and maximum
absolute change columns give dates. Differences are revised minus parent.
The [reader](histories.py) sums CSV values in binary64 and prints ten
significant digits. The simulation uses binary32 snow and water, with
binary64 overlap for supplied clocks. Stocks use closing values and
peaks use maxima. Do not add connected OFE exports together.

| History and first changed one-based slot | OFE-days | Outlet surface m³, parent → revised | Outlet sediment kg, parent → revised |
| --- | ---: | ---: | ---: |
| McCall P25, 1/17 slot 9 loses 0.34 mm, selection 16 | 3,652 | 178178.23 → 177481.54 | 0 → 0 |
| McMinnville road P1, 2000/12 slot 10 loses 1.657143 mm, selection 11 | 17,532 | 10037.15 → 10100.74 | 1656.17 → 1414.45 |
| Single-input P1, 2020/7 slot 5 loses 1 mm, selection 6 | 1,462 | 13.3482 → 13.1451 | 0 → 0 |
| Conservation rotation P2, 1/49 slot 21 loses 0.8 mm, selection 23 | 2,556 | 16717.85 → 17427.23 | 0 → 44.5037 |
| Both sprinkler schedules P2, same day and slot as rotation | 365 | 730.69 → 281.26 | 0 → 0 |

The two archived TOML fixtures use hourly 9002, KSFLAG 0, PMET and
groundwater. McCall retains RST 32, fresh 6243 and settling 15610,
including the existing fresh-density cap. Road uses −2, 100 and 250.
The staged two-OFE single-input deck uses **daily** 7777, KSFLAG 1,
frost.txt and no PMET or groundwater file. The seven-year rotation and
one-year sprinkler use hourly 7778, KSFLAG 1, PMET and groundwater.
Keep original management, slope and sidecars, including both fixed and
depletion files for sprinkler. The three staged decks use default snow.
The sprinkler dose total changes from 297.589073 to 297.591422 mm
as soil history changes. The rotation's new export occurs on 6/41.
These are sensitivities to changed history, with no field validation.

[The scratch balance check](balance.py) exposes existing daily storage,
trace and tile fields and verifies every original column. Across 25,567
OFE-days the maximum absolute residual was 0.000621 mm at McCall 2/56.
Add precipitation, irrigation and both runons. Subtract storage change
(including soil liquid, ice, thaw storage, canopy, surface and snow),
QOFE, lateral drainage, deep percolation, tile, ET and omitted trace.
QOFE accounts for the receiving area. No trace was omitted on these
five histories. Maximum daily SWE plus liquid residual was 0.000650 mm.
Full-period signed water residuals in mm were −0.08981 at McCall,
+0.04538, −0.05507 and +0.12795 on road OFEs 1–3, −0.00105 and
−0.00095 on the daily pair, −0.01047 for rotation and −0.00407 for
sprinkler. The terminal generated remainders are 0.391667 mm for
McCall and 1.646154 mm for rotation. They explain the corresponding
shortfalls in period arrivals.

### McCall and frost controls

Day 17 opens with the same 115.28783 mm SWE and 304.30798 mm soil water.
Liquid stays 8.444823 mm. Delivering 3.0600002 mm reduces closing SWE
from 111.94291 to 109.90294 mm. Day 18 receives 2.04 mm from day 17
plus eight of 23 hours of its new 5.7 mm source, giving 4.022609 mm.
Another 3.717392 mm remains due. Closing SWE is 113.92554 mm. The first
daily liquid difference occurs on 1/115. On 4/143 the bare opening
surface receives eight ninths of 28.7 mm, releases 3.273708 mm and
retains 22.237402 mm. Day 144 receives 3.188889 mm and releases
25.42629 mm to leave zero SWE. Total liquid still rounds to 28.70 mm.

MR-17 focused tests retain the shallow P114 front, early frost shutdown,
residual first-hour ice, energy-limited refreezing and complete-thaw
publication. Additional hourly single-OFE runs used 7778, KSFLAG 1,
PMET, groundwater and default snow. Stage and convert
`cloud/fr/fractious-injustice/wepp/runs/p114.run` and
`agriculture/alfalfa-with-cuttings/p2.run` as in the comparison script.
For grazing, use the [donor generator](../20261212_grazing_cycle_area/replay.py)
through writing p2.run only, with larger_future_area, 20000, 0.6,
herds (1, 1), and five years as in the [exchange control](../20261212_frost_daily_exchange/package.md).
Convert the resulting deck with tools/convert_run.py. These Rust revisions
differ from the historical native repair baselines.

| Additional history | First changed forcing | Maximum daily runoff change, mm | Period runoff, mm |
| --- | --- | --- | --- |
| P114, 14,245 days | 1986/17 slot 12, 4.2 → 3.15 mm per date | 2007/3, 31.102345 → 0 | 573.45216 → 528.79251 |
| Larger future pasture, 1,826 days | 1/49 slot 21 | 1/349, 5.007663 → 0.693568 | 48.40838 → 36.10405 |
| Cuttings, 1,826 days | 1/49 slot 21 | 1/349, 7.24851 → 2.232507 | 120.62770 → 125.53732 |

The Grand Lake stock regression first moves 0.48 mm of 0.8 mm to the
next day on 1/24. Road now has 469 erosion rows versus 475 and still
has 255 hourly pass events. The P2 furrow test keeps its original
schedule. After the earlier winter change, arrival is 84851.3984375 s
and cessation 621.6328125 s into the next day. The independent overlap
of the resulting 6.183883 mm outlet volume gives 4.412598 and 1.771286
mm. The hourly pass and five-class budget tests remain in place.

### Routed Grand Lake

[The routed replay](routed.py) uses the example P1 hill and one reach,
channel-runon soil and management, original slope and PMET, RST −1 and
the same controlled year with 90 mm on day 24. A 12 mm, 12-hour final
storm checks terminal reporting. The two receivers each deliver 101 of
102 mm, leaving 1 mm pending. Day 24 changes from 90 to 60 mm of rain.
Day 25 adds 30 mm SWE. The largest change in channel ice occurs on
day 27 at 0 versus 8.627115 mm. Read-back of the two Parquet water tables
checks consecutive end stocks through recovery. Maximum local residuals
were 0.000038 mm on the hill and 0.000230 mm on the channel. Channel
WATBAL still spreads net daily infiltration across 24 hours. LOSS uses
outlet precipitation for its single catchment series. No claim of
subhourly reach continuity follows from local phase verification.

| Quantity | Largest daily change on day 24, parent → revised | Full year, parent → revised |
| --- | ---: | ---: |
| Hill QOFE, mm | 10.540666 → 0.628184 | 10.540666 → 0.628184 |
| Channel QOFE, mm | 1719.53789 → 114.98615 | 13184.20045 → 12672.69295 |
| Reach inflow, m³ | 1074.43359 → 70.30479 | 8344.96947 → 8023.89546 |
| Reach outflow, m³ | 1073.45508 → 70.92120 | 8255.70957 → 7935.60816 |
| Reach balance, m³ | 0.799661 → 0.122684 | −0.253029 → −0.253009 |

Revised winter outlet sediment is zero. In the separate snow-free MR-19
replay all event and observation views agree, including 52,560 sediment
steps. The same pass matches parent routing byte for byte. The first
outlet sediment remains at 84,000 s on day 59 and the period water
residual is −20.716832 m³. Keep both reach residuals and early outlet
sediment open under MR-10–14.
