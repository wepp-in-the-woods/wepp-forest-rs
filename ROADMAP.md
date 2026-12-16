# Campaign roadmap

## Midnight rollover

**Branch** `midnight-rollover` · [Work package](docs/work-packages/20261216_midnight_rollover/package.md) · [Requirements](docs/requirements/midnight-rollover.md)

**Goal** — Keep storms, runoff and sediment continuous across midnight. Closing a report must leave the next interval unchanged.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| First | [MR-19](docs/requirements/midnight-rollover.md#persistent-event-state) — Give each OFE explicit ownership of persistent state, then add timed event state. | Existing decks retain their results. Reporting preserves 3.6 mm for delivery once after midnight. |
| In parallel | [MR-05–06](docs/requirements/midnight-rollover.md#first-corrections) — Isolate pass admission from reporting thresholds. | The reader accounts for both halves of a split pulse, including sediment and lateral water. |
| After the ownership checks | Extend timing through rain, snow, irrigation, infiltration, runon and erosion. | [MR-01–04 and MR-07–14](docs/requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) close through the receiving reach. |
| Before merge | Replay full histories and protect [MR-15–18](docs/requirements/midnight-rollover.md#protect-existing-corrections). | Document residuals and compatibility decisions, reconcile the 1.0.0 baseline and restore the blank board. |

**Stop here** — Merge the verified campaign into `main`. Qualify **1.1.0** afterward under the [release checklist](docs/release-checklist.md). Versioning and publication belong to that separate release.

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
