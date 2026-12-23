# Reproduction and interpretation

Run from the repository root in the [project environment](../../python.md).
Keep Python assertions enabled. The manual scripts write to fresh scratch.
No folder of historical results is needed for the first command.

```sh
j=docs/work-packages/20261221_hillslope_study
bash "$j/replay.sh"
```

This builds an offline Cargo laboratory from Git object
`716195208cb3180badb45b9b36b46099d9d30dee` and [inputs.csv](inputs.csv).
It replays the soil matrix and cascade, runs original and guarded arithmetic,
and compares ten output tables with the committed files. The second
command below also needs the [A05 deck sources](../20261221_hydrology_architecture/protocol.md),
sibling Forest checkout, CPU 6 and either the field files or HTTPS access.
It runs only the bounded manifest. Omit the final argument to fetch the
field tables into scratch. Timing series vary between executions.

```sh
bash "$j/replay.sh" histories /home/roger/Downloads/SageSTEP-1504518
.venv/bin/python -B "$j/render.py"
```

The [viewer](study.html) travels alone. Rebuild it from the CSVs and
[template](view.in) with the last command. The optional browser check
uses an existing Playwright installation and Chrome. Only the HTML is
copied into the test directory.

```sh
d=$(mktemp -d)
cp "$j/study.html" "$d/"
node "$j/offline.cjs" "$(node -p 'require.resolve("playwright")')" /usr/bin/google-chrome "$d/study.html"
```

