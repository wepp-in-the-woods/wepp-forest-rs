# Track the wet edge, keep the mesh open

**22 December 2026. Advance the moving front to a coupled test.** On
two dry, impermeable planes, tracking wet length removed the previous
large buildup of sediment ahead of the front. A receding pulse still
arrives late. The location of deposition remains sensitive to resolution,
and the water loss experiments show why a single step can obscure an
early export. These results do not qualify a mesh or a production solver.

[Self-contained comparison](front.html) · [Frozen protocol](package.md) ·
[Methods and verification](methods.md)

## What changed at the front

The [tracker](track.rs) divides the leading strip's stored water by
its wet area to find the depth behind the front. That depth sets the
speed across dry ground. Until the front reaches the next face, no
water leaves through it. A second experiment allows exchange with the
soil over the growing wet area while retaining that transfer rule.
Neither calculation receives the analytical arrival time.

These are [loaded event results](events.csv) at 640 cells and Courant
0.375. The 1641 pulse is compressed and the 925 inlet is imposed. The
units differ by profile. Analytical water uses the wet duration at the
downstream face with discrete W06 mineral exchange. It supplies a
control for water timing, not a measured sediment target.

| Profile | Water and contact | Detached | Deposited | Exported | Suspended |
|---|---|---:|---:|---:|---:|
| 1641 (g) | Analytical face | 327.115 | 7.790 | 973.643 | 4.584 |
| 1641 (g) | Tracked face | 319.977 | 7.699 | 966.455 | 4.725 |
| 1641 (g) | Tracked area | 326.939 | 7.699 | 973.417 | 4.725 |
| 925 (kg) | Analytical face | 0.20938 | 7.925 | 661.418 | 2.977 |
| 925 (kg) | Tracked face | 0.20841 | 7.963 | 661.319 | 3.037 |
| 925 (kg) | Tracked area | 0.20863 | 7.963 | 661.320 | 3.037 |

The [earlier MUSCL experiment](../20261222_contact_settling/events.csv)
deposited 43.064 g and 16.830 kg with whole-step exchange, or 45.730 g
and 17.004 kg with the offline capacity split. Those comparisons change
both water routing and contact. The two tracked rows isolate the effect
of exchange on the advancing area. Including that area recovers 6.962 g
of detachment on 1641. With clear inflow the tracked area deposits
0.0194 g on 1641 and zero on 925.

The [source and class ledger](minerals.csv) attributes 7.635 g of
1641 deposition to incoming sediment and 0.0644 g to local material.
On 925 all 7.963 kg comes from the synthetic upstream load. The
closely matched outlet totals alone would miss the redistribution.

## Timing and location

Across all pulse tests, intervals ending by the analytical arrival
deposited zero. The largest measured lead was 2.28 × 10⁻¹³ s or less.
Counting partial intervals as well, the largest mean early volume
was 1.06 × 10⁻¹⁵ m³ per face. The largest sum of estimated early
mineral crossings across all faces was 8.23 × 10⁻¹² kg or less.
No small flux was discarded. On 1641, 4.542 g detached in partly wet
strips in intervals ending by the downstream face arrival. This is
local exchange before throughflow. It did not appear downstream early.

[Water errors](water.csv) are means over 20 stations of summed absolute
interval volume differences divided by input. Loaded deposits use
tracked area, Courant 0.375 and the original clock.

| Cells | 1641 water error | 1641 outlet lag (s) | 1641 deposit (g) | 925 water error | 925 deposit (kg) |
|---:|---:|---:|---:|---:|---:|
| 40 | 24.000% | 3.852 | 9.383 | 1.601% | 9.715 |
| 80 | 11.765% | 1.865 | 8.205 | 0.818% | 8.801 |
| 160 | 5.817% | 0.915 | 8.086 | 0.414% | 8.350 |
| 320 | 2.908% | 0.455 | 7.855 | 0.208% | 8.090 |
| 640 | 1.457% | 0.227 | 7.699 | 0.105% | 7.963 |

The 1641 outlet arrival at 640 cells is 84.9659 s against 84.7390 s.
On 925 the front exits before the receding wave can reach it. Arrival
matches 1220.4443 s to floating-point precision. The wet cutoff retains
the [prior MUSCL error](../20261221_hillslope_study/totals.csv) across
all 18 controls. At 640 cells and Courant 0.375 it is 0.09936%.

