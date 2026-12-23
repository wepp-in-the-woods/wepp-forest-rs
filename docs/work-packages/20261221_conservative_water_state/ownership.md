# W01 · Precision boundaries at 0269870a

The [H01 map](../20261221_hydrology_hardening/ownership.md) still applies
after H03 separated drainage and acceptance. The [matched probe](baseline.py)
uses the original H02 frozen Rust sources and field order. It checks every
number against [drift.csv](../20261221_hydrology_hardening/drift.csv).
The unmodified single-donor test passed before editing. At 0.03125 m the
positive 1/24 share of one f32 spacing cannot change the donor.

* Precipitation owns source-day metres and pending intervals in f64.
  The driver turns rain into f32 mm then metres. WINTER also splits
  generated tails and hourly slots in f32. Snow owns depth and density.
  The product divided by 1000 gives SWE in m. Frost imports daily
  liquid, remaps to fine cells, exchanges ice, reserves and held thaw
  water, then publishes coarse stocks. The dry-point offset belongs once.
* IDAT bounds canopy and residue against local liquid plus Annual carry.
  The expansion is wide but net throughfall narrows. Timed spends that
  supply in seconds or sends an unclocked release straight to soil.
  The wave, arrivals and transit already use f64. Initial room, hourly
  callbacks, the last hour and the daily row narrow separately.
* Column owns liquid and ice. PURK debits bottom-up, redistribution moves
  excess up, DRAIN removes individual donors, lateral withdrawals run
  top-down and excess leaves at the toe. Hour 24 alone inserts evaporation
  between percolation and drainage. EVAPPM or EVAP can return residue
  water to soil. SWU spends canopy and root water after growth. Tillage
  and hydraulic parameters read state without moving water. Layer flow
  records feed WQ in withdrawal order.
* Drainage accumulates depth in m and sends hourly lateral m³ across
  unequal widths. The driver divides by receiver area. Return uses
  producer area at hour end. The wave and chemistry share the accepted
  history including midnight packets. The area convention is the model
  length times width, rounded once before promotion. Use a consistent
  area across producers and consumers.
* Audit sums stocks in f64 but the hill reads ET and deep from rounded
  mm at indices 7–9. Tile, trace and lateral also cross in f32. Recharge
  exits before groundwater. HBP, daily, peak, erosion, WQ and Parquet
  consume projections or accepted bins and cannot repair a stock debit.

Forest b96bfced PURK:187, SCON:516, SWU:173–177 and EVAP:639–654 clear
traces below 10⁻¹⁰ m. DRAIN:248 floors residual stock there. Rationale
unknown. Changing a positive stock without a transfer violates continuity.
Distinguish rejecting a small request before debit from deleting a balance.
The pinned openWEPP ce22bcd2 Rust tree has no PURK implementation.
