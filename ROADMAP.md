# Campaign roadmap

## Stage 2A — Distributed hydrology architecture

**Branch** `feature/distributed-hillslope-hydrology` · [Work package](docs/work-packages/20261221_hydrology_architecture/package.md) · [Requirements](docs/requirements/distributed-hydrology-performance.md)

**Goal** — Target 2× native Forest runtime with a 4× limit. Check water and sediment conservation to 10⁻⁷ relative per event.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | A01 time native Forest, unselected Rust and fixed-grid upwind on the [development cases](docs/work-packages/20261221_hydrology_architecture/cases.csv). | Workloads, scoring and event windows are reproducible. |
| In parallel | A02 profile costs and trace shared mesh dependencies. | Time, memory and active work are attributed to components. |
| After baseline | A03 test physical cell spacing, then A04 address measured bottlenecks. | Independent budgets, prediction effects and paired costs support an architecture decision. |

**Stop here** — Reserve H2637 and P181 for final verification of a frozen candidate. Leave solver benchmarking and production defaults for separate decisions.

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
