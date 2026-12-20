# Campaign roadmap

## Watershed HBP read-ahead

**Branch** `investigate/extensional-routing` · [Work package](docs/work-packages/20261219_hbp_read_ahead/package.md)

**Goal** — Route original passes under a nominal memory target without writing pass scratch.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Compare 512 and 1,024 MiB with cold NFS and constrained local storage. | Verify native output hashes and paired timings for both settings. |
| In parallel | Measure whole-process and container headroom on a representative openWEPP worker. | Record supported workload limits in the [qualification matrix](docs/work-packages/20261219_hbp_read_ahead/package.md#qualification-matrix). |

**Stop here** — Record performance at both budgets and supported workload limits. Leave release and deployment separate.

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
