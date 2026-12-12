# Continuous WEPP-WQ

Starting at d194538 with Forest 48e50aa and published f2a99bf. Implement native optional N, P and pesticide cycling with donor limits, carrier-limited exports and daily mass closure. Verify Indian Head and the three-year control, including disabled regressions.

Implementation in progress. Native Indian Head and the calendar-shifted 2005–07 control completed with the published source and ordered Forest patch stack. Rust replay reaches the end of both histories. Inputs are resolved from the manifest directory. Accumulate PURK and both WATBAL withdrawal sequences, run chemistry after erosion, feed limitations into the next GROW, and carry inventories over January 1. Compare per-OFE local kg/ha and route absolute kg. Check the temperature control, three unequal areas, annual grain and silage, limitations, malformed cases and disabled output before committing.

Rust CLI and ledger verified with 15 full histories including both Washington 30-year denitrification selections. Largest daily absolute residual 1.46e-11 kg/ha. The 25 agricultural rotations and sediment pass check succeeded. Next action is to archive the comparison and verify daily balance on the implementation commit.
