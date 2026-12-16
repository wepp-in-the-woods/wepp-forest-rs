# Campaign roadmap

## WEPP-Forest 1.0.0 candidate review

**Branch** `build/1.0.0` · [Work package](docs/work-packages/20261215_release_builds/package.md)

**Goal** — Give the release owner enough evidence to decide whether to issue the scientific report for candidate 261215.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now | Reconcile the [change register](docs/release-notes/wepp_forest_rs_261215/change-register.csv) with the shipped source. | Each relevant change is accounted for and trials are distinguished from shipped behavior. |
| In parallel | Review the [Grand Lake water balance discrepancy](docs/work-packages/20261215_release_builds/package.md#cross-platform-results). | The report states the impact and reviewers record whether it limits release. |
| After both reviews | Check the revised report against the [release checklist](docs/release-checklist.md) and submit it for the owner's decision. | The [review record](docs/release-notes/wepp_forest_rs_261215/publication-review.md#signoff) records the decision and document revision. |

**Stop here** — Report approval, binary publication and deployment are separate decisions. Model changes belong in their own campaign.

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
