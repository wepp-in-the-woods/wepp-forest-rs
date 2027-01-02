# Campaign roadmap

## Synthetic hillslope hydrology and erosion

**Branch** `feature/distributed-hillslope-hydrology` · [Illustrative study](docs/work-packages/20270101_synthetic_hillslopes/package.md) · [Blackwood dependencies](docs/work-packages/20261231_wbt_variable_width_mofe/package.md)

**Goal** — Show how hillslope width, soil storage and land cover change runoff and sediment delivery in four accessible HTML reports.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [I4 · Simplify a mapped hillslope](docs/work-packages/20270101_synthetic_hillslopes/package.md). Start with the convex narrowing hillside and compare the two rectangles. | Track what each change does to runoff, sediment delivery and the effect of keeping forest below the burn. |
| Parallel | Prepare the [I4 narrative](docs/work-packages/20270101_synthetic_hillslopes/story.md) and tables. | Fresh readers check the draft before chart construction and the rendered report before completion. |
| After I4 | Close the synthetic study. | Review [soil exchange sensitivity](docs/work-packages/20270101_synthetic_hillslopes/i3/README.md#check-sensitivity-to-soil-exchange-timing) before deciding on additional storm histories. |
| Independent | Trace the 2012 sediment class allocation on 549 in the [Blackwood study](docs/work-packages/20261231_wbt_variable_width_mofe/package.md). | Reproduce the failing transfer and check the supplying classes before qualification. |
| Waiting | Blackwood full histories and report → 4d synthesis | Operator review before resuming watershed experiments and again before synthesis. |

**Stop here** — Keep H2–H6, watershed runs and 4d on hold for operator review. G2 remains experimental.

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
