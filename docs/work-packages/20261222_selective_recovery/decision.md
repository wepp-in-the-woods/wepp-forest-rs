# Which grains leave first?

**Measure the small aggregate fraction in the first quarter of exported
deposit mass.** In this controlled experiment every selective rule
enriched that fraction compared with proportional bulk recovery. The
smallest difference was 14.29 percentage points across 1,296 matched
comparisons, including 432 on the reserved sequence. The selective
rules themselves overlap. Keep the release law and mesh open.

[Offline comparison](sorting.html) · [Protocol](package.md) · [Methods and checks](methods.md)

## One deposit, four predictions

We tagged 19.632 kg on the upstream quarter of a sealed 4.57 m plane.
The parent soil could supply no fresh sediment. The plane already
carried clear water at 9.817 L/s. A separate incoming feed supplied
9.816 kg in one transit, 54.574 s. The water kept flowing for the
entire four-transit window. The 1641 hydraulic and particle inputs
match the [preceding study](../20261222_finite_release/methods.md).

In the large aggregate rich deposit, 18.49% of the mass is small
aggregates and 55.48% large aggregates. The second deposit reverses
these fractions. Clay, silt and sand stay unchanged. Small and large
refer to the model's 30 and 480 μm aggregate classes. Each model
retains the same total carrier capacity. Only the recovery allocation
changes.

The table uses the large aggregate rich deposit, loaded feed first,
full access, reference rate, 128 strips and 512 steps per transit.
The last three columns account for the entire deposit. The incoming
feed has its own label and is excluded.

| Allocation | Small aggregates in first quarter | Small aggregates in all tagged export | Export (kg) | Still mobile (kg) | Left on bed (kg) |
|---|---:|---:|---:|---:|---:|
| Bulk proportions | 18.49% | 18.49% | 19.632 | <0.001 | 0 |
| Fixed parent shares | 71.61% | 35.26% | 10.295 | 0.898 | 8.439 |
| Fixed initial deposit shares | 56.78% | 28.63% | 12.681 | 1.572 | 5.378 |
| Updated deposit shares | 47.87% | 18.49% | 19.632 | <0.001 | 0 |

The endpoint hides nearly 30 percentage points of early sorting
between Bulk and Updated. **Their total tagged exports agree within
5.3 × 10⁻¹¹ kg across all 432 pairs.** This agreement extends to
partial depletion. At half rate and full access both export 13.849 kg
and leave 1.875 kg on the bed in this example.

This result follows from a modeling choice worth testing. Updated
recalculates Yalin weights from what remains, then normalizes them to
one. A class that becomes scarce loses share. The others take over.
In this regime the available total entrainment rate remains nearly the
same even as the bed changes. Fixed weights can leave considerable
opportunity unused when an abundant transport class runs out. The
experiment establishes how much this assumption matters. It provides
no evidence that the remaining grains can actually sustain that rate.

## Which differences survived?

The entries below are minima and maxima for the small aggregate mass
fraction in the first quarter of observed tagged export. Each cell
covers 216 runs spanning three feed timings, three rates, three accessible
fractions and eight grid and clock combinations. These are deterministic
sensitivity ranges. They carry no statistical confidence level.

| Allocation | Small aggregate rich | Large aggregate rich |
|---|---:|---:|
| Bulk | 55.48% | 18.49% |
| Parent | 70.70–71.61% | 51.78–71.61% |
| Initial | 83.10–84.60% | 43.35–56.78% |
| Updated | 74.17–83.29% | 32.79–51.16% |

The parent allocation puts almost the same early fraction into flow
for both deposits at the reference setting. The deposit-based rules
respond strongly to the reversed mixture. The size of that response
depends on how much is accessible and how fast it leaves. Use both
mixtures, the time series and the residue when comparing these rules.

Reversing the feed changed total tagged export by at most
6.54 × 10⁻⁷ kg, but changed peak total concentration by up to
17.85 g/L. Incoming and recovered peaks can coincide. The feed
concentration was 18.322 g/L, only 1.44% of the calculated capacity
of 1,269.282 g/L. The largest modeled concentration was 50.785 g/L
or less. These runs do not establish feed-order insensitivity near
capacity, during overload, after drying or on an infiltrating plane.

## The measurement matters

A common sample from 1 to 1.25 transits failed to show enrichment in
156 of 1,296 paired comparisons. By then a rapidly depleted deposit
could already be exporting mostly larger grains. After seeing this
problem in the initial runs we chose the mass-based measure and
[recorded the prediction](package.md#diagnostic-chosen-after-the-main-comparison)
before running the centered sequence. All 432 comparisons there
retained the predicted sign. This is a within-model test on another
forcing. Field validation remains outstanding.

In a physical trial, collect samples throughout the observation
window. Measure water volume, sediment mass, origin and size in
each sample. Locate the first 25% of the observed tagged export
retrospectively. Different treatments may reach that mass at different
times. Include residue and suspended inventory because the four-transit
stop can censor the tail.

| Sample duration | Maximum deviation if mixed uniformly | Pairs with overlapping bounds | Worst separation of bounds |
|---|---:|---:|---:|
| 3.411 s | 0.484 points | 6 | −3.25 points |
| 1.705 s | 0.153 points | 0 | +4.99 points |

The bounds assign the small aggregates in the sample crossing 25%
as early or as late as possible. The six overlaps all involved the
small aggregate rich deposit, twice the rate, one-quarter access and
64 strips. The shorter interval is a useful starting point for this
setup. The comparison assumes exact masses, perfect tags and preserved
aggregates. Neither instrument error nor mixing in a sampler is included.
Without tags, pooling the first quarter of all exported mass reduced the
minimum paired contrast to 3.84 points at 3.411 s sampling.

## Arrival and resolution

On the reference large aggregate rich Updated run the first positive
trace arrives at 10.34 s. The plug-flow travel time from the downstream
edge of the deposit is 40.93 s. Fractional strip transfers diffuse the
front. At a common 512 steps per transit the first trace moves from
5.22 to 10.34 to 20.57 s across 64, 128 and 256 strips. Passage of 1%
of observed tagged mass moves from 44.02 to 45.41 to 46.26 s. Whole-strip
translation at 512 strips gives 41.04 and 46.69 s respectively.
First positive arrival is a numerical diagnostic here.

Across the full sweep the largest changes in the early fraction are
1.92 percentage points from 128 to 256 strips at fixed clock, 0.46
points from 512 to 1,024 steps per transit at 128 strips, and 0.11
points between 256 and 512 strips when moving one whole strip per step.
The sorting contrast survives. The prescribed carrier cannot resolve
the separate convergence and performance questions on a moving front.

## Deferred research

The following proposal belongs to the separate [sediment recovery study](../../backlog/20261222-sediment-recovery.md).

**Test whether total recovery slows as mobile grains disappear.** Hold
the hydraulics, accessible mass and initial rate fixed. Compare normalized
redistribution with a rate that follows the remaining mixture's absolute
Yalin weights. Include freshly prepared beds matching the composition and
mass of partially depleted ones. Compare early sorting, tagged export
rate through depletion, and residue by class. Reserve a separate discharge
for transfer and seek measured recovery and aggregate survival before
selecting a rule. Keep the present bulk and fixed-share controls.
