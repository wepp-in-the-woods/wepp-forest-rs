# Repeating the development checks

Run from the repository root on Linux with the historical objects in
the [A05 package](../20261221_hydrology_architecture/package.md) and
the adjacent Forest clone. The [manual script](replay.sh) prints its
new scratch path. Allow around 12 GiB. It never enumerates model runs
outside the [eight cases](../20261221_hydrology_architecture/cases.csv).
No restart or prior scratch is needed.

```bash
uv sync --locked
h=docs/work-packages/20261221_hydrology_hardening
bash "$h/replay.sh"
```

The model pin is `5cc787533eee7746b763102e0e27f1aab820777d`.
A04 and A05 have identical model sources. Keep the original selection
unset for plain and control and use the existing distributed selection
for fixed and the mesh builds. [scratch.py](scratch.py) applies checked
context patches to archived sources with distinct Cargo targets.
[Mesh](mesh.patch) is the only change in the clean spacing builds.
[Observation](observe.patch) attaches the A05 allocator, daily ledger
and [additional counters](activity.rs). No hooks are compiled into
the shipped executable. Keep the A05 builder for its historical pins.
[layers.py](layers.py) applies only to the frozen instrumented source.
The percolation trial intentionally covers two non-chemistry decks.

## Measurement boundaries

- Linux 6.8.0-155-generic, Xeon E5-2697 v2 at 2.70 GHz, rustc 1.92.0,
  locked release builds, Python 3.12.3. Timing on logical CPU 6 with
  one worker, OMP, Rayon and OpenBLAS limited to one thread. Separate
  diagnostics ran on other CPUs. The script serializes these too.
  Background load and filesystem stalls can change short timings.
- Use the [A05 staging and timing driver](../20261221_hydrology_architecture/bench.py)
  with full requested products. Native uses its archived text outputs.
  The common series omits Rust WQ for the two P11s. Warm-up is repetition
  zero. Each remaining repetition reverses order. Wall and CPU include
  process start and output. RSS in KiB includes the launcher. Build
  paths can affect binary SHA-256. Raw records retain the hashes.
  [Scores](scores.csv) pair within each repetition, except for the
  Stage 1 speedup, which uses the corresponding baseline repetition.
- [Diagnostics](diagnostics.csv) concatenate unscored raw files from the
  series named in the first column. The earlier counts series used
  the H04 flat model with the same timers before adding history hashes.
  For an equivalent repeat use preschedule. For clean samples use
  `bench.prepare(work, dest, idx, mode)`, then run the returned command
  from the deck directory with its returned environment under
  `perf record -F 997 -e cycles:u` and read
  `perf report --stdio --no-children --sort symbol`.
- [Work](work.csv) uses the A05 counter definitions. The step count there
  covers retained records. [Activity](activity.csv) additionally counts
  advances before compression, idle intervals (intervals minus advances
  plus CFL cuts), no-gross-rain advances, the subset with no mobile water,
  and the subset with stationary storage and no possible entry. The last
  two rain counters count zero-net gross rain and its inactive subset.
  Writer time is nested inside WQ. Report time covers peak and product
  processing. Instrumented times include diagnostic overhead and may
  include preemption. Keep these separate from scored runs.

## Checks

[results.py](results.py) reduces the staged histories without running a
model. It checks product bytes for each scored pair and compares the
unselected release to the A04 unselected control. It compares A04 and
candidate physical lines directly, excluding only record statistics and
the bound that depends on advance count. Before and after H05 it also
compares a deterministic hash of every retained interval, strip, mixing
fraction, intake and return bin per OFE-day at both spacings. These hashes
are for same-toolchain comparisons. Independent checks verify actual
versus requested cells from physical lengths and every day's sediment
mesh, and compare clean and instrumented consumer products.

Use the [A05 equations, dates and column definitions](../20261221_hydrology_architecture/protocol.md#reading-the-ledgers).
The reducer also checks single-day absolute balances and records
[local maxima and drift](absolute.csv). The link and bed columns in
budgets are in kg. A worst-week row summarizes *all* adjacent weeks.
The same script compares operations by species, applies the Stage 1
external and internal kg reconstruction, and records independent native
WAT Q pairs in mm. Native has seven fractional scientific digits and
Rust uses round-trip daily values. The harvest rerun must match
[the original cut record](../20261221_hydrology_architecture/harvest.csv).
