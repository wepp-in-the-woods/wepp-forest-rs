# GW4 · When does recharge return to a reach?

**28 December 2026 · Isolated storage checks passed · Review before GW5**

[Groundwater package](../package.md#gw4) · [Daily equations](../../../requirements/groundwater.md#4-daily-conservative-update) · [Rust implementation](../../../../src/groundwater.rs) · [Regression tests](../../../../tests/groundwater.rs) · [Replay](#reproduction)

## Decision

Retain the daily stores as the candidate for the first connected comparison.
Proceed next with the isolated hillslope writer. Keep the hourly calculation
as a diagnostic. The daily equations conserve water, but a store that fills
during a storm can shift most of one day's local groundwater inflow into
the next day. Test that timing against channel intake and sediment before
adoption. Avoid calibrating spring fraction or bed erodibility to absorb it.

The calculations below stop at the groundwater boundary. The two reach
numbers are one-based channel rows. Daily volumes are local spring plus
previous spill **before** channel intake. They exclude runoff, interflow,
upstream arrivals and regional gain. No streamflow, shear or sediment
change can be inferred from these numbers alone.

![At Blackwood the hourly series rises early on February 5 and the daily series rises on February 6. At Cedar the hourly series rises on October 26 and the daily series catches up on October 28.](timing.png)

[Hourly values around midnight](midnight.csv) · [Daily windows through seven days after each event](events.csv) · [Largest absolute differences](extremes.csv) · [Full-history balances](timing.csv)

### How large is the timing effect?

| Reach and date | Daily (m³) | Hourly (m³) | Daily less hourly (m³) |
|---|---:|---:|---:|
| Blackwood 261, 5 February 1996 | 21.472 | 147.631 | −126.159 |
| Blackwood 261, 1 January 1997 | 154.153 | 153.962 | +0.191 |
| Cedar 371, 15 September 1988 | 44.952 | 32.952 | +12.000 |
| Cedar 371, 27 October 1994 | 37.927 | 44.652 | −6.725 |
| Cedar 371, 25 November 1999 | 44.958 | 44.652 | +0.307 |

On 5 February the Blackwood hills supplied 158.077 m³. The daily store
released 15.697 m³ from the spring and 5.775 m³ of previous spill. It
queued **138.456 m³** for 6 February. The hourly calculation had only
5.729 m³ pending at midnight. The daily case admitted the full queue
on 6 February and queued another 138.456 m³. The two release rates
converged while a large difference in pending water persisted. During the
January 1997 flood the reach had already filled. Comparing only that flood
would have missed the onset error. The Cedar September example shows the
opposite sign when recharge drops.

| Timing check | Blackwood Rule | Cedar Map |
|---|---:|---:|
| Mean extra wait to enter storage, weighted by recharge | 11.48 h | 11.50 h |
| Mean absolute daily difference, finite capacity | 4.326 m³ | 0.341 m³ |
| Mean absolute daily difference, capacity never binds | 0.608 m³ | 0.014 m³ |
| Largest absolute first-hour difference, finite capacity | 5.285 m³ | 0.432 m³ |
| Spill as a share of local groundwater admission, daily case | 67.41% | 43.17% |
| Cumulative local difference as a share of recharge, finite capacity | +0.218% | +0.601% |

Changing the clock also changed the split. A full store that refills
hourly sustains more ordinary drainage. Across the histories the daily
calculation sent 28,471 versus 29,403 m³ into the regional store at
Blackwood and 55,228 versus 57,917 m³ at Cedar. The daily calculation
therefore supplied more local water. Closing stocks explain the remainder.
These sensitivities depend on the illustrative capacity. The return
fraction of 0.8 applies only to ordinary drainage. Spill can dominate
local supply independently of that fraction.

### What changed in the experiment?

The observer on Forest-RS `5caff6c2` records D6 bottom drainage before
the historical reservoir. All four full-history HBP 2.2 outputs matched
their archived D7b SHA-256 digests byte for byte. We chose the reaches
receiving Blackwood hill 101 and Cedar hill 1 and included the other
local hill in each case. The complete structure and slope files supply
the joins and reference footprints. These are two local tests, each with
its own diagnostic aquifer, with no upstream routing or channel recharge.

| Control | Dates inclusive | Hills | Unique hill area (m²) | Length × width (m) | Capacity (m³) |
|---|---|---|---:|---:|---:|
| Rule, reach 261 | 1980–2025 | 101, 102 | 11,683.760 | 312.4 × 1.1 | 206.184 |
| Map, reach 371 | 1980–2003 | 1, 2 | 47,892.047 | 120 × 4.6 | 331.200 |

Both tests start empty on 1 January 1980 and include startup in the
statistics. No preceding days were skipped. We retained the archived
hillslope forcing, soils, frost and management. For the timing test we
borrowed 0.6 m drainable depth, T = 10 days, f = 0.8 and a = 1/6 mm⁻¹ d⁻¹
from the [GW2 examples](../gw2/controls/pw0.run.toml). These values have
no site calibration or default status. A second capacity larger than
total cumulative input isolates the effect of overflow.

- **Daily** uses the [GW4 code](../../../../src/groundwater.rs) at
  `c0526141`. Opening groundwater drains once. Hillslope drainage enters
  at day close. Spill enters the next day uniformly with spring flow.
- **Hourly** repeats the analytical equations with a 1/24 day step.
  Actual modeled recharge enters at each hour close. Overflow enters the
  next hour. Both methods use opening regional storage for recession.
- **Midnight** repeats the hourly calculation while holding all hillslope
  supply until hour 24. Its daily local volumes match the daily method
  to within 2 × 10⁻¹³ m³ mean absolute difference in every history.
  Exponential recession composes exactly over the day when there is
  no intervening supply. The daily discrepancy comes from delaying
  recharge. The distribution of pending spill also matters within a
  day. Releasing a whole day's queue in the next hour creates a large
  artificial pulse. This is a timing control only.

The additional wait counts from each completed hour to midnight. It
measures admission to storage, not a delay at the gauge. The hourly
comparison is a finer calculation with the same assumptions. Neither
series is an observed groundwater record.

## Channel soil acceptance

The [wet bed probe](bed.patch) exercises the actual channel soil
percolation calculation in a scratch build on the [inactive-footer
7778 profile](../gw2/controls/pw0.sol). It intercepts the potential
before the bottom debit. The receiving capacity is 1 m³ over 1,000 m²,
with f = 1. The empty and partly available cases use T = 10 days. The
latter starts full and gains room as its spring emerges. The blocked
case starts full and uses T = 10²⁰ days to leave less than one
representable soil increment free. All start with a wet bottom and dry
top layers. We supply 1 mm to the upper layers once in hour one.

| Receiver | Potential in hour 1 (m³) | Accepted in hour 1 (m³) | All 24 hours (m³) | New spill (m³) |
|---|---:|---:|---:|---:|
| Initially empty | 0.500000 | 0.499994 | 0.999995 | 0 |
| Spring frees space | 0.500000 | 0.003964 | 0.095159 | 0 |
| No usable space | 0.500000 | 0 | 0 | 0 |

The [measured debits](bed.csv) exactly equal credited volume at the
stored stock precision. The upper layers retain 1.000000047 m³ in
every case. The probe prescribes water reaching the column. Surface
intake under WSHIRS remains a separate GW6 question.

The bed stores liquid depth in binary32. The receiver accounts in
binary64. If rounding the new bed depth to nearest would withdraw more
than the potential or available space, retain the next higher
representable depth. Credit the difference between the actual before
and after stocks times area. Never clear a trace stock on this path.
The sub-increment remainder stays in the bed. Regressions check just
below, at and just above one increment, the 3 mm potential with only
1 m³ free, and repeated partial debits. A full queue cannot provide
free space. Only deep seepage and spring volume already released do so.

## Independent checks and restart

- The worked 100 m³ example with 40 m³ recharge closes at 120 m³,
  leaving 10.4837418036 m³ pending. Spring and seepage are 7.6130065571
  and 1.9032516393 m³. Over 500 m² the regional store starts at 3 m³,
  releases 1.5 m³ and ends at 3.4032516393 m³. With f = 0 the spill
  remains unchanged. It reaches the stream the next day even without
  spring discharge.
- The [GW2 vector](../gw2/keys.json) records rounded example values.
  The test compares these at arithmetic precision, then round-trips the
  computed stocks as binary64 hex. The resumed and continuous ledgers
  agree exactly on all 366 dates of 2024, including February 29. Full
  restart publication, topology binding and channel state belong to GW6.
- Two unequal tributaries feed one aquifer. Seepage is summed with
  compensation in reach order after the opening aquifer release. A
  separate homogeneous 60/40 split preserves aggregate fluxes and stocks
  across 60 wet and 60 dry days. The accepted 144 interval volumes sum
  back to each local source and regional release with the last interval
  taking the remainder.
- The [matched dry recessions](recession.csv) begin at 6 mm and 6 mm/day.
  The equivalent linear continuous rate is 1/day. After seven days the
  linear store holds 0.00547 mm versus 0.75 mm for quadratic recession.
  A longer tail alone cannot establish the regional law.
- [Independent Decimal calculations](analyze.py) use 60 digits and
  exponential survival, including the original hourly inputs. Over
  51,136 reach-days across both capacities, the largest state or flux
  difference was 1.26 × 10⁻¹² m³ or less. The largest absolute daily
  balance residual was 2.07 × 10⁻¹³ m³ or less. Full-period closure
  including final pending water stayed within 6.43 × 10⁻¹⁰ m³.
  The test scales each bound by the water involved and γₙ = nu/(1−nu),
  u = 2⁻⁵³, using 24 operations for daily storage accounting and
  48 per elapsed day for the cumulative comparison including hourly
  reduction. These are regression bounds for the evaluated inputs.

## Reproduction

Use the project Python 3.12 environment and Rust 1.92. The manual
[replay script](replay.sh) stages the pinned executable source outside
the worktree. It applies the [hourly observer](hourly.patch), reruns
the four hills from day one, [checks and sums OFE volumes](extract.py),
runs the [isolated Rust driver](study.rs), checks all numerical tables,
and tests the wet column. The two extracted input digests are fixed in
[analyze.py](analyze.py). No run-file option selects the new stores.

```sh
G=docs/work-packages/20261228_groundwater/gw4
B=/workdir/scratch/forest-d7b-83519a07
X=$(mktemp -d /workdir/scratch/forest-gw4.XXXXXXXX)
cargo test --locked --test groundwater
cargo test --workspace --locked
bash "$G/replay.sh" "$B" "$X"
uv run --locked --group plots python -B "$G/plot.py" "$X/results"
```

The nine deterministic regressions took 0.01 s on the development host.
They guard against premature release, charging rejected water, loss of
pending stock and nonconservative subdivision. The locked workspace
passed 746 tests with six ignored. A second clean replay reproduced all six
CSV files and the figure byte for byte. Full histories stay manual. The
[watershed timing budget](../../../requirements/groundwater.md#watershed-runtime-budget)
still requires connected runs. GW4 measures no watershed runtime change.
