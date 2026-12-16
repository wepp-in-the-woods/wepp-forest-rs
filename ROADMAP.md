# Campaign roadmap

## Midnight rollover

**Branch** `midnight-rollover` · [Work package](docs/work-packages/20261216_midnight_rollover/package.md) · [Requirements](docs/requirements/midnight-rollover.md)

**Goal** — Keep storms, runoff and sediment continuous across midnight. Closing a report must leave the next interval unchanged.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | [MR-13](docs/work-packages/20261216_mr13_operations/package.md) — Align dissolved loads with arrivals and verify operations and thaw. | Each operation applies once. Water, residue, nutrients and pesticide stocks reconcile. |
| Next | [MR-14](docs/requirements/midnight-rollover.md#follow-the-same-event-through-the-calculation) — Follow the same peak, detachment and recession through every report. | Daily, event and year-end reports account for the dated fluxes and all final stocks. |
| Before merge | [Update wepppyo3 for HBP 2.2](docs/work-packages/20261216_midnight_rollover/package.md#wepppyo3-before-campaign-closure). | The Python reader imports regenerated passes, matches Rust and retains older layout support. |
| Before merge | Replay full histories and protect [MR-15–18](docs/requirements/midnight-rollover.md#protect-existing-corrections). | Review [furrow yields](docs/backlog/20261216-furrow-sediment-validation.md), document residuals and compatibility decisions, integrate the final 1.0.0 baseline and restore the blank board. |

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
