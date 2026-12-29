# Recharge projects

**Source candidate awaiting review after [GW8 qualification](../work-packages/20261228_groundwater/gw8/README.md).** Use these schemas for a new distributed hourly recharge project. The [v1 guide](v1/README.md) remains the reference for earlier projects. Released executables retain their advertised contracts.

## What changes

Each hill reports daily restrictive-layer drainage from all OFEs, including the terminal OFE. The terminal lateral flux goes straight to the channel. A shallow store at the receiving reach takes recharge from the hills and infiltrated channel water. During the following day, the local share of ordinary drainage and any queued overflow enter the stream over 144 routing intervals. Both contribute to channel hydraulics and sediment transport. The remaining share goes permanently to the deep aquifer. Gauge discharge equals routed discharge.

## Start a new generation

1. Check the binary pair, sidecars and native reader against the [HBP 3.0 profile](../requirements/hbp-recharge.md). The old scalar HBP fields still identify the 2.x contract. Check the profile arrays and matching `recharge_schemas`.
2. Start from [hourly hill controls](v1/hillslope.md). Set `schema = "wepp-forest-hillslope-runfile-v2"` and set `pass = "H1.hbp"` under `[outputs]` with the actual hill ID. Omit `pass_layout` for the default `interval_recharge`. Omit `gwcoeff`. Use distributed hydrology, rainfed inputs and no pollutants, water quality or TotalWatSed3. Retain v1 for other applications.
3. Generate all passes with `hillslopes` into an empty directory. One generation must have every ID, the same physical calendar and the same profile. WEPPpy verifies the native projections, binds all passes and their inputs to `H.recharge.json` and stages the set together. A bare pass lacks this receipt. Never relabel an old withdrawal or try to infer recharge from it.
4. Use the [watershed control](v1/watershed.md) with `schema = "wepp-forest-watershed-runfile-v3"`, Parquet output and matching pass paths. Omit `gwcoeff`, `pass_layout`, `routing.sediment_mode` and the retired `inputs.aquifer` table. Point `inputs.channel` at the following TOML file. Resolve the hydraulics path relative to that file.

```toml
schema = "wepp-forest-channel-groundwater-v2"
hydraulics = "pw0.chn"
```

5. Use an inactive restriction footer (`0 0 0`) on the generated 7778 channel soil. Preserve the hillslope restrictions. Only replace a known generated footer. Check a supplied bed against the supported channel contract before migration. Run `watershed DECK OUTPUT_DIR` in a separate generation.

## Storage defaults and overrides

The trial default allocates 100 mm of drainable storage over the total hill area. Reserve 0.6 m over each channel footprint (length times width), then distribute the remainder by the area of hills draining **directly** to that reach. Confluences without hills retain the footprint allowance. Initial storage is empty, turnover is 30 days and local return is 100%. This is an effective capacity model based on the [Blackwood water study](../work-packages/20261228_sediment/fit/README.md). Transfer to other watersheds remains under review.

To replace the defaults, append one complete row per reach to the channel TOML. A full table is required if the footprint allowance alone exceeds the basin capacity. Depth here refers to the channel footprint. The following row illustrates an explicit override.

```toml
[[reaches]]
reach_id = 1
drainable_depth_m = 0.6
shallow_turnover_days = 30.0
initial_shallow_fraction = 0.0
local_return_fraction = 1.0
```

## Reading passes on network storage

The 3.0 watershed reader validates every pass and keeps its first year decoded. By default it reopens each hill file once for every later year. Raising `--pass-memory-mib` alone raises the admission limit for a large decoded year. It leaves that read schedule unchanged.

For NFS or other storage with expensive file opens, add `--pass-read-ahead` once after the paths. Both commands accept the flag before or after `--threads N` and `--pass-memory-mib N`.

```sh
wepp-forest-rs watershed runs/pw0.run.toml output --pass-read-ahead --pass-memory-mib 4096 --threads 8
wepp-forest-rs watershed-resume runs/pw0.run.toml output/interchange/1981-01-01.groundwater.restart.json resumed --pass-read-ahead
```

The second example assumes a 1980 start and an annual checkpoint with the paired channel file. The same executable can restart across different buffer settings. Keep the binary that produced the checkpoint. A change of executable changes its identity.

The flag retains consecutive compressed years in memory and decodes one year at a time. The nominal budget defaults to 1,024 MiB with a minimum of 512 MiB. Leave extra room for validation, worker scratch space, routing and reports. A history that fits needs one open per hill. A longer history needs another open per hill at each refill. Large local runs may prefer the lower memory footprint of the default. See the [buffer contract](../requirements/hbp-read-ahead.md) and [measurements](../work-packages/20261228_groundwater/read_ahead/README.md).

This is a standalone operational flag. It has no run-file setting, environment variable, effect on HBP bytes or role in choosing a groundwater model. Existing launchers can continue omitting it. Older executables may reject the new spelling. HBP 2.x already batches years automatically.

## Reports, restart and rollback

Read `H<ID>.recharge.parquet` for bottom drainage, `reach_groundwater.parquet` for the reach ledger and `gauge_groundwater.parquet` and `gauge_interval.parquet` for discharge, sediment and concentration. All water amounts are m³. Deep storage is cumulative loss since initialization. Counting both deep seepage and its storage increment in a basin budget would double count the water. See [field definitions](../work-packages/20261228_groundwater/gw7a/interfaces.json).

Use `watershed-resume DECK CHECKPOINT OUTPUT_DIR` with the matching channel replay file alongside the checkpoint. This replays the prefix from initialization and verifies state before continuing. Watershed v2, channel v1, old gauge and interval tables, and old restart keys cannot be reused. Changes confined to watershed inputs may reuse a verified 3.0 hill generation. To roll back, verify and reselect the original v1 controls, binary pair, reports and 2.x passes together.
