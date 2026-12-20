# Watershed routing on extensional-deepness

The Forest dashboard attempt `509606a7-2cbd-49bd-98d1-c79cdf94a415`
ran watershed job `18401238-2ca2-4638-8c79-ab3578eea664` in 2,666.319 s.
The saved generation records `hillslope_threads = 16`. WEPPpy reuses that allocation for the watershed command and passes `--threads 16` to the binary. The archive contains 1,740 hillslopes, 723 channels,
46 years and HBP 2.2. The 12,147,846 channel-days represent 1,749,289,824
600-second intervals. Positive-flow intervals perform two stateful sediment
exchanges over five particle classes.

## Full 46-year result

| Execution, 16 workers | Elapsed | Mean CPU cores | Peak RSS MiB |
| --- | ---: | ---: | ---: |
| Archived RQ watershed job, released 1.3.0 | 44m26.32s | unrecorded | unrecorded |
| Native replay, whole-reach scheduling and shared inputs | 27m05.87s | 7.61 | 1,649 |
| Native replay, six-hour blocks in waves | 16m56.50s | 9.95 | 1,616 |
| Native replay, combined dependency graph | 13m01.99s | 11.00 | 1,601 |
| Native replay, exact flow reuse, balance checks and eight blocks | 9m39.54s | 10.78 | 1,614 |
| Native replay, compact bed sediment and independent mass checks | **8m42.35s** | **10.51** | **1,639** |

All five native runs used the original 46-year inputs and private output on the same network filesystem. The six-hour wave scheduler reduced native elapsed time by 37.5% against the whole-reach revision. The eight-block build saved 25.9% against the four-block dependency graph. The archived RQ time includes wrapper verification and publication. All 13 routed Parquet files from all five replays matched the original production generation by SHA-256. The manifest matched byte for byte. All five native runs emitted identical 716,694 bytes of terminal stock diagnostics (SHA-256 `33932fc41c09ef6284247dc33c8b8a8c27088a88c993bcb66f5cbb2d25938781`).

The first wave-scheduler binary and independent branch rebuild were identical (SHA-256 `fd2a6fcc1ae9e7674b9e0c1f115965be107eb91c83695e8da07535e32fee1978`). Workspace tests passed (595 Rust tests, four ignored, 44 Python tests). The pollutant confluence also produced identical particulate and outlet tables at one and three workers. The performance runs were on a shared dual-socket Intel Xeon E5-2697 v2 host. The branch is local to this investigation.

## Progress

- [x] Create a worktree at main f5817d8. Profile the released 1.3.0 executable on the production input and output filesystem.
- [x] Reproduce the first year with the original inputs and the released hillslope binary. Compare terminal stocks and every routed product at each optimization.
- [x] Implement dependency-based reach scheduling, parallel calculation of hydraulic coefficients, borrowed timing data and caller-owned exchange rows.
- [x] Verify all 13 archived tables and the manifest on the 46-year replay of the first revision.
- [x] Measure shorter-block schedules, native SIMD, unsafe memory techniques and sediment model alternatives.
- [x] Implement four chronological blocks per reach-day and compare first-year Parquet, terminal stocks and a connected pollutant case across worker counts.
- [x] Verify the final block scheduler against the full archived generation.

## Reproduction

Run [pilot.py](pilot.py) with the original wepp directory, a new local
directory and the released executable. It copies the TOML controls, limits
them to 1980, links sidecars and rebuilds all 1,740 HBP files. Run from
the new runs directory. Choose a different existing, empty output
directory for each Parquet invocation.

    cargo build --release --locked
    /usr/bin/time -v -o TIME BINARY watershed pw0.run.toml OUTPUT --threads 16 >stdout 2>stderr
    diff -qr PARENT/interchange CANDIDATE/interchange
    cmp PARENT_STDERR CANDIDATE_STDERR

For the full replay run the same command from
`/wc1/runs/ex/extensional-deepness/wepp/runs`, using a fresh output on
`/wc1/benchmarks/`. Compare SHA-256 of every routed table to the
saved `routed` entries in the original generation and compare the manifest.
The run directory already has production results. Supply a private output
path. Local trial binaries, perf samples and time logs are under
`/workdir/extensional-routing-profile.jquSJU`; the full replay is under
`/wc1/benchmarks/extensional-routing.uFjCNZ/`. The expected [SHA-256 list](full-archive.sha256) includes the 13 tables from the saved wepp/forest-generation.json and the original manifest. From a replay interchange directory use `sha256sum -c /absolute/path/full-archive.sha256` and verify the file set has exactly those 14 names.

