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
