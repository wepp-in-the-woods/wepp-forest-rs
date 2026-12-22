# Finite release laboratory

[Decision](decision.md) · [Protocol](package.md) · [Standalone viewer](release.html)

## Reproduce

Run from the repository root using the [project Python](../../python.md)
with assertions enabled. The first command checks the saved evidence.
The second builds in a new scratch directory from local Git objects,
uses up to 12 concurrent workers and compares all ten saved CSVs byte
for byte. The third rebuilds the viewer. Copy release.html alone.

```sh
d=docs/work-packages/20261222_finite_release
.venv/bin/python -B "$d/verify.py" "$d"
bash "$d/replay.sh"
.venv/bin/python -B "$d/view.py"
```

For optional browser verification, supply the installed Playwright
module directory and Chrome executable as absolute paths.

```sh
copy=$(mktemp -d)
cp "$d/release.html" "$copy/"
node "$d/offline.cjs" "$PLAYWRIGHT" "$CHROME" "$copy/release.html"
```

## One contact

[build_release.py](build_release.py) extends the [previous scratch builder](../20261222_mineral_fate/assemble.py)
at W06 `716195208cb3180badb45b9b36b46099d9d30dee`. It inserts
[release.rs](release.rs) into the scratch copy of Physics::cell after
W06 has calculated the shear, capacity, opening load and potential
fresh detachment. The passive reference and Retain bypass this hook.
Every rule receives the same [water actions](../20261222_mineral_fate/methods.md#transfer-order).
The prior study guard against hydraulic underflow is unchanged.

During positive contact let C = (T/Q)V be suspension capacity in kg
from total capacity rate T, discharge Q and mobile volume V. Let M
be the opening suspension after local losses, H = max(0,C − M) and
S the accessible surface mass. This test admits all material stranded
by direct intake or by drainage from held storage, including these
transfers in the current step. Held and settled particles stay separate.
A second contact sees the first contact's closing mass. Incoming material
joins after local reactions and export. A newly arriving parcel cannot
release or export material until the next advance.

For wetted rill area A and accepted duration t (including the advancing
front's area weighting), potential mass P = Kr max(0,τ − τc) A t.
The test keeps the original site Kr and τc for release when the parent
is inert. No trial estimates a separate erodibility. With positive
opportunity and room, the W06 increment is D = H [1 − exp(−P/C)].
Otherwise use zero. The implementation uses expm1 near zero.

* **Passive** gives the original incoming loads and a regression check.
  **Retain** partitions with the water and never releases.
* **Instant** takes min(S,H) in donor proportions for P > 0. Parent
  detachment uses the remaining room and the original relaxation.
* **Finite** takes min(S,D) in donor proportions. An erodible parent
  supplies the remainder of D. An inert parent supplies zero.
* **Class** gives active class k a fraction sₖ of each incremental
  opportunity, using W06's Yalin shares. Stop its recovery when its
  donor empties or suspension in that class reaches C sₖ. The original
  parent mix applies to new soil. A class full for recovery can still
  receive fresh soil according to W06's bulk detachment law. Thus a
  class target limits recovery alone.

Each withdrawal is proportional across the exact source tags in that
class. The same load enters suspension and the gross recovery ledger.
Overload precludes release and leaves W06 settling unchanged. No cap
is applied to an already concentrated imported load. The plane driver
only submits accepted contacts. The parcel trial stages its bed on a
copy and checks the original remains intact before acceptance. This
does not exercise a production solver retry.

## Resolving class exhaustion

Let a be the sum of active shares. On an inert base the remaining
room decreases as dH/dP = −a H/C. Over a potential increment p
the common mass increment is x = H [1 − exp(−a p/C)] / a when a > 0.
Active classes receive sₖ x. Limit x to the earliest donor or room
boundary. If a boundary intervenes, consume −C log(1 − a x/H)/a
of potential, drop the exhausted classes and continue with the remaining
room. At most five classes can retire. At a = 0 recovery stops.

With an erodible parent integrate directly over D. While the active
set is constant, the parent receives (1 − a)x. If fₖ is the parent
fraction, class k fills at sₖ + (1 − a)fₖ per unit increment while
active. Use that rate to locate the room boundary and sₖ for the
donor boundary. Parent mass is the residual of D after recovery.
No second independent detachment budget is introduced.

The [parcel controls](controls.rs) choose round SI scales for analytical
checks. Base values are 1 kg of tagged stock distributed as (8,4,2,1,1)/16,
1 kg/m³ capacity, 1 kg/s potential supply and reverse capacity shares.
These are dimensionless contrasts expressed in SI units. A parcel
exits after reaction. Splitting keeps that parcel in place between
subcontacts. The overloaded parcel checks admission only and omits
settling. Continuous and restart trials alternate full and clear
1 m³ parcels at 1 m³/s. A dry interval adds no flowing time and has
no aging law. Identical outcomes are a control for this assumption.

The end-clipped diagnostic takes min(Sₖ, max(0,C sₖ − Mₖ), sₖ D).
For the clear inert test, class 5 empties at common increment 1/8 kg,
then class 4 at 1/4 kg cumulative. H is 7/8 then 13/16 kg. The active
fraction goes from 1 to 1/2 to 1/4. [verify.py](verify.py) integrates
these known segments independently of the Rust event search. Only
the resolved class rule proceeds to the planes.

## Experiments and evidence

[run_release.py](run_release.py) replays the [prior matrix](../20261222_mineral_fate/sweep.py)
and [forcing](../20261222_coupled_pulses/methods.md#forcing-and-controls).
Run the two isolated strips, then the 74 prior whole planes. Add 12
cases on 1641 with the second sediment feed removed. Cross limited
room and storage or 100 mm room and storage with fresh detachment
on and off, and gaps of 0, 0.5 and 8 transit times (clear0, clear,
clear8). A zero gap repeats the first boundary in the phase table.
All sequences include four transit times after pulse two. [flush.py](flush.py)
adds ten inert clean-water sensitivity runs after the primary sweep.
In these runs the deposited stock develops from pulse one. Only the
single-parcel trials start with a prescribed deposit.

* [controls.csv](controls.csv) gives each manufactured parcel in kg,
  m³ and wet seconds. [restart.csv](restart.csv) records the previous
  925 event on strip 2 for each rule and parent setting.
* [water.csv](water.csv) and [results.csv](results.csv) give cumulative
  phase totals. Strip 0 is the plane. Time is seconds since first inflow.
  Passage times use exported mass up to that phase end. −1 indicates no
  transfer. A final transfer at the stop is right-censored.
* [balance.csv](balance.csv) gives the three origins (first feed, second
  feed, local soil) and five classes at the stop. Incoming plus detached
  equals exported plus settled plus mobile, held and stranded. Capture
  equals drainage plus held. Direct stranding plus drainage equals
  gross recovery plus stranded. On isolated strips origin 3 can enter
  from upstream. [peaks.csv](peaks.csv) records the first highest
  closing mobile ratio, calculated as in the [previous study](../20261222_mineral_fate/methods.md#tables).
  Release here occurred before export. It may exceed closing mass.
* [paired.csv](paired.csv) compares each rule with Retain on the same
  clock. [refinement.csv](refinement.csv) and [gross.csv](gross.csv)
  compare cumulative histories on nested clocks, holding the latest
  posted amount between transfers. Final changes are finer minus
  coarser. [flush.csv](flush.csv) contains the supplemental end records.
  The scratch run retains step histories, local traces and phase files
  within each case directory.

## Verification on 22 December 2026

The 175 parcel rows, 1,951 original isolated observations, 608 prior
Passive and Retain phase rows, and the previous water records passed.
All 26,400 primary source and class balances were checked before
reducing the saved ledger to 6,600 final rows. The extra ten cases
check class closure in Rust at each phase. The maximum mineral error
was 5.79 × 10⁻¹³ across both sets. The primary maximum water error
was 8.41 × 10⁻¹⁴ or smaller. The event target is 10⁻⁷. Split comparisons
allow one unit in the last place of opening mass per subcontact near
zero. All ten tables reproduced byte for byte. Chrome exercised 462
settings at 1080 and 375 px with one local file and networking off.
The workspace suite passed 642 with five ignored using
`cargo test --workspace --locked`.
