# Campaign roadmap

## Distributed hydrology · Functional model first

**Branch** `feature/distributed-hillslope-hydrology` · [Working model](docs/work-packages/20261222_functional_hydrology/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · 2A.4 | Profile the [corrected 2 m model](docs/work-packages/20261222_controls/package.md#next-action) on 485 and 1143 and measure serial costs against native Forest. | Identify the dominant costs and record paired timings for the development and challenge decks separately. |
| Field | Obtain synchronized direct and toe discharge with saturation and drain state. | The measured duration distinguishes competing onset predictions. |
| After profiling | Optimize the measured bottlenecks at the same resolution. | Preserve consumer bytes and budgets, reach 2× native median and 4× per deck. |
| Held | Reserve A06, the archive, H2637 and P181 for separate authorization. | A frozen candidate passes the bounded gates. |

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