## Surprises and discoveries

The [December 14 routing benchmark](../20261214_watershed_scale/package.md)
used HBP 1.0 and predates interval sediment and persistent bed storage.
On the current deck, the first year of water balance, channel and soil
tables reproduces the archived 1980 rows field for field. Holding network,
weather and executable fixed, explicit daily sediment took 9.30 s and
delivered 2,561.54 tonnes at the outlet. The production interval model
took 55.95 s and delivered 231.52 tonnes. The daily and interval water
and soil tables matched. The change of sediment model dominates comparisons
to the old speed result.

The 723 reaches have 97 upstream depths, including 74 singleton depths.
The December 14 real network had 61 depths, including 25 singletons. Its 1,349 hillslopes and 560 channels covered 21 years in 121.11 s at 16 workers (HBP 1.0, daily sediment). The [159-hillslope opaque-fleet test](../20261218_hillslope_batch_performance/package.md) measured hillslope batching.
A 90-day instrumented release replay measured 81.48 s summed across reach
jobs and 10.13 s summed over each day's longest dependent path. The
resulting work/span ratio of about eight is an estimate for whole-reach
jobs. The original level loop used 14.27 s elapsed in those jobs. These
timers include host scheduling and omit ordered report writing.

A 12 s user-cycle sample of the full released run placed 15.1% in
`History::route`, 11.2% in pow, 11.1% in memmove, 8.1% in log1p and 6.7%
in the parabolic normal-depth solve. A separate stack sample placed
10.2 percentage points of 11.0% in memmove underneath interval sediment
history. The candidate sample placed 3.3% in memmove overall and 1.5
points under history. These percentages are shares of sampled CPU cycles.
The first 90 days contained 3,403,350 adjacent equal discharge pairs
among 9,305,010 comparisons. Exact reuse is possible without rounding
or interpolation.

## Decision log

In the first revision, schedule a reach when its last tributary completes. A OnceLock publishes
the complete result to downstream readers. Forest weather, baseflow and
report scans retain their deck order. The calculations for fixed discharge
depend on reach geometry, particles and parameters. Compute those across
changes of discharge within the existing pool. Reuse them for adjacent
identical discharges and for both 300-second exchanges. Allocate, mix and
advance the bed and suspended stocks in the original order.

Share the immutable arrivals and timing arrays by day-scoped references.
Only scalar baseflow needs modification at admission. Fill a caller-owned
five-class exchange buffer and validate it by reference before committing
bed state. The daily reporting ledger carries a different set of fields.
The existing spill-window test now checks the identity of the borrowed
interval array.

## Outcomes and retrospective

One-year measurements on shared Forest, 16 workers unless specified.
Elapsed times and CPU ratios may move with host load. The incremental
trials measured complete native processes with local output. The first
released run averaged 5.78 cores; the candidate averaged 7.67.

| Implementation | Elapsed s | User + system s | Peak RSS KiB |
| --- | ---: | ---: | ---: |
| Released binary | 55.95 | 323.61 | 335552 |
| Dependency scheduling only | 50.07 | 309.23 | 376348 |
| Also reuse shear-dependent transport capacity in the second substep | 48.79 | 313.08 | 376076 |
| Also prepare coefficients for independent flow values in parallel | 39.35 | 287.87 | 384324 |
| Also fill the sediment exchange ledger by reference | 33.58 | 249.90 | 386192 |
| Also borrow the hillslope timing arrays | 34.01 | 260.95 | 385556 |

The combined candidate matched every first-year table, the manifest and
577,883 bytes of terminal diagnostics. Borrowing removes payload allocations
by construction. Its incremental wall-time benefit was below run-to-run
variation. At one worker the release took 290.41 s and the first revision took 191.61 s. The first revision completed the entire 46-year native replay in 27m05.87s and matched the original generation.

### What consumes the time

Each wet ten-minute interval advances the inventory twice. The five grain classes share a finite substrate reserve and a pickup allowance. Shear, transport capacity, normal depth and settling determine the available transport. The exchange solves for turnover, advances suspended and bed stocks, tracks their origins and checks the class balances. The second exchange starts from the stocks left by the first. A day with no new hillslope load can still move stored sediment. In 1980 only 0.315% of reach-days had zero QOFE.

