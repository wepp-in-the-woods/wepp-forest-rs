# R10 · Forest release handoff

30 December 2026 · [Qualification](README.md) · [Machine-readable inventory](results.json) · [Campaign](../package.md#phase-3--deploy-to-forest-and-verify)

**Historical R10 handoff.** [R11](../r11/README.md) supersedes this inventory on the private Forest instance and verified withdrawal to this set. Hold deployment to shared services. The operator approved the isolated development installation on 30 December. This is an inventory and recovery plan for review. The recorded Forest build is a candidate and the CLIGEN debug build is a fixture. The qualified set has no production release authority.

## What travels together

| Owner | Tested input | Before staging |
| --- | --- | --- |
| WEPPpy | feat/r10-disturbed-oss, contract 3964fe399 and [implementation](README.md#reproduce-the-checks) | Carry the matching UI bundle, controllers, configuration, mapping, project reader and paired worker. Preserve registration of ordinary routes. |
| wepppyo3 and soil-data-access | Forest soils 5cc9973 packaged at [105c6e0](https://github.com/wepp-in-the-woods/wepppyo3/commit/105c6e04b35f3c07f59917f5ddc6e76a650de79d) and October 2026 [national catalog](../../20261229_rock_soil_builder/rs4/README.md) | Verify native ABI, catalog digest, map-unit projection, component evidence and disturbed lookup. Keep unsupported units visible. |
| CLIGEN-RS | b63800b, two observed profiles, 2015 station data | Supply a release executable with matching sidecar capabilities. Check actual coverage, units, day boundaries, sampling and donor provenance for each provider. |
| Forest-RS | 0d130a8b, hill and watershed role metadata | Verify both roles, YAML soil v2, climate v2 and v3, HBP 3.0 interval recharge, watershed v3 and the interchange reader. |
| Operator | [Fixtures](../r9/fixtures.sha256), [cached air](../r9/full_air.json) and [project outputs](results.json) | Store the reviewed artifacts and previous deployment identities separately. Repeat qualification whenever pins change. Never relabel a fixture as a release. |

The inventory records the recipe digest, executable and role metadata digests, native extension, reader, mapping and catalog. The paths refer to the private test mounts. Keep these candidates confined to isolated development. Use the existing target deployment and recovery procedures after the operator identifies the Forest host and owner.

## Open acceptance checks

1. [RS5 regional verification](../../20261229_rock_soil_builder/rs5/README.md) exercised the continental policy in an isolated adapter. The installed R10 inventory above retains the original holds. Wire the continental resolver, raw source receipts and effective soil staging into the paired job together. Refresh candidate pins and recipe identity, repeat all controls without a test adapter and retain the previous inventory for withdrawal.
2. Review the [R8 fully exposed sediment results](../r8/README.md#why-the-fully-exposed-cases-differ) separately from the fractional cases. Keep canopy independent of mapped rock. Agree on the sediment and Blackwood protection criteria before measuring adoption. Runon partition remains deferred.
3. Retain both raster and plane area in the review record. Blackwood 549 changes from 64.56% to 20.70% modeled exposure under the archived geometry. The [California study](../../20261229_rock_soil_builder/rs5/regional.html) found opposing delivery responses. It cannot validate a basin sediment correction. Performance is accepted and independent basins remain follow-on work.
4. Verify signed-in owner and nonowner behavior, retention of attempts, ordinary Builder, worker and Browse authorization and fork IDs. Use the approved normal application integration. The isolated three-route qualification object does not constitute a deployed service.
5. At R11 compare the actual mounted and packaged hashes on web and worker hosts. Record previous releases, approved replacements, effective role metadata, fixture checks and a rollback owner. Smoke-test an existing ordinary project and both new choices before expanding the trial.

## Withdrawal and recovery

Withhold the candidate inventory and stop admitting new paired jobs if any required capability, digest or published result disagrees. Preserve running work, source snapshots, attempts, original config and manifest, NoDb files and the completed generation with its pointer. Keep old inputs and outputs accessible under the original authorization policy. Use the target owner's prior verified artifact set for rollback. Recheck ordinary projects, old report access and refusal of unqualified submissions. Re-admit a restored copy against its own pinned inventory before any paired rerun. Never redirect it through legacy execution.

Local evidence covers withdrawal of the descriptor, rejected reruns, distinct-ID fork and ZIP restore. A live rollback, deployed binary replacement and operational authorization tests remain pending.
