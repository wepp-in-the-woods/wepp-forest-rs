# Reproducing the selective recovery experiment

[Decision](decision.md) · [Protocol](package.md) · [Offline viewer](sorting.html)

## Commands

From the repository root with the [project Python](../../python.md)
and assertions enabled, check the saved evidence and print paired
contrasts. The manual replay builds in a new scratch directory using
local Git objects, runs up to 12 workers, verifies the full histories
and compares the six saved tables byte for byte. The final command
rebuilds the standalone viewer. Copy sorting.html alone to read it offline.

```sh
d=docs/work-packages/20261222_selective_recovery
.venv/bin/python -B "$d/check.py" "$d"
.venv/bin/python -B "$d/report.py"
bash "$d/replay.sh"
.venv/bin/python -B "$d/view.py"
```

Optional Chrome test with paths to an installed Playwright module
directory and browser executable.

```sh
copy=$(mktemp -d)
cp "$d/sorting.html" "$copy/"
node "$d/offline.cjs" "$PLAYWRIGHT" "$CHROME" "$copy/sorting.html"
```

## Carrier and deposit

[compile_selective.py](compile_selective.py) extends the [preceding laboratory](../20261222_finite_release/build_release.py)
using W06 `716195208cb3180badb45b9b36b46099d9d30dee`.
[selective.rs](selective.rs) uses the [1641 inputs](../20261221_hillslope_study/inputs.csv)
from OFE 2 day 1328, fixed grade 0.489 and the [previous plateau discharge](../20261222_coupled_pulses/methods.md#forcing-and-controls).
The water profile is a prescribed steady state. With length L, plane
breadth B, flow Q and roughness parameter α, set transit time
T = L/(α²Q/B)^(1/3). Each of N strips always contains V = QT/N m³.
With J steps per transit, Δt = T/J and outgoing fraction f = N/J,
fV = QΔt. Outgoing and incoming volumes match at every strip.

Seed a uniform tagged deposit in the first N/4 strips. Its mass is
2QT times the previous input concentration. The accessible part
has identical initial composition to the locked part. Changing only
the two aggregate fractions preserves their combined mass fraction.
The inert parent provides the common hydraulic, particle and erosion
operands. There is no rainfall, intake, held water, burial, fresh
detachment or change of bed elevation. The initial deposit is a
prescribed test quantity. There are no field observations in these runs.

Every step reacts the opening suspension, passes fraction f downstream,
then admits the upstream transfer. No incoming mass crosses a second
strip during the step. For f = 1 this is pure translation outside the
source band. For smaller f the mixing produces numerical diffusion.
The initial mobile water is clear. Across four transits the boundary
supplies one transit of loaded water starting at time 0, T or T/2 for
early, late or middle. The remainder is clear. Thus the two reversed
orders and the reserved centered sequence have identical water volume,
input mass and wet duration.

## Allocation

Use the pinned rill shear and Yalin routines once for this constant
geometry. [plateau.csv](plateau.csv) gives the resulting operands.
A clear-water W06 cell over the full area for one transit independently
checks capacity and the full-area potential. For each contact use
C = V times capacity concentration, and P = Δt times full-area potential
rate times rate multiplier divided by N. The [prior exchange](../20261222_finite_release/release.rs)
implements the [finite relaxation and class exhaustion integral](../20261222_finite_release/methods.md#resolving-class-exhaustion)
with fresh detachment disabled. At all contacts the total suspension
remains below C. Outside the band, mixing is a convex combination of
subcapacity concentrations. W06's overload condition never triggers.

For class k let bₖ be its parent abundance and sₖ its parent transport
share. At fixed shear the raw Yalin weight is linear in abundance.
For mass vector m normalize sₖ mₖ/bₖ over the five classes. All five
parent abundances are positive here. The code checks the normalized
result against direct calls to the pinned Yalin routine with the
changed abundances for the four starting mixtures. See [weights.csv](weights.csv).

* Bulk uses the remaining mass fractions directly.
* Parent uses sₖ throughout.
* Initial uses normalized weights from the initial deposit throughout.
* Updated recomputes the weights from the accessible bed at each step.
  The [contact integral](../20261222_finite_release/methods.md#resolving-class-exhaustion)
  resolves class exhaustion with those shares frozen inside that step.
  Reweighting only at step boundaries leaves time discretization error.

Only the allocation changes. Recomputing a total transport rate for
the new mixture would confound this comparison. No rate or threshold
was fitted to a result.

## Matrix and checks

[matrix.py](matrix.py) crosses two blends, three sequences, four
allocations, rate multipliers 0.5, 1 and 2, accessible fractions
0.25, 0.5 and 1, and eight (N,J) pairs. The reference pair is (128,512).
At J = 512 use 64, 128 and 256 strips. At N = 128 use 256, 512 and
1,024 steps. Add (128,128), (256,256) and (512,512) for whole-strip
translation. This gives 1,728 treatment runs. The 16 additional cases
test the parent mixture, absent small aggregates, zero access and zero
rate under each law. The original 272 cases are a subset of the final
replay. The 32-sample diagnostic was added after observing six overlaps
at 16 samples per transit. Both reporting intervals give identical
native summaries and ledgers.

[check.py](check.py) verifies the following evidence.

* [runs.csv](runs.csv) has one row per case. All times are seconds.
  Tags identify the original deposit and the boundary feed separately.
  Passage statistics use the mass exported by 4T. A missing passage or
  fraction uses −1. Last positive output at 4T can include tiny numerical
  tails. Peak concentrations are on the native clock.
* [balance.csv](balance.csv) records origin 1 for the deposit, 2 for
  incoming sediment, and classes 1 through 5 for clay, silt, small
  aggregates, large aggregates and sand. Opening or supplied mass equals
  locked plus remaining accessible plus exported plus suspended mass.
  Recovery equals tagged export plus tagged suspension. The fully
  translating runs check every inlet parcel at its exact outlet step.
* [history.csv](history.csv) retains the 232 reference cases including
  controls. The sixteenth-transit windows contain masses in kg for the
  two fluxes and for each tagged and combined export class. Divide by
  water_m3 for g/L. Released mass is cumulative and left is accessible
  residue at the window end. The replay checks all configurations before
  retaining only reference histories. The complete per-worker files
  remain in scratch.
* [samples.csv](samples.csv) gives the small aggregate fraction at the
  first quarter of exported tagged mass. Native early_share in runs.csv
  assigns a proportional part of the crossing time step. For the
  coarser sample crossing the same boundary let m be tagged mass, x its
  small aggregate mass and r the required part of m. Add between
  max(0,r − (m − x)) and min(x,r) to the preceding small aggregate total.
  Pooling assumes r x/m. Divide by the target quarter mass. Unsuffixed
  results use 16 intervals per transit. Columns ending in 32 double the
  frequency. Fixed uses the window [T,1.25T] and untagged pools both
  sources at the first quarter of their combined export.

All 17,440 source and class balances and 111,616 sixteenth-transit
windows passed. Maximum relative balance error was 9.20 × 10⁻¹³ or
smaller against the 10⁻⁷ target. A fresh offline replay reproduced
the tables. Chrome exercised 1,566 settings at 1080 and 375 px using
one local file and networking disabled. The workspace suite passed
642 tests with five ignored under `cargo test --workspace --locked`.
