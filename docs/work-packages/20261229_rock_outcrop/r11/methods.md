# R11 verification and recovery

30 December 2026 · [Findings](README.md) · [Executable and catalog identities](inventory.json) · [Controls](controls.json)

The private instance on the Forest development host used Linux x86-64, Python 3.12, Redis and PostgreSQL 16. The operator authorized the work and controls rollback. All role containers use the same read-only application snapshot, packaged native libraries and catalog mount. The private network namespace has no external interfaces. Only disposable accounts and project directories belong here. Keep the prepared projects, credentials and database outside Git.

## Recorded runs

| Evidence | Result |
| --- | --- |
| Native | 13 Rust tests, five packaged Python tests. The rebuilt extension matched the exact RS5 SHA-256. |
| Source | [Batch check](replay/sources.py) matched all nine tables per unit and the derived 49 records, first as one batch and again as reversed individual responses. Missing and duplicated responses failed. An explicit unmapped area retained the proxy. |
| Paired integration | Five tests passed in 382.75 s with six warnings. Receipt `31ea76f461284b2d83d8d08c6f95d1d3`. Both reconstruction modes covered copies, archive restore, stale input and refusal to replace the last valid generation on a bad response. |
| Domain | 376 passed, two private fixture skips and four warnings in 41.08 s. Receipt `c14860fb2fff4384ac93a005be4d4f0f`. The separate mounted suite exercised the skipped paths. |
| Broad | 14,939 passed, 578 skipped, 1,154 deselected and 31,415 warnings in 2,367.84 s. Receipt `132e010ea6874ccd941275054eea8d27` verified the source and runtime. This clean run supersedes a run interrupted after a test edit. |
| R10 rollback | Image `sha256:6faaf153dab24e8b360451ab049f33c37a3bf2aad883a8f209d2e85b03d0f421` and application `9e9c341e161bd24da0471112afbe6f7c7bfa4604`. The ordinary RQ Engine omits candidate registration. |
| Restored R11 | Image `sha256:06f4391285acdbac84d909192565eb2d3b59d557a55b62c928b3863e81c62fb4`. Controller SHA-256 `dd82be722aeee31117af425a22a5a2e504561aa70085040dd7708c641e36658b` matched the tested checkout. |
| Recovery | Two withdrawal and restoration cycles. The final detached services repeated the nine comparisons and both queued reports. Preceding generations remained intact. |

The first batch integration test found the wrong association for texture modifiers. The actual parent is the texture record, linked by `chtkey`. The initial 70% check also found a one-step floating-point difference on the larger footprint. Its test now allows one unit in the last place. Both corrections preceded the final matrix. Cold startup on the private host can exceed an HTTP request timeout. Wait for health and worker registration before submitting. Inspection of the clean snapshot found that the generated controller was absent. Both saved source sets now have the verified controller. A local form login encountered CAPTCHA. We used application-issued short-lived user tokens for authenticated HTTP checks. No existing user account or site authorization setting changed.

## Runtime and inputs

The recorded private root is `/workdir/scratch/r11.a33d709e`. Treat this as disposable development infrastructure. PostgreSQL and Redis use ephemeral storage. Save the projects and independent receipts before removing those two containers. The [private login certificate](replay/start.sh) is short lived. The instance has no public URL. The ordinary Forest stack has different pins.

