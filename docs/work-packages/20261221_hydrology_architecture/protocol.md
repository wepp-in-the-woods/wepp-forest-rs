# Frozen development protocol

Score the five development rows, full history, separately. Run native
stdin with archived output choices, Rust hillslopes with one worker,
Parquet and HBP, including the explicit WQ ledger on both P11s. Native
lacks the Rust WQ tables. Also pair those decks without the Rust WQ
table to measure common work. All other inputs stay fixed. CPU affinity
is one logical CPU. No jobs in parallel in the timing lane. Even the
short decks cover several years. Use one complete execution per sample,
discard warm-up 0 and reverse order between rounds 1–3. Take medians of
within-round wall ratios, nearest-rank p95 across decks, ratio of summed
scored wall times and the worst individual pair. Any failure or deck
over 4× blocks acceptance. Challenges are single diagnostic histories
on the reference and the coarsest mesh to expose sensitivity. No pooled
speed score for those. Test A04 first at 20 m as the cost floor.

Use adjacent seven-day reporting windows starting day one, including
the final partial week, and their whole-history union. Also check merged
pulses from midnight one day before through midnight seven days after
each focal date. Use the same windows on every mesh, include all opening,
closing and in-flight stocks, and retain recession in subsequent weeks.
Dates are calendar year / Julian day from Stage 1 maxima and the package.

| ID | Focal dates |
|---|---|
| 1 | 4/353 |
| 925 | 2025/075, 2025/352 |
| 1641 | 8/130 |
| 1617, 1660 | 2001/332, 2002/025 |
| 459 | 2009/001 |
| 485 | 2011/105 |
| 1143 | 2025/074, 2025/352 |

No field uncertainty is available to license yield or flood changes.
Require dry retention to remain dry, identical management actions, no
change in exceedance of local critical shear or onset of detachment,
and the same hourly peak bin at focal events for decision equivalence.
Report continuous differences without granting a magnitude tolerance.
For a same-mesh optimization require unchanged outputs including source
chemistry. No mesh selection for production follows from this screen.

## Reproduction

Run in Bash from the repository root on Linux (Python 3.12 from `uv sync --locked`).
The measurements used Linux 6.8.0-155-generic, Intel Xeon E5-2697 v2,
rustc 1.92.0 and CPU 6. Binaries use independent target directories.
Concurrent diagnostics on a different core never share a timed worker.
RSS is Linux wait4 maximum KiB, including pre-exec pages. The first
series hashed the binary in memory and has a 36–40 MiB launcher floor.
Later series stream the digest. Use the history payload counters to
distinguish storage below this floor.

```sh
pkg=docs/work-packages/20261221_hydrology_architecture
w=$(mktemp -d)
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
chmod +x "$w/native"
sha256sum "$w/native"
.venv/bin/python -B "$pkg/build.py" "$w" control 173f487f
.venv/bin/python -B "$pkg/build.py" "$w" trial beda8975
bench() { taskset -c 6 .venv/bin/python -B "$pkg/bench.py" "$w" "$@"; }
bench base native control trial
bench common native control trial --common
.venv/bin/python -B "$pkg/score.py" "$w/base/raw.csv"
```

Use the exact pins in the package, including pre-rebase Rust objects.
The native run writes WAT, LOSS, soil, plot, element, event, pass and
requested yield text. Rust writes its normal interchange set (including
the reporting peak) and HBP. These are operational comparisons with
different serialization work. No timings include conversion, build,
staging or the audit probes. Check native success text as well as exit.

## A02 attribution

```sh
.venv/bin/python -B "$pkg/build.py" "$w" frozen beda8975 --probe
bench profile frozen --once
bench reference frozen --challenge --daily
.venv/bin/python -B "$pkg/work.py" "$w" profile:base:frozen:trial
```

[Measured work](work.csv) includes the cost of diagnostic writes. Times
partition the simulation loop, with the first 23 layer callbacks subtracted
from coupled routing and added to the last-hour soil and ET block. Reporting
covers peak estimation through HBP append. Other includes initial setup,
winter, management and diagnostic output. Erosion includes source handling
and the mineral trace. Instrumented HBP, Parquet and both WQ ledgers match
the clean outputs byte for byte. The maximum retained step payload sums
one day's water records across all OFEs, excluding spare vector capacity
and allocator bookkeeping. Count mobile-positive strip visits, opening
source entries visited, CFL cuts, interior arrival splits, mean accepted
dt and process allocation/reallocation calls. Memory and clock probes are
excluded from scoring.

On clean 925 and 1617, profiling the same command with
`perf record -F 997 -e cycles:u` then `perf report --stdio --no-children --sort symbol`
attributed 24.82 / 10.70% to Physics::cell, 16.97 / 5.93% to Ponding::step,
16.42 / 8.53% to Wave::advance_observed, 3.22 / 2.01% to Load::withdraw
and 0.95 / 0.57% to Load::mix. The P11 power routine took 20.42%.
These are exclusive samples, subject to inlining. Neither source grouping
nor arrival cuts explain the majority. [Common work](common.csv) alone
takes 58.17× and 58.70× on P11. The full minus common Rust trial medians
are 1.17 and 1.45 s including the extra history, chemistry and output.

The wave owns Ponding cells and accepted strips. Room, mixing fractions,
sediment stocks, gross exchange, slope samples and species inventories
must follow the local count. The outlet and P6b rain reconstruction read
the final strip and mean spill. P6b's own estimator grid and the furrow
profile stay fixed. Parquet already uses gross.len(). At 32 strips, only
0.74% and 0.34% of strip visits on 925 and 1641 have mobile water.
Retained water and front history still require entry and storage updates.

