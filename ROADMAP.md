# Campaign roadmap

## Stage 1 — Conservative distributed hillslope hydrology

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261221_distributed_hydrology/package.md) · [Specification](docs/requirements/distributed-hydrology.md)

**Goal** — Route hourly water through each OFE with existing Forest friction and local infiltration. Qualify the upwind reference before comparing higher-order solvers.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | DH-01 and DH-02 — Connect an ordinary two-OFE CLIGEN storm to the timed wave. | A dry receiver accounts for actual arrivals and the control remains reproducible. |
| In parallel | DH-03 and DH-05 — Check face transfers, independent stocks and numerical bounds. | Unequal widths, complete infiltration and midnight carry close. |
| After local checks | DH-04 — Couple hourly soil return and replay H2637 and P11. | Every surface and lateral transfer enters once. |
| After water closes | DH-06 — Verify erosion, constituent transport, passes and the broader [acceptance matrix](docs/work-packages/20261221_distributed_hydrology/package.md#acceptance-matrix). | The package records results, coverage and the Stage 2 decision. |

**Stop here** — Leave solver benchmarking and default adoption for separate decisions. The [candidate review](docs/work-packages/20261215_release_builds/package.md) remains separate.

## Board rules

- On `main`, keep the template and rules only. On a campaign branch, insert one live board above these rules. Small changes can use a work package alone.
- Keep the board to one screen. Show what can start now, what can run in parallel and what must wait. Name the dependency or decision that unblocks waiting work.
- Replace rows as priorities change. Remove finished work. Keep evidence and handoffs in [work packages](docs/work-packages/README.md), measurements in [replays](docs/replays/README.md) and deferred ideas in the [backlog](docs/backlog/TRACKER.md).
- Before merging to `main`, transfer any open actions to their packages and remove the live board. Preserve the template and rules.

## Template

```markdown
## Campaign name

**Branch** `branch-name` · [Work package](path/to/package.md)

**Goal** — One outcome the campaign must deliver.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Link the work to start. | State an observable result. |

**Stop here** — State the exit decision and what stays outside scope.
```
