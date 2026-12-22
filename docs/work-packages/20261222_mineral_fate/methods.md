# Running the mineral fate experiment

From the repository root use the [project Python](../../python.md) with
assertions enabled. The first command checks saved data. The second
prints a new scratch path, builds offline with Cargo from local Git
objects, uses up to 12 concurrent workers, and compares eight tables
byte for byte. The third rebuilds [fate.html](fate.html). Copy that
file alone to open the interactive comparison offline.

```sh
d=docs/work-packages/20261222_mineral_fate
.venv/bin/python -B "$d/check.py" "$d"
bash "$d/replay.sh"
.venv/bin/python -B "$d/view.py"
```

Optional browser check with an installed Playwright module directory
and a Chrome executable.

```sh
copy=$(mktemp -d)
cp "$d/fate.html" "$copy/"
node "$d/offline.cjs" "$PLAYWRIGHT" "$CHROME" "$copy/fate.html"
```

## Shared water and incoming loads

[assemble.py](assemble.py) uses the [previous builder](../20261222_coupled_pulses/build.py)
and W06 `716195208cb3180badb45b9b36b46099d9d30dee` including the study
hydraulic underflow guard. In scratch it records actual fractions at
the withdrawals in [couple.rs](../20261222_coupled_pulses/couple.rs).
It also records depth, discharge and duration for each positive-volume
reaction, mobile exhaustion before arrival and wetness after arrival.
Only the single-panel clock is used. The prior solver advances once
and supplies the same records to all five updates in [fate.rs](fate.rs).
Their mineral inventories cannot change water or the original suspension.