At 160 cells, eight clock phases give 7.842–8.150 g on loaded 1641
and 8.293–8.402 kg on 925. Varying Courant from 0.1875 through 0.375
to 0.75 gives 7.887, 8.086 and 8.353 g on 1641. The area swept while
a strip has no opening water is excluded from reactions. That omission
and the order of exchange and withdrawal still depend on the clock.

The [20-section comparisons](spatial.csv) put limits on the agreement.

* At 640 cells the signed deposition differences against analytical
  face water are −0.091 g on 1641 and +0.038 kg on 925. Summing
  absolute section differences gives **0.871 g and 0.352 kg**.
* On 925, [section 18](sections.csv) switches from no detachment at
  320 cells to 9.309 mg at 640. Its unrestricted potential at 640 is
  11.270 mg against a [continuous integral](../20261221_hillslope_study/reference.csv)
  of 12.553 mg. On 1641 section 9 now has 12.326 mg of potential
  against 16.163 mg. Both sections can be active while underresolved.
* The sum of absolute changes in deposition from 320 to 640 cells is
  1.300 g on 1641 and 0.817 kg on 925. A mesh decision based on the
  signed outlet change would obscure these shifts.

## What happens when flow stops and returns

In the [single-strip cycles](cycle.csv), W06 deposits the suspension
left when the mobile volume vanishes. Material already deposited never
returns to the donor load, even if depression water is deliberately
released. [Every donor class](fate.csv) retained its deposit and
cumulative export through the lull and rewetting after exhaustion.
Newly detached local sediment can still leave. For example, with full
capture and one step per phase on 1641, all 0.4472 g of original mass
settled. The 2.230 g exported after rewetting came from the strip.

**Some sediment can leave before exhaustion.** The 925 intake-only
test starts with 0.264853 mm of water and 1.796179 kg of suspended
sediment. The time to admit that depth from a zero wetting front
under uninterrupted ponding is 0.284029 s. A 9.534721 s phase split
in 16 still allows complete intake before the first transfer. At 64
substeps the first transfer occurs after 0.148980 s, while water
remains. The closing mobile volume is zero in both cases.

| Steps per phase | 1 | 16 | 64 | 256 | 1,024 | 4,096 |
|---|---:|---:|---:|---:|---:|---:|
| Intake only, donor export (g) | 0 | 0 | 1.761 | 1.410 | 1.301 | 1.272 |
| Half intake and half storage capacity, donor export (g) | 0 | 0 | 0 | 0.800 | 0.382 | 0.288 |
| Storage only, donor export (g) | 0 | 0 | 0 | 0 | 0 | 0 |

The mixed case is still changing at the finest subdivision. Whole-step
exhaustion can hide transport before drying. No evidence here determines
how much deposited material a real storm should remobilize.

## Checks against full histories

The [two observed strips](history.csv) reproduce the largest previously
identified deposits in their respective loss categories. The histories
use unmodified W06 physics. The controlled cycles use other elements of
these profiles and isolate the mechanisms.

* **1641, OFE 3, simulation day 2686, strip 6.** At 1132.155754 s
  depression storage captured all 0.881389 mm of mobile water. The
  strip deposited 3.210328 kg while retaining 5.963417 mm of water.
  Two later arrivals deposited a further 0.800055 and 1.996100 kg.
* **925, OFE 2, day 2179, strip 32.** At 21660 s reinfiltration took
  all 0.035250 mm of moving water, stranding 0.039486 kg. Outflow
  resumed at 23100 s with no opening suspension. These are simulated
  steps. They cannot verify the permanence of field deposition.

## Next decision

Couple the moving front to local ponding in scratch. Start with
nonuniform wetting and separate intake and storage. Resolve the
competition between boundary transfer, settling and exhaustion within
a step. Test a second pulse arriving before and after drying, including
disconnected wet patches. Check both source histories and the timing
of the last transfer against refined controls before testing variable
grade or multiple OFEs. Keep independent return timing, P11 cost and
the held qualification work separate.
