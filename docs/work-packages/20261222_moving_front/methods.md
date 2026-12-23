# Reproduction and interpretation

Run from the repository root in the [project Python environment](../../python.md).
Both commands create and print fresh scratch paths. The first uses local
Git objects and Cargo offline. The second needs the [A05 deck sources](../20261221_hydrology_architecture/protocol.md)
and runs only 1641 and 925 from day one.

```sh
m=docs/work-packages/20261222_moving_front
bash "$m/replay.sh"
bash "$m/replay.sh" histories
```

[build.py](build.py) assembles the [earlier laboratory](../20261221_hillslope_study/lab.py)
from W06 `716195208cb3180badb45b9b36b46099d9d30dee`, retaining its
algebraic hydraulic underflow guard. It imports the [contact reaction and clock](../20261222_contact_settling/contact.rs)
before the old routing loop. [run.py](run.py) dispatches independent
runs and concatenates their tables in manifest order. The two build
hashes identify the base and the extended executable. The history branch
builds clean W06 separately, without the laboratory guard.

## Moving water

The [experiment](experiment.rs) uses the [prior inputs](../20261221_hillslope_study/inputs.csv)
and [clock, grades and mineral fractions](../20261222_contact_settling/methods.md#forcing-and-transport).
A rectangular pulse supplies 35.96318588 L over 3.663344272 s on
1641 OFE 2. Stop at 600 s. On 925 OFE 1 impose 0.03005799227 m³/s
for one transit L/v and stop at 4L/v + 60 s. The 1641 sustained
inlet and uniform wet cutoff both run for 2L/v. These controls omit
rain, local intake and storage. The water coefficient is uniform.
Grade varies for erosion. Keep rill width fixed.

For plane width B, plateau discharge Q and flux law q = α h^(3/2)
per unit width, normalize depth by H = Q/(Bv), distance by dx and
time by dx/v with v = (α²Q/B)^(1/3). The characteristic speed at H
is 1.5v. Nominal dt is C dx/(1.5v), shortened at pulse and observation
ends. Phase moves the time lattice without moving those two endpoints.

[track.rs](track.rs) uses a single advancing edge. The [pinned openWEPP
characteristics oracle](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-hillslope-orchestrator/src/ofe_routing/iwagaki_oracle.rs)
gives the jump-speed principle for a different exponent. Here the
jump to zero depth travels at q/h. This scratch update carries only
the wet fraction f in the leading cell, with minmod MUSCL–Hancock on
full upstream cells. Its other inputs are opening strip volumes,
step duration and the incoming amount. The analytical wave is used
for scoring and in the separate exact control only.

1. In normalized units reconstruct tip depth h as whole-strip mean
   depth divided by f. The upstream slope limiter also sees this depth.
   At f = 0 initialize speed from the cube root of incoming rate.
2. Advance by distance d = √h dt in the partly filled cell. If the
   strip fills, the fraction of the step with outflow is
   a = max(0, d − (1 − f))/d for d positive. Transfer depth
   h max(0, d − (1 − f)) to the next cell. Carry the excess distance
   as its wet fraction. One crossing per step is possible. All
   transfers must be funded by opening stock. Apply incoming mass at
   close. No depth tolerance truncates a tail.
3. The face variant reacts over a dt at the wet discharge. The area
   variant also reacts before crossing, with effective duration
   (1 − a) dt [f + min(d, 1 − f)/2]. This integrates linearly growing
   wetted area for a constant tip speed and an opening mixing volume.
   Exclude the newly swept area in a cell with no opening water from
   exchange and report it as unfunded_area_m2s. Even after two reaction
   intervals withdraw sediment only once in the accepted water fraction.
   The analytical comparison uses mean rate over the actual wet time.
   No shear or capacity splitting here.

[geometry.csv](geometry.csv) independently checks opening-to-closing
water and the integrated wetted area under a sustained unit pulse.
At time t, wet length l = min(t,n) gives area-time l(t − l/2).
The 63 checks include times adjacent to a clock step. Largest
normalized stock error was zero and maximum absolute area-time error
was 5.56 × 10⁻¹⁷ or less. Excluded area is counted for this geometry
test. It is omitted only when applying the sediment law.

## Outputs and checks

[water.csv](water.csv) has 114 controls. Double cell count from 20 to
640 at C = 0.375. Add C = 0.1875 and 0.75 and shifts from 1/8 to 7/8
of a step at 40, 80 and 160 for each tracked pulse. The shock and wet
cutoff use all three Courant numbers at all six grids. Mean L1 compares
interval volumes at 20 stations with the [analytical integral](../20261221_boundary_admission/admit.rs),
normalized by supply including initial water. Whole early volume uses
intervals ending by arrival at these stations. Early volume uses every
face including partial intervals under the wet mean rate. Arrival
denotes the first downstream wet time. The maximum lead and lag use
all faces. Rate error sums absolute volume discrepancies from wet rate
times duration and divides by supply times cell count.

[events.csv](events.csv) has 288 clear and loaded pulse cases. Opening
donor concentration for loaded tests is 0.65890202366 kg per
0.03596318588 m³. Before fields count local exchange in whole intervals
ending by analytical arrival. Partial fields count exchange on the
advancing area. Early crossing apportions transferred mineral mass by
the early share of water. It sums over faces and may count the same
material more than once. Neither cumulative crossings nor detachment
ahead of the downstream face is an outlet load.

[minerals.csv](minerals.csv) reports donor (1), local (2) and combined
(0) balances by class and total (6). [sections.csv](sections.csv) checks
20 equal sections. The input plus detachment equals deposit, export
and remaining suspension within 10⁻⁷ relative to the larger side.
Water imbalance is checked after each step against cumulative supply.
The largest water and source residuals were below 5.56 × 10⁻¹⁴ and
3.08 × 10⁻¹³. [check.py](check.py) compares the wet cutoff against
the prior MUSCL run and analytical wet exchange against the earlier
results through 320 cells. [spatial.csv](spatial.csv) compares each
section with the continuous potential, analytical face run at the same
resolution and the next finer grid where available. Differences are
absolute before summation. Switch counts use zero versus positive.

## Rewetting

[cycle.rs](cycle.rs) isolates one strip of the 32-strip geometry with
midpoint plane grade. It calls W06 Wave::advance_observed, Ponding::step
and Physics::cell. Use the captured conductivity Ks and suction, zero
initial wetting front, zero percolation, no rainfall and a loaded
opening depth D = min(Ks Δt, H). Each phase spans the 32-cell nominal
step Δt at C = 0.375. This depth permits full initial entry in one
phase. Apply loss, then a lull, then one clean boundary addition of H
at rewetting. Subdivide each phase by powers of four from 1 to 4096.
The inlet pulse is applied once regardless of subdivision.

Set soil room and depression capacity to zero for the control. Assign
the loss limit entirely to either process or half to each. Use D/2,
the adjacent floating-point depths below and above D, and D itself.
Keep capacity at rewetting or reduce it to zero to force a spill.
This change tests accounting only. Rain-free soil entry first draws
on stored water, then on mobile water. Capture can refill emptied
storage, so gross capture can exceed the storage capacity.

In [cycle.csv](cycle.csv) water amounts are per phase, depths in metres
and stocks at phase close. Mineral masses are cumulative in kg.
[fate.csv](fate.csv) keeps both origins for each class at every close.
All 294 cycles close to 10⁻⁷ or better. At full loss, independently
check whether the first increment permits outflow. For required entry
F = D − depression capacity and suction S, the initially ponded
Green–Ampt time is [F − S ln(1 + F/S)]/Ks. Outflow precedes exhaustion
if the first substep is shorter. The donor deposit and export must
remain unchanged after the loss phase once all suspension has cleared.

[observe.py](observe.py) traces two strips at the [prior maximum visits](../20261222_contact_settling/histories.csv)
without changing their updates. [history.csv](history.csv) includes
all 1,878 accepted visits on those OFE-days. Times are seconds since
midnight. Opening mass precedes splash. Left mass excludes next_in_kg,
the upstream transfer applied at close. Water and mineral balances are
checked per row. Clean and observed executables must differ and produce
identical reports and budgets.

## Verification

Clean manual replays matched all eight laboratory tables and the
history table byte for byte. The workspace suite passed 642 tests with
five ignored. The focused suite passed all 40 tests including manual
controls. Linux x86_64, Rust 1.92.0 and Python 3.12.3.

```sh
cargo test --workspace --locked
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests continuous::erosion::timed::tests event::ponding::tests --include-ignored --test-threads=1
```

[front.html](front.html) is a single file. The optional browser check
exercised 166 settings at two widths with networking disabled. It
requested the local file once and produced no page errors.

```sh
m=docs/work-packages/20261222_moving_front
.venv/bin/python -B "$m/view.py"
d=$(mktemp -d)
cp "$m/front.html" "$d/"
node "$m/offline.cjs" "$(node -p 'require.resolve("playwright")')" /usr/bin/google-chrome "$d/front.html"
```
