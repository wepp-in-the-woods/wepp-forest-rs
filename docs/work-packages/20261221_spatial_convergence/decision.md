# S06 · Hold mesh selection

**22 December 2026 · [Updated assessment of sediment stability](#sediment-stability).**
The [functional model](../20261222_functional_hydrology/package.md) now uses
2 m for development. The original qualification findings follow.

**No tested spacing supports all the requested decisions.** Keep
71619520 at the ordinary opt-in 32 strips as a reproducible control.
Do not freeze it, 2 m or the profile rule for performance qualification.
The strongest blocker is the volume arriving in the first strip at
one instant. Refining the receiving length alone can increase local
shear even as hourly volumes settle. A mapped slope sample in every
segment did not resolve that sensitivity. There is no field uncertainty
estimate here that licenses changing onset, yield or hydrograph shape.

[Protocol](package.md) · [Reproduction and column definitions](methods.md) ·
[Event values](events.csv) · [Contact and forcing](contact.csv) ·
[Peak arrivals](pulse.csv) · [Extrema and terminal sums](differences.csv)

## Resolution and timing

The [70 histories](grid.csv) contain 63 distinct deck and grid pairs.
All seven duplicates matched product bytes. Both P11s repeat 20 at
10 m. On 459, 20, 10 and 5 m all give one cell per reach. On 1, 925
and 1143 profile repeats 2 m. The profile rule raises P11 counts
from 4/2/2 to 16/6/16, 1641 from 3/3/20 to 3/20/20, 459 from 3/3/3
to 17/17/17 and 485 from 15/15/15 to 20/59/20.

The table counts exact OFE-day changes against corrected fixed 32.
Only the last column restricts dates to A05 focus. A changed bin
includes a change into or out of dry state. [Switches](switches.csv)
retain both values. [Margins](margins.csv) keep ties. [Successive
differences](successive.csv) compare adjacent resolutions directly.

| Grid | Wet/dry | Above critical | Detachment onset | Focal peak hour |
|---|---:|---:|---:|---:|
| 20 m | 31 | 1,202 | 1,103 | 2 |
| 10 m | 24 | 1,161 | 1,090 | 1 |
| 5 m | 21 | 1,114 | 1,084 | 0 |
| 2 m | 8 | 1,076 | 1,074 | 0 |
| 1 m | 4 | 47 | 42 | 0 |
| Profile | 5 | 1,074 | 1,072 | 0 |
| 64 each, only 925, P11s and 1143 | 0 | 12 | 6 | 0 |

On the [uniform plane](plane.csv), R = 10⁻⁴ m/s, L = 10 m and
alpha = 1 give Tc = 100 s. Mean rising q to 50 s is
(R × 50)³ᐟ² / 2.5 = 0.00014142136 m²/s. All errors were below
8e−15 m²/s. At 7Tc/6 after cutoff the characteristic from L/8
reaches the toe. Exact q is 0.000125 m²/s. At dt = 0.03125 s the
last-cell flux estimate exceeded it by 3.94, 1.84, 0.845 and 0.363
× 10⁻⁶ m²/s at 40, 80, 160 and 320 cells. At 320 cells halving
dt from 0.125 twice **increased** the error from 0.023 to 0.249 to
0.363 × 10⁻⁶. Temporal and spatial errors can cancel. Do not infer
the spatial error from a coupled CFL refinement alone.

At common dt, a face release at the end of one step became available
for discharge on the next. Across 1–40 subdivisions each corresponding
face matched within arithmetic error. A 1 m³ late pulse (0.25 m³
return) also closed across 19 alternating widths, including one-cell
reaches and a fourfold slope change. Exactly midnight transfers stay
in transit until opening. The dry, absorbing and rollover regressions
passed. This isolates numerical subdivision from creating another
management or soil column.

For an instantaneous volume V on a dry, impermeable receiver,
h = V / (W dx), so first discharge Q = W alpha h³ᐟ² grows as
dx⁻³ᐟ² and the CFL limit falls as dx³ᐟ². The isolated test verifies
this at 1–64 cells and two slopes. The packet is conserved. A finite
pointwise limit does not follow. Real storms also change entry,
source duration, wetted area, capacity, slope and rill width.
Even a direct packet can be large relative to receiving area if
the donor takes a longer step. No one-cell timing defect was found.

## Consequential cases

**925.** On 2025/075, OFE 1's hour 9 peak was 80.1255
and 80.1264 m³/h on the 20 m and fixed grids. The last center slope
was 0.3366 versus 0.44639 at nearly equal instantaneous Q
(0.02997 versus 0.03006 m³/s). Shear changed from 1.926 to 2.257 Pa
against 2 Pa. Gross rill detachment rose from zero to 1.519 kg.
At 5, 2 and 1 m it was 1.918, 1.604 and 1.490 kg. The 2 m class
exports were 0.0521, 0.3433, 0.3610, 0.4891 and 0.3588 kg.
On 2025/352 all exceeded critical. OFE 1 at 20 m and fixed detached
9.315 and 7.706 kg while OFE 2 exported 293.335 and 232.592 kg.
The magnitude depends on the extent and duration of excess shear.

Terminal period export at 20, 10, 5, 2 and 1 m fell from 780.653
through 673.845, 643.907 and 618.129 to 608.543 kg. For 8, 16, 32
and 64 per OFE, successive changes were −28.299, −16.064 and
−8.038 kg. This supports a decreasing tail for that integral only.
The 32 to 64 change on 2025/352 alone was −2.957 kg.

**P11.** On 2001/348, OFE 3 has length 3.6 m and width 33.8 m.
Holding counts equal across the three reaches gives the following
first-strip maxima on the short receiver. The slope was 0.2256 at
each maximum. Both decks have 3 Pa critical shear.

| N | dx m | 1617 Pa | 1617 dt s | 1660 Pa | 1660 dt s |
|---|---:|---:|---:|---:|---:|
| 16 | 0.225 | 2.401 | 3.199 | 3.220 | 2.708 |
| 32 | 0.1125 | 3.819 | 1.220 | 5.173 | 1.004 |
| 64 | 0.05625 | 6.087 | 0.447 | 7.876 | 0.364 |

On 1617 the 32-strip step began at 3,600 s with 0.035145 m³ return
and 0.000211 m³ direct intake. At 64, return was 0.035286 m³ and
peak Q increased from 0.02242 to 0.05700 m³/s. On 1660 midnight
delivered 0.054840 m³ return and 0.000211 m³ direct at 32.
At 1 m, maxima of 1.071 and 1.340 Pa both missed onset. The profile
rule gave 2.480 and 3.254 Pa. Fixed detachment was 2.497e−8 and
8.214e−8 kg. On 1617 the full-period terminal hourly L1 changes
shrank from 0.04772 to 0.02294 to 0.00986 m³ for successive doublings
from 8. Terminal export changes were −0.00467, −0.00210 and
−0.00258 kg. The two frozen P11 focal days retained their peak bins
under profile with terminal daily L1 at most 0.0103 m³.

[Origins](origins.csv) show why a local switch and a terminal load
must be read separately. At fixed 32, 1617 exported 0.077827 kg,
almost entirely OFE 1 day 714. On 1660, OFE 1 days 713 and 714
contributed 0.011895 and 0.166130 kg and OFE 3 day 714 supplied
8.214e−8 kg. The [tile and species rows](tile.csv) show 2.4336 m³
tile on 1617 OFE 3 with species 2 tile loss 1.218e−5 kg.
Fixed to profile dissolved and attached exports changed from
5.0513e−5 and 3.4941e−5 to 5.0368e−5 and 3.5076e−5 kg.
1660 had no tile. Corresponding exports changed from 1.09775e−4
and 7.97554e−5 to 1.09749e−4 and 7.97910e−5 kg.

**1143 (P395).** On 2025/074, OFE 5 at fixed 32 took 13.28227 m³
return and 0.10498 m³ direct at midnight. The first center at
0.8806 m reached 46.732 Pa over 2.696 s. At 64 the center at
0.4403 m reached 56.124 Pa over 0.956 s. Both grades were 0.5952.
At 20 m the first step lasted 60 s and reached 11.847 Pa. The
hour 6 peaks at 20 m, fixed and 64 were 163.129, 163.157 and
163.157 m³/h. Export fell from 77,503.6 through 70,993.7 to
70,423.6 kg. At fixed, generation was 70,935.5 kg rill and
94.45 kg interrill, plus 158.11 kg accepted. The remainder after
export increased suspension. The shorter intense contact did not
dominate the integrated loss. OFEs 1 and 2 moved from hour 5 to
6 at 20 m. Their fixed winning margins were 0.01767 and 0.04341
m³/h, both positive.

On 2025/352 the first OFE 5 intake at 20 m, profile, fixed and
64 was 2,100, 2,077.84, 2,074.03 and 2,074.57 s. The corresponding
hour 2 peaks were 600.851, 606.211, 606.247 and 606.426 m³/h.
At fixed the maximum was 16.240 Pa in strip 1 ending at 6,030.90 s.
At 64 it was 16.243 Pa in strip 44 at 38.31 m ending at 6,032.06 s.
Fixed rill and splash were 185,469 and 442.5 kg, export 187,349 kg.
A stable maximum magnitude can mask a different location.

Period export changed by −1,366, −12,144 and −7,133 kg on successive
doublings from 8. Even the target sweep reversed from 3,213,160 kg
at 10 m to 3,237,929 kg at 5 m. The largest profile versus fixed
daily export gap was 2021/003, OFE 5, 457.30 versus 171.74 kg.
With the same net water depth to reported precision, upstream intake
was 126.995 versus 125.024 m³. Peak contact was a direct packet
at 11,441 versus 15,080 s and rill generation rose from 162.53 to
447.50 kg. Prior history and timing both matter.

**Precision control, 1143 OFE 3 on 2022/129.** Across all grids plant
and residue intercepted 0.837213 and 2.362787 mm from 3.2 mm. Measured
carry at this boundary was zero. The fixed, 5 m and 20 m opening mobile
depths 4.91984e−7, 7.15253e−7 and 1.93240e−6 m infiltrated completely.
No surface intake, spill-driven splash, rill loss or closing film.
The [W06 parent difference](../20261221_conservative_water_state/switches.csv)
of 4.106e−14 kg with about 1.16e−10 m residual throughfall remains
a precision discontinuity. All corrected grids stayed at zero.
[Independent postings](precision.csv) explain the remaining fixed to
1 m return change from 39.77603 to 34.34768 m³. Lateral input fell
from 158.23846 to 152.81048 m³ and the opening stock fell by
0.000367 m³ with equal losses, lateral exits and closing stock.

**1641.** On 8/130 all grids retained the water within the hill.
At fixed versus profile OFE 3 took 2.4821 versus 2.4398 m³ from
upstream, admitted 75.1496 versus 75.1073 m³ to soil including
local water and ended with no retained or mobile surface stock.
All accepted sediment settled. Deposits at 20, 5, 2 and 1 m were
109.659, 119.165, 96.840 and 93.210 kg, compared with 84.493 fixed
and 88.504 profile. Terminal water and sediment stayed zero throughout.

On 4/233 both 2 m and profile had three donor strips. At 1,709.30675 s
the same 0.0359632 m³ direct packet reached OFE 2, with zero return.
The 3 versus 20 receiving strips gave 4.372 versus 11.187 Pa despite
a lower sampled grade (0.5 versus 0.28). The first-step lengths were
8.482 versus 1.499 s. Profile crossed 5.6528 Pa and detached 0.97818 kg.
The runs start the day with slightly different soil and interception
states. This paired packet complements the identical dry-start test.
The other profile onset, 8/228, added 0.10376 kg. Improving slope
coverage alone can increase boundary sensitivity.

**459 and 485.** On 459, 2009/001, OFE 1 received 137.017 mm winter
liquid and 136.656 mm net. Fixed and profile outflow was 59.2010 and
59.1937 m³ with entry 139.474 and 139.481 m³. The one-cell outflow
was 58.9009 m³. All three OFEs had zero return that day.
On 485, 2011/105, OFE 1 had 38.639 mm net and 9.099 mm opening
retention. Fixed and profile returned 4.09307 m³ each, retained
54.204 and 54.215 m³ and peaked at 10.112 and 10.100 m³/h in hour 2.
OFE 3 received 4.71008 m³ midnight return on fixed. Peak shear
fell from 3.281 to 2.947 Pa under profile. [Onset totals](onset.csv)
put 1,068 reversals in context. Fixed generated 0.00032888 kg on
those OFE-days and exported 0.00003250 kg. Profile generated and
exported zero on them. The two full-period terminal exports were
0.002431 and 0.002270 kg. Of 49 changed peak bins, 13 involved exact
wet ties. On 2001/338 OFE 2 moved from hour 19 to 18 with top-two
margins 1.60e−14 and 6.84e−13 m³/h. Retain both small margins.

**Agriculture.** On 1, 4/006, 19.5712 mm melt reached an empty
surface. Fixed to profile top ice changed from 0.51039 to 0.51846 mm
and conductivity from 9.5266e−9 to 8.8507e−9 m/s. Entry fell from
1,405.73 to 1,360.14 m³. Outflow rose from 923.917 to 968.817 m³
and closing mobile from 35.672 to 36.363 m³. This comparison uses
f64 on both sides. The earlier [winter precision pair](../20261221_conservative_water_state/decision.md)
changed the antecedent in the opposite direction. The 20 m peak
was hour 14 versus 13 on fixed, profile and 1 m. The 4/353 focal
peak stayed in hour 21. All 13 [cuts](harvest.csv) agreed on keys
and dates. Harvest was 2.255817, 2.255236 and 2.255194 kg/m² at
fixed, profile and 1 m.

## Qualification and handoff

**Conservation passed on this manifest.** All 212,954 hill-days
passed local and daily reconstruction. For each of water, classes
1–5 and total, [no misses](misses.csv) across 30,452 adjacent weeks
including partial, 110 focus windows and 70 unions. Maximum relative
errors were 3.8071e−13 for water, 5.7361e−15 for class 2 and
2.3924e−15 for total. The 28,317 zero-scale total weeks used the
absolute bound. Maximum bed and class-link discrepancies were
6.733e−12 and 2.274e−13 kg. Across individual source keys the largest
local and link discrepancies were 4.059e−10 and 1.3631e−14 kg.
[Species](chemistry.csv) closed within 1.214e−14 kg per history,
7.106e−15 kg locally and 1.017e−19 kg on links with zero final
pending. All operation keys matched.

All 70 observed histories and 27 targeted repeats matched clean
HBP, Parquet and applicable WQ bytes. Unselected products and daily
files matched on eight decks. The two P11 consumers account for
much of the cost even on short elements. [Work](work.csv) on 1617
fell from 484,401 CFL cuts and 60,433 arrival splits at fixed 32 to
125,871 and 19,606 on profile. The first strip still has to process
every packet, and the chemistry and mineral origins must survive
any future optimization.

**Cost failed.** All 140 executions including warm-ups and common
work completed. [Per-deck medians](scores.csv) below divide full
wall time by native hourly Forest. Only the five development decks
contribute. The 2× goal and 4× limit remain open.

| Deck | Plain | Fixed | 2 m | Profile | Profile CPU s | Profile peak KiB |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.58 | 2.49 | 6.80 | 6.51 | 6.039 | 19,472 |
| 925 | 0.17 | 1.48 | 1.24 | 1.23 | 1.325 | 24,080 |
| 1641 | 0.75 | 3.23 | 1.08 | 1.66 | 1.531 | 34,592 |
| 1617 | 1.84 | 56.14 | 3.68 | 16.88 | 2.701 | 31,900 |
| 1660 | 1.85 | 56.19 | 3.29 | 12.27 | 1.951 | 26,636 |
| Median | 0.75 | 3.23 | 3.29 | 6.51 | | |
| p95 | 1.85 | 56.19 | 6.80 | 16.88 | | |
| Worst pair | 1.91 | 69.13 | 7.16 | 19.57 | | |
| Pooled | 0.68 | 7.65 | 3.03 | 4.15 | | |

Profile median paired ratios were 7.14× plain and 0.516× fixed.
Without WQ, P11 profile still cost 9.12× and 7.51× native.
Profile wall times on 1617 ranged from 1.925 to 3.204 s. The
individual 2 m pair on that deck reached 6.44×. Treat small timing
differences cautiously, especially identical grids. Peak scored RSS
was 82,276 KiB fixed, 34,644 at 2 m and 34,592 on profile.
Memory does not block a choice.

### Next discriminating experiment

The unresolved input is the **time support of a boundary volume**.
Preserve the measured arrival instant as the earliest admissible time.
In a separate fixture, give the 1641 direct packet and the 1617 return
identical dry receiving geometry, then repeat with the actual opening
water, soil room, cover and forcing held fixed. Cross donor subdivision
with independent receiver doubling and a common clock. Compare one
instantaneous pulse with a known finite-duration laboratory inflow
of the same volume. For direct flow retain the donor's measured release
interval as a duration control. For return obtain independent timing
before assigning a duration to a real hillslope. Keep all remaining
volume in transit and track the original sources through midnight.
Measure first-strip h, Q, shear, above-critical wetted area × seconds,
gross erosion, class deposition and terminal loads. Test whether
integrated losses stabilize even where point shear does not. Do not
smooth actual hourly return or spread it backward in this model.

**2A.4** can use fixed 32 for same-grid cost and byte comparisons.
Keep 2 m and profile as diagnostic workloads only. Retain reusable
buffers, unrounded water postings and source days. Recheck the five
paired costs, all consumers and the eight-history budgets after any
optimization. A scientific mesh freeze requires resolving packet timing
and demonstrating stable decisions or independent physical evidence
for changes. A06 remains separately held. No wider replay or rollout.

## Sediment stability

**22 December 2026.** Reassessed the saved W06 histories under the
[stability criteria](../../requirements/distributed-hydrology-performance.md#sediment-stability).
Compare sediment delivered at the hill outlet. For each pair of meshes,
sum the absolute daily differences over the same full history. This
keeps changes on different days from cancelling. All masses are kg.

| Deck | 2 m export | 1 m export | Daily differences summed, 5 to 2 m | Daily differences summed, 2 to 1 m |
|---|---:|---:|---:|---:|
| 1 | 1,170.32 | 1,170.44 | 4.39 | 0.417 |
| 925 | 618.13 | 608.54 | 25.78 | 9.59 |
| 1641 | 0 | 0 | 0 | 0 |
| 1617 | 1.266 | 1.251 | 0.0230 | 0.0152 |
| 1660 | 1.664 | 1.653 | 0.0370 | 0.0112 |
| 459 | 0.0000319 | 0.00000651 | 0.00166 | 0.0000254 |
| 485 | 0.00240 | 0.00234 | 0.000566 | 0.000129 |
| 1143 | 3,208,162 | 3,200,875 | 43,661 | 14,407 |

The daily differences shrank on all seven exporting decks. Every mesh
gave zero sediment export on 1641. The P11 onset changes and 1641
internal deposition differences alone no longer justify a hold.

Keep 1143 as a check on daily sensitivity. On 2025/074 the outlet
changed from 71.04 to 70.48 tonnes between 2 and 1 m. On 2021/003 it
changed from 0.457 to 0.210 tonnes. The latter is a large fraction of
a smaller load. Neither comparison establishes field accuracy. These
unequal refinement ratios also leave time-step sensitivity open.

For reproduction use the [saved logs](methods.md) under `hist/<id>/probe-{5,2,1}/log`.
For each [audit.days](../20261221_hydrology_architecture/audit.py) record,
sum the five exported classes on the last OFE with `audit.measures(flow[-1], mass[-1])[9]`.
Match dates, then sum absolute differences. All three sets of totals
agreed with [terminal_sum_candidate](differences.csv) for `export_kg`.

**Development decision.** Use the 2 m target for the functional model.
Its [measured runtime](scores.csv) of 3.29× native median and 6.80× on deck 1
is acceptable for development. Defer optimization. Retain the pinned fixed
32 control for comparisons. A06 remains held.
