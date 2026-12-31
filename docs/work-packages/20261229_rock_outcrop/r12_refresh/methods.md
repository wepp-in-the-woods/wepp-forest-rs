# Replaying the private Forest refresh

30 December 2026 · [Decision and controls](README.md) · [R11 private runtime](../r11/methods.md) · [R12 archives](../r12/methods.md)

## Scope and rollback

The Forest development operator owns this instance. It shares no network, project store or queue with the ordinary application. The web, engine, worker and Browse roles have the original R11 names. The database, Redis, TLS material, catalog, project store, users and prepared inputs persist across both changes. The [R11 operating limits](../r11/methods.md#runtime-and-inputs) still apply. Keep the credentials outside Git. Retain both image and source sets. A change to the source mount alone leaves the wrong model in the image.

| Set | WEPPpy | Local image ID on Forest |
| --- | --- | --- |
| R11 rollback | `5c60cd34e528bb6eeb3400fe67fd49f4c22a942f` | `sha256:06f4391285acdbac84d909192565eb2d3b59d557a55b62c928b3863e81c62fb4` |
| R12 refresh | R11 with the [new pins](inventory.json), recorded in `d84c01172c48de1b289099a8021c04b61fef7299` | `sha256:f6dd8c10bf595644a175f7598317c075801dd29c5be05db3db32b0516183c91f` |

The recorded roots are `/workdir/scratch/r11.a33d709e` for R11, `/workdir/scratch/r12.c8efe272` for the Cedar archives and `/workdir/scratch/r12-refresh.yNrAriwe` for the refresh. Treat these as host-local evidence. To verify that evidence without changing any service, set `work` to the recorded refresh root and `archive` to the Cedar root. From the Forest-RS checkout run

```bash
k=$PWD/docs/work-packages/20261229_rock_outcrop
py=$PWD/.venv/bin/python
"$py" -B "$k/r12_refresh/check.py" "$work" "$archive" | diff - "$k/r12_refresh/results.json"
```

## Recreate the image and hill runs

Use a fresh `work` directory and an isolated R11 rehearsal root `old` with the completed R11 projects. Do not point these commands at a shared deployment or overwrite a running image tag. Check that the [original inventory](../r11/inventory.json) matches the application and image. The [staging script](stage.py) checks both R12 binaries and sidecars against [committed input hashes](../r12/results/inputs.json). It preserves the role and capability claims and updates the installed names, local tag and metadata hashes.

```bash
set -euo pipefail
cmp "$old/candidate/wepppy/forest_r11.json" "$k/r11/inventory.json"
cp -a "$old/image" "$old/candidate" "$old/ops" "$work/"
"$py" -B "$k/r12_refresh/stage.py" "$archive" "$k/r12/results/inputs.json" "$work/image"
cmp "$work/image/r11-runtime.json" "$k/r12_refresh/inventory.json"
cp "$work/image/r11-runtime.json" "$work/candidate/wepppy/forest_r11.json"
image=wepppy-disturbed-oss:r12-5c7f9717
docker build --network none --pull=false -t "$image" "$work/image"
for arm in C E; do
  for hill in 741 822; do
    dest="$work/$arm-$hill"
    mkdir "$dest"
    cp -L "$archive/$arm/$hill"/{*.txt,*.man,*.slp,*.cli,*.yaml,run.toml} "$dest/"
    docker run --rm --pull never --network none --user "$(id -u):$(id -g)" \
      -v "$dest:/case" -w /case --entrypoint /opt/r9/forest "$image" \
      hillslopes /case/output /case/run.toml --threads 1 >"$dest/log" 2>&1
    diff -qr "$archive/$arm/$hill/output" "$dest/output"
  done
done
```

The recorded runs executed in parallel with one thread each. The [checker](check.py) verifies all seven inputs per case, every output, the HBP against the [R12 table](../r12/results/hills.csv.gz), and the five daily balance maxima against the executable's precision bounds.

## Exercise both service sets

Use the R11 [runtime](../r11/replay/runtime.sh) with the existing read-only catalog mount. The running group used the prepared source under `/checks` and did not require a separate survey mount. Keep the generated controller bundle. Link only the same private R11 data paths into the new root. The copied [smoke test](../r11/replay/smoke.py) needs distinct creation keys and state filenames to preserve the two original projects.

```bash
for sub in state wc1 tmp; do ln -s "$old/$sub" "$work/$sub"; done
sed -i 's/r11-7f48029/r12-5c7f9717/' "$work/ops/runtime.sh"
sed -i 's/forest-private-r11-/forest-private-refresh-/; s/file = base \/ (choice/file = base \/ ("refresh-" + choice/' "$work/ops/smoke.py"
```

Export `CATALOG` and, if using the checked-in mount list, `SURVEY` as in R11. Run [identity.py](../r11/replay/identity.py) and `pinned().probe()` in the new image before switching. Require both choices for all three providers. For a negative check use a disposable container on `--network none` with the fresh application and image. Bind the R11 `forest_hill.json` read-only over `/opt/r9/forest_hill.json`, then repeat separately with `forest.json`. In both cases `pinned().probe()` must reject the stale sidecar before any job starts. Use the same private namespace for each of the following phases.

1. **first** — start all four roles from the refresh root. Run the copied smoke test.
2. **rollback** — return all four roles to the R11 root and image. Read the prior R11 projects with their own inventory. Keep the refresh projects for the return trip.
3. **restored** — start all four roles from the refresh root again. Repeat the smoke test using the same creation keys. Require fresh job and generation IDs and preserve earlier receipts.

For each change confirm the source pin, target image ID and private network identity first. The R11 [drain](../r11/replay/drain.sh) refuses waiting, running or failed jobs. Stop only the four named roles. Start each using [serve.sh](../r11/replay/serve.sh) from the target root. Wait for [readiness](../r11/replay/ready.py) and worker registration before dispatch. Never use the R11 `previous` option here. It selects R10. On failure restore the intact R11 group after resolving any queue issue.

Use the following checks for each phase with `target` and `phase` set as above. Run the block in a subshell to keep its runtime variables local.

```bash
(
  source "$target/ops/runtime.sh"
  run_r11 /ops/ready.py
  docker logs r11-private-worker 2>&1 | grep 'Listening on default'
  bash "$work/ops/audit.sh" "$phase"
  if [[ "$phase" != rollback ]]; then run_r11 /ops/smoke.py; fi
  docker exec -i r11-private-engine python -Bu - <"$k/r12_refresh/access.py" >"$work/$phase-access.log" 2>&1
  for mode in daily hourly; do
    cp "$work/state/refresh-$mode.json" "$work/$phase-$mode.json"
  done
)
```

The [access check](access.py) uses the existing private test identities. The [output check](check.py) reads both completed generations through the [R10 model audit](../r10/verify.py). It compares calendars, totals, residuals, climate, soil, HBP and gauge files to the R11 controls. It regenerates the hill, receipt, watershed and restart hashes from the old values using the new executable identity. For each channel replay the watershed identity is the only replacement. Every other output must match byte for byte. Compare the scientific fields of fresh runs to [results.json](results.json). Generation IDs belong to the recorded jobs.
