# Campaign roadmap

## Sediment delivery in forest watersheds

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261228_sediment/package.md) · [Blackwood events](docs/work-packages/20261228_sediment/blackwood.html)

**Goal** — Determine why Blackwood exports so little sediment with the current hydrology. Preserve [D7 settings and conclusions](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) and the [performance budget](docs/work-packages/20261227_subsurface_hydrology/controls.md#d6-performance-requirement).

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [Trace fresh detachment and pickup](docs/work-packages/20261228_sediment/spatial/README.md#decision) at 759 and 739 for the control and [K2power4](docs/work-packages/20261228_sediment/calibration/README.md) on identical water and incoming sediment in windows 22, 23 and 26. | Identify how much mass enters, accumulates and passes through the network by source and class. |
| For review | [Isolate groundwater return location](docs/requirements/groundwater.md) with the [archived controls](docs/work-packages/20261228_sediment/groundwater/README.md) before designing new inputs. | Separate the effect of admitting water from the change in channel intake at zero baseflow. |
| Before groundwater implementation | Freeze [HBP 3.0](docs/requirements/hbp-recharge.md) fixtures and pin the [watershed benchmarks](docs/requirements/groundwater.md#watershed-runtime-budget). | Agree on producer and consumer contracts and record the pre-change control for the 5% per-deck wall-time ceiling. |
| In parallel | Check the October 1982 peak and look for independent evidence on reach 821 gradient and channel sediment supply. | Separate discharge and observation limits from sediment process uncertainty. |
| After attribution | Review evidence with the operator before further fitting or changing physics. | Identify a testable cause and an independent check. |

D8 remains waived. Defer new hydrology processes, Cedar storm attribution, further hydrology fitting, fire effects and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). Reopen [U6–U8](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) only for a specific timing question.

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
