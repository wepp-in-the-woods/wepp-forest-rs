# Reproduce shear and Yalin comparisons

Manual only. Use the [profile host and inputs](../20261222_profile/methods.md),
[original H1 inputs](../20261222_controls/package.md#reproduce-manually),
[corrected six-year confluence](../20261222_outlet_clock/methods.md),
the project Python and an offline Cargo cache. Run at the repository root
with production sources matching `658dd074`. Reserve one logical CPU for
the serial measurements. Staging, builds and audits are outside the timing.

| Build | Rust revision | Production computation |
|---|---|---|
| base | `a032083ee32d4d21dc6542c0d97edbf7190d9d19` | Corrected 2 m model |
| shear | `043eb620f18ae54175e34b60a05698285672203b` | Reuse equal-slope shear |
| shared | `658dd0742ad5e6225f566fe70ce45ae2dc45894e` | Also share dimensionless transport terms |

The original scratch root was `/home/workdir/shear-ERpdz3gv`. The first
two model comparisons used the staged trees before commit. For the
shared build the tree `2e7c7b697b7f1cb29f30b11c2adfaa758980d1e3` omitted
only the new unit test in `src/yalin.rs`. The separate native timing and
second channel check used a fresh release build with that test present.
[Challenge hashes](challenge.csv) and [benchmark hashes](raw.csv) identify
the actual executables.

## Direct checks and release builds

```sh
set -euo pipefail
s=docs/work-packages/20261222_shear
pr=docs/work-packages/20261222_profile
p=.venv/bin/python
prior=/home/workdir/interrill-61SoAsfN/new
site=/home/workdir/outlet-clock-I1mMi7tg/fixed/net/1/1143
w=$(mktemp -d)
cargo fmt --all -- --check
cargo test --workspace --locked --offline
cargo test --release --lib --locked --offline
cargo build --release --locked --offline
bash docs/work-packages/20261216_mr09_sediment/check-transport.sh ../wepp-forest
cargo test --locked --lib mr09_native_operands -- --nocapture
bash "$s/grid.sh" "$w"
for pair in base:a032083e shear:043eb620 shared:658dd074
do
    mode=${pair%:*}
    rev=${pair#*:}
    mkdir -p "$w/$mode/tree"
    git archive "$rev" Cargo.toml Cargo.lock src third_party docs tests examples |
        tar -xC "$w/$mode/tree"
    (cd "$w/$mode/tree" && cargo build --release --offline --locked)
    cp "$w/$mode/tree/target/release/wepp-forest-rs" "$w/$mode/model"
    taskset -c 6 "$p" -B "$s/pair.py" "$w/$mode"
    if test "$mode" != base; then
        "$p" -B "$s/budgets.py" "$prior" "$w/$mode" "$rev"
        bash "$s/check.sh" "$w/$mode" "$prior"
    fi
done
```

[Grid setup](grid.sh) compiles [the same-input comparison](grid.rs) with
both actual operand modules, the previous channel module and the new one.
MR09 particle properties set diameter, specific gravity and soil fractions.
Sweep the largest particle's target Reynolds number from 10⁻¹³ to 10⁴ in
0.001 increments of log₁₀, plus adjacent floating-point inputs at each
Shields knot and the channel guard. Check the direct Shields result,
hillslope total and five shares at five sand fractions, and all five channel
capacities with zero and mixed loads. Compare each path to its own parent.
The prescribed shear for each path uses its own units and viscosity.

[Challenge timing](pair.py) uses one whole history per release and deck
on CPU 6, in the displayed build order. Its three CSVs are combined with
a leading mode column in [challenge.csv](challenge.csv). Independent
[probe builds](budgets.py) and [checks](check.sh) use the unchanged
control procedure. Compare all eight CSVs including the reference output
hashes, day and interval changes against the old writer, clocks, source
records, chemistry and independent balances.

## Channel and performance checks

```sh
mkdir "$w/final" "$w/repeat"
cp target/release/wepp-forest-rs "$w/final/model"
for n in 1 8; do
    "$w/final/model" watershed "$site/ws.toml" "$w/final/net-$n" --threads "$n"
    diff -qr "$site/1" "$w/final/net-$n"
done
bash "$s/range.sh" "$w" "$prior" "$site" 658dd074
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/final/native"
chmod +x "$w/final/native"
taskset -c 6 "$p" -B "$pr/timing.py" "$w/final"
"$p" -B "$pr/scores.py" "$w/final"
cp "$w/final/model" "$w/final/native" "$w/repeat/"
taskset -c 6 "$p" -B "$s/repeat.py" "$w/repeat"
```

[Range check](range.sh) adds an assertion only in a scratch tree.
The [repeat](repeat.py) retains every development and common-work
repetition and omits the three single-run challenges. Keep both sets
of timings. The first run included host contention and diagnostic work
on other cores. Follow the [original scoring](../20261222_profile/methods.md#timing)
for each series without deleting slow observations.