On a 25-day single-worker trace, water took 1.41 s, hydraulic preparation 4.20 s, stateful exchange 6.51 s and finalization 0.064 s. A 16-worker scheduling simulation using those measured costs and zero dispatch overhead predicted 2.118 s for whole reaches, 0.963 s with separate water and coefficient stages, 0.769 s for four sediment blocks and 0.765 s for eight. These are scheduling estimates. The next table uses complete native executions.

### Scheduling and numerical trials

| Option | First-year seconds | Decision |
| --- | ---: | --- |
| Four six-hour blocks, 16 workers | 23.47, 28.43 prototype, 21.78 integrated | Adopt. Water runs by tributary readiness. Prepare immutable coefficients across reaches, then publish six hours of exports per reach. The next reach can start while its parents continue. |
| Eight or twelve smaller blocks, 16 workers | 25.20, 23.52 | Retain four. Extra jobs and boundaries bought little on this network. |
| One, four or twelve blocks, 8 workers | 46.58, 37.35–37.83, 36.00 | Four captured most of the measured benefit at this worker count. |
| Per-block readiness counters vs precomputed waves, 8 workers | 35.59 vs 36.13–36.66 (four), 34.64 vs 34.67 (eight) | Keep waves. A counter and dispatch per completion produced similar wall times. |
| Generic scalar, Ivy Bridge target, hand-written four-lane provenance arithmetic | 34.78–36.32, 34.77–37.00, 36.49–36.54 | All outputs matched. Keep portable Rust. The provenance additions are a small part of the exchange. |
| Four-lane settling exp/expm1 using glibc libmvec | 35.76 vs 34.98 scalar | Seven tables changed. Annual totals hid differences on 299 outlet days (maximum 7.28e-12 kg). |
| Single 600-second exchange | 31.37 | Changes the model. The outlet lost 1.315 kg over 1980, with a maximum daily difference of 0.07158 kg. A separate Grand Lake 80 mm storm also changed (4,816.486706 to 4,816.484327 kg). |
| Daily sediment | 9.30 | Changes the outlet prediction by more than a factor of ten here. |

### Memory and unsafe Rust

| Option in the actual routing loop | First-year seconds | Finding |
| --- | ---: | --- |
| Borrow immutable timing and share completed upstream blocks | 33.58 before timing borrow, 34.01 after | Removes per-hill payload allocations. Filling the large ledger by reference cut the sampled memmove share from 11.1% to 3.3%. Peak RSS grew from 335,552 KiB in the release to 389,036 KiB with four blocks while more reaches had work in flight. |
| Unchecked indexing of prepared interval coefficients | 36.23–38.17 vs 37.50–37.71 | Bounds are established by the sorted change list. The wall-time ranges overlap. |
| Share mutable job slots through UnsafeCell with a manual Sync implementation | 35.98–38.51 vs 37.50–37.71 | Each job is claimed once. Removing its uncontended mutex gave no repeatable gain. Immutable inputs already cross threads through ordinary references. |
| Safe push, spare-capacity write per row, bulk set_len | 37.84–39.22, 37.56–39.56, 37.06–41.35 | No repeatable gain from introducing unsafe initialization. The shipped block buffers reserve 36 rows and push initialized values. |
| Safe upper-bound reservation for change records | 35.48–36.82 vs 37.50–37.71 | Modest on this pair. The filtered length depends on discharge. An exact-length promise would be invalid. Indexed collections already know their output count. |
| Reinterpret pass bytes with transmute | Source inspection | The spill window already reads into typed storage through zerocopy. Compressed HBP requires decoding and validation. There is no redundant type-conversion copy on this path. |

The branch implements its routing changes in safe Rust. The experimental patches, timing data and platform requirements are in the [trial notes](trials/README.md).

### Vectorized normal depth

A four-lane normal-depth solve took 0.415–0.425 s vs 0.804–0.813 s scalar over five passes through 115,450 sampled flows from days 1, 92, 183 and 274. All f32 depth bits matched the Rust reference on that sample. In a separate full-year trial, batching four positive-demand flows within a reach took 24.65 and 23.81 s vs 26.93 and 24.40 s for scalar (execution order scalar, SIMD, SIMD, scalar). User CPU fell from 218.65–222.38 s to 205.79–210.30 s. All 13 first-year tables, manifest and final stocks matched. CPU savings were consistent, wall times overlapped. This remains a prototype. It links x86 AVX glibc vector math, and multi-platform floating-point equivalence and full-generation validation are open.

