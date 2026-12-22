# Distributed hillslope delivery to a channel

**Passed for one reach · 22 December 2026.** Keep the 2 m model and
existing MC4 and R3 coupling. Across 26,299 days, all five classes arrived
at R3 in the same ten-minute slots and with exactly the masses exported
by the hillslope. The accepted channel flows and stocks stayed nonnegative
through all 3,787,056 intervals. No change to the production model.

[Histories](totals.csv) · [Selected days](events.csv) ·
[Ten-minute timing](slots.csv) · [Largest differences](largest.csv) ·
[Reproduction](methods.md)

## What the test covers

Each of the [eight histories](../20261221_hydrology_architecture/cases.csv)
ran from day one with its own weather, groundwater settings, hourly soil
balance and [current adaptive step](../20261222_time_refinement/decision.md).
Route each hillslope as the sole head inflow to the same 894 m parabolic
Grand Lake channel. A ninth case uses a controlled storm across midnight.
This checks numerical transfer. The common receiver cannot establish
field accuracy or predict yields for the original networks.

- **Recession and midnight.** An 80 mm storm began on day 59 at 23:30.
  Water and sediment first reached the channel in the next ten minutes.
  Local losses took all 1.267 m³ in that interval. Outflow began at
  23:40–23:50. The channel carried 247.531 m³ and 289.802 kg of suspended
  sediment across midnight without a reset. From 01:00 to 01:10 on day
  60 the head supplied zero while storage delivered 12.663 m³ and 21.662 kg.
  Water, suspension and loose bed stocks matched the next opening exactly
  at every day and year boundary.
- **Timing-sensitive delivery.** On 1143, 2024/358, slots 21 and 23
  retained 4.238 and 4.028 m³ of surface runoff. After slow inflow the
  head received 5.813 and 5.603 m³. Outlet discharge integrated to 2.643
  and 4.848 m³. On 2025/352 the hill delivered 187.37 tonnes while
  80.75 tonnes left the channel. The source and class budgets account for
  the difference through storage and channel erosion.
- **Slow water.** The 1 ha threshold admits baseflow on 1, 925 and 1143.
  The five smaller drainage areas have no downstream reach in this test
  to receive their held baseflow. Tile drainage still entered with lateral
  inflow on 1617. On 1660 the 9.211 m³ surface delivery on 2001/348
  remained on that date. Deck 1641 contributed no surface water or sediment.
- **Numerical stability.** MC4 produced a negative raw outlet rate on
  4,406 days. The existing acceptance calculation accounts for undershoot
  and limits release to available water. No negative rate passed to the
  interval reports. The largest ten-minute water imbalance was
  2.22 × 10⁻¹⁶ m³. The largest daily difference between eligible pass
  water and integrated head supply was 0.0000692 m³ after rate rounding.
  The largest whole-history sediment imbalance was 6.92 × 10⁻⁸ kg on
  1143 with 3,208 tonnes delivered. The example's 900 m erodible depth
  left ample substrate in every history. These runs do not test exhaustion.

## Next action

Check two tributaries joining a downstream reach with the same distributed
passes. Pair 459 and 485 to cross the groundwater threshold at the junction.
Use 925 and 1143 for contrasting sediment loads. Check the shared midnight
endpoint, tributary contributions, held baseflow and one versus multiple
workers. Keep optimization, A06, the archive, H2637 and P181 deferred.
