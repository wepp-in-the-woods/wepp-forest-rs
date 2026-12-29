# Campaign roadmap

## Groundwater return and channel sediment

**Branch** `feature/distributed-hillslope-hydrology` · [Implementation plan](docs/work-packages/20261228_groundwater/package.md) · [Sediment study](docs/work-packages/20261228_sediment/package.md)

**Goal** — Test whether placing groundwater where it resurfaces improves channel sediment delivery while preserving observed flow, transferable parameters and practical runtime.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · [GW8](docs/work-packages/20261228_groundwater/gw8/README.md) | Verify the [new-project default](docs/run-files/recharge.md) on Blackwood and Cedar. Check all non-groundwater payloads and compare the same water and R3 histories. | Report timing, recycling, lower-boundary effects and independent event distributions. |
| After hill generation and verification | Time both watershed paths and verify rollback with the integrated pair. | [Runtime](docs/requirements/groundwater.md#watershed-runtime-budget) target +2%, ceiling +5% per path and deck. Stop on failure. |
| Before adopting fitted parameters | Review [valley transmission and event distributions](docs/work-packages/20261228_groundwater/valley/README.md). Check sediment loads at comparable flows and constrain spring locations independently. | Explain frequency, magnitude, duration and seasonal load. Use date matches for diagnosis. Keep the original R3 settings for qualification. |
| When additional Tahoe records are available | Test [multiyear channel storage and flushing](docs/work-packages/20261228_sediment/tahoe/README.md) across basins. | Compare monitoring coverage, event distributions and sediment supply at comparable flows before proposing process changes. |

**Stop here** — Review qualification before merging or publishing. Keep the [D7 deferrals](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff), additional calibration and deployment separate.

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