### Exact flow caching

Adjacent equal discharges already reuse coefficients in the branch. Among the 115,450 sampled positive-demand values **after** adjacent deduplication, 28,337 repeated an earlier value in the same reach-day. An eight-entry recent-value list caught 27,810 of those repeats. The safe cache prototype references the prepared coefficients by index and preserves the bits of the discharge. It took 22.07 and 23.42 s vs 23.86 and 23.68 s in the paired integrated controls. User CPU fell from 214.64–216.91 s to 193.73–196.92 s. First-year outputs and terminal stocks matched. This is a portable follow-up with better measured CPU savings than the architecture-specific depth prototype. Watersheds with mostly unique discharges would pay for the lookup with fewer hits.

### Size and topology with fixed local forcing

Each synthetic reach received two separately generated HBP passes with identical forcing. Within each size, the balanced tree and straight chain use the same hillslopes, channel parameters, one year of climate and 80 mm storm. Only the tributary connections differ. Compare outputs between implementations within each topology. Changing the connections changes the hydrology. Every release/branch comparison matched all product files and terminal stocks. Each cell below is one complete executable run on shared Forest, in seconds.

| Reaches | Shape | Release, 1 worker | Release, 16 | Block scheduler, 1 | Block scheduler, 16 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 3 | balanced | 0.39 | 0.32 | 0.33 | 0.27 |
| 3 | chain | 0.41 | 0.37 | 0.33 | 0.28 |
| 31 | balanced | 3.94 | 1.06 | 3.27 | 0.76 |
| 31 | chain | 4.04 | 3.53 | 3.58 | 1.83 |
| 127 | balanced | 16.42 | 2.39 | 13.34 | 2.13 |
| 127 | chain | 17.16 | 14.82 | 15.23 | 7.24 |

The balanced 127-reach deck gave the original scheduler a 6.9-fold speedup at 16 workers. The same number of reaches in a chain gave it only 1.16-fold. Producing partial upstream exports helped the chain most. Additional threads still consume more total CPU on a thin network. See the [raw CPU and memory measurements](trials/shapes.csv).

### Worker scaling on the archived first year

The integrated executable ran the 1980 deck five times on CPUs 16–31. All worker counts produced the same files and terminal stocks. Times include pass loading and output writing.

| Workers | Wall s | Speedup over one worker | Average CPU cores | Peak RSS MiB |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 169.28 | 1.00× | 1.00 | 319.6 |
| 2 | 100.13 | 1.69× | 1.86 | 364.8 |
| 4 | 59.60 | 2.84× | 3.38 | 363.6 |
| 8 | 32.25 | 5.25× | 6.16 | 371.6 |
| 16 | 23.35 | 7.25× | 9.67 | 381.1 |

## Second pass on worker utilization

The first scheduler completed a native 46-year replay in 1,016.50 seconds at 9.95 average cores. Use that binary as the control. Keep the same four chronological blocks, water and sediment calculations, input deck, thread cap and output order. Compare elapsed and CPU time, exact product hashes and terminal stocks.

### Progress

- [x] Time the first-year stages and count underfilled scheduling rounds.
- [x] Measure per-block dispatch and overlap across water, hydraulic and sediment tasks.
- [x] Verify the selected scheduler at 1, 2, 4, 8 and 16 workers and on balanced and chain networks.
- [x] Reconstruct the production graph from the structure and compare every dependency with the scheduler. Cross-check the WEPP to TOPAZ mapping, network and stream orders.
- [x] Compare the complete 46-year replay and retained terminal diagnostics.

### Surprises and discoveries

The first 100-wave plan ran 81 waves with fewer than 16 jobs. Of 20.54 seconds in an instrumented first-year replay, the first 19 wide waves took 5.38 seconds and the 81 narrow waves took 3.34 seconds. Water routing took 4.47 seconds, coefficient preparation 3.70 seconds, and deck-ordered sediment finalization 0.61 seconds. Daily boundaries kept these phases from overlapping even when a reach already had all required inputs.

### Decision log

Test a single dependency graph per day. A reach can release water to its children immediately. Its own hydraulic preparation can overlap with downstream water. Each sediment block needs its own preceding stage and the corresponding block from each tributary. Keep immutable blocks for readers and one owner per reach's mutable state.

### Outcomes and retrospective

