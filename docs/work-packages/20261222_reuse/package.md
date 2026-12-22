# Stage 2A.4 · Exact reuse between strips

**Measured · 22 December 2026.** Skip the adjacent-strip cache.
Only 10,694 of 69,541,057 adjacent wet pairs on 485 and 1143 had
identical hydraulic inputs. Preparing fixed particle and cover terms
once per overland flow element (OFE) per day offers a modest saving.
Keep that change in scratch while investigating the larger cost on
development deck 1. Production equations, mesh, clock and code are
unchanged.

## What repeats

| Adjacent wet pairs in one step | 485 | 1143 |
|---|---:|---:|
| Pairs examined | 31,643,860 | 37,897,197 |
| Same discharge | 7,886 | 243,447 |
| Same seed width | 31,643,860 | 37,383,510 |
| Same slope | 0 | 7,717,186 |
| All hydraulic inputs equal | 0 | 10,694 (0.028%) |
| Same shear for the same mixture | 44,180 (0.140%) | 20,055 (0.053%) |
| Of those, at the existing 10⁻⁶ Pa floor | 44,180 | 10,812 |

Cover and mixture were constant within each OFE-day. On 485 the
width always matched but the slope always changed. The shear floor
explains every adjacent match in that deck. On 1143 discharge differed
in more than 99% of pairs. No tolerance or rounding was applied.

Expanding the comparison to the previous wet call across step boundaries
gave just 36 matching hydraulic inputs on 485 and 10,697 on 1143.
Looking back one step on the same strip could save 0.76% and 0.72%
of hydraulic calls respectively. Even storing every distinct input for
a whole OFE-day would save at most 2.12% and 1.33% of hydraulic calls.
For Yalin the corresponding ceilings were 2.51% and 1.36%. These
are separate fractions of calls. A cache would also incur lookup and
storage costs. We did not benchmark a cache.

[Counts per OFE and deck](reuse.csv) · [Counting rules and commands](methods.md)

## Fixed terms

The [scratch trial](fixed.patch) computes `spg.powf(-0.4)` for each of
the five particle classes at OFE-day setup. It computes rill friction
on the first flowing strip and reuses it for that day. Each flowing
strip still gets its own shear solve and five-class capacity calculation.
Channel routing continues to use its existing inputs.

| Strip calculations | 485 | 1143 |
|---|---:|---:|
| Flowing calls | 35,130,172 | 39,395,100 |
| Baseline specific gravity powers | 52,715,533 | 175,359,350 |
| Trial specific gravity powers | 87,660 | 54,800 |
| Baseline cover powers | 35,130,172 | 39,395,100 |
| Trial cover powers | 2,994 | 1,030 |

The [two pairs](timing.csv) used the same two release binaries in
opposite order on CPU 6. Times are full-history wall seconds. Each
reduction uses the baseline in its own pair.

| Deck | Baseline first | Trial second | Reduction | Trial first | Baseline second | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| 485 | 36.213 | 33.942 | 6.3% | 32.034 | 34.962 | 8.4% |
| 1143 | 49.681 | 47.248 | 4.9% | 42.445 | 49.163 | 13.7% |
| 459 | 1.254 | 1.196 | 4.7% | 1.178 | 1.211 | 2.7% |

Both orders favored preparing the fixed terms. On 1143 the trial
itself varied by 4.80 s, more than the 2.43 s saved in the first
pair. The first trial overlapped audit work on other cores. The reverse
pair ran after the audits. Two pairs give little precision. These
challenges are outside the five-deck score. The [previous median of
2.92× native](../20261222_shear/package.md#runtime-against-native-forest)
and the [2× median and 4× per-deck targets](../../requirements/distributed-hydrology-performance.md#runtime)
still apply.

## Verification

Every challenge run including the observer matched the 33 saved
products and the baseline balance and end-state diagnostics.
Across all eight controls the trial reproduced [all 92 output files](../20261222_controls/products.csv)
and all eight audit tables byte for byte. The [independent budgets](../20261222_controls/package.md#conservation)
include 25,934 hill days, 3,708 weekly windows, 12 event windows,
77,795 source records and both P11 ledgers. No change in water,
detachment, deposition, export or class balance was observed.

## Next action

Measure the [ponded depth solve](../../../src/infiltration.rs#L37-L70)
on deck 1. It accounted for [48% of sampled cycles](../20261222_profile/package.md#where-the-cycles-went)
in the original profile. Count repeated inputs, bracket expansions
and bisections, then check how often available water limits intake.
Preserve the Green–Ampt relationship and the accepted front and water
states. Check exact products and budgets before considering a change.
Keep P11 chemistry separate. A06, the archive, H2637 and P181 remain
on hold.
