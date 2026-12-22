# Measuring exact reuse at 2 m

Manual diagnostic on Rust `00d00f17b803cbde9b716f21ecf1fa5ab5f79e06`.
Use the [profile host and frozen inputs](../20261222_profile/methods.md#timing)
and [corrected controls](../20261222_controls/package.md#reproduce-manually).
The scratch root was `/home/workdir/reuse-Pq0ZYgo6`. The two patches
apply independently to release executables in separate archives.
Keep measurement code out of the installed model.

## Counting rules

[Count](count.patch) observes each visit to the strip calculation.
Each OFE starts each day with fresh counters. The three histories
have no furrow intervals. A dry visit breaks spatial adjacency and
invalidates the previous step for that strip. Only positive discharges
call hydraulics and Yalin.

- The hydraulic comparison uses the binary64 bits of strip discharge
  in m³/s before conversion to discharge per rill, seed width in m and
  gradient. The OFE-day fixes spacing, plane width, temporary rill
  status and all four cover inputs. This is the reuse available for
  that key. Conversion could round different discharges to one value.
- The second comparison uses the bits of the actual soil shear in Pa
  after the existing 10⁻⁶ Pa floor. Particle properties and sand
  fraction remain fixed in the same scope. The floor column counts
  matching pairs at that value, including any with equal inputs.
- In [the counts](reuse.csv), `adjacent_*` compares consecutive wet
  neighbors in one retained step. Divide by `adjacent`. The
  `previous_*` columns use the most recent wet call anywhere in the
  same OFE-day. The `step_*` columns use the same strip on the immediately
  preceding retained step. Divide these hit counts by `wet` for the
  share of calls saved. Subtracting `distinct_*` from `wet` gives
  the most hits possible with unlimited storage for that key within
  each OFE-day. These counts say nothing about the cost per hit.
- `days` and `wet_days` count OFE-days. `covered` and `sandy` count days
  with positive rill cover and sand above 0.5 respectively. Each
  `active_classes` contribution is an actual positive-excess Yalin term.
  Each contributes one specific gravity power in the baseline.
  `cover_powers` counts the positive-cover evaluations in strip
  hydraulics. These are source evaluation counts, independent of
  compiler transformations. Upstream packet acceptance is outside
  the comparison.

[Fixed terms](fixed.patch) evaluates five specific gravity powers per
OFE-day, including dry days. The first wet strip initializes both
friction factors after the possible dry irrigation canopy adjustment.
Subsequent calls reuse those two factors. No change to width growth,
depth iteration, shear, Shields interpolation, capacity partition or
transfer order is needed. The trial measures the two changes together.
The scratch patches target the release replay only.

## Manual reproduction

Start at the repository root with production sources matching the pin,
the project Python and a populated offline Cargo cache. Use scratch
outside any Git working tree. The original baseline was the release
binary verified in the [preceding experiment](../20261222_shear/methods.md).
The original first fixed run overlapped independent audit work on
other physical cores. The reverse order ran after that work finished.
These commands serialize the jobs for replication.

```sh
set -euo pipefail
p=.venv/bin/python
z=docs/work-packages/20261222_reuse
e=docs/work-packages/20261222_shear
a=docs/work-packages/20261221_hydrology_architecture
prior=/home/workdir/interrill-61SoAsfN/new
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --locked --offline
mkdir "$w/base"
cp target/release/wepp-forest-rs "$w/base/model"
bash "$z/build.sh" "$w" count
bash "$z/build.sh" "$w" fixed
taskset -c 8 "$p" -B "$e/pair.py" "$w/count"
for mode in base fixed fixed2 base2; do
    if [[ $mode == *2 ]]; then
        mkdir "$w/$mode"
        cp "$w/${mode%2}/model" "$w/$mode/model"
    fi
    taskset -c 6 "$p" -B "$e/pair.py" "$w/$mode"
done
"$p" -B "$z/reduce.py" "$w"
cmp "$z/reuse.csv" "$w/reuse.csv"
cat "$w/timing.csv"

# Feed the identical trial sources to the independent budget probe.
(
    export GIT_INDEX_FILE="$w/index"
    git read-tree 00d00f17b803cbde9b716f21ecf1fa5ab5f79e06
    git apply --cached "$z/fixed.patch"
    git write-tree > "$w/fixed/tree-pin"
)
"$p" -B "$e/budgets.py" "$prior" "$w/fixed" "$(cat "$w/fixed/tree-pin")"
bash "$e/check.sh" "$w/fixed" "$prior"
```

The trial tree was `1b8319e8ae59e86bf37063c13ac9279e723ee9ff`.
[Reduction](reduce.py) checks retained steps and visits against the
frozen histories, complete output hashes, exit status, terminal hill
state and balance diagnostics. The counter run is excluded from
[timing](timing.csv). The audit builds a separate observed executable
and compares all eight tables with the reference.
