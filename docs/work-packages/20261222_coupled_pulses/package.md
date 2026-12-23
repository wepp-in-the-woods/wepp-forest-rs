# Two pulses with intake and depression storage

Started 22 December 2026 from e0581b63. Follow the
[moving-front decision](../20261222_moving_front/decision.md#next-decision).
Use W06 716195208cb3180badb45b9b36b46099d9d30dee and the same
[1641 and 925 operands](../20261221_hillslope_study/inputs.csv).
Scratch only. Keep fixed grade per profile, no rain or soil return.
Do not change the production solver or freeze a mesh.

## Protocol before results

1. Allow multiple advancing wet edges. Couple to W06 Green–Ampt entry
   and depression capture. Test zero loss and a prescribed constant
   storage deficit against independent jump travel times. Require
   funded outflow, no transfer of newly arrived mass until the next
   step and nonnegative, finite inventories. Use no small-flow cutoff.
2. Send two separately tagged loaded pulses at the previous plateau
   rates. Each lasts two nominal plane transit times. Vary the lull
   from half a transit to eight transits. Measure actual wetness when
   the second pulse begins. Include an isolated, initially clear
   wet patch from halfway to three quarters of the plane.
3. Isolate intake, depression storage and their combination. Compare
   limited room and ample room. Follow water origins, both donor
   loads and local detachment through all five classes. Check balances
   by source, section and whole plane to 10⁻⁷ relative or better.
4. Refine space and time independently. Record first and last transfers
   and the timing of the bulk of export. Test finer local steps at
   exhaustion against whole-step and globally refined controls.
   Treat positive tails, right censoring and activity changes explicitly.
   Keep the independent field, P11 cost and A06 work separate.

## Result

Completed 22 December 2026. **Selection held.** The wetting history
changed whether pulse two reached the outlet. Mineral export remained
sensitive to how water was lost while suspension persisted.
[Review the decision](decision.md), [compare the results offline](pulses.html)
or [reproduce the experiment](methods.md). The [current handoff](decision.md#next-decision)
covers the numerical coupling to WEPP erosion.
