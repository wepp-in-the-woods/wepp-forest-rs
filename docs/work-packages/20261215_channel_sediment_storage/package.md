# Channel sediment storage and remobilization

**Enabled for paired hourly HBP passes · 15 December 2026.** The [initial trial](report.md) exposed a strong deposition response at unit coefficients. The [follow-up calibration](calibration/README.md) varies precipitation first, then settling, remobilization, erodibility and critical shear. Both output formats use the same sediment equations.

## Why this matters

The [Blackwood delivery check](../20261215_channel_armoring/flow/README.md#how-much-hillslope-sediment-reaches-the-outlet) recorded zero channel deposition during the eight later unmatched windows. With channel erodibility set to zero, 263.544 t of hillslope input yielded 263.544 t at the outlet to three decimals. The [constant-flow test](../20261215_channel_armoring/flow/README.md#controlled-test-of-the-settling-rule) showed how a subcapacity pulse passes through. That is evidence about the solver. The amount and size distribution of sediment stored in the field remain unknown.

At Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b, [Bed](../../../src/channel.rs) remembers erosion geometry. [Exchange::add](../../../src/channel_interval.rs) classifies the sign of a mass change within a routing phase. Neither records what remains of a deposited pulse. The [interval solver](../20261215_interval_channel/package.md) hands sediment downstream within the same step. Pinned openWEPP ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2, crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly.rs, ws11_route_interval_sediment, uses that same transfer convention. A deposited stock is different from suspended material retained in transit.

## Accounting contract

Track dry kg separately for each particle class. The production watershed currently uses five. Start with one mobile bed inventory per reach, allocated once across the reach. Preserve the following distinctions through every confluence.

| Original source | How it enters the simulation |
| --- | --- |
| Pre-existing loose channel material | Zero at cold start. Only the independent accounting example uses a nonzero initial source. |
| Hillslope delivery | Mass crossing the hillslope–channel boundary from the existing passes. |
| Fresh channel substrate | Newly detached material debited from the existing erodible geometry exactly once. |

A source tag stays with the mass. Remobilization transfers mass from stored material to moving material. A hillslope grain can be deposited and remobilized repeatedly and still be attributed to a hillslope at the outlet. Track a second flag for whether exported material has passed through storage. Record the original source for each release. The implementation tracks two origins and first passage versus previously stored mass. Individual contributor IDs and storm tracers are outside this trial.

For each reach, class and origin, let B be loose bed stock, I upstream plus local supply, E fresh erosion, R remobilization, D gross deposition and O outgoing mass. Without suspended carryover, require both balances at every step.

```text
B_end = B_start + D − R
O     = I + E + R − D
B_start + I + E = B_end + O
```

Across the network, internal transfers cancel. Across a reporting period, compare initial stock plus hillslope delivery and fresh channel erosion with outlet export plus final stock, explicitly accounting for boundary sinks such as ponds where applicable. If suspended carryover is added, include its initial and final mass. Never infer gross D and R from the sign of their difference. Do not sum release events as unique sediment yield.

### Initial conditions and inputs

Keep `pw0.chn` at **99.1** with no extra records. The storage model initializes loose material to **0 kg per channel and class** once at the start of the simulation. Fresh substrate remains erodible under the historical erodibility, shear and depth rules in [Bed::rate](../../../src/channel.rs). The 900 m erodible depth in Blackwood is a limit on incision. Converting it into loose material would invent a second source.

Deposits persist by origin across dry steps and calendar boundaries. An in-memory copy of the inventory preserves both tags. There is no watershed checkpoint reader or writer. The study reports stock at the start of scoring separately. An empty cold start is an assumption about unobserved loose sediment. The reset control tests the effect of discarding six years of deposits. A future dated format can supply measured initial stocks by channel and class if needed.

### Run and calibrate

```sh
cargo build --release --locked
target/release/wepp-forest-rs watershed "$BLACKWOOD/runs/pw0.run.toml" "$NEW_OUTPUT" --threads 8
```

Use a fresh directory and paired hourly HBP 2.1 passes. The hard-coded BED_STORAGE constant in channel_interval.rs is true. No process flag is required. The historical daily comparisons and passes without paired events retain daily routing. Automatic routing detects the first surface event on each hill and rejects a mixture of paired and unpaired events. When all hills are dry, minor version 1 uses interval routing unless the layout was specified as Forest sources. Request detailed exchange ledgers in the watershed run file for either output format. Parquet reports the same export and fresh erosion with its existing schemas. The annual delivery ratio can include material stored in earlier years in the numerator. Neither the pass format nor the channel file changes. No impoundment routing or suspended carryover is included.

The [watershed run file](../../run-files/v1/watershed.md) replaces the
historical `channel_sediment.txt` sidecar. Omit the input table for unit
defaults or supply both coefficients. Select each report independently.

```toml
[inputs.channel_sediment]
settling_factor = 1.0
remobilization_share = 1.0

[outputs.channel_sediment]
budget = "sediment_budget.csv"
storage = "bed_storage.csv"
steps = "sediment_steps.csv"
```

* [Interval routing](../../../src/channel_interval.rs) uses hourly sediment shares, the same accepted 600 s water flows and the same-step confluence convention. A dry reach stores all arrivals and releases nothing.
* [Reach calculation](../../../src/channel_storage.rs) uses one well-mixed section per reach, bed slope, mean outlet discharge and wetted width from the existing hydraulic section routine. The wetted plan area A equals reach length times that width. Local side and head inputs receive the same exposure. The historical ten-section profile and its outlet control remain in the reference modes.
* A shear budget in dry kg is K × positive excess shear × A × step duration with the existing conversion from lb. Write that budget as B. The maximum mass remobilized is min(opening stock, remobilization_share × B), in proportion to each class and origin. This share must lie in [0, 1]. A smaller share reserves more of B for fresh erosion when deposits are abundant. A thin bed can be exhausted even at a small share. Pass the remaining fraction and maximum rate to DCAP. Apply the actual incision and widening to the representative section once. Split fresh erosion by the normalized channel soil fractions. K = 0 makes the loose bed immobile too.
* For fall velocity w, shear velocity u★ and discharge Q, the trial effective settling speed is v = w² / (w + 0.4 u★). Here u★ is the square root of shear divided by water mass density. The coefficient 0.4 is the von Kármán constant. The interpolation is an experimental assumption. A steady mixed mass balance with export Q times concentration and settling vA × settling_factor times concentration sends Q / (Q + vA × settling_factor) of available load downstream. The nonnegative settling_factor scales the effective area for this transfer without changing the hydraulic geometry or shear budget. Limit that export by the class Yalin capacity integrated over width and time. Apply the same fraction to both origins within each class. The balance becomes a deposit, accessible from the next step onward. A released grain can settle again in the same reach.
* `bed_storage.csv` gives one row per day and class for each selected element in `chan.inp`. Element **0** is the network total with internal transfers canceled. All masses are dry kg. The `in` columns include local input. The `out_stored` columns are subsets of `out`. A channel-origin grain keeps its origin in other reaches. The `fresh` column counts local substrate removal once. `sediment_budget.csv` adds `released_kg` to the network balance. Its residual is hillslope input + fresh + released − deposited − outlet. The `detached_kg` entries in this mode describe fresh erosion only. Use the separate bed ledger to check the change in storage. `sediment_steps.csv` records all 144 daily outlet flows and class exports.

### Particle routines

[Transport capacity](../../../src/channel_capacity.rs), [reach sediment routing](../../../src/channel.rs) and [exchange accounting](../../../src/channel_interval.rs) now take the class count from the arrays. Diameter, specific gravity, detached fraction and fall velocity stay paired with each class. The capacity tests compare one class with ten identical classes and permute three distinct loads and their properties together. A reach test puts 100 kg in class ten alone. With fresh erosion disabled, both the daily and interval routines deposit part of the pulse and export the remainder. No other class gains mass.

The production pass reader, channel soil calculation and outlet reports still use five classes. Custom classes require a common definition or a conservative mapping across hillslopes and reaches. NSERL source in DEP e2609d9e67757f667c603e01048e8f9890ef657c, `src/wepp20240930/pmxprt.inc` and `prtcmp.for`, allows up to ten classes, with detached fraction, diameter in mm, specific gravity, clay, silt, sand and organic matter. Rust does not read `partsize.dat`.

### Five-class replay

Compared the working tree with Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b using the [Blackwood forest assignment](../20261215_blackwood_sources/forest/README.md), the same 586 hourly passes and all 306 channels. Daily routing produced byte-identical `chan.out`, `chanwb.out` and `water_events.csv` over 4,749 days in 1980–92. The largest daily differences in outlet volume, peak and sediment were zero at file precision. The daily CSV sums to 304,801,323.244 m³ and 18,593,002.226 kg, including 1,051,792.879 kg detached within the outlet reach. This control verifies the unchanged historical daily calculation.

Use the reference directory as BLACKWOOD and a fresh output path as REPLAY.

```sh
cargo test --workspace --locked
cargo build --release --locked
# Use format = "text" and omit the two channel_sediment tables in daily.run.toml.
target/release/wepp-forest-rs watershed "$BLACKWOOD/runs/daily.run.toml" "$REPLAY" --threads 3 --sediment daily
diff -rq "$BLACKWOOD/routed" "$REPLAY"
```

## Reproduce the initial comparisons

Start with the completed [armoring study](../20261215_channel_armoring/package.md) scratch tree, including its [zero-erodibility delivery replay](../20261215_channel_armoring/flow/check_delivery.sh). The comparison uses the replays at Rust fa2d8a371cdccb4abfd1366c36e5608a3b18e50b and these working-tree changes. No change to native Forest or the pinned openWEPP source was made.

```sh
# The instrumented study patches source from the pre-TOML revision.
git worktree add --detach "$NEW_WORK-source" 1cd46bb5
cd "$NEW_WORK-source"
bash docs/work-packages/20261215_channel_sediment_storage/run.sh "$STUDY" "$NEW_WORK"
```

[run.sh](run.sh) replays the full histories and builds the pre-storage hourly comparator from the pinned Rust revision in scratch. The standard daily files and original zero-K delivery table must match first. [controls.py](controls.py) builds the capacity-only and 300 s sensitivity cases in scratch. [allocation.py](allocation.py) checks class budgets, reversed priority and an empty stock on 1 January 1986. These substitutions have no CLI flags. [spatial.py](spatial.py) accumulates every Blackwood reach and class across the full history in a separate instrumented build. [geometry.py](geometry.py) converts the final stock to an equivalent bed thickness using mapped dimensions and DCAP density. [analyze.py](analyze.py) checks the calendars, identical water, daily hillslope loads, interval sums, carryover by class and origin, gross exchanges and nonnegative masses, then scores fixed and newly detected windows. [plot.py](plot.py) uses the resulting CSVs. The case names `mobile` and `mobile0` denote storage with the reference K and zero K. `hourly0` and `daily0` are the corresponding zero-K controls.

The tests exercise dry deposition, a later release, repeated storage, exact depletion, a source-free subsequent pulse, failed trial rollback and a midnight confluence with mixed origins. The three-reach integration test compares one and eight workers and verifies the unchanged water files. Bed geometry and the loose stock are separate. A changing width affects exposure and does not rescale kg already in storage.

## Independent check

[check.py](check.py) is an exact-arithmetic accounting example with prescribed transfers. Run `python3 check.py /tmp/tahoe-source-check.csv` in this directory and compare with [example.csv](example.csv). The empty-start check detaches 2 kg of fresh substrate, exports 1 kg, stores 1 kg and releases it on the following step. The CSV also tests a hypothetical preloaded bed. An initial 6 kg receives 8 kg of hillslope input and 2 kg of fresh erosion. Half of the new load deposits. A dry step retains 11 kg. A later flush exports 6 kg initial, 4 kg hillslope and 1 kg substrate. The next flush releases nothing. Total export is 16 kg, including 11 kg remobilized. Impossible releases and deposition are rejected. This verifies bookkeeping only.

**Next action.** Follow the [joint calibration results](calibration/README.md). Compare the predicted bed texture and inventory with independent observations as they become available. Keep deposition and remobilization active during calibration.
