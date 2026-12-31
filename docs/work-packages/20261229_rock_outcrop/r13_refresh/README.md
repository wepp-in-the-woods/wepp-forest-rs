# Private WEPPpy integration after Blackwood

31 December 2026 · [Campaign](../package.md) · [R13 corrections](../r13/corrections/README.md) · [R12 rollback pair](../r12_refresh/methods.md) · [Inventory](inventory.json)

The isolated Disturbed OSS application on Forest now uses Forest-RS `39382397` for hillslopes and watersheds and CLIGEN-RS `98ef98d6` for both observed profiles. The binaries and sidecars live in the private image. The image inventory and the mounted WEPPpy inventory must match. This retains the native reader, soil builder, catalog, mapping, HBP 3.0 and existing calibration. Public registration and production deployment remain outside this change.

[WEPPpy f8217a96c](https://github.com/rogerlew/wepppy/commit/f8217a96c2cd96b2cef01e662a8875282c873d46) records the mounted inventory on `feat/r10-disturbed-oss`. The engine, worker, web and Browse services matched the [preflight identity](runtime.json). The installed image is `sha256:3cd7c1729613469a18790ef66591e9746ef977dfc891d0982326bba29a2db224`. Builder published revision `71e614bb8bedbc917a3faef19b0a24b67bec8b444c84aa88c96b670d74025baf`. Use fresh projects for this revision.

## Focused acceptance

The [image check](check.sh) used one thread for the revised Blackwood 333 history from 1980 through 2025. The ten outputs match the corrected reference, including exactly zero frozen water in OFE 3 on 10 April 1997. The installed generator reproduced the R13 corrected text and Parquet files byte for byte on 549, 581 and 591 for both Daymet modes. The WEPPpy capability probe admitted daily v2 and hourly v3 for Daymet, gridMET and PRISM.

Two fresh Builder projects ran through the private queue using the same prepared 2019–2020 gridMET fixture as R12. The [reported results](results.json) reproduced the R12 climate hashes, HBP, recharge Parquet, gauge volume, sediment and maximum daily water residual exactly. The [comparison](compare.py) excludes the new generation ID and the recharge manifest hash, which contains the Forest binary fingerprint. Both changed as expected.

| Profile | Days | Gauge volume (m³) | Sediment (kg) |
|---|---:|---:|---:|
| Daily v2 | 731 | 29,313.197 | 0.007802 |
| Hourly v3 | 731 | 28,484.971 | 0 |

The ordinary project retained its ordinary config. The smoke test verified repeat creation, rejected nonowner submissions and checked receipt access for the owner (200) and another user (403). Verification was limited to the affected binaries, these projects and the installed identities. No broad WEPPpy suite or full watershed replay ran during this refresh.

## Installation and recovery

On Forest the previous root is `/workdir/scratch/r12-refresh.yNrAriwe` and the active root is `/workdir/scratch/r13-integrate.YLfIEnxY`. The isolated application persists the same database, network, private test identities, catalog and project store. The previous application and image remain paired for recovery. [Image preparation](stage.py) verifies the R12 inventory and exact release executable hashes. The following commands describe the recorded switch. Use a fresh scratch root, new project keys and an unused tag for a new rehearsal.

```bash
set -euo pipefail
k=$PWD/docs/work-packages/20261229_rock_outcrop/r13_refresh
py=$PWD/.venv/bin/python
old=/workdir/scratch/r12-refresh.yNrAriwe
export CATALOG=/workdir/scratch/r7.iZ3nR0xP/data
export X=/workdir/scratch/r13.QzeE0dVK Z=/workdir/scratch/r13fix.S27Y7fKD
export image=wepppy-disturbed-oss:r13-39382397-98ef98d6
work=$(mktemp -d /workdir/scratch/r13-integrate.XXXXXXXX)
cp -a "$old"/{candidate,ops,image,switch.sh,state,tmp,wc1} "$work/"
"$py" -B "$k/stage.py" "$work/image" target/release/wepp-forest-rs /workdir/cligen-rs-observed-hourly/target/release/cligen
cmp "$k/inventory.json" "$work/image/r11-runtime.json"
cd "$work"
sed -i "s|^image=.*|image=$image|" ops/runtime.sh
sed -i 's/refresh-/r13-/g' ops/smoke.py
docker build --network none --pull=false -t "$image" image
docker image inspect "$image" --format '{{.Id}}' >image.id
bash "$old/preflight.sh" "$old"
bash "$k/check.sh"
bash switch.sh "$PWD" active "$(cat image.id)" "$PWD/preflight.json" >active.log 2>&1
"$py" -B "$k/compare.py" "$old" "$work"
```

The private switch script checks the isolated network and empty queue, changes the four roles, verifies readiness and compares live identities. For recovery from the active root use `bash switch.sh "$old" rollback "$(cat "$old/restored-engine.image")" "$old/preflight.json"` with the same catalog. Keep project revisions separate. The R12 refresh exercised rollback. This update retained the prior pair without another switch back.
