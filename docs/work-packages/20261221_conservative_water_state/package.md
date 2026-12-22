# Stage 2A.2 · Conservative water state

Started 21 December 2026 on `feature/distributed-hillslope-hydrology`.
Parent `0269870af97f029c23c6939b1f008f1acaa42525` has the
[H06 model and H08 evidence](../20261221_hydrology_hardening/decision.md).
Follow the [physical requirements](../../requirements/distributed-hydrology.md)
and [cost and conservation rules](../../requirements/distributed-hydrology-performance.md).

Forest REAL parity is retired. Give each distributed inventory one persistent
f64 owner and post each accepted transfer on both sides before projecting
reports. Keep process order, equations, source and management clocks,
upwind law, product contracts, exclusions, defaults and unselected Rust bytes.
Speed justifies purposeful memory use, even a tenfold footprint is deployable.
Retain H04 buffers and contiguous history. Measure RSS with time. Keep
diagnostic controls in scratch. No new settings, Forest edits or publication.

## Sequence and gates

1. W01 reproduce the [matched stock failures](../20261221_hydrology_hardening/precision.md)
   on 1641 and 485 and locate narrowing before changing calculations.
2. W02 carry liquid through all mutations, hour 24 ET and calendar boundaries.
3. W03 reconcile precipitation, interception, winter, soil, wave, transit and
   external losses with committed stocks. No balancing flux or cutoff.
4. W04 test physical boundaries, consumers and unselected compatibility.
5. W05 repeat the [frozen protocol](../20261221_hydrology_architecture/protocol.md)
   from day one on [eight cases](../20261221_hydrology_architecture/cases.csv)
   at fixed 32, 5 m and 20 m. Reconstruct external net flux minus stock
   change for each focus, adjacent week including partial weeks and union.
   Require ≤10⁻⁷ relative to max(supply, spend, absolute stock change) for
   water, five sediment classes and total. Use derived absolute bounds at
   zero and retain local checks, bed, transfer and species reconciliation.
   Time the five development decks against native hourly Forest, parent
   and unselected Rust with all consumers on one pinned worker, warm-up
   and three alternating rounds. Target 2× native, limit 4× per deck.
6. W06 record decision and blockers. Leave mesh selection to 2A.3 and
   optimization to 2A.4. A06 stays held. Exclude archive, H2637, P181,
   solver comparisons and adoption.

**In progress** — W01. Manifest and Forest executable hash match H08.
