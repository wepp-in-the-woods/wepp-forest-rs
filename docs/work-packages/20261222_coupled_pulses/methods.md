# Reproduction and interpretation

From the repository root, use the [project Python](../../python.md)
with assertions enabled. The first command checks the saved data.
The second prints a new scratch path, builds with Cargo offline,
runs the matrix, checks it and compares all nine CSVs byte for byte.
Allow 12 concurrent worker processes. The third rebuilds the
[standalone viewer](pulses.html) from the saved tables.

```sh
d=docs/work-packages/20261222_coupled_pulses
.venv/bin/python -B "$d/check.py" "$d"
bash "$d/replay.sh"
.venv/bin/python -B "$d/view.py"
```

Optional browser check with an installed Playwright module and Chrome.
The two shell variables point to the module directory and browser binary.

```sh
copy=$(mktemp -d)
cp "$d/pulses.html" "$copy/"
node "$d/offline.cjs" "$PLAYWRIGHT" "$CHROME" "$copy/pulses.html"
```

The [builder](build.py) uses the [study laboratory](../20261221_hillslope_study/lab.py)
at W06 `716195208cb3180badb45b9b36b46099d9d30dee`, including its
hydraulic underflow guard. It exposes the mean power function locally
and compiles the three Rust files here into scratch. The moving edge
and multiple wet areas are experimental. The [upwind control](reference.rs)
uses W06 whole strips, Wave::advance_observed and State::advance
with the same forcing at step close. It retains its own internal
substeps. Neither branch changes the shipped CLI.

## Forcing and controls

