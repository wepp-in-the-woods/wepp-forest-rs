# Stage 2A.2 · Conservative water state

**Complete locally.** [Decision and next action](decision.md) · [Evidence and reproduction](methods.md).
The bounded conservation gate passed. A06 remains held.

Started 21 December 2026 on `feature/distributed-hillslope-hydrology`.
Parent `0269870af97f029c23c6939b1f008f1acaa42525` has the
[H06 model and H08 evidence](../20261221_hydrology_hardening/decision.md).
Follow the [physical requirements](../../requirements/distributed-hydrology.md)
and [cost and conservation rules](../../requirements/distributed-hydrology-performance.md).

Forest REAL parity is retired. Give each distributed inventory one persistent
f64 owner and post each accepted transfer on both sides before projecting
reports. Keep process order, equations, source and management clocks,
upwind law, product contracts, exclusions, defaults and unselected Rust bytes.
Speed justifies purposeful memory use, even a tenfold footprint is deployable.
Retain H04 buffers and contiguous history. Measure RSS with time. Keep
diagnostic controls in scratch. No new settings, Forest edits or publication.

## Sequence and gates

1. W01 reproduce the [matched stock failures](../20261221_hydrology_hardening/precision.md)
   on 1641 and 485 and locate narrowing before changing calculations.
2. W02 carry liquid through all mutations, hour 24 ET and calendar boundaries.
3. W03 reconcile precipitation, interception, winter, soil, wave, transit and
   external losses with committed stocks. No balancing flux or cutoff.
4. W04 test physical boundaries, consumers and unselected compatibility.
5. W05 repeat the [frozen protocol](../20261221_hydrology_architecture/protocol.md)
   from day one on [eight cases](../20261221_hydrology_architecture/cases.csv)
   at fixed 32, 5 m and 20 m. Reconstruct external net flux minus stock
   change for each focus, adjacent week including partial weeks and union.
   Require ≤10⁻⁷ relative to max(supply, spend, absolute stock change) for
   water, five sediment classes and total. Use derived absolute bounds at
   zero and retain local checks, bed, transfer and species reconciliation.
   Time the five development decks against native hourly Forest, parent
   and unselected Rust with all consumers on one pinned worker, warm-up
   and three alternating rounds. Target 2× native, limit 4× per deck.
6. W06 record decision and blockers. Leave mesh selection to 2A.3 and
   optimization to 2A.4. A06 stays held. Exclude archive, H2637, P181,
   solver comparisons and adoption.

### W01 complete

[Ownership and sources](ownership.md). Manifest and native hash matched.
On the H02 matched build `beda8975`, [baseline.py](baseline.py) reproduced
every frozen matched value. Year 11/066–072 on 1641 had zero supply,
−0.00015233571450107286 m³ on 0.4962073672329104 m³ and 168 unchanged
OFE 2 postings. Identical inputs with wider percolation gave +5.43e−14 m³
posting error. On 485 the −5.511405147311962 m³ union includes
−3.13749035 m³ percolation and −2.36031107 m³ subsequent drainage.
Reject H02's restart from rounded layers. W02 carries stocks through both.

W02 preparation moved the shared simulation and stock reader to
`src/continuous/driver.rs` so the water calculation can be specialized
once at dispatch. No arithmetic changes. All 402 library tests passed
and the relocated subhourly patch applies.

### W02 column

The existing trial selector now dispatches once to the same driver and
water modules compiled with a different depth type. This keeps the
unselected and channel calculations at their existing precision without
duplicating equations or maintaining parallel stocks. The inventory
includes the fine frost mesh during winter exchange. Ordered WQ transfers
carry the actual debits. Retain the SWU small-request test before
withdrawal. Remove stock clearing and flooring only on the trial.
All 402 existing library tests passed, then both new donor and trace
tests passed in under 0.01 s. W03 covers rain, interception
and reporting boundaries.

### W03 integrated model

The trial carries precipitation, interception, pending melt, ice, ET,
groundwater and surface transfers in metres through the ledger boundary.
The hill reads the six physical loss terms before millimetre projection.
Recompute rounding bounds with binary64 unit roundoff. Preliminary fixed
runs completed on all eight histories. Library tests passed (404) and the
clock patch applies. W04 and W05 cover process edges and
independent reconstruction with a scratch observer.

### W04 process checks

Pin `716195208cb3180badb45b9b36b46099d9d30dee` for the builds.
411 library tests passed in 6.69 s including both precisions of the
freeze/thaw cycle, a leap-year storm with half the input pending until
hour 1, subnormal carry and frozen saturated tile, lateral and toe
withdrawals. Existing unequal-width, dry, recession, sparse arrival,
HBP, erosion and transport fixtures run alongside them. The new tests
catch erasure of positive stores and loss of flux identity.
WB11 in openWEPP ce22bcd2
`hydrology/support_helpers_mod/coupling/frost.rs` snaps geometry within
10⁻¹² m of both endpoints. Physical rationale unknown. At the lower
boundary this can clear ice and at the upper boundary it can remove
open water. Compare both stores just below, at and above each cutoff.
Only clamp to physical geometry in the trial. See W05 for production histories,
consumers and costs.

The workspace gate exposed one obsolete cross-precision identity in
`tests/timed_rain.rs`. The parent passed that test. In the two-year
all-snow fixture, only two columns differed. At 1/059 on OFE 1, SWE
changed from 1.0000001 to 1 mm. On 1/032 soil storage changed from
271.7172 to 271.71716 mm. Check every distributed row against cumulative
snowfall and invariant soil, keeping the other fields equal. Both OFEs
finish with 13 mm in the pack and 3 mm pending from 16 mm. The updated
workspace suite passed. All eight unselected histories match parent
daily CSV, HBP, interchange and requested chemistry bytes.

### W05 qualification complete

[Methods and column definitions](methods.md) · [Manual replay](replay.sh)
· [Budgets](budgets.csv) · [Clean timings](scores.csv).
All 24 histories completed. No misses across 11,124 adjacent weeks,
36 focus windows and 24 unions for each of seven quantities. In the
[first hour on 485](pair.csv), the earlier kernel reproduced both H02
stocks and fluxes exactly. Matched percolation error fell from
−2.18733e−9 m to zero. Starting drainage from the same stock of
0.23928571184388092 m gave −1.75794e−9 m versus −5.56e−18 m.
See W06 for numerical differences and remaining gates.

### W06 complete

[Decision](decision.md). Accept bounded conservation. Carry the water
calculation into spatial convergence in 2A.3. Hold A06. Keep the
1143 onset change and the P11 cost overrun open. No mesh selection,
archive replay, adoption or publication here.

The aggregate source review and following checks passed. Workspace tests
had 640 passes and four ignored. Both selected Parquet checks, 59 Python
discovery tests, four clock tests and seven opt-in harness checks passed.

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
cargo build --release --locked
WEPP_DISTRIBUTED=1 cargo test --locked --test parquet -- pollutant_confluence two_headwaters
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" uv run --locked python -B -m unittest discover -s tools
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```

The syntax-checked replay script consolidates commands executed in
stages. A second reduction of all histories reproduced all nine
balance and prediction tables byte for byte. Timings were taken once
under the frozen protocol. Only tests and documentation followed
the measured model pin.
