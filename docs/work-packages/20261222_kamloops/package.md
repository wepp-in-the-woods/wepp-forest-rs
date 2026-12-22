# Kamloops distributed watershed

The figures below predate the [interrill correction](../20261222_interrill/package.md).
The corrected distributed replay yielded 0.0094 kg from the hillslopes
and 5,585.38 kg at the watershed outlet.

**Passed · 22 December 2026.** The opt-in 2 m model ran the intact
478.10 ha Kamloops watershed for all 366 days of 2060. The 53 hillslopes,
21 reaches and 10 junctions completed with the existing WEPP erosion
relationships, MC4 and R3. The 83 output files matched byte for byte
with one and eight workers. Production code and defaults remain unchanged.

[Standard comparison](comparison.csv) · [Selected days](events.csv) ·
[Sources](sources.csv) · [Channel balances](balances.csv) · [Methods](methods.md)

## Outlet response

| Annual quantity | Standard hourly | Distributed 2 m |
|---|---:|---:|
| Hillslope surface runoff, m³ | 0.773 | 0.800 |
| Hillslope lateral inflow, m³ | 595.59 | 595.57 |
| Hillslope baseflow, m³ | 2,013,220.80 | 2,013,348.83 |
| Outlet discharge, m³ | 2,010,960.08 | 2,011,087.94 |
| Peak discharge, m³/s | 0.3280144 | 0.3280143 |
| Reported hillslope detachment, kg | 0.138 | 167.464 |
| Reported hillslope deposition, kg | 0.088 | 166.932 |
| Hillslope export, kg | 0.050 | 0.532 |
| Fresh channel erosion, kg | 9,594.93 | 9,595.88 |
| Outlet sediment, kg | 5,584.96 | 5,585.78 |

Both peaks occurred on day 11. The largest daily discharge difference
was 10.77 m³ on day 72. The largest daily outlet sediment difference
was 0.222 kg on day 208. Annual differences were +0.0064% for outlet
volume and +0.0148% for sediment.

Only hill 45 exported surface water or sediment, on days 208 and 314.
The two runs report detachment and deposition differently. The
[hill 45 investigation](../20261222_hill45/package.md) found that
counting hourly load changes at the standard stations gives 2.291 kg
detachment and 1.759 kg deposition for the distributed year. The
distributed calculation also uses much more local rainfall excess.
The outlet agreement cannot establish which local estimate is right.
Tracing identified 0.407 kg of hillslope material at the distributed
outlet. Channel erosion supplied the remaining 5,585.37 kg.

## Numerical checks

- Baseflow was 99.97% of the water delivered by hillslopes. The 42 side
  positions supplied 1,418,832.94 m³ and the 11 heads supplied 595,112.25 m³,
  including groundwater. Each reach exceeded the 1 ha admission threshold.
- In all 1,106,784 reach intervals the reconstructed water supply and
  five incoming classes agreed with actual admission. Accepted discharges,
  volumes and stocks stayed nonnegative. Midnight endpoints and stocks
  carried forward exactly. The year closed with 284.55 m³ in channels,
  4,010.48 kg on the bed and 0.153 kg in suspension.
- All 53 adjacent reporting windows and the full year met the 10⁻⁷
  relative channel balance target. The largest water residual relative
  to throughput was 2.20 × 10⁻⁸ in days 1–7. The largest individual
  class residual was 8.46 × 10⁻¹⁶. The conservative rounding bound for
  water exceeds the target in every window, so the result applies to
  this replay. Annual water drift was +0.000635 m³.
- The daily reach, outlet, annual source and hillslope reports reconciled.
  The [original inputs](inputs.sha256) have one OFE per hill. This is a
  functional test using simulated weather. It does not establish field
  accuracy, substrate exhaustion behavior or runtime qualification.

## Next action

Check nonzero lateral sediment delivery on the [existing confluence](../20261222_confluence/package.md).
Regenerate the 1143 and 925 passes with the corrected model. Replay
the head positions first, then move the same passes to side positions
in a controlled copy. Keep all other inputs fixed. Check transfer of each
class, attribution and storage through the junction and midnight.
Kamloops supplied only slow water from the sides. Keep optimization,
A06, the wider archive, H2637 and P181 deferred.
