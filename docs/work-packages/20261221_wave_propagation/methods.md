# Reproducing the wave experiment

Run manually from the repository root with the [project Python](../../python.md).
The probe has no external Cargo dependencies. Each invocation needs an
empty scratch directory. Keep Python assertions enabled.

```sh
set -eu
g=docs/work-packages/20261221_wave_propagation
p=.venv/bin/python
work=$(mktemp -d)
mkdir "$work/results"
/usr/bin/time -v "$p" -B "$g/run.py" "$work"
"$p" -B "$g/analyze.py" "$work" "$work/results"
"$p" -B "$g/render.py" "$work/results"
for file in wet.csv errors.csv sections.csv totals.csv propagation.html; do
    cmp "$g/$file" "$work/results/$file"
done
rustfmt --edition 2024 --check "$g"/*.rs
uvx --offline ruff check "$g"/*.py
```

[run.py](run.py) extracts W06 716195208cb3180badb45b9b36b46099d9d30dee
using Git. The scratch crate includes the wave, ponding and infiltration
modules, the rill friction and SHEARS functions and their constants.
A local error type and finiteness assertion support the two rill functions.
The analytical face integral comes from [admit.rs](../20261221_boundary_admission/admit.rs).
The measured inputs come from the prior day-one capture for 1641, year 4,
day 233, OFE 2, [anchor row 1328](../20261221_boundary_experiment/anchor.csv)
and its [rill law](../20261221_front_exposure/law.csv).
These are isolated water and shear fixtures. No deck history or mineral
transport is simulated here.

## Wet response

Write L for length, V for volume, W for model area divided by L and
T for the 3.663344 s short release. The uniform depth is
h₀ = (V/(TWα))^(2/3) = 2.719705 mm. The flux per unit width is
αh^(3/2). Its derivative at h₀ is a = 0.12560878 m/s. Transit takes
L/a = 36.38281 s. With N cells set Δx = L/N, Δt = CΔx/a and
θ = 2πm/N for m cycles per reach. At station k sample cell j = kN/20.
The observer checks every accepted interval for splitting, water loss
and clipping. The largest water residual uses the larger of supply
including initial storage and outflow including final storage. Periodic
runs compare storage directly since the whole outlet returns immediately.

[probe.rs](probe.rs) advances four independent nonlinear histories per
condition. Combine the positive minus negative cosine runs as real and
the corresponding sine difference as imaginary. Normalize by twice
the imposed depth amplitude. This cancels even terms. Compare to unit
gain and the phase of the linear continuum solution.

- **Periodic** initializes exact cell means, using depth amplitude
  εh₀ sin(θ/2)/(θ/2). Return the outgoing volume at interval close.
  At step s the continuum phase at the cell center is θ(j − ½ − Cs).
  Observe at 0.15, 0.375 and 0.75 transits. The linear update weights
  the cell by 1−C and its upstream neighbor by C. Its gain and signed
  phase relative to the continuum follow from
  `[(1−C + C exp(−iθ)) exp(iCθ)]^s`. Positive phase means spatial lag.
- **Driven** starts at uniform depth. The left boundary adds a sinusoid
  of amplitude εah₀ to unit-width discharge at the opening time, with
  angular frequency Cθ per step. Its integrated volume joins closing
  stock just like an upstream face. The depth amplitude scale is εh₀.
  The continuum phase at the outlet of cell j is θ(Cs − j). Substitution
  of a time harmonic in the cell recurrence gives
  `H = C / (exp(iCθ) − (1−C))`. Compare to `[H exp(iθ)]^j`.
  Positive phase means a temporal lead. Unwrap measured phase successively
  over stations from the inlet. The largest predicted station increment
  is 12.37°, well below a half cycle. Compute the discrete prediction
  independently from the phase per cell.

The leading numerical diffusion coefficient of the periodic update is
aΔx(1−C)/2 in m²/s, by expanding the logarithm of its multiplier at
θ = 0. All comparisons use the full discrete response.

### Finite disturbance check

For relative depth perturbation y, one outgoing increment relative to h₀
is f(y) = (2C/3)[(1+y)^(3/2)−1] after removing steady discharge.
Write A for the initial relative amplitude including the cell average
factor, or ε for driven runs. Monotonicity bounds |y| by M = A on the
periodic reach and M = 1−(1−1.5ε)^(2/3) for the inlet, using the
smaller steady flux. Check C√(1+M) < 1.

