# Where storm timing is retained and lost

The current models keep the rain intensity curve for infiltration and
direct runoff. **They discard the timing of local soil input before
computing return flow.** Then they add the largest return rate to the
direct peak regardless of when either occurred. These assumptions act in
opposite directions. A separate approximation in channel routing also
removes timing. It cannot cause the hillslope sediment change because
erosion is already complete by then.

![Model rainfall intervals with previous and current runoff peaks for a mixed, return-only and storm-only day. Peak lines mark magnitudes only.](storm_curves.png)

[Interval data](storm_curves.csv) use the actual pre-interception Rust
storm profile, checked by integrating back to climate depth. The curves
are relative to storm onset. The climate peak intensity is a point value,
so the maximum interval mean can be lower. Horizontal lines show printed
or computed maxima and say nothing about time to peak. Examples are the
Hill 42 sediment discrepancy, the largest paired legacy peak and the
largest paired current peak. Source names describe the current run.

![Storm peak intensity and peak runoff exceedance curves by source. Legacy mixed peaks exceed peak rain intensity at many quantiles.](intensity_distribution.png)

The second figure ranks climate peak intensity and the two peak runoff
series separately over the same 46,745 paired slope-days with positive
climate peak and no current melt flag. Comparing quantiles does not
pair the same event at a particular rank. See [event pairs and timing
trials](peaks.md) for direct comparisons.

## Static review

Sources are Rust `20c1661b`, Forest `23918d27` and the parent of
MIXPEAK `f24c957e`. Scope is the hourly, single-OFE, noncontoured
Disturbed path. The [replay](package.md) gives full revisions and
the isolated change across the MIXPEAK commit.

1. **Rainfall keeps relative time.** Rust
   [forcing.rs](../../../src/continuous/forcing.rs#L89) builds an
   interval profile from depth, duration, relative peak time and
   intensity. [solve_plane](../../../src/event.rs#L560) subdivides it
   for infiltration and excess. The no-breakpoint storm has no measured
   clock start. For melt, [DISAG](../../../src/event.rs#L465) uses
   positive hours, their peak position and depth. Gaps between wet hours
   do not survive in the fitted profile.
2. **The soil balance receives one daily depth.** In
   [continuous/mod.rs](../../../src/continuous/mod.rs#L1283) local FIN
   is throughfall less storm runoff on a single plane. The hourly loop
   adds FIN / 24, preserving upstream hourly contributions separately.
   Forest `src/watbal_hourly.for:353–380,489–517` does the same. Daily
   evapotranspiration is evaluated in the last substep. Excess above the
   soil storage limit is recorded by hour in `ui_SCrunf` at lines
   922–941 and [return_depths](../../../src/continuous/mod.rs#L1368).
   A 3-hour and a 24-hour storm with identical FIN and otherwise identical
   soil inputs have identical local hourly forcing. Hour 24 can also
   include a change from residue water accounting.
3. **Legacy routing concentrates return.** In the parent
   `src/irs.for:567–604` positive surplus is added to active excess
   rates as surplus / active duration. When duration is unavailable the
   alternate branch uses forcing support or a day. A short burst can
   therefore carry most of a day's soil return. This is the historical
   source path checked by the paired builds.
4. **MIXPEAK separates volumes but lacks a common time axis.** Forest
   `src/irs.for:590–601,737–768` calls `src/mixpeak.for` before
   augmenting the excess profile. The separate storm solve subtracts
   return depth and preserves integrator state. The mixed result
   overrides the ordinary IRS peak. Rust
   [mixed_peak_from_origin](../../../src/event.rs#L72) and
   [event_duration](../../../src/continuous/mod.rs#L1562) likewise
   sum the storm maximum and maximum hourly return divided by 3,600.
   For two nonnegative series on the same time grid the sum of their
   maxima is an upper bound on their simultaneous maximum. The two
   rates here have different temporal resolution. They cannot establish
   the simultaneous instantaneous peak. A small-rate guard and a one-day
   duration limit can also affect very small peaks.
5. **Erosion uses the implied duration.** Rust
   [erosion.rs](../../../src/continuous/erosion.rs#L164) reconstructs
   peak from depth / duration. Peak times hydraulic length drives
   rill discharge, shear and transport capacity. The continuity
   calculation also receives effective runoff duration and the original
   excess intervals. Changing just a reporting field would not change
   sediment. The peak substitution changes the actual erosion operands.
6. **The source-aware channel path rebuilds both components.**
   [ForestSources](../../../src/continuous/mod.rs#L1585) retains
   24 weights, separate volumes and a storm peak. Forest
   `src/mixpass.for:182–210` and Rust
   [Hill::distribute](../../../src/channel.rs#L48) use only the sum
   and maximum of those weights. Return duration in seconds is
   `max(storm duration, 3600 × sum(weights) / max(weights))`.
   The router applies a constant rate from the start of the day over
   that duration, prorating overlap with 600-second intervals. Reversing
   the weights preserves this reconstructed pulse. The storm component
   is also reconstructed from peak, duration and volume. In the shaped
   branch its characteristic time is duration / 2.67. Neither path
   reconstructs the original time of peak.

For Hill 42, 12 April 2065, the production return maximum occurred
in hour 24. The component formula gives 21.68 hours of uniform routed
return starting at the beginning of the day. This is an illustration of
the routing formula on the captured values. The Disturbed harness ends
at the hill outlet.

## Decision

Retain separation of direct runoff and soil return. Test interval-based
FIN first, including the water retained by depression storage and
recession infiltration. In a separate routing trial compare actual
hourly return bins with the present constant pulse using identical
hillslope passes. Require mass conservation for each component and
test early versus late input, zero return, a uniform day and midnight
carry. Compare storm peaks on a common clock before changing erosion.
The ideal discriminator is observed subdaily rain and runoff together.

The source review identifies assumptions shared with Forest. It does
not establish a Rust translation error. Four focused regressions passed
for peak routing, separate source volumes and return-flow support. They
verify implementation behavior and do not validate physical timing.
