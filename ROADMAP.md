# Campaign roadmap

## Midnight rollover

**Branch** `midnight-rollover` · [Work package](docs/work-packages/20261216_midnight_rollover/package.md) · [Requirements](docs/requirements/midnight-rollover.md)

**Goal** — Keep storms, runoff and sediment continuous across midnight. Closing a report must leave the next interval unchanged.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [MR-03 under MR-19](docs/work-packages/20261216_mr03_mr04_irrigation/package.md) — Carry furrow water and sediment onto a dry date. | A 6 mm tail arriving at 23:30 delivers 3 mm per date. Water and five classes balance through recovery. |
| In parallel | [MR-05–06](docs/requirements/midnight-rollover.md#first-corrections) — Isolate pass admission from reporting thresholds. | The reader accounts for both halves of a split pulse, including sediment and lateral water. |
| In parallel | [MR-02](docs/requirements/midnight-rollover.md#first-corrections) and [MR-04](docs/work-packages/20261216_mr03_mr04_irrigation/package.md#mr-04--supply-still-pending) — Resolve winter phase and irrigation schedules. | Temperature reversal conserves precipitation and every requested irrigation depth is accounted for. |
| In parallel | [MR-10–14](docs/requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) — Follow sediment to the outlet. | Explain the [early sediment and water residual](docs/work-packages/20261216_mr09_sediment/package.md#grand-lake) and close interval budgets. |
| Before merge | Replay full histories and protect [MR-15–18](docs/requirements/midnight-rollover.md#protect-existing-corrections). | Document residuals and compatibility decisions, integrate the final 1.0.0 baseline and restore the blank board. |

**Stop here** — After the verified campaign merges into `main`, qualify **1.1.0** under the [release checklist](docs/release-checklist.md). Versioning and publication belong to that separate release.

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
