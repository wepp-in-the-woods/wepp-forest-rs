# Ponded infiltration experiment

Manual only. Use the [profile host and frozen inputs](../20261222_profile/methods.md#timing)
and [corrected controls](../20261222_controls/package.md#reproduce-manually).
Production code matches Rust `435c0f6bccba380d01f7331d7a1d62c15ab35ec3`.
The original scratch root was `/home/workdir/ponding-t1Qj7lmg`.
The trial tree including the patch was `62f70fca0f5fc94228b0d54ca8fe219d2180d987`.

## What was counted

[The observer](count.patch) follows every accepted wave step, including
steps omitted from the sparse sediment history. At each call from
[Ponding::step](../../../src/event/ponding.rs#L43-L68) it counts bracket
doublings and bisections executed by [ponded_depth](../../../src/infiltration.rs#L37-L70).
It classifies the strict minimum of computed capacity, remaining
soil room after percolation and available supply before infiltration.
A tie at the minimum gets a separate category. A strip bypassing
the solver contributes only to the step census.

The key consists of the three binary64 argument patterns in solver
order. Driving depth includes the integrated starting front and
conductivity times the remaining ponded duration. The starting front
includes any pre-ponding intake. The third argument is suction. All are
in metres. The solver has no additional state.

In [solves.csv](solves.csv), `adjacent` compares with the immediately
preceding strip, `previous` with the previous solver call and
`any_in_step` with all earlier calls. All three reset at each water
step. [Steps](steps.csv) group steps by call count and number of distinct
keys. Counts for all three comparisons can agree even when the number
of distinct keys exceeds one.

## Checks and timing

The [one-result trial](last.patch) retains only the previous key and
depth within the wave step. A strip bypassing the solve leaves them
alone. A miss calls the unchanged solver and replaces the pair.
The [shadow check](shadow.patch) also advances a copy of every strip
with a fresh solve whenever required and compares all fluxes and the
new water state before routing. It checks bits for the seven floating
point quantities and equality for the ponding flag. The count and
trial builds leave the original test entry point unused in release.
The shadow uses that entry point.

[The replay](measure.py) checks every distributed run against the
eleven deck 1 hashes. The [reduction](reduce.py) also checks balance
diagnostics, solver census and repeated executable hashes. Only clean
runs enter [timing.csv](timing.csv). After all audit jobs completed,
one worker on CPU 6 ran a warm-up round followed by four measured
rounds alternating execution order. Each includes initialization,
the full five years and normal outputs. Native Forest `b96bfced`
uses the archived stdin. Standard Rust runs without distributed
hydrology. The Stage 1 comparison uses the [historical median](../20261221_hydrology_architecture/base.csv)
for its 32-strip trial. It is not a paired timing.

## Reproduce

Start at the repository root with a populated offline Cargo cache,
the project Python and scratch outside a Git checkout.

```sh
set -euo pipefail
p=.venv/bin/python
h=docs/work-packages/20261222_ponding
e=docs/work-packages/20261222_shear
a=docs/work-packages/20261221_hydrology_architecture
prior=/home/workdir/interrill-61SoAsfN/new
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --offline --locked
mkdir "$w/base"
cp target/release/wepp-forest-rs "$w/base/model"
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/base/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/base/native" | sha256sum -c -
chmod +x "$w/base/native"
bash "$h/build.sh" "$w"
(cd "$w/last" && cargo test --offline --locked --release --lib)
for mode in count shadow; do
    taskset -c 8 "$p" -B "$h/measure.py" "$w" "$mode"
done
"$p" -B "$e/budgets.py" "$prior" "$w/last" "$(cat "$w/tree-pin")"
bash "$e/check.sh" "$w/last" "$prior"
taskset -c 6 "$p" -B "$h/measure.py" "$w" pairs
"$p" -B "$h/reduce.py" "$w"
cmp "$h/solves.csv" "$w/solves.csv"
cmp "$h/steps.csv" "$w/steps.csv"
```
