# Reproduce the integrated depth comparison

Use the [profile host and frozen histories](../20261222_profile/methods.md#timing),
[corrected H1 controls](../20261222_controls/package.md#reproduce-manually)
and [six-year confluence](../20261222_outlet_clock/methods.md).
Production sources match Rust `d963bd7641309620d1e849020925492f4b5012b7`.
The independent budget executable used the staged tree
`2ab8b06ee1e04e7e1493f4e721cb3d755a1f7eec`. The original scratch
directory was `/home/workdir/depth-fLUxhh3f`. These are manual checks
outside routine CI.

## Tests and controls

Start at the repository root. Use the project Python, a populated
offline Cargo cache and scratch outside a Git working tree.

```sh
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_shear
h=docs/work-packages/20261222_ponding
j=docs/work-packages/20261222_depth
pr=docs/work-packages/20261222_profile
a=docs/work-packages/20261221_hydrology_architecture
prior=/home/workdir/interrill-61SoAsfN/new
site=/home/workdir/outlet-clock-I1mMi7tg/fixed/net/1/1143
old=/home/workdir/shear-ERpdz3gv/final
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo fmt --all -- --check
cargo test --locked --offline --lib ponded_depth_reuse
cargo test --workspace --locked --offline --no-fail-fast
cargo test --release --lib --locked --offline
WEPP_FOREST_TEST_BIN="$PWD/target/debug/wepp-forest-rs" "$p" -B -m unittest discover -s tools
cargo build --release --offline --locked
cp target/release/wepp-forest-rs "$w/model"
"$p" -B "$s/budgets.py" "$prior" "$w" d963bd7641309620d1e849020925492f4b5012b7
bash "$s/check.sh" "$w" "$prior"
for n in 1 8; do
    "$w/model" watershed "$site/ws.toml" "$w/net-$n" --threads "$n"
    diff -qr "$site/1" "$w/net-$n"
done
```

The budget check runs clean and observed histories, verifies strict
pass readback and compares eight tables with the frozen references.
The watershed check routes fixed passes. It checks routing and
worker consistency separately from the changed hillslope calculation.

## Challenge solver counts

Use the [original observer](../20261222_ponding/count.patch) on the
pre-optimization model. The [reduction](counts.py) verifies every
product and the number of accepted steps for each history. It counts
matches on all three depth arguments since the previous solve in the
same step, weighting by actual bisections for the final column in
[counts.csv](counts.csv). The original observer was reused from
`/home/workdir/ponding-t1Qj7lmg/count/model`. Its two replays ran
on separate cores and were excluded from the timing series.

```sh
mkdir "$w/count"
git archive 435c0f6b Cargo.toml Cargo.lock src third_party docs tests examples |
    tar -xC "$w/count"
(
    cd "$w/count"
    git apply "$OLDPWD/$h/count.patch"
    cargo build --release --offline --locked
    cp target/release/wepp-forest-rs model
)
"$p" -B "$j/counts.py" "$w/count"
cmp "$w/count/counts.csv" "$j/counts.csv"
```

## Timed series

Finish all other builds, probes and audits before starting the series.
[Timing](../20261222_profile/timing.py) uses one worker on CPU 6,
full histories and normal outputs. [Scoring](../20261222_profile/scores.py)
requires all 93 rows and all expected products. The final comparison
uses the previous [shear and Yalin build](../20261222_shear/methods.md#channel-and-performance-checks)
for standard Rust and P11 without chemistry as well.

```sh
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/native" | sha256sum -c -
chmod +x "$w/native"
taskset -c 6 "$p" -B "$pr/timing.py" "$w"
"$p" -B "$pr/scores.py" "$w"
"$p" -B "$j/compare.py" "$old" "$w"
```

Round zero warms each development and common-work pair. The next
three rounds alternate execution order. Use medians of within-round
wall ratios. The median times shown separately can give a different
quotient. The three challenges use one history per mode with no
warm-up or aggregate score. Historical Stage 1 comparisons follow
the [profile method](../20261222_profile/methods.md#timing).