The selected combined scheduler completed the 46-year, 16-worker replay in 781.99 seconds. This saved 234.51 seconds (23.1%) against the wave scheduler on the same native command and network filesystem. Mean CPU use rose from 9.95 to 11.00 cores while user plus system CPU fell from 10,110.01 to 8,601.41 seconds (14.9%). Peak RSS was 1,639,124 KiB. Other local trials overlapped part of this run. These were single full executions on a shared host.

Every archived routed table and the manifest matched. The terminal diagnostics matched both earlier native replays byte for byte. The replayed binary SHA-256 was `e0e6ecab93e16942a3ca029a26909985b7c4336aa996a169345d3ca5c11e383c`. The rebuild after adding the test had identical executable code (SHA-256 of .text `5169694f502f8dc243919f101bafcf9cc38e1620ccb6c379e1ce9e8a0d774985`). Its ELF build ID and section table offset differed. The replay and timings are in the private scheduler subdirectories of the scratch paths above.

The first combined scheduler prototype matched the 1980 products and terminal diagnostics in 15.35 seconds versus 21.26 seconds for the original four-block implementation.

### Topology reconstructed from the production structure

The watershed control points to `pw0.str` and supplies 1,740 hill passes. Each channel's WEPP element ID is the pass count plus the one-based structure record number. The first column holds the element type. Columns 2–4 identify local hillslopes, 5–7 identify channel inputs (left, right, top), and 8–10 are unused impoundment references here. The solver preserves its existing top, left, right summation order.

The audit reconstructed 723 reaches and 722 links. Every hill connects exactly once. The network has 364 headwaters, 355 two-parent junctions, four three-parent junctions, and a single outlet, WEPP 2463 (TOPAZ 24). All mapped slots matched Peridot structure.json. All channel connections matched network.txt and the Whitebox netw.tsv inflow links. All 723 computed Strahler orders agreed with channels.parquet. Orders 1–5 contain 364, 156, 101, 54 and 48 reaches respectively.

WEPP 1741 and 1742 share the maximum path length of 97 reaches. They enter 1743. The path first reaches order 3 at 1754, order 4 at 1788 and order 5 at 2278. The last 48 reaches on this path all have order 5. Ordering by Strahler value alone leaves their dependencies unresolved. Every headwater has order 1, and its distance to the outlet ranges from 1 to 96 links. In this deck the original headwater sequence already equals the entire longest-path-first sequence.

A diagnostic build emitted the four-block plan for comparison. Each reach has six tasks (water, hydraulic preparation and four blocks) and five local dependencies. Each channel link contributes one water dependency and four sediment dependencies. All 4,338 tasks, 7,225 edges, prerequisite counts and 364 starting jobs matched the independent reconstruction. The scheduler derives the graph once from the structure via the existing parser. It requires no terrain sidecars.

### How the scheduler uses the network

Workers claim headwaters in descending downstream distance. The last completed prerequisite releases each task exactly once. A worker continues directly to a ready downstream task and makes additional ready tasks available to other workers in the same Rayon pool. Each reach completes its daily sediment accounting after its last block. Completed water and sediment exports are immutable. Daily output and pollutant processing start after the pool joins.

The first-year 16-worker control at `0e8eb5a` took 21.26 and 20.42 seconds. The selected build took 15.14 seconds (170.36 user and 1.57 system seconds). Its 359,576 KiB peak resident memory compares with 382,564 and 381,012 KiB in the controls. Isolating readiness within the sediment stage took 20.17 seconds. Overlapping stages gave the largest benefit.

With one timestamp pair per water task, coefficient preparation and sediment block, the average number of in-progress tasks rose from 8.88 to 13.12. All 16 workers had tasks in progress for 27.3% of the old routing window and 69.6% of the new one. Four or fewer tasks were active for 44.4% and 19.2% respectively. These windows start after weather and baseflow admission and end before reporting. They include scheduling waits and day finalization. A preempted task still counts as in progress. CPU use is measured separately.

For the 127-reach controlled networks, the balanced tree took 1.90 seconds with phase barriers and 1.54 seconds with the combined scheduler. The chain fell from 7.11 to 3.78 seconds. Each comparison used 16 workers. Both binaries matched their respective one-worker release outputs and terminal stocks on every 3-, 31- and 127-reach fixture.

The workspace passed 596 Rust tests (four ignored) and 44 Python tests. The added regression checks that a failed parent keeps its confluence from running and a later execution receives fresh prerequisite counts. It ran in the normal unit suite with no additional model replay.

