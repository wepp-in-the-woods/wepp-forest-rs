# Campaign roadmap

## Hillslope peak flow and sediment

**Branch** `revised-peakflow` · [Five-minute investigation and diagnostic](docs/work-packages/20261217_five_minute/package.md)

**Goal** — Determine which parts of storm timing improve peak discharge and sediment predictions while retaining hourly production settings.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [Observe timed departures on both clocks](docs/work-packages/20261217_peakflow_suite/package.md#next-work). | Five-minute observations preserve hourly outlet water, sediment accounting and daily state. |
| In parallel | Check generated and routed peaks against measured short-interval storms. | Rain timing, outlet discharge and event sediment are available on the same sites. |
| After timing checks | Compare selective refinement with integrated delivery on held-out storms. | Direct runoff and mixed events have separate accuracy and cost estimates. |

**Stop here** — Keep experiments in scratch. Production adoption needs independent observations.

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
