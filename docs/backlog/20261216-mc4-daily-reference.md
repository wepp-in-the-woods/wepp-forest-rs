# MC4 routing and the daily reference flow

**Concept · 16 December 2026** · [Tracker](TRACKER.md) · [Independent review](../work-packages/20261216_midnight_review/package.md#a-future-pulse-changes-earlier-discharge)

## Motivation and governing calculation

For two reaches with identical initial states and inflows through time
T, downstream discharge through T should agree if routing uses only
information available by T. The [two-pulse experiment](../work-packages/20261216_midnight_review/probe.sh)
changes the last 600 s of the day and moves the 00:10 endpoint from
0.63442785 to 0.7865312 m³/s, even with one 894 m cell in both runs.

[Reach routing](../../src/channel.rs) takes half the maximum of the
previous peak, opening discharge and the day's top and weighted lateral
inlet rates. The reference flow determines Manning depth, wave celerity,
spacing and Muskingum coefficients. This [inherited rule](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/src/channel.rs#L358-L377)
can conserve water while allowing a future pulse to change earlier
discharge. The motivation for using the full date remains uncertain.

## Proposed experiment

Hold geometry and grid fixed. Calculate reference flow from the opening
state and arrivals available through each step. Compare this with frozen
coefficients and the daily reference. Then test grid changes separately.
Preserve the shared discharge endpoint and enforce opening water plus
net supply equals integrated release plus closing water. Carry suspended
and deposited mass through any remapping, by class and origin.

## Checks and promotion

- Change only a future pulse. Require identical earlier hydrographs,
  water stocks and class deliveries. Repeat with lateral and top inflows.
- Shift the same pulses across midnight and compare at equal elapsed
  times from identical initial states. Include dry recovery and confluences.
- Test positivity, conservation and travel time under time and space
  refinement. Compare with measured hydrographs before claiming accuracy.

Promote to a work package when routing accuracy is prioritized. Write
a science contract before changing defaults. Decide how to choose the
reference as a dry front arrives and how to transfer state if the
number of cells changes. The review leaves production routing unchanged.