### Dispatch and order alternatives

[Reconstruction and benchmark instructions](trials/README.md#second-pass-on-the-scheduler) accompany the [raw timings](trials/scheduler.csv). The headwater order and block count trials ran concurrently with the full replay. Longest-path-first produced exactly the same 364 starting IDs in the same sequence as deck order, yet their wall times differed by up to two seconds in this series. The Strahler-weighted variant had 14 of the first 16 heads in common with the selected order and took 18.27 and 20.31 seconds. The ordering trials give no clear reason to add a stream-order cost model. A shared priority heap took 14.88 seconds in the first series with 176.55 seconds of CPU time, close to the selected implementation with 171.93 CPU seconds. The simpler work-stealing design avoids a global queue lock.

Eight blocks used 12.12–12.36 average cores and took 15.83–17.38 seconds, compared with 11.10–11.30 cores and 17.12–18.09 seconds for four in the same series. Twelve blocks showed similar occupancy to eight. Two blocks took 20.71–22.45 seconds. This investigation retains four for the complete replay to isolate the impact of scheduling. More blocks remain a throughput option on long chains. They increase task count and add synchronization, with a small first-year wall-time gain here compared with the benefit of overlapping phases.

## Third pass targeting ten minutes

The target is 600 seconds for the 46-year native run with 16 workers, original pass files and output on the same network filesystem. Include input validation, scratch I/O, routing, report generation and exit. RQ verification and publication have separate costs. Require all 13 Parquet files, the manifest and terminal diagnostics to match the previous full replay byte for byte.

### Progress

- [x] Profile the combined four-block scheduler at `02dab79` and measure the critical path from its actual dependencies.
- [x] Separate the effects of hydraulic reuse, balance checks and smaller blocks on the 1980 pilot.
- [x] Check cache eviction, neighboring flows, both sides of the roundoff floor, ordinary relative roundoff and nonfinite inputs.
- [x] Compare the eight-block task graph to the structure and verify the complete 46-year run.

### Surprises and discoveries

On the 1980 control, inclusive samples attributed 48.55% of user cycles to interval advancement, 32.25% to sediment-day preparation and 11.13% to water routing. R3 exchange accounted for 30.92% and normal depth for 15.77% across their callers. These nested costs overlap. The two balance routines alone took 7.25% and 6.73% of self cycles. The Xeon recorded 366 million floating-point assists in one year.

A separate trace timed every task over the 366 dates. The four-block routing windows totaled 12.324 s. Their 162.825 task-seconds included 20.668 for water, 56.767 for hydraulic preparation and 85.389 for sediment and finalization. The longest dependency chains summed to 5.528 s. Summing the larger of each day's longest chain and its task time divided by 16 gives an optimistic 10.198 s. The difference of 2.126 s limits the benefit of scheduling alone at those observed task costs. Timings include preemption. The bound excludes serial work outside the scheduler and assumes free dispatch.

A separate instrumented control opened all 46 years on the network filesystem. Of the 73.37 s in PassStore::open, parallel shard loading, validation and packing took 22.07 s and the serial storage loop took 50.97 s. The latter includes scratch writes and per-shard checks. Its 741-day windows and 297,671 surface events generated about 14.2 GB of temporary data. In the first 1,096 days, loading passes took 0.75 s, hill fluxes 0.19 s, the routing pool 42.40 s and downstream reporting 4.25 s. This probe stopped after three years, before normal finalization. These numbers describe the probe only.

### Decision log

- Inline the class balance check so the single-step caller can fold the subnormal floor at compile time. The daily count still depends on the number of parents. Keep its error handling and tolerance.
- For the origin balance compare the absolute error against both the original relative term and the floor. For nonnegative binary64 values up to 32 spacings from zero, the bit pattern equals the number of spacings. Multiplication by 32 is monotone, so distributing it over the maximum preserves the test. Keep the original order of the epsilon multiplication, finite checks and commit after every class passes. This avoids a subnormal multiply when both masses are zero.
- Cache the eight most recent mean discharges by exact f32 bits within one reach-day. Hydraulic inputs are fixed there. A miss appends a calculation and eviction only drops a lookup key. Each interval keeps its original slot, including errors. Each positive-flow interval still advances the state twice. No approximation, unsafe code or hardware-specific build is required.
- Use eight chronological 18-interval blocks. The cache and balance changes recover more CPU time than the scheduling change. Shorter blocks improve overlap at a small CPU cost. Keep the same headwater priority and dependencies.

### Outcomes and retrospective

[Paired pilot measurements](trials/ten-minute.csv) used the same 1980 inputs and 16 physical cores. Every variant matched every interchange file and the terminal diagnostics. See [reproduction](trials/README.md#ten-minute-target).

| Change from the four-block control | Elapsed s | User CPU s | Floating-point assists, millions |
| --- | ---: | ---: | ---: |
| Control | 14.79–16.16 | 168.33–173.52 | 366.1 |
| Inline class check | 13.60–14.81 | 156.55–159.28 | 174.5 |
| Cache eight flows | 13.92–14.54 | 152.56–154.20 | 366.1 |
| Both | 13.21–13.42 | 141.53–144.00 | 174.5 |
| Both and equivalent origin floor | 11.78–12.19 | 130.44–130.48 | 12.5 |
| All three with eight blocks | 11.36–11.75 | 132.63–133.11 | 12.5 |

The release build from this worktree repeated the pilot in 11.59 s with 133.02 user and 2.30 system seconds. The two added regressions passed in the workspace suite (598 passed, four ignored), including the existing pollutant and multithreaded confluence comparisons. All 44 Python tests passed.

The task trace from `3b8b329` matched all 7,230 tasks, 13,005 dependencies and the headwater order reconstructed from the structure. Both the four- and eight-block audits produced the same channel CSV. Each of the 723 reaches now has nine local dependencies and each of the 722 links carries one water and eight sediment dependencies.

The complete native execution took **579.54 s**, 20.46 s inside the target and 202.45 s (25.9%) faster than the previous full replay. CPU time fell 27.4% to 6,173.69 user and 72.64 system seconds. Peak RSS was 1,652,356 KiB. Across the whole process the mean was 10.78 cores, down from 11.00. Between loading windows 3 and 23 the process averaged 11.68 cores, including reporting. Reducing CPU work was the main gain. Each full replay was a single measurement on shared Forest. Tests and a rebuild on two cores overlapped parts of this one. Allow for run-to-run variation.

The release binary under `pass3/branch` had SHA-256 `31dd1f40ee63aff24a4b8ec72b3c2f71f2effeff1f98a8d187f54881c404e3c7`. The rebuild after adding tests and correcting a comment had identical loaded bytes apart from the ELF section-table offset and build ID. Both .text sections hashed to `7745e6ba37d37c8aeab5e4b1b9161b9965e788ffceea71c5b66cd0a925f88b82`. The private `ten/interchange` directory contained exactly the 14 expected files with the archived hashes. All 716,694 bytes of stock diagnostics matched. This is a native replay on the investigation branch. RQ timing and deployment remain separate.

### Remaining opportunities

A fresh 1980 cycle profile of the timed executable (18,057 samples, none lost) places 40.74% of user cycles in interval advancement, including 31.96% in R3 exchange. Sediment preparation accounts for 27.46% and water routing 13.49%. Normal depth across callers accounts for 14.21%. The origin acceptance routine is down to 1.68%. The profile reproduced the pilot products and diagnostics.

1. For further CPU work, measure the two exchange substeps separately, especially the five-class split, retention and release loops. The exchange routine alone has 21.73% self cycles. Preserve source attribution, chronological state and both substeps.
2. For elapsed time, compare local and network scratch on the same full inputs before changing the temporary format. The earlier storage loop measurement includes validation. It is an upper bound on what eliminating those writes alone could recover in that probe.
3. For hydraulic preparation, measure repeated exact discharges across day boundaries and check all changing inputs, including the bed, before considering longer-lived reuse. The previous vector math experiment does not guarantee identical results on other platforms.

No further profiling is needed to choose between the tested changes for this deck. Check a different network shape and the real RQ workflow before making a general performance claim.

## Fourth pass on R3 sediment exchange

### Progress

- [x] Measure both updates of the 600-second interval on the 1980 control at `757a962`.
- [x] Separate bed representation from mass validation and test capacity and allocation alternatives.
- [x] Compare the new binary with the control with all optional sediment reports enabled.
- [x] Verify the full native 46-year replay and profile the selected implementation.

### Surprises and discoveries

A [separate sampling probe](trials/README.md#r3-exchange) recorded 250,000 wet intervals at the last paired snapshot. The first update splits incoming mass, and the second consumes its exact remainder. Both spent the most time in the class loop after capacity calculation. These are approximate mean nanoseconds per sample, including timing overhead.

| Work on the five classes | First update | Second update |
| --- | ---: | ---: |
| Split and prepare direct and held masses | 78 | 62 |
| Allocate pickup and fresh erosion | 171 | 141 |
| Flux calculation | 63 | 59 |
| Transport capacity | 90 | 83 |
| Release, capacity split, checks and ledger | 341 | 307 |

Only 50 of 2.5 million sampled class updates had an outgoing fraction below one. Bypassing the unrestricted split did little for user time and increased branch misses. Reusing inverse denominators and forcing inlining added solver complexity with overlapping elapsed ranges. Keep the original capacity path and allocation arithmetic.

### Decision log

1. The bed has only two nonzero components, stored hillslope and stored channel mass. Use a two-double Stored record for opening and closing bed, deposits and releases. This reduces each from 40 to 16 bytes. Keep all five fields in moving and suspended loads. The lateral field is a subset of first-pass hillslope mass. Only the stored components increase when a bed release joins the moving load.
2. Evaluate independent component checks with Boolean AND and ordered bounds. For binary64, zero through the largest finite value includes signed zero and excludes negatives, NaN and infinities. LLVM emitted 28 packed double comparisons (`cmplepd`) in Inventory::exchange versus zero in the control with the same release options. The function's machine code shrank from 8,247 to 6,232 bytes. These counts are from the Forest x86-64 build. No unsafe Rust, CPU-specific build flags or new runtime settings were needed.
3. Preserve the two chronological updates, pickup limits, finite reserve, class and origin balances, and commit only after all checks pass. No changes to hydrology, hydraulic caching, the scheduler, scratch storage or report formats.

### Outcomes and retrospective

The [main eight trials](trials/exchange.csv) used the staged 1980 deck and 16 workers. Compact storage alone reduced user time from 131.48–133.35 to 124.43–124.87 seconds. Independent checks brought it to 114.29–115.27 seconds. Wall time fell from 11.36–11.81 to 10.32–10.37 seconds. Instructions fell from about 609 to 491 billion. The integrated build repeated in 10.90 seconds, with 116.76 user seconds.

The workspace suite passed 600 Rust tests with four ignored. All 44 Python tests passed. New cases cover both source masses, lateral input, split conservation, signed zero, subnormal values, the largest finite mass, infinities and NaN. The separate 1980 comparison reproduced all 366 daily budget rows, 3,660 class storage rows and 52,704 outlet intervals byte for byte. All selected outlet closing masses in the storage report matched the default terminal diagnostics.

All six Grand Lake storm fixtures (balanced and chain, 3, 31 and 127 reaches) reproduced every interchange file and terminal diagnostic of the earlier combined scheduler at both one and 16 workers.

The complete 16-worker native replay took **522.35 seconds**, saving 57.19 seconds (9.9%) against the 579.54-second control. User plus system CPU fell 12.1% to 5,490.23 seconds (5,414.28 user, 75.95 system). Whole-process mean CPU use was 10.51 cores. Peak RSS rose from 1,652,356 to 1,678,292 KiB despite the smaller records. Timings are single executions on shared Forest with other builds and tests overlapping part of this run. The output directory `exchange/interchange` on the same network volume contained exactly the archived 13 Parquet tables and manifest. All hashes and the 716,694 terminal diagnostic bytes matched. This measurement covers the native executable only.

The replay binary in `exchange/candidate` had SHA-256 `cefd6e7edd2d8a7bec3e045d413c7c179294293bfa4a346c836cd0d54402fe55`. The final build at `b350bf2` includes scoped Clippy expectations for explicit non-short-circuit bounds. The range helper also emitted packed comparisons but changed instruction selection. Both the timed and final binaries have identical loaded content outside the build ID and section-table offset. Their .text SHA-256 is `518bbae3372f68263ba6a59981855372c861087ad645991c5e4d1c8515e1f04d`.

A fresh 1980 profile recorded R3 exchange on stacks representing 23.68% of sampled user cycles, down from 31.96%. Hydraulic preparation now accounts for 31.67%, and normal depth across callers accounts for 17.34%. These inclusive shares overlap. For a subsequent CPU experiment, measure repeat discharges and changing hydraulic inputs across days before extending reuse. Keep the network scratch comparison separate from CPU changes.
