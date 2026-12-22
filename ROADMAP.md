# Campaign roadmap

## Distributed hydrology · Mesh selection held

**Branch** `feature/distributed-hillslope-hydrology` · [Spatial decision](docs/work-packages/20261221_spatial_convergence/decision.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Research | [Check integrated exposure against the analytical dry front](docs/work-packages/20261221_boundary_experiment/decision.md#next-decision) and obtain independent toe-return timing. | Local shear and integrated transport decisions have physical support. |
| 2A.4 | Use corrected fixed 32 for same-grid performance engineering. Keep both experimental meshes diagnostic. | Preserve consumer bytes, source identity and 10⁻⁷ budgets. Recheck 2× native target and 4× limit. |
| Held | A06 requires separate authorization and a frozen candidate. | Physical, product and cost gates support final verification. |

**Stop here** — Reserve full H2637 and P181 for A06. Keep solver comparisons and production defaults separate.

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
