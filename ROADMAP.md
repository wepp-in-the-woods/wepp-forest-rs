# Campaign roadmap

## Midnight rollover

**Branch** `midnight-rollover` · [Work package](docs/work-packages/20261216_midnight_rollover/package.md) · [Requirements](docs/requirements/midnight-rollover.md)

**Goal** — Keep storms, runoff and sediment continuous across midnight. Closing a report must leave the next interval unchanged.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [MR-08 and MR-19](docs/work-packages/20261216_mr19_event_state/package.md) — Trace mobile recession and runon from the [last wet minute](docs/work-packages/20261216_mr07_ponding/package.md#recession-limit) through a dry date. | Close interval water balances at both OFEs and verify arrival times. |
| In parallel | [MR-05–06](docs/requirements/midnight-rollover.md#first-corrections) — Isolate pass admission from reporting thresholds. | The reader accounts for both halves of a split pulse, including sediment and lateral water. |
| In parallel | [MR-02–04](docs/requirements/midnight-rollover.md#first-corrections) — Carry winter and irrigation inputs to the receiving hour. | Temperature reversal and dry-day furrow tests conserve water. |
| After surface routing | [MR-09–14](docs/requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) — Follow sediment to the outlet. | Explain the [early sediment and water residual](docs/work-packages/20261216_mr19_event_state/package.md#routed-replay-and-limits) and close interval budgets. |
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
