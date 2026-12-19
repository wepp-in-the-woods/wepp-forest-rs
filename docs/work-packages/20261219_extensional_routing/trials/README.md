# Repeating the routing trials

Use the [pilot staging script and Parquet comparison](../package.md#reproduction). The [measurements](measurements.csv) record wall time, user and system CPU seconds, and peak resident memory. Forest was shared. Trials in the same named series used the same input, output filesystem, worker count and affinity. Separate series include competing workloads and cache effects.

Start each prototype in a fresh worktree at `2a2cff0`, the safe whole-reach scheduler. The exceptions are `depth-batch.patch` and `cache8.patch`, which use `3d39ca9`, the integrated four-block scheduler. Set `trials` to the absolute path of this directory. Use a distinct Cargo target per variant. For a scalar patch:

    git apply "$trials/unchecked.patch"
    cargo build --release --locked --target-dir "$target"
    cd "$pilot/runs"
    taskset -c 0-15 "$target/release/wepp-forest-rs" watershed pw0.run.toml "$out" --threads 16

Compare every file in `interchange` and the stderr terminal stocks. An earlier build that reused the wrong executable was excluded from the measurements. Check the compiler log and executable hash before timing.

| Patch | Additional steps or purpose |
| --- | --- |
| unchecked, raw-slot, reserve | Single changes to coefficient indexing, uniquely claimed job storage, or change-list capacity. |
| safe-push | Replaces eager daily history initialization with reserved vectors. Apply spare-per-row **or** spare-bulk on top of safe-push. |
| pipeline | Stream directly into immutable blocks. Prototype-only PIPE_BLOCKS selects a divisor of 24. Apply ready-blocks for dependency counters or copy-blocks for copying completed rows from a history. The shipped plan has four fixed blocks. |
| serial-coefficients, hour-sized-leaves | Compare within-reach coefficient scheduling granularity. |
| class-avx | Compile the executable crate with `cargo rustc --release --locked --bin wepp-forest-rs -- -C target-cpu=ivybridge`. Compare an unpatched build with the same options. Requires AVX. |
| vector-passage | Build passage.c with `gcc -O3 -mavx -ffp-contract=off -c`. Add `-C target-cpu=ivybridge -C link-arg=/absolute/path/passage.o -C link-arg=-lmvec` after the cargo rustc separator. |
| cache8 | Replace the adjacent-run index with an eight-entry recent-flow list and a byte index per interval. Equality uses the exact discharge bits within the same reach-day. |
| depth-batch | Build depth-batch.c with the same GCC flags, link its object and libmvec with cargo rustc. Batches four positive-demand flows per reach and uses scalar depth for tails or failed convergence. This prototype targets Linux/glibc on AVX machines. |
| one-exchange | Changes the model to a single exchange. Compare outlet totals, daily values and a separate connected storm. |
| stage-trace, depth-sample | Separate instrumented builds. stage-trace emits nanoseconds per reach and phase. depth-sample writes four days of actual positive-demand flows and their reference Rust depths. Exclude instrumented runs from throughput measurements. |

For the standalone depth test, retain lines starting with `DEPTH` from the sampler. Each line has focal, slope and roughness as decimal f32 bit patterns, then a Python list of (discharge bits, expected depth bits). Expand each pair to five little-endian u32 values in that order without a record header. Compile depth.c with `gcc -O3 -mavx -ffp-contract=off depth.c -lmvec -lm -o depth` and run `./depth samples.bin 0` then `./depth samples.bin 1`. The first pass checks every output bit against Rust. Each timing includes five passes.

The unsafe variants are isolated source experiments. Omitting bounds checks requires an in-bounds index even when the result goes unused. Extending vector length requires initialized elements. An unsafe iterator length guarantee cannot describe the filtered discharge count in advance. See [slice indexing](https://doc.rust-lang.org/std/primitive.slice.html#method.get_unchecked), [Vec::set_len](https://doc.rust-lang.org/std/vec/struct.Vec.html#method.set_len), and [TrustedLen](https://doc.rust-lang.org/std/iter/trait.TrustedLen.html).

For the network-shape comparison, stage each size (3, 31, 127 reaches) with `python3 shapes.py NEW_DIRECTORY N /absolute/path/to/binary`. From its runs directory invoke each binary with `watershed balanced.toml OUTPUT --threads NWORKERS`, then repeat with `chain.toml`. Use 1 and 16 workers, pin to CPUs 0–15 and use a fresh output each time. Compare complete interchange directories and stderr within each topology. These runs used the included Grand Lake 80 mm climate with the pass and channel fixtures in this repository.

## Second pass on the scheduler

[Scheduler trials](scheduler.csv) use the release profile. The 1980 series compares the original four-block waves at `0e8eb5a` with the combined graph at `df6f0e7`. The order, block-count and scaling series ran while the full archive was replaying. Treat the measurements as within-series observations on a shared host. The 16-worker first-year, ordering, block-size and shape tests ran on CPUs 0–15. The separate scaling sweep used CPUs 16–31. Every reported row passed a full product file and terminal-stock comparison against its own reference.

- The selected scheduler runs one worker loop per available worker up to the number of headwaters. It continues one newly ready task inline and hands others to Rayon. The overlap prototypes finished the sediment totals in deck order. The final version computes each total when the reach's last sediment block completes.
- For the headwater order trials, deck uses the structure sequence. Selected sorts by decreasing number of downstream links. Short reverses that preference. Strahler uses the sum of downstream stream orders. The two trials ran in opposite sequences.
- For the block count trials, change the compile-time BLOCKS constant and rebuild separately. The recorded sequence was 4, 8, 12, 2, 2, 12, 8, 4. Each block still contains a whole number of 600-second intervals. The control at `02dab79` uses four blocks.
- For occupancy, record a monotonic start and end timestamp around each water job, hydraulic preparation and block, indexed by reach and stage. Sort the endpoints for each day, increment at starts and decrement at ends. Sum time at each active count over all 366 dates. Count the time between job admission and the first start and between the last completion and return from routing as zero. Each reach's finalization is included in the last block in the selected implementation. Instrumented runs are excluded from scheduler.csv.

### Reconstruct and check channel dependencies

[The offline tree audit](topology.py) reads the watershed TOML, derives the element offset from the hill pass list, and follows the three channel contributor slots of the referenced 99.1 structure. It targets single-outlet channel trees with exactly one assignment per hillslope. The CSV preserves the left, right and top slots for channels and hills. Depth includes the selected reach, distance counts links, and the longest-path marker includes ties.

    python3 "$trials/topology.py" "$pilot/runs/pw0.run.toml" "$work/network.csv"

To compare the scheduler's emitted plan with the reconstructed structure, use a separate checkout at `df6f0e7`. Apply [the trace patch](task-trace.patch) and build the release binary there. Run the multithreaded R3 pilot and capture stderr:

    git apply "$trials/task-trace.patch"
    cargo build --release --locked
    binary="$PWD/target/release/wepp-forest-rs"
    cd "$pilot/runs"
    "$binary" watershed pw0.run.toml "$work/output" --threads 4 2>"$work/trace"
    python3 "$trials/topology.py" pw0.run.toml "$work/verified.csv" --trace "$work/trace"

The diagnostic compares the task set, individual incoming links, prerequisite counts and starting headwater order. For comparison with the reference diagnostics, remove lines beginning with `TASK ` or `HEADS ` from the trace. To cross-check the terrain model, translate WEPP element IDs with channels.parquet and hillslopes.parquet, compare all slots to structure.json, and compare each parent set to network.txt and the inflow IDs in dem/wbt/netw.tsv. The terrain files are used only in this independent audit.

## Ten-minute target

[Measurements in execution order](ten-minute.csv) use the staged 1980 pilot, Rust 1.92.0 release profile, 16 workers pinned to CPUs 0–15 on Forest. Use empty output directories and compare the whole interchange directory and stderr after each run. The host was shared and some builds ran on other cores. Read small wall-time differences together with user CPU and hardware counters.

Use `02dab79` for base. For inline, add `#[inline(always)]` to Exchange::check in src/channel_interval.rs. For cached, apply cache8.patch to base. Combine them for both. For floor, also apply the change to Inventory::accept in src/channel_r3.rs from this revision. For split, change BLOCKS from 4 to 8 in src/channel_pipeline.rs on top of floor. Branch is the integrated release build. Rebuild and save each distinct executable. The first eight trials and the next four use reversed orders within each group.

    perf stat -o COUNTERS -e cycles:u,instructions:u,fp_assist.any:u,fp_assist.simd_input:u,fp_assist.simd_output:u -- /usr/bin/time -f '%e %U %S %M' -o TIME taskset -c 0-15 BINARY watershed pw0.run.toml OUTPUT --threads 16

The assist events are specific to this processor. For cycle sampling, use `perf record -F 131 -e cycles:u --call-graph dwarf,8192` on a separate pilot. For inclusive shares, sum sample periods once for each stack containing a given routine. For self shares, use `perf report --stdio --no-children -g none`.

For the eight-block audit, apply task-trace.patch to this revision in a separate checkout. Follow the trace procedure above with `--blocks 8` on topology.py. The default of four keeps the earlier control reproducible. To bound the schedule at measured costs, collect the start and end of each task as in the occupancy trace. In topological order add each duration to the largest accumulated cost of its direct predecessors, using zero for a headwater. The largest result is that day's dependency span. Compare it with total task duration divided by 16, then sum the daily maxima.

## R3 exchange

[Exchange trials](exchange.csv) use the 1980 pilot from the ten-minute study and the same CPU affinity. Use `cycles:u,instructions:u,branch-misses:u,fp_assist.any:u` in the perf stat recipe. Rows 1–8 form the main comparison in opposite orders. Rows 9–20 explore additional changes and rows 21–25 are spot checks. Some builds and tests ran on other cores. Treat the small differences within each group as indicative. The uninstrumented variants all reproduced the reference interchange directory and stderr.

- **base** uses the timed ten-minute study executable, equivalent to `757a962`.
- **compact** uses the two-origin storage changes in this revision while retaining the original short-circuit validation of each existing mass component.
- **valid** adds the new validation expressions. **candidate** is the integrated build with tests and comments.
- **bypass** adds a branch to valid for unrestricted transport, replacing a split by 1 with a direct transfer and zero rejects. **cold** also moves the zero additions into the capacity-limited arm.
- **reuse** additionally returns the accepted iteration's inverse denominators from allocate for the subsequent pool split. **inline** also forces allocation inlining.
- **simple** uses valid with a predicate applied explicitly to each field. **turn** adds inverse reuse to simple. **finalrow** uses simple and assigns closing stocks once after both updates.
- **shared** uses valid with a common array validation helper. **shareturn** adds inverse reuse. **together** adds both inverse reuse and allocation inlining to shared.

For a separate timing probe at the control, count calls per worker reaching the wet loop. Sample every 127th call, starting a clock at the beginning of each substep. Read elapsed time before and after allocate, before and after for_load and after the class loop. Count classes passing a fraction below 1. Sum the measurements outside the timed region. Record aggregate snapshots every 50,000 samples per substep. This measures the instrumented code including timer reads, counters in the class loop and possible preemption. Use only the uninstrumented runs for elapsed comparisons.

For the optional report comparison, copy the pilot TOML alongside the original, append the [three sediment report names](../../../usersum/channel-parameterization.md#measure-depletion-and-export-separately) and run both binaries into empty private output directories. Compare all three CSVs, the entire interchange directory and stderr with the same report selection. With storage enabled the five final outlet stocks move from stderr into the last day's class rows. Verify the four closing masses per class against the default run.
