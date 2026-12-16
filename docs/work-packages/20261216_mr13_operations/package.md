# MR-13 · Operations, chemistry and thaw across midnight

**Verified for hourly timed hillslopes · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [Verified arrival times](../20261216_mr10_mr12_channel/package.md#verified-channel-routing)

**Handoff** — Preserve the [verified arrivals](#verified-arrivals) and the
[MR-14 terminal chemical inventories](../20261216_mr14_reporting/package.md#connected-stocks). The [wepppyo3 reader](../20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure)
remains a separate requirement before merge. Native Forest is unchanged.
The assignment and observations below describe the parent.

## Reproduce the parent

Rust `18c95e835304036b92655ffdeabf2f3587c3253a` passed 528 workspace
tests with four ignored. All 19 ordinary water-quality histories and
invalid-input checks passed. From scaffold `64399f83809c53871fc0b2096f8721722bf660e5` on `midnight-rollover`,
retain the parent release before editing. Use Python with PyArrow.

```sh
pkg=docs/work-packages/20261216_mr13_operations
work=$(mktemp -d)
py=/workdir/wepppy/.venv/bin/python
forest=/workdir/wepp-forest
git rev-parse HEAD > "$work/parent-revision"
cargo build --release --locked
cp target/release/wepp-forest-rs "$work/before"
"$py" -B "$pkg/replay.py" "$work/parent" --binary "$work/before" --forest "$forest"
```

The [replay](replay.py) stages [water-quality fixtures](../../../tools/replay_wq.py)
from Forest `4c46152ccd91a7de8a55fc417b9dbc20814c527e` in scratch.
It preserves the original weather history, adds timed pulses on otherwise
dry dates and saves input decks, daily CSVs, traces, species ledgers and
HBP 2.2 files. Inspect the ledgers for chemistry. HBP provides the water
and mineral carrier checks. Each output directory must be new.

## Early dissolved delivery

Use the three-OFE P11 control, 2000–02, hourly, slope lengths 7.2, 3.6
and 3.6 m, width 33.8 m, soil 9002, KSFLAG 0, management 98.4, PMET,
groundwater and the staged upstream tracer. Add 72 mm from 23:00 to
midnight on day 180 of leap year 2000. Day 181 is dry. The link opens
empty and clears on day 181. All 9,864 species rows balance locally
within 2.28 × 10⁻¹³ kg/ha.

| OFE 2 receives from OFE 1 | June 28 · day 180 | June 29 · day 181 |
| --- | ---: | ---: |
| Accepted surface water, m³ | 0.000005998290 | 0.037663610400 |
| Dissolved pesticide credited, kg | 2.238692712 × 10⁻⁶ | 0 |
| Maximum at 1 mg/L, kg | 5.998289825 × 10⁻⁹ | 3.766361040 × 10⁻⁵ |

Day 180 implies **373.22 mg/L**. Convert receiver `surface_in` from
kg/ha to kg using 0.012168 ha and `surface_runon_mm` to m³ over
121.68 m². The fixture's [solubility](../../../src/continuous/wq/input.rs)
bounds kg by m³ × mg/L ÷ 1,000. This upper bound is independent of the
mixing rule. It does not determine the exact first-day load. The trace
in `cases/multi/late/daily.csv.log` shows 0.000003093095 m³ direct and
0.037660513638 m³ return water still in transit at midnight.
`recovery.csv.log` shows both clear the next day.

[Routing::route](../../../src/continuous/wq/transport.rs) credits the
upstream daily dissolved export to the next OFE and clears the shared
loads at the outlet. [Timed water](../../../src/continuous/mod.rs) uses
accepted arrivals. [Attached chemistry](../20261216_mr09_sediment/package.md#verified-hourly-transport)
already distinguishes source and suspension. The ordinary audit assumes
same-date equality across each link. Retain that control where applicable.
On a timed link compare opening pending + departures with accepted mass
+ closing pending. Require two-day recovery of the supplied mass here.

## Management and thaw controls

- **Annual P1, 2005–07.** One OFE, hourly, soil 9003, KSFLAG 0, management
  98.4, PMET and groundwater. Add 80 mm in one hour starting at 23:30 on
  day 236 of 2005. Move the three staged February 2007 applications to
  the August 25 grain harvest, then delay only those applications one day.
  Two distinct fertilizer records give 4 kg N/ha and 1 kg P/ha in total.
  One spray gives 1 kg/ha. Grain harvest is 0.02842667 kg/m² once on
  day 237. The two 40 mm portions reproduce the single event's daily,
  harvest and chemistry CSVs byte for byte. Delaying application preserves
  the earlier history. Check actual stock debits and subsequent exports.
- **Rotation P2, seven years.** Hourly 7778, KSFLAG 1, management 98.4,
  PMET and groundwater. Keep the archived control and add 6 mm from
  day 4 at 23:00 to day 5 at 01:00. Each date receives 3 mm. Parquet
  frozen soil water falls from 7.930776 to 6.250619 mm as SWE rises
  from 3 to 6 mm. Day 6 releases 8.600001 mm including 2.6 mm of new
  precipitation. The unmodified history has 0.244559 mm frozen on day 5.
  Verify opening and closing ice, liquid, snow and thaw storage through
  the hourly transition. This control runs without chemistry.

## Implementation and acceptance

1. Follow [persistent event ownership](../../requirements/midnight-rollover.md#ownership-and-lifetime).
   Give each undelivered transfer one owner, source, destination, arrival
   interval and mass in kg per species. Follow actual direct and return
   water. Track lateral and tile pathways separately. Preserve sediment
   source concentrations across deposition, suspension and export.
   Check unequal areas, partial reinfiltration, no receiver water, a new
   shower, a terminal tail and year end. Compare a fixed-grid uninterrupted
   solve with a read-only report inserted at midnight. Require the same
   first receiving interval, final stocks and completion time.
2. Trace [host operations](../../../src/continuous/mod.rs) and
   [chemistry order](../../../src/continuous/wq/mod.rs) before changing
   sequencing. Distinguish dated operations from subdaily arrivals.
   Verify harvest or tillage, crop and residue updates, stress, uptake,
   each scheduled dose, reactions and exchanges occur once at their
   documented times. Include a pulse just before, at and after midnight.
   Check a dry tail against a new dose and a thawing column. Preserve
   [MR-17](../../requirements/midnight-rollover.md#protect-existing-corrections).
3. Rebuild independent balances for water, residue, N, P and each pesticide
   using the [WQ ledger](../20261212_wq/package.md). Include atmospheric
   inputs, transformations, removals, gas, decay, leaching, plant, snow,
   mobile and bound pools and pending loads. Distinguish internal transfers
   from external losses. Check donor limits and solubility on the accepted
   carrier. Reject solutions that discard mass, clamp the reported value
   or charge the receiver before arrival. Preserve ordinary WQ-disabled
   behavior and verify that selecting other outputs leaves state unchanged.
4. Search pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`
   before translating. Compare matched inputs with Forest
   `b96bfced25b7388e930100693f5549df93375a99` and WEPP-WQ
   `f2a99bf7906db066763f27a8f0bbb65ce84750c3` in scratch. Start from
   the [process inventory](../20261212_wq/package.md#source-and-process-inventory).
   Document differences in temporal resolution and justify departures
   with independent controls. Keep instrumentation in scratch.

## Verification and handoff

```sh
cargo fmt --all -- --check
cargo test --locked --lib wq
cargo test --locked --lib frost
cargo test --workspace --locked
cargo build --release --locked
"$py" -B "$pkg/replay.py" "$work/revised" --verify --forest "$forest"
python3 -B tools/replay_wq.py "$forest" "$work/ordinary" --baseline "$work/before"
python3 -B docs/work-packages/20261216_mr10_mr12_channel/grand_lake.py "$work/routed" --check-onset
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/histories"
```

The parent fails `--verify` at the receiving solubility bound. Add permanent
interval and inventory regressions beyond that check. Compare all 25,567
ordinary OFE-days, preserve regenerated 2.2 timing and investigate unexpected
failures on the parent. Record revisions, settings, first divergent interval,
largest daily differences, totals, units and precision under the
[closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item).
Update this package, requirements, campaign, index and roadmap. Keep the
downstream reader task visible. Commit and push to `midnight-rollover`.

## Verified arrivals

Rust `245365818c60b08f30a4f4bce2c812765de24173` against scaffold
`64399f83809c53871fc0b2096f8721722bf660e5`, with the fixtures, soil versions,
sidecars, weather histories and switches above. The scaffold failed
`--verify` at OFE 2. The first water packet on day 180 arrives at
86,322.598549 s with 3.094310196 × 10⁻¹⁰ m³. The parent has only a daily
chemistry credit. Its first observable error is at the close of day 180
when the 86,400 s arrivals are still pending.

| P11 OFE 2, kg | Day 180 accepted | Pending at midnight | Day 181 accepted |
| --- | ---: | ---: | ---: |
| Dissolved N | 1.133752e−12 | 7.118893e−9 | 7.118893e−9 |
| Dissolved P | 3.470121e−11 | 2.178909e−7 | 2.178909e−7 |
| Dissolved pesticide | 3.564765e−10 | 2.238336e−6 | 2.238336e−6 |
| Attached pesticide | 2.526489e−14 | 1.715275e−14 | 1.715275e−14 |

The first day's dissolved concentration is 0.059430 mg/L. The two
receipts recover 2.238692712 × 10⁻⁶ kg. OFE 2 retains 2.909473442 × 10⁻¹⁰ kg
in depression water at midnight. OFE 1 retains 8.163381379 × 10⁻¹² kg
on suspended mineral. Those stocks and both incoming link stocks clear
during dry recovery. No pesticide leaves OFE 2 by surface water on either
date. The attached receipts already had the correct dates on the parent.
The correction prevents later deposits from funding earlier withdrawals.

[Daily differences and totals](comparison.csv) pair both versions by
calendar year, Julian day, OFE and species. Flux totals sum all OFEs,
including internal crossings. Closing totals sum the last date. Each
maximum identifies the earliest largest absolute local gap and both
values. For dissolved pesticide receipts, the full three-year sum is
0.003911964520 kg before and 0.003911965527 kg after, with the largest
gap of 2.238336236 × 10⁻⁶ kg on OFE 2 day 180. Moving exposure to soil
reactions changes later decay and export. Daily and harvest CSVs and
regenerated HBPs in the scaffold controls are byte-identical across
revisions. Chemical ledgers print 17 significant digits. Water depths
originate in REAL/f32, timed steps and chemical inventories use f64.

### Transfer and balance checks

- [Runon](../../../src/continuous/wq/runon.rs) checks each direct or
  hour-close return packet against the receiving water time and volume.
  The receiving OFE owns the packets from its immediate predecessor,
  separately per species. A 24:00 departure waits for the next 00:00
  intake. Mass travels through the same 32 strips as water. Local water
  and depression storage supply infiltration first, then moving water.
  Remaining mobile water can refill depressions. Spills and face exports
  take their mixed shares. A new local withdrawal uses only the remaining
  solubility of each packet. Unused mass stays in soil.
- [Attached transfers](../../../src/continuous/wq/transport.rs) use
  MR-09's accepted, deposited, suspended, exported and pending mineral
  by source OFE and generating day. The source concentration survives
  class sorting and mixing. A local detachment that settles locally
  the same day makes no net chemical withdrawal.
- The timed ledger's `suspended` and `routed_dissolved` are included in
  local closing kg/ha. The incoming link's `pending_dissolved_kg` and
  `pending_attached_kg` sit outside that inventory. Both
  [Python](../../../tools/wq_inlet.py) [checks](../../../tools/replay_wq.py)
  reconcile opening pending + upstream export = accepted + closing
  pending, converting kg/ha at each local area. Lateral delivery remains
  a separate same-date transfer. Tile and bottom are external losses at
  each OFE. Surface, attached and lateral losses leave the slope only
  at the outlet.
- [Independent reconstruction](audit.py) sums plant, residue, snow,
  soil fractions, suspension and dissolved water. It counts wet and dry
  deposition, fixation, doses, residue additions and removals, harvest,
  grazing, gas components, parent decay and external exports once.
  Uptake, return, burial, sorption, mineralization, nitrification,
  immobilization, washoff and internal vertical movement stay internal.
  The maximum reconstructed local residual across scenarios is
  1.951 × 10⁻¹³ kg/ha or less. Whole-period absolute slope residuals
  stay below 2.73 × 10⁻¹² kg. Retain the prior ledger's 10⁻¹² scaled
  and 10⁻¹⁰ kg/ha absolute checks. Paired link checks use 10⁻¹² relative
  or 10⁻¹⁵ kg absolute tolerance. Water conversions allow four f32
  epsilons for area, depth and serialization.
- The fixed-grid unit control shifts the report within the same wave.
  Packets arrive one second before, exactly at and one second after the
  cut, with simultaneous direct and return water. The first receiving
  step, subsequent exported masses and timestamps, partial infiltration,
  final stocks and completion time agree with the uninterrupted solve.
  Tests reject a packet without intake and straddle the remaining
  solubility with neighboring f64 values.
- [Additional histories](controls.py) include a noon pulse, overlapping
  showers at 00:00 and 00:00:01, and an OFE 2 spray on dry day 181.
  The new dose leaves earlier history and both incoming loads unchanged.
  In separate calendar trials the same 72 mm pulse replaces the CLI
  rain on February 29 (18.7 mm) or December 31 (4.2 mm) of 2000.
  Leap day carries 0.000267006300 kg dissolved pesticide to March.
  Stopping on day 366 preserves every ledger row of the longer prefix,
  with 0.000218436116 kg dissolved and 5.807653 × 10⁻¹⁰ kg attached
  pending at OFE 2. January 1 receives 0.000219524328 kg dissolved
  including new departures. This is a prefix check, with no restart file.

### Operations and thaw

The existing host order passed. Daily residue decay and management
precede growth. Growth uses the prior nutrient limitation. Chemistry
updates temperature, plant removals, returns, uptake and stress, then
dated products, reactions, deposition, washoff, decay and transport.
On August 25 the 0.09103059 kg/m² shoot supplies 0.02842667 grain
and 0.06260394 standing plus flat residue. Dead roots gain 0.02658604
kg/m². Buried mass stays at 0.10597761 kg/m² during harvest. Plant
N debits split into 6.824142 harvested and 1.706036 returned kg/ha.
P splits into 1.449760 and 1.412500 kg/ha. New uptake is zero that day.
Two fertilizer records and one spray supply 4, 1 and 1 kg/ha of N, P
and pesticide. One half-life consumes 0.5 kg/ha of pesticide. Runoff
exports 0.148944530 and sediment 0.000038566 kg/ha. Delaying the
spray with the fertilizers leaves only the original trace on day 237
and moves the 0.5 kg/ha decay to day 238 with zero surface export.
The split and unsplit controls match byte for byte across daily,
harvest and species reports. Trace, harvest and pass selection leave
the chemistry ledger unchanged.

[Scratch probes](probe.py) read the ice and liquid in each fine cell,
the freeze reserve, ponded thaw and bottom water, hourly snowfall,
release and SWE. Over hours 1–24 on days 4–6 the largest absolute
soil and pack residuals are 0.00001371 and 0.00000180 mm, within
four f32 epsilons of the entering stocks plus inputs. The thaw reserves
are zero in this window. Day 4 ends with 7.930776 mm ice and 635.104232
mm liquid. Hour 1 of day 5 has 7.861118 mm ice and 635.173898 mm liquid
before daily drainage. Day 5 ends with 6.250619 and 634.912143 mm.
SWE rises from 3 to 6 mm during that first hour. Day 6 releases
8.600001 mm and closes with 4.022141 mm ice and 640.213812 mm liquid.
The archived day 5 has 0.244559 mm ice. MR-17's existing frost and
winter guards pass.

| Full daily water balance | Largest signed residual, mm | Simulation year, day, OFE | Signed sum, mm over OFE-days |
| --- | ---: | --- | ---: |
| P1 harvest | +0.00003272 | 2, 125, 1 | +0.013610 |
| P1 delayed | +0.00003096 | 1, 105, 1 | +0.013488 |
| P11 late | −0.00030088 | 2, 351, 2 | −0.039614 |
| P2 archive | −0.00029371 | 1, 213, 1 | −0.010465 |
| P2 thaw | −0.00030271 | 1, 219, 1 | −0.010843 |

These are local depth diagnostics. The audit differences consecutive
soil, snow, interception, mobile, retained and thaw stocks and checks
inputs less ET, drainage, trace and QOFE. It allows 24 f32 epsilons
times the sum of stocks and flows for hourly updates. P11 water
crossings are checked separately in m³. Over 2,556 days P2 precipitation
rises from 2,611.453850 to 2,617.453850 mm. QOFE rises from 147.952271
to 159.479767 mm. The largest change is year 1 day 8, zero versus
7.256966 mm on the same 11.900003 mm liquid input. The extra runoff
also draws on lower period ET (−2.837652 mm), lateral (−2.413794 mm)
and deep drainage (−0.275534 mm). The paired histories use different
forcing and retain the resulting soil differences.

### Native comparison

The pinned openWEPP Rust search found no soluble pesticide transport.
[Matched calls](native.sh) assemble Forest `b96bfced25b7388e930100693f5549df93375a99`
with WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. With fresh
6 kg/ha donors, 50 mm saturated water, 100 mm layer, 1.5 g/cm³ soil,
Kd 1 and the fixture solubility, 0.15478964 mm runoff at percop 0.5
exports 0.000773948210 kg/ha in Forest and 0.000773948200 in Rust.
For 100 Mg/ha sediment and enrichment 1 the attached results are
0.300000012 and approximately 0.300000 kg/ha within REAL precision.

The pinned host rejected the newer TOML manifest at
`getAllocationSizes.f90:69`. The [paired replay](paired.py) uses the
old positional manifest and soil equivalents in scratch. Both hosts
read a common P11 CLI storm on June 28, 72 mm in one hour, peak
fraction 0.5 and ratio 1.1. This control has no 23:00 clock. Both
export zero dissolved pesticide that day. All 9,864 rows pair.
Forest already opens OFE 1 on January 1 with 11.788749 kg/ha pesticide
versus 6 in Rust and 39.866246 kg/ha N versus 60.589552. Preserve
the [labeled pesticide inventory decision](../20261212_wq/package.md#decisions-and-follow-up).
Day 180 opens with 9.189152 versus 5.091743 kg/ha pesticide. OFE 3
runoff pesticide totals are 0.001877092 versus 0.225594842 kg/ha.
The largest daily gap occurs on 2002 day 25 at 0.000259368 versus
0.034403821 kg/ha. Different entering inventories and runoff histories
preclude attribution to the matched transport equation. No tuning or
native edits were made.

### Reproduction and limits

Run the parent and verification blocks above, then from the revised
root run the following with fresh scratch paths.

```sh
"$py" -B "$pkg/controls.py" "$work/revised" "$work/extra"
"$py" -B "$pkg/probe.py" "$work/probe" "$work/revised"
"$py" -B "$pkg/audit.py" "$work/parent" "$work/revised" "$work/extra" "$work/probe"
cmp "$pkg/comparison.csv" "$work/extra/comparison.csv"
bash "$pkg/native.sh" "$work/matched"
git -C "$forest" archive b96bfced25b7388e930100693f5549df93375a99 fpm-src | tar -xC "$work/matched/forest"
bash "$work/matched/forest/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$work/bin"
python3 -B "$pkg/paired.py" "$work/revised" "$work/bin/wepp_hill" "$work/pair"
python3 -B -m unittest discover -s tools -p 'test*wq*.py'
python3 -B tools/wq_inlet.py 11 "$work/revised/cases/multi/late/daily.csv.ledger" "$work/loads.csv"
```

Formatting and the locked release build passed. WQ passed 34 tests,
frost 79 and the workspace 531 with four external fixture tests ignored.
Eleven Python WQ tests passed. The inlet exported 3,288 dated rows.
All 19 ordinary histories (55,124 species rows) and invalid inputs
passed. Repeating with `--binary "$work/before"` in a new directory
gave 42 identical daily, ledger and layer files. All 25 files from
the five WQ-disabled histories match the parent on 25,567 OFE-days,
including regenerated 2.2 passes and the daily control. Grand Lake
retains the 23:50 first export, zero through 23:30 and annual residuals
−0.00002244 and +0.00005866 m³ on both routing settings.

Local chemical mobilization remains a daily mixture over the departing
volume. The model assigns no hour to a fertilizer or spray. On timed
days infiltrated solute, lateral input and deposited chemicals enter
soil after the day's withdrawals so they cannot supply earlier exports.
This can delay same-day reuse. Suspended, moving and pending mass
retains its source chemistry while traveling. Ordinary untimed links
retain their daily mixing rule. Field rates, watershed chemistry,
report dating and downstream Python import remain separate questions.
