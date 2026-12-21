# Campaign roadmap

## Stage 1 — Conservative distributed hillslope hydrology

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261221_distributed_hydrology/package.md) · [Specification](docs/requirements/distributed-hydrology.md)

**Goal** — Route hourly water through each OFE with existing Forest friction and local infiltration. Qualify the upwind reference before comparing higher-order solvers.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Complete the [qualification histories](docs/work-packages/20261221_distributed_hydrology/qualification.md). | Every date, failed check, unsupported control and endpoint inventory is accounted for. |
| After verification | Record the Stage 2 readiness decision. | The measured reference and limits are reproducible. |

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