Use a fresh, operator-owned scratch directory for reproduction. Do not start a second instance with the same names. The scripts target only the private qualification namespace. Obtain the prepared [R9 weather inputs](../r9/README.md#reproduce-the-checks), [R10 paired mounts](../r10/README.md#reproduce-the-checks), [R7 survey catalog](../r7/README.md) and [RS5 subset](../../20261229_rock_soil_builder/rs5/methods.md). Keep all archived projects read-only.

Build the candidate using the [R10 local image procedure](https://github.com/rogerlew/wepppy/blob/9e9c341e1/docs/work-packages/20261226_forest_rs_soils/artifacts/r10.md) with the [R11 image recipe](replay/Dockerfile). Extract the pinned wepppyo3 `release/linux/py312` directory to `py312`. Keep the verified Forest executables and both sidecars in `r9`. Use `cargo build --release --locked --offline --bin cligen` at the generator commit in the inventory and stage that executable at `r9/cligen`. The raw output of `cligen capabilities --json` must match the R10 capability digest. Use the [candidate sidecar](cligen.json), matching `soil-data-access` binary and `inventory.json` copied as `r11-runtime.json`. Never attest a rebuilt executable against another binary's sidecar. Use local tags `wepppy-disturbed-oss:r11-7f48029` and `wepppy-disturbed-oss:r10-105c6e0`. Image IDs above describe this host. Verify actual payloads on every service.

The private `candidate` and `r10-src` directories contain materialized source at the [two application revisions](README.md#what-changed). Run the controller builder in each checkout and include its ignored output under `wepppy/weppcloud/static/js/controllers-gl.js`. The controller sources and templates agree between these revisions. Do not substitute the deployment checkout. Use the isolated WEPPpy test runner with its verified dependencies and temporary Redis, as for R10. Supply the new py312 package, R11 image, private writable receipt and tmp directories. Keep the survey, weather and example mounts. There is no test adapter mount.

```bash
wctl run-pytest --profile python -- tests/microservices/test_disturbed_oss.py tests/nodb/test_forest_inputs.py -xqs
wctl run-pytest --profile python -- tests/soils/test_forest*.py tests/microservices/test_rq_engine_builder_routes.py tests/microservices/test_disturbed_oss.py tests/nodb/test_forest_inputs.py tests/weppcloud/routes/test_pure_controls_render.py -q --maxfail=1
wctl run-pytest tests --maxfail=1
```

The first command requires the private mounts. Check collection and skips. Run the other two with ordinary isolated test mounts and the updated native package. The deployment check below requires the completed fixtures and exercises actual ownership, database and queue operations independently of pytest.

## Private service rehearsal

Start at the Forest-RS repository root. Set `work` to the fresh scratch directory, `jobs` to the completed mounted pytest temporary root containing `test_recipe0` and `test_qualification0`, and `out` to its writable receipt directory. Set `CATALOG` to the October projection directory containing `manifest.json` and `SURVEY` to the R9 survey response directory. For the source audit mount the RS5 scratch root read-only as `/rs5` and run [sources.py](replay/sources.py) in the R11 image with the same application, catalog and survey paths.

```bash
set -eu
k=$PWD/docs/work-packages/20261229_rock_outcrop
py=$PWD/.venv/bin/python
export CATALOG SURVEY
mkdir -p "$work/ops" "$work/tmp/wt-paired"
cp "$k/r11/replay/"*.{sh,py} "$work/ops/"
cp -a "$jobs/test_recipe0" "$work/tmp/wt-paired/"
"$py" -B "$k/r9/audit.py" "$jobs/test_qualification0" "$out/results.json" > "$work/audit.json"
cmp "$work/audit.json" "$k/r9/results.json"
diff <(jq -S . "$out/multi.json") <(jq -S . "$k/r9/multi.json")
bash "$work/ops/start.sh"
bash "$work/ops/activate.sh" candidate
bash "$work/ops/drain.sh"
bash "$work/ops/activate.sh" previous
bash "$work/ops/drain.sh"
bash "$work/ops/activate.sh" candidate
source "$work/ops/runtime.sh"
run_r11 /ops/continental.py
"$py" -B "$k/r11/check.py" "$out" "$jobs/test_recipe0" "$k/r11/inventory.json" "$work" > "$work/verified.json"
cmp "$work/verified.json" "$k/r11/controls.json"
```

The [identity check](replay/identity.py) compares each role to both copies of the package and the actual imported extension. [Activation](replay/activate.sh) checks service readiness, runs the hash comparisons and exercises the [queued projects](replay/smoke.py) or [withdrawal checks](replay/withdraw_check.py). [The additional case](replay/continental.py) changes only the surveyed unit for a separate project. Use [drain.sh](replay/drain.sh) only for this private group. It checks the network identity and refuses withdrawal with waiting, running or failed jobs. Retain both image sets, both source snapshots and all project generations. If a comparison fails, keep the previous group active until the failure is understood. Never replay an R11 recipe through R10.
