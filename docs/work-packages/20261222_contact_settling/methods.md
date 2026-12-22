# Reproducing the contact tests

Use the repository root and [project Python](../../python.md) with
assertions enabled. Both manual commands print a fresh scratch directory.
The first needs only the Git objects, Cargo toolchain and local files.
The second also requires the [A05 sources](../20261221_hydrology_architecture/protocol.md),
a sibling Forest checkout and CPU 6. It runs only the four named
development decks, timing two. Raw timings will vary.

```sh
k=docs/work-packages/20261222_contact_settling
bash "$k/replay.sh"
bash "$k/replay.sh" histories
```

[run.py](run.py) builds the [previous laboratory](../20261221_hillslope_study/lab.py)
from W06 `716195208cb3180badb45b9b36b46099d9d30dee` and adds
[contact.rs](contact.rs). It prints both binary hashes. The second is
the executable used here, SHA-256
`4518c5667728419189fc18d8a19fabe308b9a1be80114b806cba157f80dd83b4`
on this host. The laboratory keeps the earlier algebraic rearrangement
for underflow of the hydraulic operand when u equals zero. The history
runs use the original W06 arithmetic. No diagnostic is a shipped option.

## Forcing and transport

Use the two [captured geometries](../20261221_hillslope_study/inputs.csv)
with the [earlier stress inputs](../20261221_hillslope_study/methods.md#controlled-inputs-and-accepted-faces).
The initially dry planes receive rectangular inflow. No local rain,
interrill source, intake or depression capture. Fix the rill width and
mean hydraulic coefficient. Compute erosion at each strip midpoint.

| Control | Inflow | End |
|---|---|---|
| 1641 OFE 2, day 1328 | 35.96318588 L over 3.663344272 s, one eighth of the donor step | 600 s |
| 925 OFE 1, day 1902 | Imposed 0.03005799227 m³/s for one transit L/v | 4L/v + 60 s |

Use grades 0.28 then 0.50 at 5% of length on 1641 and interpolate
the captured grade on 925. The first OFE of 925 has no such historical
upstream donor. Loaded tests use 0.65890202366 kg per 0.03596318588 m³
partitioned by receiver mineral fractions. Clear tests allow local
detachment. Neither pulse is a reconstruction of an observed storm.

For width B = area/L and plateau rate Q, speed v = (α²Q/B)^(1/3).
Use dt = C dx/(1.5v), shortening steps at pulse and observation ends.
The [analytical integral](../20261221_boundary_admission/admit.rs)
uses b = 2x/(3v), arrival x/v through x = 3vT and T + √(b³/(2T))
thereafter. Flow is zero before arrival, Q on the remaining plateau
through T+b and Q(b/(t−T))³ in the fan. The separate
[MUSCL–Hancock route](../20261221_hillslope_study/alternate.rs)
uses a limited spatial reconstruction. Only the analytical route uses
the known front to drive transfers.

Hold the accepted parent face volume and opening mobile volume V
fixed through all local reactions. Run W06 Physics::cell with the
reaction discharge and zero withdrawal, evolving suspension in order.
Withdraw the original outgoing fraction once at close. Mix incoming
mass after withdrawal. Stock arriving at close can leave on the next
step. Preserve deposited mass by source and accumulate aggregate class
increments in W06 order. The analytical solution supplies water.
Mineral exchange and advection remain discrete on both routes.

## Local exchange

* **Parent** uses mean discharge over the entire step.
* **Wet** uses the same volume divided by the duration after analytical
  arrival. MUSCL lacks that arrival information.
* **Shear** retains the wet interval where known. Split at the plateau
  end and bracketed critical shear crossing. Precompute the critical
  rate on [0, 2Q] per grade. Locate bracketed changes by bisection
  to adjacent representable values.
* **Capacity** also compares carrying mass (capacity rate times V
  divided by discharge) with the suspended mass at each panel opening.
  Split once when endpoint predicates differ. This test can miss
  interior reversals and does not track a continuously moving load
  threshold. Re-evaluate actual stock in every reaction. Constant
  discharge segments take one reaction. Vary equal panel counts on
  the changing portions only.

Normalize subinterval integrals to the accepted amount. On MUSCL use
a centered linear time profile with the minmod slope of neighboring
mean discharges at interval midpoints. Limit magnitude to twice the
mean divided by duration to keep endpoints nonnegative. Use zero slope
without both neighbors. This offline calculation reads the next step.
It is a sensitivity test, unsuitable as a causal delivery law.

[Events](events.csv) include 420 cases, 20 through 640 cells by
doubling at C = 0.375. Repeat at C = 0.1875 and 0.75 for 40–160
cells. Test 2, 4 and 8 panels at C = 0.375 through 160 cells.
At 640 compare only parent and one-panel capacity. First contact is
the first positive outgoing step at each strip. Exposure integrates
wetted area above critical shear. Potential integrates the corresponding
unloaded detachment. Masses are in kg and times in seconds.

[Phase](phase.csv) repeats 132 analytical controls on 1641. The
constant-speed shock reaches face j at tick 1.5j/C. Test raw x/v,
the aligned tick, its adjacent floating-point times and seven shifts
of the step lattice, each beginning with a shortened step. Keep the
post-intersection front unchanged. [Onset](onset.csv) records the
loaded first outgoing step at each face. [results.py](results.py)
checks strip 5 independently using opening mass times class fractions,
water admitted since the previous face's arrival, and the zero-capacity
loss fraction 1 − exp(−fall speed × contact area × duration / V).

[Arrival](arrival.csv) repeats the one-panel capacity runs at C = 0.375
from 40 to 640 cells. Bin each entire interval by the analytical
arrival, using the common lattice for aligned shock labels. Bin 0 ends
by arrival, 1 straddles it, 2 starts at or after arrival and ends by
T+b, and 3 covers the rest including a plateau-to-fan transition.
Detachment and deposition sums must recover event totals within 10⁻⁷
relative. Last-bit differences in the two shock clocks can label
tiny analytical detachment as early.

## Checks and outputs

[Run checks](run.py) match 192 prior [class and total rows](../20261221_hillslope_study/classes.csv)
at C = 0.375 through 160 cells, both routes and inlet loads. All 960
values match exactly, including closing suspension. The largest relative
water residual was 1.97 × 10⁻¹⁴ or less across the 420 cases. The sum
of absolute reintegration errors on subdivided intervals divided by
total inflow times cell count was at most 1.71 × 10⁻¹⁶. Direct
whole-interval and constant-rate shortcuts contribute zero by construction.

[Minerals](minerals.csv) uses origin 1 for inlet, 2 for local and 0
for combined mass, classes 1–5 and 6 for total. Require finite
nonnegative terms and input + detachment = deposition + export +
remaining suspension within 10⁻⁷ of the larger side, separately by
origin and class. Maximum relative residual against supply was below
7.10 × 10⁻¹⁴. [Sections](sections.csv) applies the same balance to
each of 20 equal spatial sections for total mass. [Differences](differences.csv)
counts zero/positive activity changes and sums absolute section
differences against the parent on the same water or analytical capacity
with matching panel count. Local differences cannot cancel downstream.

## Full histories and cost

[history.py](history.py) adds [counters](fieldwork.rs) to W06 in
scratch for all four day-one histories. In [histories.csv](histories.csv)
mode 0 has no mobile water or positive loss, 1 has water and zero
outflow, 2 starts positive after a reset or gap, 3 follows a contiguous
zero with positive flow, and 4 continues positive flow. With zero
mobile water, modes 5, 6 and 7 mark positive reinfiltration, depression
capture or both. Reset prior observations each OFE-day. Count available
mass after splash. Detached mass records rill generation. Day, time
since midnight, strip, discharge and duration describe the largest
deposit per group, with zero placeholders for groups without deposits.

[measure.py](measure.py) adds separate [work counters](work.rs).
In [work.csv](work.csv) OFE 0 sums all elements, phase 0 marks rain,
1 a rain-free incoming packet, 2 neither, 3 all. Loaded, multi and
sources count opening entries. Empty means zero outflow with no entries.
Stranded means zero outflow with entries, regardless of mobile volume.
Positive outflow is active. Test exact hydraulic operand bits on
adjacent strips, the previous step at that strip within the hour,
and anywhere earlier in the same step.

Time clean release binaries separately with the [A05 harness](../20261221_hydrology_architecture/bench.py).
Native hourly Forest comes from `b96bfced25b7388e930100693f5549df93375a99`.
The Rust workload includes configured water quality. Use one warm-up
and three scored serial runs on CPU 6, alternating order on a shared
Xeon E5-2697 v2. [Reuse](../20261221_hillslope_study/cost.py) skips
empty cells and repeats no equal-slope shear solve. [Ranges](shortcut.py)
groups adjacent empty cells, preserving the transfer into the first.
Constants additionally precomputes cover friction and particle
specific gravity powers. [performance.py](performance.py) checks every
Rust report and budget against fixed 32, including warm-ups, and takes
medians of paired ratios. All 32 Rust trials and all six instrumented
deck runs matched. The two work totals also agree with the history
observer. This series cannot qualify a full candidate.

## Verification

Rust 1.92.0 and Python 3.12.3 on x86_64 Linux. A clean offline replay
matched all eight deterministic laboratory tables byte for byte. The
history and timing steps ran individually and a second reduction
reproduced their four tables. The workspace passed 642 tests with five
ignored. All 40 focused tests passed including the manual cases.

```sh
cargo test --workspace --locked
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests continuous::erosion::timed::tests --include-ignored --test-threads=1
```

[contact.html](contact.html) needs only a browser. To regenerate and
optionally check the isolated file with installed Playwright and Chrome,
run the following from the repository root. The check exercised all
41 combinations at two widths with networking disabled, one file request
and no page errors.

```sh
k=docs/work-packages/20261222_contact_settling
.venv/bin/python -B "$k/view.py"
d=$(mktemp -d)
cp "$k/contact.html" "$d/"
node "$k/offline.cjs" "$(node -p 'require.resolve("playwright")')" /usr/bin/google-chrome "$d/contact.html"
```
