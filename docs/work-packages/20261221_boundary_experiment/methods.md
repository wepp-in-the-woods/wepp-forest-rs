# Reproducing the boundary experiment

Run manually from the repository root with the [project Python](../../python.md)
environment and local A05 inputs. Use a fresh directory on a build volume.

```sh
c=docs/work-packages/20261221_boundary_experiment
a=docs/work-packages/20261221_hydrology_architecture
p=.venv/bin/python
work=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
"$p" -B "$c/replay.py" "$work"
"$p" -B "$c/check.py" "$work/runs" "$work/results"
for f in "$work/results/"*.csv; do diff -u "$c/${f##*/}" "$f"; done
```

[replay.py](replay.py) uses the [2A.3 builder](../20261221_spatial_convergence/build_mesh.py)
to archive 716195208cb3180badb45b9b36b46099d9d30dee. Both binaries
use locked Cargo release builds. The script prints binary digests, wall
and CPU seconds, peak KiB, exit and completion. The second build adds
[boundary.rs](boundary.rs) inside continuous/erosion/timed.rs and captures
hydraulics in hourly.rs. The observer works on copies. Each deck runs
from day one with and without observation. A05 compares every report and
the budget file when present. The short trials run within the observer,
up to eight threads per deck. Timings here include diagnostic work.

## Opening state and controls

[anchor.csv](anchor.csv) records the two real contacts. Days 1328 and 714
are 1641 profile OFE 2 on 0004/233 and 1617 fixed OFE 3 on 2001/348.
Capture Wave, soil room and Plane immediately before the first simultaneous
arrival. Reapply all packets and require the original dt and all strips'
spill, mobile water and outflow to match exactly. Compare first depth, Q,
shear, critical value, arrival time, volume and cell count to the archived
2A.3 traces. The observer copies the mineral inventory before acceptance.
Use rill widths after the original SHEART update throughout the controlled
minute, including the no-packet control. Both widths are 0.15 m in both
cases. This isolates the volume and does not test width evolution.

The direct and return trials preserve their own actual opening profiles.
Replicate each parent strip 1, 2, 4 or 8 times. Copy intensive quantities
including front, room and sampled erosion slope. Divide each source's
suspended kg equally among the copies. Preserve the plane's alpha, length,
area, percolation, depression, conductivity and suction, the day's erosion
factors, cover and particles. Use the recorded rain rates, gross dry flags
and exact interval edges for 60 s after contact. Exclude later upstream
packets. Retain the coincident direct packet in 1617. There is no subsequent
hour close in either window. The trials stop before coupling the answers
back to soil, chemistry or management.

The three dry fixtures share the 1641 receiver, zero initial water and
suspension, no entry, percolation, depression or rain. Use its direct volume
and source classes (dry_load), the same volume alone (dry_clear), or the
1617 return volume alone (dry_return). The latter tests geometry transfer,
with 1641 erosion parameters. In tail, repeat the loaded dry fixture over
600 s. All toe quantities are exports from the test receiver.

## Supply and clock

Let D be the measured duration of the 1641 upstream step. The upstream
release ended at contact. A prescribed rectangle **starts** at that instant
and pays out V times the elapsed fraction at right edges. This causal
duration experiment shifts the centroid. It does not reconstruct the
within-step flux. The 1617 slot of 3600 s is accounting metadata. No
return rate was observed. Treat all imposed inflows as numerical laboratory
controls. No field observations or new field parameters are used.

- base omits the test packet. pulse gives it all at the left edge.
- sixteenth, eighth, quarter, half, rect and double specify durations
  D/16 through 2D by successive doubling.
- d3 through d24 and fast3 through fast24 use 3, 6, 12 or 24 donor cells
  independently of receiver size. The upstream laboratory reach uses the
  receiver's width and alpha. Set initial uniform depth from
  Q = V/T = width × alpha × h^(3/2) with T = D or D/8 respectively.
  Choose length V/(width × h), retain V after rounding length to the Plane
  type, and report the resulting transit time L/(alpha × sqrt(h)).
  No head inflow, losses or donor erosion. The same Wave solver supplies
  each outlet crossing. A uniform passive concentration apportions the
  original source classes. This controls spatial diffusion in a known
  recession, independent of actual donor history.
- midnight repeats the dry eighth with the time origin shifted so the
  midpoint is a date boundary. [day.csv](day.csv) separates water accepted
  before midnight, due at midnight and still awaiting release, with the
  corresponding mineral inventory. New local detachment changes day.
  Transferred material retains its generating day. Compare against the
  continuous calculation. This tests fixture accounting across a date
  change, separate from production rollover.

Use a shared 32 or 64 Hz clock, split at every rectangular endpoint and
recorded weather edge. Require one accepted water advance per interval.
The finite supplies enter at the next step start. Count any last crossing
due at cutoff separately from water still on the donor. Neither enters
the receiver early. The observed dt of the original step is reserved for
reconstruction.

## Independent checks and outputs

For an impermeable dry receiver the pulse has h = VN/A and
Q = alpha × (A/L) × h^(3/2) before the first withdrawal. Use the promoted
model geometry and f64 roundoff allowances for multiplication, division
and the wave's mean power. For the uniform donor the rarefaction depth is
(2x/(3 alpha t))² behind its leading characteristic. Its remaining fraction
is 1 − u through u = 2/3 and 4/(27u²) thereafter, where u is time divided by
initial transit time. Require decreasing maximum absolute fraction error
on donor doubling.

For the loaded dry receiver after a rectangle of duration T, replace t
by t − T in the rarefaction. Its leading characteristic meets the dry
front at 3T. In all three long trials this occurs before the toe. Integrating
over length L gives storage C/(t − T)² with C = 4AL²/(27 alpha²). The
front reaches the toe when this equals V. T = 0 gives the pulse limit.
[recession.csv](recession.csv) compares storage at 600 s and gives the
analytical front time. Small numerical water ahead of the front counts
in exact wet/dry tests.

[check.py](check.py) audits each receiver, donor plus transfer and each
source by class at 10⁻⁷ relative to the larger physical side, requiring
exact zero when one side is empty. It checks source days, generated kg
against gross rill plus interrill, switches and the complete crossing of
grids. The model's own step checks remain active.

- [trial.csv](trial.csv) gives first-strip maxima h after entry and before
  outflow, Q and shear, start of earliest peak step, reach maximum shear,
  first-strip seconds above critical, wetted area time over the reach,
  its above-critical subset and largest simultaneous above-critical area.
  Other quantities are whole-reach totals or stocks. No downstream flux
  correction is applied.
- [class.csv](class.csv) gives kg for each origin in particle order 1–5.
  Incoming includes the entire supply. Accepted plus pending must equal
  incoming. Initial plus accepted plus generated must equal deposited
  plus exported plus closing suspension. Absent origins carry zero mass.
  Existing permanent bed deposits are outside the mobile ledger.
- [changes.csv](changes.csv) gives finer minus coarser differences and
  zero/positive switches, identified by the finer endpoint. Hold the two
  other axes fixed. Omit the two date controls from refinement counts.
