# GW0 · Frozen controls and the terminal soil cell

28 December 2026 · [Groundwater package](../package.md) · [Decision criteria](plan.md)

The pre-change release is Forest-RS 1.3.3 at `e9065ccf`. Its executable sources match D7's `ae3db413`. All 16 archived [first admissions](../../20261228_sediment/groundwater/admission.csv) and the complete [sediment reduction](../../20261228_sediment/package.md#reproduction) reproduced byte for byte, including the historical wepp_260430 peak comparison. The archived Blackwood inputs distinguish D10 and D25 by anisotropy and Rule by lower boundary. Cedar uses A with the Map override. Compare each location change against its own history.

[Deck identities](inputs.csv) cover 2,667 HBP 2.2 files. Each file passed its D7 SHA-256 check. Each structure assigns every hill exactly once in the first three contributor slots. The structure digest binds that assignment. The input digest hashes each sorted named input and then the passes in run-file order, using the relative name, NUL and binary file digest. The separate pass digest uses lines of hill ID, space, hex digest and LF. [Observation and comparison hashes](observations.sha256) pin the daily gauges, annual peaks, windows and reductions. Retain the original reporting profiles, Gregorian histories from 1 January 1980, cold channel start, empty sediment stores and all preceding water and bed updates. See [Blackwood](../../20261227_subsurface_hydrology/d7a/methods.md) and [boundary and Cedar settings](../../20261227_subsurface_hydrology/d7b/methods.md).

## What happens in the last OFE?

The [bottom boundary](../../../../src/continuous/soil.rs) computes a conductivity across soil and restriction in series. In the distributed 7778 case it weights by thickness. The [D6 sweep](../../../../src/continuous/d6.rs) competes downward and lateral losses for mobile liquid over eight intervals per hour. Bottom drainage is capped by that conductivity and uses a 24-hour mobile-water timescale. Incoming lateral water can remain stored. The integrated spatial correction needs both neighbors. The last face uses the analytical local solution with the same vertical law. There is no downstream column to estimate an additional loss from.

The [driver](../../../../src/continuous/driver.rs) adds accepted bottom volume from **every** OFE, including the last. It replaces the outgoing lateral volume at each face. The layer sums integrate accepted intervals. Adding upstream crossings again would duplicate water. Historical HBP 2.2 runs a hill reservoir before handoff. [HBP 3.0](../../../requirements/hbp-recharge.md) will carry the accepted bottom volume and the terminal lateral export separately. Only the former recharges the watershed store.

The [regression](../../../../src/continuous/water_tests.rs) puts all mobile water in the deepest 200 mm of a 1,600 mm profile. It independently checks both capped loss and joint exponential decay, a dry downstream receiver twice the area and an isolated wet maximum inside a compatible stencil. One-hour fluxes in mm over the donor area are identical in these three placements.

| Restriction K (mm/h) | Bottom recharge (mm) | Final lateral (mm) |
|---:|---:|---:|
| 0 | 0 | 0.072329 |
| 0.01 | 0.010200 | 0.072312 |
| 14.2 | 0.890835 | 0.070843 |

When the last OFE instead starts at field capacity and receives bottom runon from twice its area, 0.144624 mm supplied at K = 0.01 splits into 0.141417 mm retained, 0.002970 mm recharge and 0.000236 mm lateral. Differences in the last digit reflect rounding. This test checks the soil split. GW5 must separately decode the pass and reconcile the area-weighted debits. A different physical moisture gradient can change an interior reconstructed flux.

## Replay

Use a clean checkout of the pinned revision for the executable. Run the new regression in the current tree. Use a fresh local scratch directory, keep it for GW1, and retain the baseline for GW8.

```sh
E=$PWD/docs/work-packages/20261228_groundwater/gw01
S=$PWD/docs/work-packages/20261228_sediment
A=/workdir/scratch/forest-d7a.ice44
B=/workdir/scratch/forest-d7b-83519a07
X=$(mktemp -d /workdir/scratch/forest-gw01.XXXXXXXX)
py=$PWD/.venv/bin/python
cargo test --lib --locked continuous::distributed::water_tests
sha256sum --check "$E/observations.sha256"
"$py" -B "$S/groundwater/admission.py" "$A" "$B" "$X/admission.csv"
cmp "$X/admission.csv" "$S/groundwater/admission.csv"
mkdir "$X/results"
"$py" -B "$S/baseline.py" "$A" "$B" /workdir/scratch/cedar-d7b-152c3893 "$X/results"
"$py" -B "$S/peaks.py" "$A" "$B" /workdir/blackwood-three-TOsLHmyQ/260430/daily.csv "$X/results"
diff -rq "$S/results" "$X/results"
uv run --no-project --offline --with google-crc32c python -B "$E/prepare.py" "$A" "$B" "$X"
cmp "$X/inputs.csv" "$E/inputs.csv"
mkdir "$X/code"
git archive e9065ccf Cargo.toml Cargo.lock third_party src examples | tar -x -C "$X/code"
(cd "$X/code" && cargo build --release --locked --bin wepp-forest-rs)
cp "$X/code/target/release/wepp-forest-rs" "$X/baseline"
```

## Watershed benchmark

The [six measurements](gw0.csv) used Linux, dual Xeon E5-2697 v2, 48 hardware threads, 125 GiB RAM, rustc 1.92.0, CPU 16–23, eight workers and 512 MiB of pass memory. The [connected D2 benchmark](../../20261219_watershed_sediment_outputs/comparison.md) has 1,000 hills, 400 reaches and three years. Its legacy snow settings require explicit legacy phase and pack in this reader. Only the scratch TOML changed. The original 1,009-file identity is `87910f847afbf92334014fae686f32fae1775a68e310fd631835fbdbbcfa2550`. The revised run-file SHA-256 is `f3aba4bbc716df3031a5558491bd3f7355962df4ba6f73b9fcfde0cfaef31f18`.

```sh
bench=docs/work-packages/20261219_watershed_sediment_outputs
D=/workdir/extensional-routing-profile.jquSJU/annual.jx9O0V/small
"$py" "$bench/input_identity.py" "$D/runs/pw0.run.toml"
mkdir -p "$X/scale/runs"
ln -s "$D/output" "$X/scale/output"
cp -as "$D/runs/." "$X/scale/runs/"
sed '/^\[inputs.snow\]/a precipitation_phase = "legacy_rst"\nsnowpack_model = "legacy_forest"' "$D/runs/pw0.run.toml" > "$X/scale/runs/gw.toml"
"$py" "$bench/benchmark.py" gw0 "$X/scale/runs/gw.toml" "$X" "$X/bench" --models baseline --repeat 6 --threads 8 --cpu-list 16-23 --pass-mib 512
```

After a 14.11 s warm-up the median was **14.36 s** (14.20–14.59 s). The retained executable at `/workdir/scratch/forest-gw01.cguKnTJ9/baseline` has SHA-256 `56d7979f8546c42976868e2df1cb5c4f2998ca6e9c92421ad0595c8259837180`. Path and toolchain can affect rebuild hashes. Use the pinned D10, Rule and Map decks above at ten workers and 4,096 MiB for isolated alternating pairs at GW8. Concurrent GW1 diagnostic timings cannot establish the [2% target or 5% ceiling](../../../requirements/groundwater.md#watershed-runtime-budget).
