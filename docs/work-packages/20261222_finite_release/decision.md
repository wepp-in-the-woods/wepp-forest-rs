# Sediment returns during flow, even without a restart

**Carry both finite rules forward as hypotheses. Keep mesh selection on
hold.** Under the same loaded inflow, the two rules agree on export to
about 2 mg while differing by 6.12 kg in fresh soil detached. They
predict different particle sizes and sources at the outlet. Those
measurements could discriminate between them.

[Offline comparison](release.html) · [Protocol](package.md) · [Methods and verification](methods.md)

## What the outlet hides

Both pulses on 1641 carry sediment. The 4.57 m plane has 100 mm of soil
room, 1.360 mm of depression storage, 512 strips and 17,408 steps.
Each pulse lasts 109.148 s. The gap is 27.287 s. All rules receive
39.264 kg and export 25.208 L of water. Fresh soil can detach.

| Rule | Fresh (kg) | Gross release (kg) | Settled (kg) | Stranded (kg) | Export (kg) | Peak internal R |
|---|---:|---:|---:|---:|---:|---:|
| Retain | 52.206 | 0 | 0.087 | 89.734 | 1.649372 | 0.0355 |
| Finite bulk | 15.921 | 36.285 | 0.087 | 53.449 | 1.649372 | 0.0355 |
| Finite by class | 22.045 | 30.161 | 0.084 | 59.576 | 1.649374 | 0.0352 |
| Instant at spare capacity | 51.591 | 333.291 | 3.990 | 73.191 | 13.674159 | 0.5960 |

R is particle volume divided by carrier water volume. All four cases
end with empty mobile and held stocks. A grain can strand and return
repeatedly. Gross release is an internal transfer. Only inflow and
fresh detachment fund the mass balance.

The finite rules give stranded sediment first claim on the same
entrainment opportunity as fresh soil. The bulk rule takes donor
proportions. The class rule allocates opportunities using the five
Yalin transport shares and accounts for classes filling or running
out during contact. The site erodibility and threshold serve as
test scales for both. **The near equality of total export partly
follows from that shared budget.** It cannot validate either rule.

| Outlet measurement | Retain | Finite bulk | Finite by class |
|---|---:|---:|---:|
| First pulse (kg) | 0 | 0.370 | 0.297 |
| Second pulse (kg) | 0.462 | 0.716 | 0.654 |
| Local soil (kg) | 1.188 | 0.563 | 0.699 |
| Small aggregates (% by mass) | 31.87 | 31.88 | 43.40 |
| Large aggregates (% by mass) | 42.09 | 42.09 | 31.93 |

These are two different partitions of the same [export](balance.csv).
At the fixed clock from 32 through 512 strips, the small aggregate
share stays between 31.87 and 31.89% for bulk and 42.89 and 43.40%
for class release. The difference persists at all three 256-strip
clocks. In these inputs each source starts with the same particle
fractions. Selective recovery alone can change what is exported.

## Separate supply from hydrology

Switch the second pulse to clear water and make the parent inert.
Only the first pulse supplies mineral, 19.632 kg. On the same 512-strip
plane the [clean follow-up](flush.csv) gives these window totals.

| Feed switch | Water out (L) | Bulk out (kg) | Class out (kg) | Bulk mean (g/L) | Class mean (g/L) |
|---|---:|---:|---:|---:|---:|
| Continuous | 151.256 | 3.672 | 3.190 | 24.28 | 21.09 |
| After 27.287 s | 25.208 | 0.606 | 0.527 | 24.02 | 20.89 |

The mean is total export divided by total outlet volume. Inserting
the gap reduces water and sediment export about sixfold. Mean
concentration changes by about 1%. The gap also changes intake and
connectivity. Inferring dry aging from the mass difference would be
unsafe. Retain exports only a numerical trace in continuous flow and
zero with the gap. With two loaded pulses and the parent still inert,
Retain, bulk and class export 0.462, 1.213 and 1.091 kg respectively.

The continuous bulk minus class contrast is 0.475, 0.480 and 0.482 kg
at 128, 256 and 512 strips on one clock. With the gap it is 0.084,
0.078 and 0.079 kg. Across those grids and two more 256-strip clocks,
bulk always exports more. With an eight-transit gap at 128 strips,
no outlet water arrives in the observation window despite 22.876 kg
of gross bulk release. Thirty of the 86 main plane cases per rule
still transfer sediment at the stop. All comparisons use the observed
window, including the four-transit tail.

## Failure checks

* **Contact.** With a 1 kg tagged bed and 1 m³ of clear water, bulk
  recovery rises from 0.3935 kg at 0.5 s to 0.8647 kg at 2 s. A
  10⁻¹² s exposure releases about 10⁻¹² kg. Instant releases the full
  kilogram in that brief test. Instant fails the zero-duration limit
  even though it respects the capacity of the carrier.
* **Splitting.** Clipping class withdrawals once at contact end gives
  0.283030 kg in one step, 0.299763 in two and 0.320238 in 64. Accounting
  for exhaustion within the contact gives 0.321046 kg at every split,
  matching an independent integral. With fresh soil enabled on that
  parcel the resolved rule releases 0.243697 kg and detaches 0.388423 kg.
  The [failed construction](controls.csv) stays in the parcel tests only.
* **Arrival.** At [925 strip 2](restart.csv), 3060.645416 s, the previous
  restart rule moved 137.320 kg into 1.003 × 10⁻¹⁷ m³. The new rules
  release zero. That water arrives after the contact calculation.
  There is also no release over this entire 925 deep run, so this case
  alone cannot demonstrate recovery under active shear.
* **Incoming load.** Replaying 1641 strips 201 and 256 separately with
  original upstream loads gives peaks of R = 8.82 and 9.88 inside them
  even with finite release. On 201 the bulk rule recovers 0.02366 kg.
  On 256 it recovers zero. Both inherit concentrated suspension from
  upstream. Across all 86 whole planes the finite rules keep internal
  and outgoing R below 0.045. This is an observation, with no cutoff.

## Refinement

Maximum gaps in cumulative histories on the loaded 1641 pond case
with fresh soil enabled, in kilograms. [Export and settling](refinement.csv)
and [gross release](gross.csv) use every accepted step.

| Refinement | Rule | Export | Settling | Release |
|---|---|---:|---:|---:|
| 256 to 512 strips at fixed clock | Bulk | 0.01654 | 0.00325 | 0.11422 |
| Same | Class | 0.01654 | 0.00311 | 0.11141 |
| 256 strips, C from 0.1875 to 0.09375 | Bulk | 0.00259 | 0.00610 | 0.00691 |
| Same | Class | 0.00259 | 0.00538 | 0.00489 |

Class release gaps decline from 0.629 to 0.426, 0.131 and 0.111 kg
across successive fixed-clock grids. Export gaps are 0.370, 0.078,
0.160 and 0.0165 kg. The nonmonotonic export sequence and sensitivity
to runoff volume still prevent a mesh choice. Neither the recovered
mass nor these grid differences have been assessed against observed error.

## Next experiment

**Test selective recovery independently of the parent mix.** On an inert
base with a measured tagged deposit, cross a fine-rich and a coarse-rich
stock with identical clear and loaded flows. Hold the water history,
total stock, parent properties and contact fixed. Reverse feed order.
Measure the first arrival, class fractions and concentration through
each switch, together with residue by class. Check whether the difference
survives uncertainty in the release rate and in how much stranded
material is accessible. Reserve a separate sequence for transfer.
The current class rule uses the parent's Yalin shares even as the
stranded mix changes. That assumption needs a direct test before model
selection. Keep P11, toe timing, A06 and held decks separate.
