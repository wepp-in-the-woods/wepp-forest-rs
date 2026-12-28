# Campaign roadmap

## Groundwater return and channel sediment

**Branch** `feature/distributed-hillslope-hydrology` · [Implementation plan](docs/work-packages/20261228_groundwater/package.md) · [Sediment study](docs/work-packages/20261228_sediment/package.md)

**Goal** — Test whether placing groundwater where it resurfaces improves channel sediment delivery while preserving observed flow, transferable parameters and practical runtime.

| When | Next action | Ready to move on when |
| --- | --- | --- |
| Now · [GW2](docs/work-packages/20261228_groundwater/package.md#gw2) after [GW1 review](docs/work-packages/20261228_groundwater/gw01/README.md) | Freeze HBP 3.0, reporting, restart and run-file contracts. | Independent fixtures distinguish accepted bottom drainage, terminal lateral export and legacy withdrawals. |
| [GW3–GW5](docs/work-packages/20261228_groundwater/package.md#gw3) | Qualify readers and finite stores in parallel. Check the writer after reader agreement. | Both decoders agree with hill debits including the terminal bottom cell. Legacy files remain compatible. |
| After GW4 and GW5 · [GW6–GW8](docs/work-packages/20261228_groundwater/package.md#gw6) | Resolve dry-runon intake at zero spring flow, connect the watershed, verify WEPPpy migration and rollback, then qualify full histories. | Review science, transfer and [wall time](docs/requirements/groundwater.md#watershed-runtime-budget) on both paths. Target +2%, ceiling +5% per deck. |

**Stop here** — Review before adoption, new fitting, deployment or default changes. [D7 decisions and deferrals](docs/work-packages/20261227_subsurface_hydrology/package.md#current-handoff) remain in effect.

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
