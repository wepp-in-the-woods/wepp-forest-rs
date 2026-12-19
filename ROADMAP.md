# Campaign roadmap

## Long hillslope batches

**Branch** `perf/hillslope-batch` · [Work package](docs/work-packages/20261218_hillslope_batch_performance/package.md)

**Goal** — Sustain parallel simulation and preserve ordered output through 1,000 years.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Review the [resource bounds](docs/work-packages/20261218_hillslope_batch_performance/package.md#resource-bounds) against the target worker's memory and NFS allocation. | The operator can budget simultaneous jobs and their staged files. |
| Before merge | Move any follow-up into the package and remove this board. | Only the rules and template remain on main. |

**Stop here** — Local verification only.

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
