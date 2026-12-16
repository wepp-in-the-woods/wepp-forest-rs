# MR-10–12 · Channel timing and conservation

**Verified on the 600 s grid · 16 December 2026** · [Campaign](../20261216_midnight_rollover/package.md) · [Requirements](../../requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) · [Verified inlet](../20261216_mr05_mr06_pass/package.md#verified-delivery)

**Handoff** — Preserve the [verified controls](#verified-channel-routing)
for [MR-14 reporting](../20261216_mr14_reporting/package.md#verified-reports) alongside the [MR-13 checks](../20261216_mr13_operations/package.md#verified-arrivals). Use regenerated
2.2 passes for timed runs. Keep [native tile parity](../20261216_mr05_mr06_pass/package.md#tile-histories)
and field validation separate. Native Forest was left unchanged.
The assignment and parent observations below describe the starting point.

## Reproduce the parent

Rust `0a4eebb43e1cef980f8bd1630806c362c2eaa514` on `midnight-rollover`
passed 516 workspace tests with four ignored. Build the documentation-only scaffold in scratch from the current checkout.

```sh
pkg=docs/work-packages/20261216_mr10_mr12_channel
work=$(mktemp -d)
mkdir "$work/src"
git archive 1351c07cb5e43f1fe44267bdeca29d91f0d1ed10 | tar -x -C "$work/src"
(cd "$work/src" && CARGO_TARGET_DIR="$work/target" cargo build --release --locked)
cp "$work/target/release/wepp-forest-rs" "$work/before"
python3 "$pkg/grand_lake.py" "$work/parent" --binary "$work/before"
bash "$pkg/parent.sh" "$work/parent" "$work/traces"
head -7 "$work/traces/midnight/load.csv"
```

The [replay](grand_lake.py) saves both 365-day decks, paired 2.1 passes,
inlet CSVs and 52,560 outlet intervals per run. It runs default point
sampling and `--interval-average` on the same pass. The [probe](parent.sh)
instruments only a temporary archive of the pinned Rust parent. It checks
the default budget and outlet files byte for byte against the release.
`grid.csv` contains one row per reach-day in these single-reach cases.
`load.csv` contains only steps with incoming sediment.

Both use [Grand Lake P1](../../../examples/run-files/p1.run.toml), one
OFE, soil 9003, KSFLAG 0, management 98.4, hourly balance, original PMET,
no groundwater sidecar and [element 2](../../../examples/run-files/pw0.run.toml)
with 7778 channel soil, KSFLAG 1, 98.4 management and 600 s intervals.
`first` changes day 1 rain from 80 to 30 mm on the shared climate.
`midnight` repeats the [MR-19 sequence](../20261216_mr19_event_state/replay.py)
including the earlier rain and shower, dry channel weather and 80 mm
from day 59 at 23:30 through day 60 at 00:30.

## MR-10 · Class and arrival timing

The probe supplies the [decoder](../../../src/pass_day.rs) and
[hourly weights](../../../src/pass_store.rs) with 1 m³ and 1 kg per hour.
The first hour should carry only class 1 and the second only class 5.
With both on one date the reconstruction assigns 0.5 kg of each class
to **both** hours. Across midnight each date gets its intended class.
Both cases conserve total kg. Paired 2.1 retains hourly total kg and one
daily mixture. Its fields cannot recover arbitrary hourly mixtures.

A second loss of timing occurs within the hour. On day 59, slot 24 has
364.822449 m³ and 417.153080 kg. The [interval allocation](../../../src/channel_interval.rs)
spreads that mass over six steps. The first 69.525513 kg arrives in
23:00–23:10 and settles at zero outlet flow. At 23:20 the reach exports
19.378601 kg. **39.669326 kg has exited by the 23:30 storm onset**.
Fresh channel detachment is zero on this date. Both sampling options
give the same premature mass.

Trace [timed exports](../../../src/continuous/erosion/timed.rs) before
hourly aggregation. Preserve actual water and five-class arrival intervals
through the writer, parser, pass store, spill windows and reach. Test
class order reversal, differing concentrations, a dry gap and coincident
sources. Compare the same physical sequence with only the report cut moved.
Require no pulse-derived arrival before its source departs. Track earlier
deposits and local detachment independently. Verify all five classes by
interval, date and whole event. Version any richer encoding and test old
readers, explicit rejection and documented fallback. Preserve 2.1 validation.

## MR-11 · Source clocks and compatibility

In [Hill::distribute](../../../src/channel.rs) a 36 m³ paired pulse in
hour 1 occupies steps 1–6 and in hour 24 occupies steps 139–144.
Forest-source 2.1 (SRC3) return weights in either hour produce steps
1–6. Verify the meaning of those weights against Forest before changing
their use. Repeat through generated passes and a receiving reach. Cover
storm-only, return-only, mixed and slow flow, first day versus carried
opening, head versus sides, each water sampling mode and the daily 2.0
layout. Document or reject timing that a layout cannot represent. Check
zero and adjacent binary32 values around the 10⁻⁶ m³ storm cutoff.
Preserve the [MR-05–06](../20261216_mr05_mr06_pass/package.md) small deliveries.

## MR-12 · Channel water and sediment balances

The [reach balance](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/0a4eebb43e1cef980f8bd1630806c362c2eaa514/src/channel.rs#L697) is inlet + local runoff
− loss − outlet − change in storage. On the default point grid, summing
144 interval amounts and trapezoidally integrating the same 144 rates
with the opening endpoint differ by `300 s × (closing rate − opening rate)`.
The table sums this term at the head and sides. Skipped withdrawal is
the signed lateral contribution on steps where the [dry interior](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/0a4eebb43e1cef980f8bd1630806c362c2eaa514/src/channel.rs#L411-L430)
does not advance. The remainder subtracts both diagnostics from the
reported residual. Values are m³.

| Case | Reported residual | Endpoint term | Skipped withdrawal | Remainder |
| --- | ---: | ---: | ---: | ---: |
| First, day 1 | −4.550673 | −4.550701 | 0 | +0.000028 |
| First, year | −5.067112 | −5.067147 | 0 | +0.000035 |
| Midnight, day 59 | +9.862556 | +30.327454 | −20.464880 | −0.000017 |
| Midnight, day 60 | −30.331581 | −30.331618 | 0 | +0.000036 |
| Midnight, year | −20.716832 | −0.251930 | −20.464880 | −0.000022 |

The 54.608410 m³ first-hour pulse contributes an extra half interval
at initialization. On day 59 the daily loss is 21.432312 m³. MC4 skips
138 dry steps while the daily balance still charges the full loss.
Switching to interval averages leaves annual residuals of −5.021667
and −20.880445 m³. The decomposition diagnoses the parent. Subtracting
these terms from the reported residual would leave the transfers wrong.

1. Reconcile actual source volumes with MC4 input integration. Distinguish
   interval means from inherited upstream endpoint rates. Protect the
   shared midnight ordinate, raw and accepted outlet, changes in grid
   spacing, opening and closing storage and recession. Verify the
   [MC4 regressions](../../../src/channel_confluence_tests.rs), including
   the true midnight-only half interval.
2. Follow [local runoff and loss](../../../src/continuous/channel_water.rs)
   into channel soil and routing. Withdraw only available water when it
   is present. Account for unmet infiltration demand and verify actual soil
   credits, storage, drainage and downstream volume independently. Test
   a losing reach, two tributaries, dry start and a continuing recession.
3. Reconcile each 600 s interval and the full event. For each class track
   incoming load, fresh detachment, deposition, remobilization, export and
   any suspended stock. Check [bed storage and origin](../../../src/channel_storage.rs)
   separately. Measure travel lag with a conservative pulse before adding
   suspended storage. Do not let an early pulse disappear into the bed.
   Repeat through dry recovery and across year end, leap day and terminal
   stocks. Compare split and uninterrupted solves on a fixed grid.

## Verification and handoff

Search pinned [openWEPP interval routing](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly.rs#L1208)
and the [HBP contract](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-INFILE-HBP-001.md)
before translating. Compare matched inputs with Forest
[CHRQIN](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/chrqin.for)
and [WSHCHR](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/wshchr.for)
in scratch. Explain departures with independent checks. Preserve
[MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections).

```sh
cargo fmt --all -- --check
cargo test --locked --bin wepp-forest-rs pass_store
cargo test --locked --bin wepp-forest-rs channel::
cargo test --workspace --locked
cargo build --release --locked
python3 "$pkg/grand_lake.py" "$work/same" --passes "$work/parent"
python3 "$pkg/grand_lake.py" "$work/revised" --check-onset
python3 docs/work-packages/20261216_mr05_mr06_pass/replay.py "$work/inlet" --verify
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$work/before" "$PWD/target/release/wepp-forest-rs" "$work/histories"
```

The onset check failed on both parent sampling modes. It checks only
the first outlet time for the regenerated timed fixture. Add permanent
source, inlet and interval budget tests. Repeat MR-19's equivalent
breakpoint comparison on the revised executable. Its optional parent
argument assumes unchanged routing, so omit that argument here. Compare
all five upstream histories across 25,567 OFE-days and explain pass changes.

Record revisions, configurations, first changed interval, largest daily
differences, full totals, numerical bounds and compatibility decisions
under the [closure rules](../../requirements/midnight-rollover.md#how-to-close-an-item).
Track each ID separately. Update this package, requirements, campaign,
index and board. Commit and push verified changes to `midnight-rollover`.

## Verified channel routing

Rust `51efa4ff52d2e9ca93ba79ebd24adae7916112ce` follows merge
`7228334` of `main` at `46e594ba30159b6380dfb17a0430f26ba53ac5c8`.
The comparison release was `1351c07`. The upstream fix alone reduced
the first control's day 1 residual to +0.000032 m³. On the same passes
day 59 still had −20.539307 m³ and exported 54.320668 kg by storm onset.

Run the verification commands above on the revised checkout, retaining
the parent directory. Then run the additional checks from the repository
root. Use Python with PyArrow for the two Parquet checks.

```sh
python3 -B "$pkg/controls.py" "$work"
python3 -B "$pkg/histories.py" "$work"
python3 -B docs/work-packages/20261216_mr19_event_state/replay.py
py=/workdir/wepppy/.venv/bin/python
"$py" -B "$pkg/audit.py" "$work"
"$py" -B docs/work-packages/20261216_mr02_winter/routed.py "$work/winter" "$work/before"
PATH=/usr/bin:/bin:$PATH bash "$pkg/native.sh" /workdir/wepp-forest
for version in parent corrected; do
    PATH=/usr/bin:/bin:$PATH bash docs/work-packages/20261216_grand_lake_balance/replay.sh /workdir/wepp-forest "$version"
done
```

Formatting passed. The six store tests, 60 channel tests and full locked
workspace passed (528 passed, four ignored). Rebuilt release and replayed
from initialization. MR-15–18 regressions include the shared midnight
half-interval, peak ties, tributary and bed provenance, winter and pond
library controls. The two-headwater confluence agreed with one and eight
workers. Complete exhaustion uses the exact incoming amount. Subtracting
local storm water from the rounded sum had charged 0.004856383566220758
m³ against 0.004856383566220757 m³ available in step 10.

### MR-10 class delivery

The [writer](../../../src/continuous/hbp.rs) uses a Rust extension of
the pinned openWEPP paired contract. Both header and payload say 2.2.
The [wire order](../../run-files/v1/hillslope.md) preserves the 24 pairs
of hourly totals and adds 144 rows of water and five dry masses. The
reader validates count, finite nonnegative amounts, wet support, hourly
sums and each class against concentration times volume. The regrouping
bound is 864 binary64 epsilons at the compared scale. The existing
hourly checks still apply. Only wet events occupy the interval scratch
file. A one-day spill test recovers both pulses and clears the dry slot.

[Timed departures](../../../src/continuous/erosion/timed.rs) use the
overlap of each direct or furrow discharge with the receiving bins.
A two-second flux ending at 601 s splits 8 m³ and each class equally.
A timed toe return is booked at hour close. A solver resolving only an
hour supplies uniform sixths of that hour's mixture. Reversing classes
1 and 5, varying concentration, leaving a dry gap and adding class 3 from
a second source preserve the same sequence on either side of a date cut.
In the serialized control, 18 m³ each carry 24 and 48 kg in distinct
steps. Class mass uses binary64 totals, avoiding a second scaling by
the rounded daily volume.

### Source clocks and compatibility

**MR-11** — [Forest at b96bfced](native.sh) passes dated UI_SCRUNF
weights through MIXHOURS in CONTIN. MIXRETURN uses their sum and maximum
to derive duration. The archived CHRQIN driver puts 35.9999992 m³ in
hour 1 and zero in hour 24 for either input. Rust preserves the recorded
hour. Both sampling choices integrate the six 0.01 m³/s means to 36 m³
within REAL roundoff. For the binary32 neighbors and exact value of
10⁻⁶ m³, native storm delivery was 0, 0 and 1.000000083×10⁻⁶ m³. Rust
delivers all three positive amounts and zero at zero. The cutoff has
no identified physical basis. The pinned 36 m³ cold WSHCHR case opened
with 23.795576 m³ and reported 58.539654 m³ out, zero closing and
+1.255922 m³ residual. The dated Rust pulse starts empty and accounts for
36 m³ as export plus storage change at the head and either side. The
pre-correction Rust first-hour test accounted for 39 m³.

The separate [upstream matched-input replay](../20261216_grand_lake_balance/package.md)
compares Rust `8081723` and Forest `c44393b5`, then Rust `8b8394d` and
Forest `f8152d72`. Each pair matched all 365 openings and 52,560 endpoints
for the original 80 mm deck. Total outlet fell from 9328.806521 to
9048.814939 m³ and annual residual changed from −280.040218 to +0.000574
m³. These are historical pairs. The revised branch uses the independently
checked supply integral and physical opening stock.

[Generated layout checks](controls.py) compare batch and direct writes,
readbacks and both routing options. The old binary rejects 2.2 with
HBP-E-004. It still reads generated 2.0 and SRC3 2.1 with identical
boundary CSVs. The revised router rejects explicit hourly sediment on both layouts. The daily deck delivered 90.130721 / 90.130727 m³ at the outlet
(point / average). The nine-storm SRC3 case with return-only day 1 and
mixed day 4 delivered 66470.196786 / 66470.196751 m³. Maximum absolute
daily balances were below 0.000004 and 0.000477 m³ respectively.

Paired 2.1 retains the shared daily mixture and six uniform steps per
hour. It cannot recover finer timing. With that fixed pass the revised
outlet still exported 24.264637 kg by 23:30. Regenerate from the original
inputs for MR-10 timing. Daily and SRC3 storm reconstructions assume day
start. Slow volumes are uniform. See the [reader matrix](../../run-files/v1/watershed.md#source-timing).
There is no downgrade writer for paired 2.1.

### MR-12 water and sediment

[MC4](../../../src/channel.rs) integrates inherited endpoint pairs by
trapezoid and source means by rectangle. Only the volume part of the
head update changes. The KX boundary term remains. A new grid interpolates
the profile, preserves the endpoints and distributes the difference
between carried water and its new K-weighted storage by cell length.
On the 101-cell limit, 2KX ≤ Δt prevents a negative first coefficient
from propagating alternating flow across an unresolved reach. At 0.00259
m/s the wave travels about 9.3 m in six intervals on a 5 km reach. The
7.2×10⁻⁵ m³ trace and its controls stay in storage, replacing the native
7.19285745×10⁻⁵ m³ at the center. The six-day resolved native hydrograph
and the 6 m trace recession still pass.

A 6 m reach exposed another cut dependence. Whole-day MC4OUT scaling
gave 0.06329151 versus 0.05759606 m³/s at the second sample of the same
two-step pulse. Negative raw rates now reduce subsequent positive
ordinates on that grid. Accepted rates reserve the next half-interval
using available water. The [fixed-grid regression](../../../src/channel_interval.rs)
moves the cut through two 60 m³ steps on 6 and 894 m reaches. The next
72 rates match within 144 REAL epsilons of the 0.1 m³/s input scale.
Storage and five exported masses match exactly at each step.

[Channel soil](../../../src/continuous/channel_water.rs) uses local GRNA
excess, hourly winter releases with gaps and actual arriving water.
TRNLOS and QINF still estimate potential from duration. An empty step
cannot pay it. Saturation bypasses the latest withdrawals within the hour,
with older soil return at hour close. Drainage follows its receiving hour.
The first control leaves 10.112534 m³ demand unmet over the year. Day 59
of the midnight case has 364.822449 m³ in, 21.432283 m³ net loss,
105.781487 m³ out and 237.608675 m³ carried. Day 60 has a small net
return of 0.000059 m³. The independent soil check starts with measured
opening water in the unit control and compares consecutive Parquet
stocks from day 2 of the replays. Four 0.1 mm winter traces on days
56, 337, 348 and 356 are excluded under MR-02. Maximum errors were
0.001473 mm for soil and 0.0000037 mm for snow.

The first 600 s in the first case originally exported 0.083342 kg at
0.01689049 m³/s. The corrected hydraulic front stores all 11.092854 m³.
Immediate dry deposition would have stranded 0.088362 kg. In the
[conservative test](../../../src/channel_storage.rs), a zero outlet with
1200 m³ remaining holds all five classes. Two 600 m³ releases export
half each with settling and incision disabled. Production mixes incoming
and opening suspension by volume, holds the fraction remaining in the
water and subjects throughflow to bed exchange. A dry bed receives grains
left without water. This well-mixed approximation needs field validation.

The regenerated midnight event has zero outlet kg through 23:30.
The first export ends at 23:50 with 0.538227 kg. Day 59 receives
417.153080 kg, detaches 0.258618, releases 0.181976, deposits 82.162399,
exports 37.111693 and carries 298.319581 suspended. Day 60 opens with
that exact stock and closes with 0.000007704 kg. The year receives
13653.822838 kg, detaches 0.258618, releases 15.302377, deposits
8179.018585 and exports 5490.365247 kg. The dry tail leaves less water
than two 600 s intervals at the smallest positive binary32 rate.

### Full histories and limits

[Independent audit](audit.py) reads the CSV intervals and Parquet stocks
by year and Julian day. The table shows the largest daily outlet change
for each default run and period totals. Values are rounded here to six
decimals. Water first changes on day 1 of both histories. Sediment first
changes on day 1 or 59 respectively. Fixed 2.1 and regenerated 2.2 agree
to the shown precision in the first case.

| Case and quantity | Day | Parent → revised on that day | Parent → revised year |
| --- | ---: | ---: | ---: |
| First, m³ | 1 | 234.242218 → 200.782791 | 4094.964620 → 4065.101948 |
| First, kg | 1 | 0.500053 → 0.491832 | 0.500053 → 0.491832 |
| Midnight 2.1, m³ | 60 | 2829.159912 → 2846.619385 | 6046.372243 → 6065.647255 |
| Midnight 2.1, kg | 60 | 4820.473372 → 5011.686531 | 4921.875822 → 5098.787671 |
| Midnight 2.2, m³ | 60 | 2829.159912 → 2982.567383 | 6046.372243 → 6065.647177 |
| Midnight 2.2, kg | 60 | 4820.473372 → 5453.253554 | 4921.875822 → 5490.365247 |

Both revised sampling modes give the same values on these paired inputs.
For interval averaging the parent first-case annual outlet was 4094.919168
m³ with the same kg. Parent midnight day 60 was 2829.229980 m³ and
4820.519973 kg, year 6046.535780 m³ and 4921.922423 kg.

| Reported water residual, m³ | Largest day | Signed value | Year |
| --- | ---: | ---: | ---: |
| First, both passes | 3 | −0.00001216 | −0.00002244 |
| Midnight 2.1 | 60 | −0.00003628 | −0.00006710 |
| Midnight 2.2 | 60 | +0.00008983 | +0.00005866 |

Allow four binary64 epsilons at supplied volume per step, 144 REAL
epsilons on daily transferred amounts and the integrated subnormal
resolution. Soil and snow allow four REAL roundings per hour at supply
scale. Independent bed and mobile checks allow four binary64 operations
per step at total mass scale. Each step and date also checks the five
classes internally. Across both sampling modes and the calendar extension,
the largest reconstructed step error was 1.06×10⁻²² m³, daily error
0.0001221 m³ and class/origin error 1.82×10⁻¹² kg.

The [calendar run](controls.py) repeats the timed sequence on the
2020–21 calendar with additional 80 mm storms at 23:30 on each last
date, lasting 1800 s. Day 59 enters leap day and day 366 carries
3304.313205 kg into January 1. After 731 dates, 15605.387759 kg have
left the reach. The unfinished final report retains 1061.404937 m³
and 3330.973674 kg suspended, separate from hillslope and bed stocks.
The MR-19 equivalent breakpoint replay matches all 365 daily and boundary
rows, 52,560 steps, 3,650 class rows and 365 budgets exactly.

The [winter replay](../20261216_mr02_winter/routed.py) retains 101 mm
of dated input and 1 mm pending. Outlet water first changes on day 1,
also the largest difference, 72.833900 → 69.120697 m³. Annual outlet
is 7993.834768 → 7988.797987 m³ and annual residual −0.253035 →
−0.000015 m³. Day 24 changes from +4.974892 to −0.000013 m³ residual.

[All five histories](histories.py) use the [prior deck inventory](../20261216_mr05_mr06_pass/histories.csv).
Daily, element, outlet and boundary CSVs match byte for byte over 25,567
OFE-days. Maximum and total upstream changes are zero at printed precision.
SI daily HBP matches. McCall, McMinnville, rotation and sprinkler hourly
files change at byte 11 (schema minor). Readback against terminal geometry
passes for each history with the MR-05 rounding bounds. Largest surface
difference is McCall 5/85, 21141.170493 → 21141.167969 m³, full totals
178195.329246 → 178195.320408 m³. Largest sediment difference is road
2013/271, 218.53496503932263 → 218.5349650403283 kg, period
1414.450517452474 → 1414.450517452792 kg.

These checks establish conservation and timing on the stated grid.
Production MC4 still selects its reference discharge and spacing by date.
The fixed-grid result does not prove identical travel times under a
changed grid or altered soil and management. The empirical potential
loss and mixed-reach residence model remain uncalibrated. There is no
substep resolution inside a 600 s report, general restart, routed pond
support or watershed chemistry here. MR-14 verified report dates, tied peaks and terminal inventories. Native Forest and its published binaries remain unchanged.