The quadratic remainder lies between zero and CM²/(4√(1−M)).
The linear update is a contraction in maximum norm. Thus the even part
of the pair after k steps is at most k times that remainder bound.
For the odd part the quadratic flux contributes at most CM/2 times
the even bound at each face. The third-order remainder is at most
CM³/(24(1−M)^(3/2)). Summing both faces and both quadratures gives
the conservative normalized complex bound

```text
√2 M³/A [s(s−1)C²/(8√(1−M)) + sC/(12(1−M)^(3/2))].
```

Add one binary64 epsilon for the driven linear tail. This is an
exact-arithmetic check on the finite perturbation. It can be loose for
long runs. Also report observed convergence of the largest complex
difference as amplitude falls. No field tolerance follows from this bound.

## Dry transfer

The driven recurrence has delay weights for l ≥ j given by
`w(l) = choose(l−1,j−1) C^j (1−C)^(l−j)`. Each cell adds one independent
geometric delay. Mean and variance in steps are j/C and j(1−C)/C².
Starting at l = j, multiply by (1−C)l/(l+1−j) for the next term.
Once the ratio decreases below one, bound the omitted tail with a
geometric sum and stop below binary64 epsilon. No normalization is
applied. Use the last retained lag at j = N as the driven run length.
[dry.rs](dry.rs) checks the first two moments and mass at every face,
and sums the complex weights at all three frequencies against H^j at
the stations.

Use the previous [matched rectangles](../20261221_boundary_admission/methods.md)
and nominal clock at each duration. For each interval evaluate three
face volumes.

1. **exact** integrates the analytical shock and fan over that interval.
   This still samples at strip outlets and uses interval means.
2. **pred** forms the weighted sum of those integrals shifted by
   (l−j/C)Δt. The analytical solution already includes travel time.
   Centering retains spread and asymmetry and uses future as well as past
   analytical values. It cannot serve as a causal routing scheme. Keep
   the kernel at the nominal plateau clock even for the intervals split
   at cutoff and 600 s. A dry front has varying characteristic speed.
   This extrapolation is the hypothesis under test.
3. **actual** runs W06 from empty using the integrated left flux at close.
   For zero infiltration and no rain this reproduces the prior flux run.
   Compare the 20 station histories at every step. Pairwise L1 is the
   sum of absolute interval volume differences divided by V. The plane
   score is the unweighted average over stations.

Check exact and predicted cumulative volume with the analytical remaining
tail at 600 s using the same shifts. Each translated front starts after
zero. This verifies the integrated volume at each station. It does not
establish a local stock balance for the offline convolution.

For shear use the stored erosion width 43.1052293811319 m. The hydraulic
width from area and length is 43.105229400922475 m. The distinction
matters when checking both [critical discharge brackets](../20261221_front_exposure/root.csv)
at adjacent binary64 values. For every strip with discharge above
the lower bracket, verify SHEARS exceeds 5.6528 Pa and integrate wetted
area × time and that exposure times Kr times excess stress. Off-station
sums can skip intervals entirely before the first translated arrival or
after the latest fan falls below critical. When even the plateau is
subcritical all such terms vanish. A section is active if any strip
contributes. The [reduction](analyze.py) cross-checks exposure, potential,
station volumes, peaks, clocks and history differences against the
[archived sections](../20261221_boundary_admission/sections.csv).

### Arrival ties

The plateau front arrives at exactly 1.5j/C nominal steps, an integer
on these clocks. Use that identity before the trailing fan catches it.
For later arrivals use the analytical fan front. The early volume counts
intervals ending by arrival. Also save a lower count excluding ties
and an upper count including the entire straddling interval. The prior
observer evaluated the equivalent speed with different floating-point
arithmetic. Its early volume differs on 312 of 720 rows, all within
the tie bounds. For example, section 1 of the short 20-cell C = 0.375
run arrives on step 4. The earlier observer computed 3.9999999999999996
steps and counted 2.986385 L. Including the tied interval gives
6.403321 L. This bookkeeping affects only the early-volume diagnostic.
