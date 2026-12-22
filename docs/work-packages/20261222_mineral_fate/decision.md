# Sediment retained during infiltration and rewetting

**Keep mesh selection on hold.** In these controlled runs, following
water into depression storage and leaving sediment on the surface as
water infiltrates removes the concentrated outlet transfers. Releasing
the entire inventory on the first sign of mobile water creates extreme
concentrations inside the slope. The outlet alone barely distinguishes
the release rules.

[Interactive comparison](fate.html) · [Protocol](package.md) · [Methods and checks](methods.md)

## Same water, different sediment

On the synthetic 4.57 m plane from 1641, two 109.148 s pulses arrive
27.287 s apart. Use 100 mm of soil room and 1.360 mm of depression
storage. At 512 strips and nominal Courant number 0.375, **25.208 L**
reaches the outlet in every case. Each run admits 39.264 kg of sediment.
Local detachment responds to the changing suspension and supplies
another 51.80–52.21 kg. The four alternatives transfer mineral in
proportion to the water lost. They differ only in release.

| Rule | Export (kg) | Settled (kg) | Stranded (kg) | Gross release (kg) | Peak R inside |
|---|---:|---:|---:|---:|---:|
| Previous passive update | 13.035 | 78.030 | 0 | 0 | 665.58 |
| Retain | 1.649 | 0.087 | 89.734 | 0 | 0.0355 |
| Release held sediment on restart | 1.649 | 0.087 | 89.734 | 1.799 | 2.00 |
| Release held and stranded on restart | 1.649 | 1.493 | 88.327 | 39.335 | 501.50 |
| Include immediate refill | 1.649 | 2.893 | 86.911 | 133.564 | 286,366 |

R is the estimated volume of particles divided by their carrier water
volume. Each peak is a closing mobile stock. Settled mass includes
deposition on exhaustion under the passive rule. Stranded mass is left
behind by infiltration and available only to rules that can release it.
All five runs end with empty mobile and held stocks. Gross release can
count a particle repeatedly as it leaves and reenters storage.

**This experiment measures sensitivity. Field accuracy remains open.**
Retain cuts export by 87.35% and shifts most of the input and detachment
into the stranded inventory. Its median sediment passage moves from
281.771 to 286.648 s. With local erosion off, export falls from 4.706 to
0.462 kg. The previous 5.356 kg exported at R above one with local erosion
on drops to zero. Across all 74 whole-plane cases, Retain keeps the
peak ratios in suspension, held water and outflow below 0.045. The
idealization makes every loss a perfect proportional separator. The
amount actually trapped or later recoverable needs independent evidence.

## Where the difference originates

The [isolated strips](local.csv) received the original upstream class
loads on every step. The 256-strip test and the 512-strip table above
use different resolutions.

* On strip 201, proportional retention reduces the peak mobile R
  from 299.46 to 8.82. The original inlet can still bring concentrated
  sediment to this strip. The strip passes 33.450 kg, down from
  36.980 kg.
* On strip 256 alone, Retain reduces export from 13.254 to 7.600 kg
  and strands 6.202 kg. Its peak outlet R falls from 4.69 to 0.620.
  Applying Retain on **all 256 strips** gives 1.637 kg. The fate of
  suspension upstream matters as much as the final strip in this test.

The [source ledger](balance.csv) explains why the restart trials are
difficult to distinguish at the outlet. At 512 strips the full restart
rule releases 18.555 kg of stranded first-pulse sediment over the run.
No first-pulse mineral reaches the outlet. Of the 1.649 kg exported,
0.462 kg comes from pulse two and 1.188 kg from local erosion, rounded
independently. All four alternatives have identical cumulative export
at every one of the 17,408 steps.

This insensitivity has limits. In [222 paired histories](paired.csv)
comparing three release rules to Retain, 188 cumulative export curves
matched exactly, including cases with no runoff. The largest gap was
1.083 g in 1641 with limited soil room, storage, the clear patch and
immediate refill. Twenty-four of the 74 cases still exported sediment
at the stop for each rule. Comparisons end after four transit times
of drainage and cannot exclude later release.

## Why instantaneous release fails

The [peak records](peaks.csv) locate the failure. On 1641, strip 323
at 190.290264 s releases 107.49 g into 0.1155 mL at restart. Allowing
immediate refill moves the maximum to strip 295 at 291.524365 s,
where 305.91 g joins 0.573 microlitres. The outlet peak R is only
0.0355 in both runs. An outlet test would miss this behavior.

On 925 with 100 mm of soil room and no depression storage, the 128-strip
full restart test releases 137.320 kg on strip 2 into 1.003 × 10⁻¹⁷ m³
at 3060.645416 s. The effect also occurs with detachment disabled.
Eight follow-up runs varied grid and clock around this case. The
table shows the full restart rule with local erosion enabled.

| Strips | Nominal C | Peak strip | Water at peak (m³) | Released (kg) | Peak R |
|---:|---:|---:|---:|---:|---:|
| 64 | 0.375 | 2 | 2.007 × 10⁻¹⁷ | 273.756 | 6.73 × 10¹⁵ |
| 128 | 0.375 | 2 | 1.003 × 10⁻¹⁷ | 137.320 | 6.75 × 10¹⁵ |
| 256 | 0.375 | 2 | 5.017 × 10⁻¹⁸ | 68.619 | 6.75 × 10¹⁵ |
| 128 | 0.1875 | 8 | 2.349 × 10⁻⁴ | 122.871 | 257.87 |
| 128 | 0.09375 | 10 | 2.044 × 10⁻⁶ | 92.992 | 22,369 |

The magnitude depends on very small water residuals and the clock.
The structural problem is that any positive water stock can release
an entire inventory. The extreme ratios describe an experimental
update outside its physical range. No threshold suppressed them.

## Refinement and the next decision

For 1641 at the same 17,408 steps, increasing 256 strips to 512
reduces the [maximum cumulative export gap](refinement.csv) from
1.831 kg under passive transport to 0.01654 kg under Retain.
The corresponding settling gaps are 2.776 and 0.00325 kg. Retain's
export gaps across successive fixed-clock grid pairs are 0.370,
0.078, 0.160 and 0.0165 kg. The sequence is nonmonotonic.

At 256 strips, halving C from 0.1875 to 0.09375 changes the Retain
export history by at most 0.00259 kg and settling by 0.00610 kg.
The full restart rule gives the same export gap but a 0.427 kg
settling gap. Small changes at the outlet do not establish convergence
of the internal sediment balance.

**Next experiment.** Keep Retain as a reference. Test release during
finite flowing contact using available tagged material and the
remaining transport capacity after accounting for existing suspension.
Distinguish redeposited material from new substrate to avoid charging
detachment twice. Start with a loaded pulse followed by clean water
over an explicitly measured initial deposit. Vary contact duration
and discharge independently. Check zero contact, zero spare capacity,
vanishing inflow and exhaustion before repeating the coupled pulses.
Seek synchronized concentration and retained-mass measurements to
choose between rules. Leave production, P11, A06 and the held decks
unchanged.
