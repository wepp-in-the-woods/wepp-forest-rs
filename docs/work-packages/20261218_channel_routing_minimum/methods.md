# Reproducing the minimum-gradient comparison

Use the [geometry replay](../20261218_channel_geometry/methods.md) through
the native comparison in a separate checkout of the immediate parent
`3d6396baa7679169d769c1ff4d01d5f37255f17b`. Keep that study's scratch
directory as `s`. It includes the verified 625 HBP 2.2 passes, decoded
bins, audit, profiles, extracted Fortran driver and the two observer records
at reviewed main `bfb10f28035ff98351a7299e375f50e57d64179d`. The parent
differs from reviewed main by tests and documentation. We reused those
observer records after matching all four text reports against fresh parent
runs for **both** profiles.

Use the paired 1980–86 Blackwood archive with corrected WBT widths, Armored
Bare on 381 and 591, fixed management, weather, soil, groundwater, hourly
balance, substrate, roughness, R3 defaults, two exchanges per 600 s interval,
reviewed CLIGEN reconstruction and reporting-only P6b. The
[digests](../20261218_channel_geometry/cases.sha256) identify both profiles
and the frozen passes. Each watershed run starts on 1 January 1980. Only
the two ordinates of element 910 differ between the decks.

## Manual commands

Set `parent_dir` to the parent checkout above and `s` to its absolute scratch
path. Run from the checkout containing the minimum.

```bash
set -euo pipefail
p="$PWD/docs/work-packages/20261218_channel_geometry"
q="$PWD/docs/work-packages/20261218_channel_routing_minimum"
(cd "$parent_dir" && cargo build --release --locked --bin wepp-forest-rs)
cargo fmt --all -- --check
cargo test --locked --bin wepp-forest-rs channel::tests::channel_
cargo test --locked flat_channel_uses_distinct_routing_and_soil_gradients
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
python -B "$p/test_profiles.py"
cargo build --release --locked --bin wepp-forest-rs
t=$(mktemp -d "$PWD/target/minimum.XXXXXXXX")
bash "$q/replay.sh" "$s" "$t" "$parent_dir/target/release/wepp-forest-rs" \
    "$PWD/target/release/wepp-forest-rs"
bash "$q/low-grade.sh" "$t"
u=/wc1/runs/de/declassified-ruse
(cd "$u" && sha256sum --quiet -c "$p/topaz.sha256")
bash "$p/controls.sh" "$t" "$t/candidate" "$u"
for file in budgets checks classes displacement extremes waves; do
    cmp "$t/$file.csv" "$q/$file.csv"
done
```

[Replay](replay.sh) collects the commands used in separate scratch
directories here, sequenced for a rerun. It builds the observer only in
scratch. [Compare](compare.py) checks native REAL grades and applies the
[accounting rules](../20261218_channel_geometry/methods.md#accounting) to
every day, reach, source and class. `before` and `minimum` share the
precision-preserving deck. `original` is the candidate with the archived
zero. Differences in all three-case tables use `before` as the reference.
The two-case [hydrographs](waves.csv) use the precision-preserving deck
on both builds. The report utilities also accept the original study
defaults. All seven historical tables from report.py and waves.py reproduced byte for byte.

## Executables

Local Linux SHA-256 values include build path and source line effects.

| Build | SHA-256 |
| --- | --- |
| Parent release | `7807f62acfe5c0b83664d240b9ab54778159f0e51eb7011407fd723cc9963790` |
| Minimum release | `6ea051a2a59a08ba68a8eba2759a6f29b016a68e86bd345d621e2425508847ea` |
| Reviewed main with observer | `5868ca4bb7b07175d7da0f5402abd4fa26b3e2dbeb312549a54eea8cd58c7e6c` |
| Minimum with observer | `89d92dfefdaa3a2b925d855c9e4f720057e8b933328f19b88339589026a5b454` |

The clean six-thread runs took 278 and 280 s on the parent, 284 and
289 s with the minimum, in archived and precision order. Jobs overlapped
on a shared host. These single timings describe reproduction cost.
