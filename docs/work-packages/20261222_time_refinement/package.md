# Time refinement at fixed 2 m spacing

**Protocol · 22 December 2026** · [Functional model](../20261222_functional_hydrology/package.md)
`5f22b46fe2ec157f0e53c503d37643a1630f8e8c`. Manual scratch only.

Replay the [eight histories](../20261221_hydrology_architecture/cases.csv)
from day one. Keep the same run files, cells, rain allocation, arrival
rules, hourly soil clock and erosion equations. Divide both the active
60 s hydraulic ceiling and the CFL limit by 1, 2 and 4. Continue to land
on arrivals and forcing boundaries. Record actual step counts and durations.

Use the [W06 audit](../20261221_conservative_water_state/methods.md) on
each day, consecutive weeks including partial weeks, the 12 frozen
A05 windows (day before through six days after) and full histories.
Require event closure within 10⁻⁷ for water, five classes and total.
Check current-step products against the saved 2 m reference.

Compare adjacent refinements on outlet hourly flow, peak and timing,
entry, storage, recession and daily sediment delivery. Retain signed and
absolute changes and inspect growing differences, spikes, onset changes
and drift in context. No numerical yield tolerance inferred from calibration.
Use [existing criteria](../../requirements/distributed-hydrology-performance.md).
No solver changes, optimization, archive sweep or held histories.

## Outcome

**Complete · Retain the original step for development.** The initial
protocol miscounted the frozen focus list as eleven. The unchanged
[A05 list](../20261221_hydrology_architecture/audit.py) contains 12 dates.
All 12 were used for all three settings. No dates were added to the screen.

[Decision](decision.md) · [Methods and checks](methods.md).
A second reduction reproduced all eleven result tables byte for byte.
Next verify pass delivery and routing through connected channels, including
timing near day boundaries. Keep the archive, H2637, P181 and A06 held.
