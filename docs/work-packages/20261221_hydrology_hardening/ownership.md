# H01 · Ownership at A04

| Owner | Inputs and clock | Commit and consumers |
|---|---|---|
| continuous/mod.rs | Management, winter, pending supply, hourly mode and local geometry. Width × length rounds in f32 before promotion. Untimed rain starts at midnight. | One prepared state per OFE. Clone the wave for retry. Only accepted closing state, transit and departures replace the prior values. The distributed trial rejects irrigation, contour retry and daily balance. |
| hourly::Timed | f32 storm shape, start and net metres. Actual hourly melt slots, bypass in equal shares for unclocked release. | Split at forcing, minute, arrival and hour boundaries. Unused incoming midnight packets become receiver transit. Sum entry, direct, excess and rain in f64 before projecting entry for soil. |
| wave::Wave | f32 Forest length and alpha promoted for CFL steps. Each Ponding owns front, retained and mobile depths in f64 m. | One upstream face depth per strip. Transfer m³ on producer area at release end, accept on receiver strip area at step start. Direct and toe return retain separate fields. The front stores history only. |
| soil::Column | Local top-two-layer room including ice. Callback posts hours 1–23, cumulative entry controls redistribution. Hour 24 percolates before ET and drains after ET. | f32 liquid, ice, tile, lateral, return and deep metres. Only lateral enters the next soil. Overflow travels at hour end. WQ reads actual ordered withdrawals. |
| hourly::History | One accepted day shared by all consumers. | Timed erosion checks donor acceptance and five classes, deposit and suspension by source OFE and day. Dissolved runon replays ordered mixing per species. P6b reads spill and toe discharge on its own grid. Reports and HBP take actual bins including toe return. |
| audit::Ledger | Day opening before preparation through closing after routing. | Surface, soil and two links per OFE then external hill including pending water, snow, thaw and interception. Groundwater is outside. Deep and ET cross the external check via rounded report mm. |

The wave allocates a temporary strip vector on every call, plus boxed
mixing on every tracked CFL advance and boxed strips per saved record.
The day retains these across all OFEs until sediment, chemistry and reports
finish. Replay also traverses arrivals and source inventories. Keep carrier
and class reconciliation because a skipped arrival or duplicated credit
can change fate with unchanged total water. The step progress assertion
protects against a stalled CFL loop. The room length check guards against
a truncating zip, but room and cells have a common owner in the driver.

At A04 the soil callback also selects compression, and the history filter
can return before departure publication. A moving outlet currently implies
retention. Remove this dependency in H03. Consolidate the two postings
of drained water without moving the evaporation boundary.

## First checks

The manifest reproduced byte for byte. Native SHA-256 matched the
[A05 pin](../20261221_hydrology_architecture/package.md). On a fresh
frozen run from year one, A05 audit.days and windows reproduced the
1641 week exactly, −0.00015233571450107286 m³ on 0.4962073672329104 m³.
The new library control isolates positive drainage with no REAL stock
decrement. It ran in under 0.01 s. Keep this characterization while
evaluating the separate numerical experiment. See the package for paired
costs and product checks.