Local verification used Rust 1.92.0 on Linux 6.8.0-155-generic x86_64,
Xeon E5-2697 v2, Python 3.12.3, and Cargo release with the lockfile.
The offline replay reproduced all ten tables. The other checks were
run individually, including the full clean and observed histories,
parallel daily exports, serial benchmarks and re-reduction of those
results. The optional browser check covered 1,244 settings, one
file request, keyboard-compatible section buttons and narrow screens.
The workspace suite passed 642 tests with five ignored. The focused
wave and hourly suite passed all 30 including the manual convergence
matrix. See the [previous subdivision and width checks](../20261221_spatial_convergence/decision.md#resolution-and-timing).

```sh
cargo test --workspace --locked
cargo test --locked --lib -- continuous::wave::tests continuous::hourly::tests --include-ignored --test-threads=1
```

## Controlled inputs and accepted faces

[Capture](capture.py) takes the first contact operands on the specified
simulation day in an unshortened W06 history, then compares clean and
observed products. [Laboratory builder](lab.py) extracts Ponding, Wave,
the timed erosion state and operands, and the analytical
[face integral](../20261221_boundary_admission/admit.rs). Inspection
variables belong to the scratch executable only. For 1641 reuse the
[preceding plane](../20261221_front_exposure/law.csv), including its
two grades and fixed rill, in place of the raw profile. Keep the 925
and 1143 piecewise-linear profiles. Use the captured mean hydraulic
coefficient per plane, local midpoint grade for shear, a fixed rill
width including strip one and the plane's own particle fractions.
All three synthetic receivers are impermeable, without rain, storage
losses, width growth or interrill generation.

| Control | Plateau input | End of inflow T | End of observation |
|---|---|---|---|
| 1641 OFE 2, day 1328 | 35.96318588 L divided by 3.663344272 s | One eighth of [donor step](../20261221_boundary_experiment/anchor.csv) | 600 s |
| 925 OFE 1, 2025/075 | [Contact Q](../20261221_spatial_convergence/contact.csv) of 0.03005799227 m³/s | L/v | 4L/v + 60 s |
| 1143 OFE 5, 2025/074 | 13.38724745 m³ divided by 60 s | 60 s | 4L/v + 60 s |

The last volume includes direct and return supply. The synthetic load
uses a uniform 0.65890202366 kg per 0.03596318588 m³ for comparability
even on the other two geometries. This is a stress test. It assigns
no mineral source to actual returning soil water. The 1641 sustained
case uses the same Q until 2L/v. The wet cutoff starts at uniform depth
Q/(Bv) and stops at 2L/v, with B = area/L and v = (α²Q/B)^(1/3).

[Routing](probe.rs) uses 20 through 640 cells in powers of two on
dt = C dx/(1.5v). Split at input end and observation end. For the
shifted 1641 pulse anchor the time lattice to T, with a short first
step. Report nominal dt separately. Availability follows the W06 rule
that arrivals at close can first depart next step. Reject any unfunded
transfer. The [alternatives](alternate.rs) use a minmod linear
reconstruction with Hancock prediction and the constant-material
specialization of openWEPP `ce22bcd` in
`crates/openwepp-hillslope-orchestrator/src/ofe_routing/kinematic_wave.rs`.
Use corrected [limiter directions](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/work-packages/20260706-mofefid-d10b-gap005-source-authority-reconciliation-001/artifacts/limiter-adjudication-evidence.md),
both positivity-limited stages and conservative TVD face correction.
Use exact zeros for vanishing gradients and omit upstream tiny-depth
roundoff repairs. This screen is specific to our interface.

For a dry rectangle let b = 2x/(3v). First wet time is x/v through
x = 3vT and T + √(b³/(2T)) thereafter. Discharge after arrival is Q
until T+b and Q[b/(t−T)]³ thereafter. The wet cutoff has first wet
time zero and T = 0. Integrate these discharges over each accepted
interval. Face L1 sums absolute volume differences divided by total
input or the initial wet stock. Its two time components split by
interval end at 3T, meaningful for the finite pulse. Early volume
counts only complete pre-arrival intervals. First wet bounds refer to
the first positive interval, including arbitrarily small precursors.
Half-height fields are first and last interval ends at or above Q/2.
Peak time is the first strict maximum, including rounding differences
on plateaus. Zero is the sentinel for an unreached rate. Exposure,
potential and gross mass columns sum over strips within a section.
The remaining hydrograph columns use its downstream face.

[Continuous integration](analyze.py) inverts the rectangular Chezy
relation with hydraulic radius R, width w, slope S, spacing d and
friction f. Use Q = √(8gS/f) (plane width/d) w² R^(3/2)/(w−2R)
and shear = 9807 sin(atan S) R (1.11/f). Integrate the time with
shear above critical and Kr times positive excess, weighted by strip
area times w/d. Split at physical sections, profile breaks, the
meeting and threshold roots. Integrate the fan in u = (t−T)/b.
Doubling Gauss–Legendre order from 16 to 32 changed summed absolute
potential by at most 3.52 × 10⁻¹³ kg. This checks quadrature only.
The exact-face calculation still uses Forest's depth iteration and
midpoint slope. Sampling differences include that iteration.
Absolute sampling and propagation errors sum magnitudes section by
section. They need not add to the final error.

On unshifted pulses with C = 0.375 through 160 cells, advance both
clear and loaded suspensions over the same faces. Keep separate local
and imported source keys. Check each source and class independently
and compare class totals, including deposited and still-mobile stock.
Class 6 denotes the total. Empty section mass fields denote unrun
transport. [Original failures](transport_failures.csv) were rerun
by evaluating the positive two-thirds power as the square of a cube
root ratio when the original intermediate was zero. No mass or
discharge was discarded. Component times use the guarded build on CPU
6, alternating orders after warm-up, including the two sediment
updates and balance checks. Omit section sampling, file writes and
historical consumers. Require the same final class rows each run.

## Independent cascade

Use section 3.1 of [Papanicolaou et al.](https://doi.org/10.1002/2017WR021109)
for the three 8 m impermeable reaches. Slopes are 0.02, 0.015 and
0.01, with lateral supply 0.00108, 0.000638 and 0.0008 m/s for 10 s.
Report per unit width. Manning uses n = 0.009 and m = 5/3 as in
openWEPP's Iwagaki oracle. The matched Forest law uses m = 3/2 and
the bare surface below. Compare each law only with its own reference.

[Cascade](cascade.py) transforms distance to y = ∫α^(−1/m) dx and
depth to H = α^(1/m) h. Flux becomes H^m. In each reach the transformed
source s is constant. For cumulative storage U from the head, U_y = H
and U_t + H^m = F(y) with F the integrated supply rate.

- During forcing, H increases at rate s on a characteristic. Over a
  reach the displacement is (H_end^m − H_start^m)/s. Neither the head
  disturbance nor a new interface wave can cross its whole reach before
  cutoff, checked explicitly. Minimize the action at cutoff among the
  local, head and admissible entering branches. Include both branches
  when characteristics cross. Along a path integrate
  dU/dt = F + (m−1)H^m with F−H^m constant.
- After cutoff at T, minimize U(z,T) + (t−T)(m−1)
  [(y−z)/(m(t−T))]^(m/(m−1)) for upstream z. Include the stationary
  point on each flat-depth segment. Subtract the resulting storage
  from supplied volume and difference on 0.25 s bins. The 16,384
  versus 65,536 panel comparisons differ in L1 by 3.97 × 10⁻⁸
  (Manning) and 1.33 × 10⁻⁶ (Forest) or less.
- Independently debit outgoing volumes at opening depth and add lateral
  supply at step close. Compare the [actual W06 update](patches.rs)
  with source-averaged power on the same Forest inputs and clock.
  Use a speed bound from the largest transformed supply and split bins
  evenly below the Courant limit. Retain positive closing stocks at
  100 s for Manning and 600 s for Forest. For the reported plateau
  compare quarter-second bins with α₁(10r₁)^(3/2), allowing eight
  ulps of total volume divided by bin duration for differencing.

## Physical contrasts

[Patch driver](patches.rs) uses three 4 m by 1 m reaches, 4, 8 and 16
cells each. Mean grades are 3.5% or 14%. Multiply by (1,1,1),
(1.5,1,0.5) or its reverse. All use 0.15 m rills spaced 1 m apart.
Bare has 1 mm initial and current roughness. Rough uses 40 mm.
Vegetated uses 1 mm, 0.999 cover, 0.82816315 m canopy, 6 m maximum
height and 17 maximum live friction. These are prescribed contrasts
using the W06 aggregate friction law. They are neither calibrated
SageSTEP parameters nor a reconstruction of Iowa. Consider B, R and V
uniformly and reverse BRV to VRB at identical relief.

Apply either 15 or 45 L/min across the inlet for 12 minutes, or
constant 23 or 92 mm/h rain for one hour. Allow 20 more minutes of
drainage, keeping all ending stock. Constrain dt by full potential
unit supply through each material at Courant 0.75, subdividing minutes
evenly. Confirm one accepted wave step per reach. Report the first
positive minute, peak minute and volume-weighted time using bin centers.
Outflow in L per minute is the one-minute volume in litres. Blank
centroids have zero outlet volume. Compare 16 minus 8 cells and, at 16,
BRV minus VRB. See [contrasts.py](contrasts.py).

- Sealed has zero conductivity and depression capacity.
- Dry and limited share conductivity 9.3000017 × 10⁻⁶ m/s and
  suction 0.01875467 m from 1641 and depression capacity 0.0112202 m
  from 925. Only available room varies, 100 versus 5 mm. Both start
  with zero wetting front. This isolates finite room without
  reconstructing a soil profile. Percolation is zero.
- Sink uses 3 m room, 0.005 m/s conductivity, zero suction and
  depressions. Those bounds can absorb the entire largest inlet
  pulse on the smallest strip. Break applies this sink only on reach
  two. Assert zero discharge from the absorbing reach and account for
  local rain on the last reach. Check cumulative entry against room
  spent and the global water inventory every minute. Capture and
  reinfiltration are internal movements.
- Compute minimum SL/h and SL/(h Fr²) across reaches with positive
  mobile water using each reach's maximum pre-transfer depth,
  L = 4 m and Fr = α/√g. Apply the low-Froude screen conservatively
  to all wet reaches. A blank ratio means no mobile flow.

## Field support

[Field program](field.py) verifies release v1 of
[USDA 1504518](https://doi.org/10.15482/USDA.ADC/1504518), skips the
photo archive, checks the publisher's file digests and records
[SHA-256 values](files.csv). The local cache is
`/home/roger/Downloads/SageSTEP-1504518`. No redistribution of the
source archive or publication is needed. Group by site, year, plot ID
and rate or rain run. Inventory all three sites. Do no response
analysis at Castlehead. Within the other sites require all three
release series starting at recorded zero, increasing times, at least
two nonnegative measurements per rate and consistent runoff flags.
Keep genuine zeros and omit incomplete or inconsistent triples.
The printed plot clock has positive measurements at 0:00 in some
series. Do not infer the time from release to first runoff.

Integrate measured runoff and instantaneous runoff times concentration
by linear trapezoids on the original times, cutting the last interval
at the shortest recorded duration or 480 s. No extrapolation.
This is a common-window estimate. Actual bottles have finite fill times.
The rate sequence follows the [methods paper](https://essd.copernicus.org/articles/12/1347/2020/essd-12-1347-2020.html).
Each new rate inherits the preceding wetting. Bordered plots follow
large-plot rainfall by roughly two hours. Join RI to LP by changing
only the experiment prefix within site and year, checking field
number. Keep velocity in m/s and mean rill depth at 2 m in cm.
Estimate summed wetted width as count times mean width. The source
TRAW includes dry gaps. Preserve zeros in the observation table.
Use positive paired values for ratios. Missing sentinels become blanks.

## Performance and product checks

Use [the pinned cases](../20261221_hydrology_architecture/cases.csv)
and [A05 protocol](../20261221_hydrology_architecture/protocol.md).
The same clean W06 binary runs plain and selected fixed. The same
scratch [reuse binary](cost.py) runs control and selected reuse. First
skip an empty suspension with zero outflow, still accepting incoming
load at step close. Then reuse the grown-width shear for an identical
end slope. Rebuild separately with the W06 observers for audits.
[Verification](verify.py) compares HBP, interchange and applicable
species report bytes, daily CSV and harvest, then reconstructs
[W06 windows and bounds](../20261221_conservative_water_state/methods.md).
Unselected comparison is plain against control. Selected comparison
is fixed against reuse. Only the selected observed run has the
independent stock counters.

One worker per execution on CPU 6, fresh staging, locked release, warm-up
repetition zero and three alternating scored pairs. Use median of paired
ratios per deck, nearest-rank p95 across the five decks, largest pair
and pooled wall seconds. Native is the frozen hourly Forest executable
from `b96bfced25b7388e930100693f5549df93375a99`. The shared comparison
disables Rust water quality on both P11s. [Other denominators](baseline.csv)
pair plain Rust in the same series and [Stage 1](../20261221_hydrology_architecture/base.csv)
by matching repetition in the separate frozen series. In scores,
paired speedup divides fixed time by the named build time. The component
benchmark has no bearing on these gates.

For a separate profile, stage 1617 using the A05 bench.prepare helper
with mode fixed and preserve its working directory and environment.
Run the returned command under `perf record -e cpu-clock:u -F 499`
and report self samples with `perf report --stdio --no-children --sort symbol`.
Here power accounted for 23.47%, wave advance 10.91%, log1p 8.11%,
erosion cell 7.92%, Yalin 7.49%, shear 6.73% and runon WQ 4.26%.
These are sampled symbols. They are not an exclusive decomposition
by physical process. See the existing [phase profile](../20261221_hydrology_architecture/work.csv)
and [per-OFE step counts](../20261221_spatial_convergence/work.csv)
for the separate workload evidence.
