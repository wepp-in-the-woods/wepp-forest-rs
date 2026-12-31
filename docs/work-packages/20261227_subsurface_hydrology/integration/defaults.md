# Distributed D6 and the hourly snow defaults

28 December 2026 UTC · [D7 handoff](../package.md#current-handoff) · [Run-file migration](../../../run-files/v1/README.md#snow-migration) · [D6 integration](README.md)

## Decision

Starting at `e2b06c0a`, a rainfed hourly hillslope uses distributed routing with D6 unless the run file requests standard hydrology. Both hillslopes and channel planes default to hourly Harder–Pomeroy and the single-layer hourly pack. This is the [N5 “both” treatment](../../20261226_hourly_snowpack/n5/README.md). There is no independent drainage selector. Harder–Pomeroy with the legacy pack is rejected even if the phase key is absent.

Use `precipitation_phase = "legacy_rst"` under `[inputs.snow]` to restore the threshold and legacy pack. The earlier RST plus hourly pack experiment remains reproducible by explicitly naming both. Legacy settling density (`ssd`) requires the legacy pack. For standard hydrology set `distributed_hydrology = false` at the top of each hillslope file. Daily balance, irrigation and contour retry require this choice. The positional converter writes both historical choices explicitly. Air reconstruction remains a separate input.

## Verification against explicit settings

The reference is a release build of `b3964166`, already running D6 for explicit distributed hillslopes. We changed how settings are resolved. We held the physics and [calibration](../controls.md#development-panel) fixed.

| Comparison | Input change | Result |
| --- | --- | --- |
| Blackwood 101, 561, 581 from 1980 through 2025 and Cedar 381, 741 from 1980 through 2003 | Drop the distributed key and entire snow table on the new build | 55 identical output files and 25 identical balance records |
| Same five hills, standard verification | Request standard explicitly on both builds, keep “both” | 55 identical output files |
| Three one-hill, one-channel cold fixtures, v2 RH, v2 VPD and v3 embedded temperature | Omit both snow tables on the new build, hold routing fixed | 84 identical output files including hillslope and channel water histories |

The [hillslope replay](replay.py) checks the archived settings before omission. The removed table specifies zero offset, 100 kg/m³ fresh density, unit compaction multiplier and 0.50 albedo. It also contains an inactive RST threshold. The script preserves the other inputs, runs from the first day and compares SHA-256 for every output. Distributed runs also compare the surface, soil, surface link, lateral link and whole-hill ledger lines.

The [cold replay](snow_defaults.py) uses distributed routing for v2 RH and standard routing for v2 VPD and v3. On the 80 mm opening storm the two v2 hillslope traces give 79.97449 and 76.56419 mm of snowfall. Both hillslopes close near 80 mm SWE because liquid can refreeze. The channel planes close at 79.59154 and 79.16462 mm. On v3 day 3 the hill receives 6.90512 mm as snow and closes at 5.85054 mm SWE. The channel finishes bare. The [climate tests](../../../../tests/parquet.rs) check snowfall before pack processing and storage after it.

The [subhourly diagnostic](../../../subhourly.md) instruments standard erosion. Its breakpoint test previously inherited routing from an example deck. With the new distributed default the probe saw zero routed volume on day 59 while the model reported 9.318235783 m³. The test now selects standard explicitly. The diagnostic rejects unsupported distributed controls before opening results.

## Manual replay

From the repository root with the [project environment](../../../python.md), use a fresh working directory. The first two comparisons require the local [D6 archive](../d6/README.md). The cold replay uses repository fixtures only.

```sh
p=docs/work-packages/20261227_subsurface_hydrology/integration
a=/workdir/scratch/forest-d6.jbgPoGgb
w=$(mktemp -d)
for rev in b3964166 e2b06c0a; do
  mkdir "$w/$rev"
  git archive "$rev" Cargo.toml Cargo.lock src third_party examples docs/run-files tests/fixtures | tar -xf - -C "$w/$rev"
  cargo build --manifest-path "$w/$rev/Cargo.toml" --locked --release --bin wepp-forest-rs
done
old="$w/b3964166/target/release/wepp-forest-rs"
bin="$w/e2b06c0a/target/release/wepp-forest-rs"
.venv/bin/python -B "$p/replay.py" "$a" "$w/defaults" "$bin" "$old" defaults
.venv/bin/python -B "$p/replay.py" "$a" "$w/standard" "$bin" "$old" standard
.venv/bin/python -B "$p/snow_defaults.py" "$w/cold" "$bin" "$old"
```

For D7 regenerate every pass from the original start date. Pin both snow selectors across revisions, including channel planes. Compare distributed D6 against the previous distributed build `dc39d2d6` and explicit standard hydrology. Keep `wepp_260430` as the historical reference. These regressions establish repeatability. Routed watershed skill and sediment qualification remain open.
