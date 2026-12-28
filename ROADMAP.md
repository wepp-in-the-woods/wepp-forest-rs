# Campaign roadmap

## Surface and soil coupling for forest hillslopes

**Branch** `feature/distributed-hillslope-hydrology` · [D6 work package](docs/work-packages/20261227_subsurface_hydrology/package.md) · [U1–U8 sequence](docs/work-packages/20261227_subsurface_hydrology/coupling.md#execution-sequence) · [Fixed controls](docs/work-packages/20261227_subsurface_hydrology/controls.md)

**Goal** — Establish one causal exchange between distributed surface routing and integrated soil drainage. Preserve historical standard for paired replay.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · U5 review | Review the [two reference comparisons and long-profile pilot](docs/work-packages/20261227_subsurface_hydrology/u5/README.md). | Decide whether to test exchange spacing on the seven controls with the fixed forcing window. Review long-profile costs before wider runs. |
| U6 after review | Compare hourly, 30, 15 and 7.5 minute exchanges with drainage fixed at 450 s. Include hourly feedback controls with identical surface cuts. | Separate surface step changes from the effect of earlier feedback on runoff, return time, storage and cost. |
| U7 after interval selection | Test hourly frost against day-prepared frost. | Reconcile heat and water. Recheck exchange spacing if thermal feedback changes the decision. |
| Before expanding coverage | Profile memory and CPU by day and consumer on Blackwood 581. | Establish a feasible budget and document any unsupported cases before running the remaining panel. |
| After qualification · U8 | Review D6 coverage, historical replay and consumer compatibility. | Decide whether to migrate, revise or retain the experiment. |

**Stop here** — Review U5 before starting U6. Preserve defaults, Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. Hold adoption, fitting, fire effects, sediment qualification and [S14–S16](docs/work-packages/20261223_blackwood_snow/package.md). D7 and D8 remain waived.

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