## Physical meshes and sparse replay

The pre-rebase pins above are required for historical measurements.
A03 was built at `90d41576` on top of main `5f2b18ef`. A04 used the
same sources with the sparse change at `af763c8e`. The scratch builder
injects a spacing selector into its copy of the continuous driver.
It accepts just the five trial points and requires distributed mode.
The checked-in executable has no spacing option. The existing Stage 1
selector retains 32 strips. The A04 follow-up at 5 m was added after
seeing the 20 m threshold changes. Neither spacing was selected.

Continue with the same fresh scratch root and function defined above.
Use `cp` to identify the unselected binary for each control pass.

```sh
py=.venv/bin/python
"$py" -B "$pkg/build.py" "$w" mesh 90d41576 --mesh
"$py" -B "$pkg/build.py" "$w" observed 90d41576 --mesh --probe
cp "$w/mesh" "$w/plain"
bench controls control plain mesh --daily
bench sweep native control mesh-20 mesh-10 mesh-5 mesh-2 mesh-1
bench detail observed-20 observed-10 observed-5 observed-2 observed-1 --once
bench stress observed-20 --challenge --daily
"$py" -B "$pkg/build.py" "$w" sparse af763c8e --mesh
"$py" -B "$pkg/build.py" "$w" pruned af763c8e --mesh --probe
cp "$w/sparse" "$w/plain"
bench verify plain sparse sparse-20 --daily
bench paired native control mesh-20 sparse-20
bench common4 native control mesh-20 sparse-20 --common
bench refine native control mesh-5 sparse-5
bench compact pruned-20 --once
bench confirm pruned-20 --challenge --daily
cargo build --release --locked
cp target/release/wepp-forest-rs "$w/plain"
cp "$w/plain" "$w/fixed"
bench clean plain fixed --daily
"$py" -B "$pkg/score.py" "$w"/{base,sweep,paired,refine}/raw.csv
"$py" -B "$pkg/score.py" "$w"/{common,common4}/raw.csv
"$py" -B "$pkg/work.py" "$w" profile:base:frozen:trial \
  detail:sweep:observed-1:mesh-1 detail:sweep:observed-2:mesh-2 \
  detail:sweep:observed-5:mesh-5 detail:sweep:observed-10:mesh-10 \
  detail:sweep:observed-20:mesh-20 compact:paired:pruned-20:sparse-20
"$py" -B "$pkg/audit.py" "$w" "$w/results"
"$py" -B "$pkg/checks.py" "$w" "$w/results"
"$py" -B "$pkg/harvest.py" "$w" > "$w/harvest.csv"
"$py" -B "$pkg/precision.py" "$w" > "$w/precision.csv"
```

Each series has its own raw.csv with hashes, elapsed and CPU seconds, peak
RSS, order, status and completion. [Diagnostics](diagnostics.csv) concatenate
profile, reference, detail, stress, controls, verify, compact, confirm and clean,
one header only. These use independent CPU affinity and are unscored.
Binary hashes can depend on build paths. The [score reducer](score.py)
pairs native and Rust within each series. Speedup over Stage 1 pairs the
same repetition index in the separate frozen series. [Work](work.csv)
counts stored steps, their mean duration, strip visits and payload bytes.
For pruned-20 these cover consumer records only. Use observed-20 for
actual hydraulic work on the same mesh. The sparse path counts every
water step separately for the absolute bound.

### Reading the ledgers

[Audit](audit.py) verifies the complete daily calendar, continuity of
water, five mobile and five in-flight stocks and bed masses. At the
hillslope boundary, sum external rain and recorded losses including
evaporation, deep drainage, tile and winter trace. Add only the final
surface and lateral exports. The independent endpoints include soil
liquid, ice, dry-point storage, surface water, interception, snow, held
thaw, pending supply and transit. Groundwater lies outside. Suspended
inputs are interrill plus rill generation. Spend deposition and terminal
export, verify bed growth independently and reconcile adjacent releases
against actual acceptance plus change in transit.

[Budgets](budgets.csv) show signed residual, scale, absolute relative
error (blank at zero scale), absolute bound and maximum daily bed and
link discrepancies in kg. Water uses m³. The first and last columns are
the included dates, ending at midnight after the latter. For each
quantity the worst weekly row includes the number of windows, misses,
bound-limited windows and signed accumulated drift. The union uses
only the first and last stocks. Check every week, every focus window
and the union, with positive scale max(supply, expenditure, |Δstock|).
For water sum the daily Stage 1 hill bounds with 492 rounded operations
at unit roundoff 2⁻²⁴. For sediment use the 16 operations in Budget::check
per strip update and possible source key (OFE count × elapsed days),
unit roundoff 2⁻⁵³ and the sum of daily stock and flux magnitudes.
Apply n u / (1 − n u) to each day, summing bounds across days and
classes. These conservative bounds can exceed the relative target.
Never substitute the bound for measured error.

[Events](events.csv) use first intake seconds (−1 for none), one-based
hour of peak (0 for dry), maximum strip shear, local critical shear
and L1 distance between 24 hourly volume vectors. Class masses are
in PRTCMP order. [Differences](differences.csv) pair with the frozen
history by OFE and date, with both values at the largest daily absolute
difference, terminal sums and counts of OFE-days changing threshold,
detachment or wet state. Sums of daily peaks and endpoint stocks are
diagnostic. [Native Q](native.csv) uses WAT with seven fractional
scientific digits versus round-trip daily Rust, in mm on cumulative area.
Plain, sparse and sparse-20 here mean unselected, selected fixed grid
and selected 20 m respectively. None is an observation.