Use the [captured operands](../20261221_hillslope_study/inputs.csv)
from 1641 OFE 2 day 1328 and 925 OFE 1 day 1902. For each, keep the
scalar grade (0.489 or 0.258165), roughness law, fixed rill width,
conductivity, suction and five class properties. Plane breadth B is
area divided by length L for both water depth and volume accounting.
The captured rill geometry stays in the erosion calculation. Omit
rain, return, percolation, and changes in grade. These are synthetic
rectangles using the [previous rates](../20261222_moving_front/methods.md#moving-water).

For unit-width flux q = α h^(3/2), define v = (α² Q/B)^(1/3), H = Q/(Bv)
and T = L/v. Two pulses each last 2T. Give each the same mass per
volume, 0.6589020236634798 kg per 0.03596318587850541 m³, apportioned
by the profile's fractions. Follow the second pulse for another 4T.

| Profile | Q (m³/s) | H (mm) | T (s) |
|---|---:|---:|---:|
| 1641 | 0.009817036895 | 2.719705 | 54.574214 |
| 925 | 0.030057992269 | 3.097038 | 1220.444278 |

| Loss case | Soil room | Depression depth D |
|---|---:|---:|
| sealed | 0 | 0 |
| storage | 0 | H/2 |
| intake | H/2 | 0 |
| both | H/2 | H/2 |
| deep | 100 mm | 0 |
| pond | 100 mm | H/2 |
| profile (925 only) | 100 mm | 11.220202 mm |

Room is a finite depth over wetted soil. The [matrix](run.py) sets
the sequences. Short and late gaps last 0.5T and 8T. One, two and
four give intermediate gaps in T. Patch starts the short test with
clear mobile H and retained D from L/2 to 3L/4. Donor sets rill
erodibility to zero for both pulses. Forget and erase reset only
the episode intake variable at the start of pulse two, respectively
where mobile depth is zero or everywhere. These diagnostic extensions
and the concentration trace follow the initial [protocol](package.md).

## Within one strip

[Water and sediment update](couple.rs) · [Clock and diagnostics](pulse.rs)

1. Track mobile extent f and the largest contacted fraction w of the
   current wetting episode. Normalize whole-strip water and episode
   intake depths by w for the W06 ponding step. Available soil room
   is max(0, w times room minus prior soil entry) in strip depths.
   Held water pays entry first. Mobile water pays the remainder and
   replenishes depression storage. Retire the episode when no water
   remains on the surface and none arrives. This pools wetting ages
   within a strip and approximates the soil under a returning front.
2. Use the mean of the flux law over opening and remaining mobile
   depth on f. Apply a minmod-limited Hancock prediction on wet
   interiors with a full central strip. An advancing tip has a
   volume budget q dt/dx. Covering already contacted length costs
   h = (q/α)^(2/3) per unit fraction. Virgin length costs h + D.
   Only the excess can leave, bounded by available mobile water
   after reserving new storage. A fresh incoming parcel sets its
   extent using the incoming wet discharge. Deficits on previously
   contacted ground are addressed by the next ponding step.
3. Use the pinned cell reaction with the partial strip's mean moving
   extent during advance and the wet duration of throughflow. Withdraw
   outgoing suspension by the exported fraction of mobile water.
   Accept incoming water and sediment at close, then charge new
   storage. Water moving to storage or soil does not automatically
   take a proportionate share of suspended mass. Exhaustion deposits
   residual suspension. Deposits stay in place. The protocol has no
   separate mineral inventory in depressions.
4. Nominal step is C dx/(1.5v), divided evenly across each phase by
   rounding the step count up. Shorten at characteristic Courant one
   using the maximum of H and current wet depths. C defaults to 0.375
   in the matrix. The local panel test applies only on a full strip
   with room for the mobile depth m when the ponded Green–Ampt time
   [I(F + m) − I(F)]/Ks is positive and within the step. I is the
   pinned infiltration integral and F the current episode intake.
   Subdivide up to that time, aggregate outgoing transfers and finish
   residual ponding before accepting new arrivals. This tests a local
   approximation. It leaves the neighboring cells on the global clock.

## Saved evidence

Keys are profile, loss, sequence, strip count, nominal C and local
panel count. Volumes are m³, mineral masses kg and times seconds.
Phase totals accumulate from the start except where indicated.

* [Events](events.csv) and [origins](origins.csv) give stocks and
  cumulative fluxes. Sources 1 and 2 denote the two pulses. Source
  3 denotes initial clear water in the water ledger and all local
  erosion in the mineral ledger. Capture is a transfer to storage.
  Reinfiltration counts direct mobile entry. Avoid adding either
  to total soil entry. Drying outflow sums gross internal and exit
  transfers on visits that empty before receipt of upstream water.
* [Zones](zones.csv) records four equal sections with first, last
  and active step counts for each phase. [Timing](timing.csv) gives
  first, 1%, 50%, 99% and last transfers for each source at each
  section end across the observation window. Times are posted at
  interval close. Percentages refer to observed transfers only.
  −1 means absent. A last transfer at the stop is right-censored.
  [Classes](classes.csv) gives final balances by source and class.
* [Exposure](exposure.csv) records first-pulse peak mass concentration
  and the history at first cutoff and restart. Still length counts
  contacted ground with retained water and no mobile water. History
  is the area integral of episode intake, already included in entry.
* [Solids](solids.csv) reports maxima and totals **within each phase**.
  For a closing mobile stock or exiting parcel use
  R = Σᵢ massᵢ / (1000 kg/m³ × specific gravityᵢ) divided by water
  volume. Dense columns sum transfers where R > 1. [Upwind](upwind.csv)
  records cumulative outlet diagnostics. [Trace](trace.csv) records
  strips 201 and 256 in the 1641 short pond test at 256 strips when
  mobile water opens or arrives. A missing denominator gives zero
  in the trace. The trace run reproduces the seven main tables exactly.

## Verification on 22 December 2026

The [checks](check.py) passed for 572 moving-edge runs and 113 upwind
controls. In the sealed and storage controls the first front fills
H + D before moving on. At distance x it should arrive at
t = x(1 + D/H)/v and pass Q(2T − t) by first cutoff.
All 208 section checks posted first transfer within one time step
including rounding. Maximum volume error normalized by supplied
volume was 3.63 × 10⁻¹⁴. Maximum observed moving-edge Courant number
was 0.77880. Maximum relative water and mineral balance errors were
8.58 × 10⁻¹⁴ and 1.98 × 10⁻¹² across both methods, below 10⁻⁷.
This tests arithmetic and simple wave travel. It cannot validate
the coupled sediment law.

A fresh offline build reproduced all nine tables byte for byte.
The offline page exercised 158 settings at 1080 and 375 px with
one local request. The focused continuous tests passed 40 cases.
`cargo test --workspace --locked` passed 642 with five ignored.