The [matrix](sweep.py) starts with individual strips 201 and 256 of
the earlier short-gap 1641 test. Each receives its original incoming
mineral by source and class and maintains its own history. Neither
feeds the other. For whole planes each update passes its own outgoing
load to the next strip. All use the [original inputs and four phase windows](../20261222_coupled_pulses/methods.md#forcing-and-controls).
An erosion-off run sets rill erodibility to zero. Both incoming loads
are always present. Area, fixed grade, soil room, depression depth,
Green–Ampt history, transport capacity calculation, contact, settling
speeds and timing stay as before.

There are 33 primary water cases, each with local erosion on and off.
The 1641 short pond series uses 32–512 strips and independent time
steps. Other controls at 128 strips include both planes, sealed,
storage only, limited intake, both limited losses, 100 mm intake with
and without storage, long gaps and a clear initial patch. After the
largest restart ratio appeared in the 925 short deep case, four
additional water cases varied the grid or the clock there. The
[protocol](package.md) preceded the primary runs. Peak witnesses
and the eight additional runs are diagnostic follow-ups.

## Transfer order

In every inventory each source carries five class masses. Proportional
withdrawal of volume dV from volume V moves dV/V of each class and
subtracts exactly that amount from its donor. A complete withdrawal
empties the donor. The four experimental updates share these steps.

1. Drain held sediment to the stranded surface inventory with its
   share of depression water entering soil. Strand the share of
   mobile sediment associated with direct intake. Move suspension
   with water used to replenish depression storage. Soil receives
   water alone.
2. Apply the pinned W06 cell reaction on the observed wet contacts
   to the remaining suspension. Capacity relative to suspension
   affects both settling and new detachment. Export the fraction
   associated with the outgoing water. Deposit residual suspension
   if mobile water is exhausted. Settled material stays on the bed.
3. If a release is due, set aside the eligible stocks before mixing
   incoming material. Accept the incoming load, charge new storage
   in proportion to its share of the mixture, then add the release
   to closing suspension. Neither arrivals nor released particles
   can leave until a later step.

| CSV rule | Treatment |
|---|---|
| Passive | Original update. Ignore loss fractions for sediment, deposit residual suspension on exhaustion. |
| Retain | Partition as above and never release. |
| Ponded | On a dry-to-wet transition release the held stock. |
| Rewet | On that transition release both held and stranded stocks. |
| Refill | Also release both when mobile water empties before receipt and is positive at the same step's close. |

Dry means zero opening mobile water even if depression storage is
positive. Wet means strictly positive closing mobile water. A restart
can occur during a pulse. A small positive trace prevents a dry opening.
All releases are instantaneous sensitivity limits. There is no
entrainment rate, extra capacity allowance, concentration cutoff,
feedback on water or exposure-dependent removal from the stranded
pool. The settled and stranded pools represent different mechanisms
in this experiment. Their sum is often more comparable than either
alone across rules.

## Tables

Times are seconds since the first pulse. Water volumes are m³ and
mineral masses kg. Strip 0 denotes the entire plane. Phases are first,
gap, second and tail. Flux totals and maxima accumulate from the start.

* [water.csv](water.csv) records shared water by phase. Capture and
  direct reinfiltration describe internal transfers. Use soil entry,
  held, mobile and outlet for the balance.
* [results.csv](results.csv) gives totals and closing stocks. First,
  1%, 50%, 99% and last sediment transfer times refer to the observed
  window ending at the listed phase. −1 means no transfer. A last
  transfer at the stop is right-censored. [history.csv](history.csv)
  samples every eighth of a transit. Plot coordinates use eight
  significant digits. Tables and checks use the saved model precision.
* [balance.csv](balance.csv) records sources 1 and 2 for incoming
  pulses and 3 for local erosion. On isolated strips, incoming source
  3 includes upstream detachment and detachment in the strip is separate.
  For each class and source, input plus detachment funds export,
  deposition and the three closing stocks. Capture funds held stock,
  drainage and held release. Direct stranding plus drainage funds
  stranded stock and surface release. Initial clear water supplies
  zero mineral. Gross recycling can exceed the unique supply.
* [peaks.csv](peaks.csv) identifies the first occurrence of the
  highest mobile volume ratio through each phase, including the
  entering load and release in that step. A zero peak has strip 0
  and time −1. Dry refers to the opening and empty to the point just
  before acceptance. R = Σᵢ[mᵢ / (1000 kg/m³ × specific gravityᵢ)] / V.
  Use the water volume V of the stock or outgoing parcel. Empty
  inventories report zero. Dense columns count outlet totals with
  R above one. Worst kg is the largest single closing mobile mass
  observed above one, which may occur at a different time from peak R.
* [local.csv](local.csv) gives the five isolated updates at the
  [previous observation times](../20261222_coupled_pulses/trace.csv).
  Release is internal and already included in mobile mass.
* [paired.csv](paired.csv) compares cumulative export and deposition
  against Retain on every step. [refinement.csv](refinement.csv)
  compares adjacent runs on 1641 with the short gap and storage.
  Space fixes the 17,408-step clock, time fixes strip count and joint
  fixes nominal C at 0.375. [collect.py](collect.py) verifies nested
  times, holds cumulative amounts between postings, records the first
  maximum absolute gap and integrates the absolute gap over the full
  window for the mean. Final delta is finer minus coarser. Full native
  clocks remain in each scratch run's series.csv.

## Verification on 22 December 2026

A two-source manufactured control uses exact binary fractions with
all five classes. It verifies partial capture, stranding, complete
withdrawal, rewetting, and that a new arrival cannot immediately
leave. The passive update matches the original loads and transfers
exactly on each visit. The sealed control requires the same result
from all five rules. All 1,951 original isolated observations matched
for time, entering and closing mobile mass, transfers, water volumes
and ratios. The earlier event rows matched on 148 phase comparisons
including the isolated driver. The new 64-strip C = 0.046875 case
for 1641 has no prior event row.

[check.py](check.py) reconciles 1,520 phase records and 22,800
source-by-class rows. Without detachment or release, mixing and
settling cannot raise any class above inlet concentration. The
independent concentration bound held for Retain in both water stocks
and cumulative outflow at each phase end. Maximum relative mineral
and water errors were 4.99 × 10⁻¹³ and 8.41 × 10⁻¹⁴ or smaller,
against the 10⁻⁷ target. A fresh offline replay reproduced all eight
CSVs byte for byte. Chrome exercised 550 settings at 1080 and 375 px
with only the local file. The workspace tests passed 642 with five
ignored using `cargo test --workspace --locked`.
