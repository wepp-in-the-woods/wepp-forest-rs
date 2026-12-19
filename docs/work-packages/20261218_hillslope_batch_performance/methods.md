# Replaying the Forest batch measurements

Run manually in Bash on Forest. Use Python 3.12 or later, NumPy and PyArrow
for readback. Keep the original checkout and live project untouched. Test
with stable inputs and no other publisher in these directories. The
[results](package.md) distinguish quiet runs from diagnostic processes.

## Source and storage

The development checkout used `git fetch origin`, `git ls-remote --symref
origin HEAD` and `git worktree add -b perf/hillslope-batch
../wepp-forest-rs-hillslope-performance origin/main`. HEAD resolved to main.
To replay the same pair from a checkout containing this package, use a
fresh worktree. Absolute build paths can affect executable hashes.

```bash
set -euo pipefail
umask 077
base=ed4c4779eb63c1e8ded61b7debd0d4f094f7741d
change=8ca81f88827bdf85f587eb083812b6d4cf163009
d=docs/work-packages/20261218_hillslope_batch_performance
scripts="$PWD/$d"
tree=$(mktemp -d /home/workdir/hill-replay.XXXXXXXX)
git worktree add --detach "$tree" "$base"
cd "$tree"
src=/wc1/runs/op/opaque-fleet/wepp/runs
w=$(mktemp -d /wc1/benchmarks/wepp-forest-rs-hillslopes.XXXXXXXX)
findmnt -T "$src"
findmnt -T "$w"
df -h "$w"
rustc -vV
cargo -V
taskset -cp $$
lscpu
free -h
uptime
cat /proc/self/cgroup
cargo build --release --locked
cp target/release/wepp-forest-rs target/parent
git switch --detach "$change"
cargo build --release --locked
cp target/release/wepp-forest-rs target/measured
sha256sum target/{parent,measured}
py=/home/workdir/wepppy/.venv/bin/python
python3 -B "$scripts/bench.py" "$w" prepare
python3 -B "$scripts/derive.py" "$w"
sha256sum "$w"/{full,short,skew,long}.json
```

The [driver](bench.py) checks the exact names and control values, copies
regular files with buffered reads and writes, then compares SHA-256.
All 159 live CLIs share one inode with 160 links. No symlinks were found.
The first attempt with Python 3.14 copy_file_range stalled on NFS COPY and
was retired separately. No trial used that copy. A fresh 799-file inventory
includes the 159 controls, climates, slopes, soils and management files,
gwcoeff.txt, pmetpara.txt, snow.txt and empty wepp_ui.txt. No watershed
control was present. The authoritative inline snow values were 0°C,
100 and 250 kg/m³. Every trial copies its dependencies again. The caller
owns only its private workspace. Allow at least 32 GiB free per trial for
this selection and room for retained trials. This manual reserve covers
the measured inputs, products and spill with substantial margin.

[Derivation](derive.py) retains the Tripoli CLIGEN weather by month and
day for years 1–100, repeated ten times. February 29 in years 400 and 800
uses the previous day's forcing from year 100. All other dates exist in
the source years. It adjusts the header, emits exactly 365,242 chronological
days and expands each hill's 100 yearly management index pairs to one
1,000-year rotation with the original initial condition. It sets the total
years in both management and TOML. The controls have no other dated
inputs. Seven years uses the first seven management slots and 2,556 days.
Skew keeps hill 1 at 100 years and shortens hills 2–16. These fixtures
test throughput and state continuity, without claiming a new climate scenario.

## Measurements

Run each command once per fresh label. The driver starts an absolute
executable from runs, with arguments `hillslopes ../output`, then the numeric
controls, then `--threads N`. Only the progress and stamp probes append
`--progress-json`. Stamps record receive time. Repeat the quiet pairs
sequentially for the least interference. The recorded shared-host campaign
overlapped long-running comparisons and used the masks below.

```bash
trial() {
  local cpus=$1 label=$2 deck=$3 exe=$4 n=$5 count=$6
  shift 6
  taskset -c "$cpus" python3 -B "$scripts/bench.py" "$w" "$label" "$deck" "target/$exe" "$n" "$count" "$@"
}
trial 0-15 parent-full16 full parent 16 159
trial 16 parent-full1 full parent 1 159
trial 17-19 p-full1 full parent 1 159
trial 17-19 c-full1 full measured 1 159
trial 0-15 c-full16 full measured 16 159
trial 0-15 repeat-full16 full measured 16 159
trial 0-15 parent-long16 long parent 16 17
trial 17-19 c-long1 long measured 1 17
trial 0-15 c-long16 long measured 16 17
trial 0-15 parent-trace full parent 16 16 progress
trial 0-15 c-trace full measured 16 16 progress reverse
for case in short skew; do
  trial 0-15 parent-$case "$case" parent 16 16
  trial 0-15 c-$case "$case" measured 16 16
done
for group in c p; do
  exe=measured
  if [ "$group" = p ]; then exe=parent; fi
  for case in short skew; do
    trial 0-15 "$group-$case-b" "$case" "$exe" 16 16 reverse
  done
done
for deck in full long; do
  trial 20 mem-$deck "$deck" measured 1 1
  trial 20 mem-$deck-off "$deck" measured 1 1 omit-pass
  diff -qr "$w"/mem-"$deck"{,-off}/output/interchange
done
for n in 1 4 8 16; do trial 0-15 p-a$n full parent "$n" 16; done
for n in 1 16 8 4; do
  trial 0-15 c-a$n full measured "$n" 16
  trial 0-15 p-b$n full parent "$n" 16
  trial 0-15 c-b$n full measured "$n" 16
done
taskset -c 20-23 python3 -B "$scripts/profile.py" "$base" "$change"
for mode in old new plain plain2 new2; do
  trial 0-15 diag-$mode full probe-${mode%2} 16 16 stamp
done
trial 0-15 diag-long long probe-new 16 17 stamp reverse
trial 0-15 diag-full full probe-new 16 159 stamp reverse
```

[Phase probes](profile.py) edit disposable Git archives under target. Each
reports accumulated wall nanoseconds once on stderr. Index order is job,
acquire, write, spill append, HBP append, HBP finish, pass I/O, close,
receipt binding and publication. Acquire includes retirement. Its short
uncontended retirement cost also appears in the wait subtraction. Write
includes waiting, staging and ordered work. Subtract acquire and spill
append for an estimate of consolidation including replay. HBP finish
includes pass I/O. Close, bind and publish run after the workers. The plain
variant removes the Snappy frame codec, leaving typed binary encoding.
The probes and scripts are outside the production build.

## Correctness

```bash
p=docs/work-packages/20261218_native_execution
deps=target/release/deps
contract=$(ls -t "$deps"/libwepp_forest_input_contract-*.rlib | head -1)
rustc --edition 2024 -O "$p/passes.rs" -L "$deps" \
  --extern openwepp_input_contract="$contract" -o target/passes
for label in c-full16 c-long16; do
  target/passes "$w/$label"/output/*.hbp >"$w/$label/readback"
done
"$py" -B "$scripts/audit.py" "$w" "$w/measurements.csv"
export TMPDIR="$w"
parent=$PWD/target/parent
candidate=$PWD/target/measured
forest=/home/workdir/wepp-forest
"$py" -B tools/replay_wq.py "$forest" "$w/wq0" --binary "$parent" --washington
"$py" -B tools/replay_wq.py "$forest" "$w/wq1" --binary "$candidate" --washington
mkdir -p target/probe
ln -s "$PWD/docs/work-packages/20261218_water_quality" target/20261218_water_quality
sed 's/== 20$/== 21/' "$p/compare.py" >target/probe/compare.py
PYTHONPATH="$PWD/$p" "$py" -B target/probe/compare.py "$parent" "$candidate" \
  "$w/wq0" "$w/wq1" "$w/verified" >"$w/verified.log" 2>&1
awk '/^inputs /{print $3"  "$2}' "$w/verified.log" | diff "$p/../20261218_water_quality/inputs.sha256" -
for mode in parent default one two four repeat; do
  run="$w/verified/$mode"
  target/passes "$run"/{examples/run-files/output,output}/*.hbp >"$run/readback"
  diff "$w/verified/parent/readback" "$run/readback"
done
"$py" -B "$p/recovery.py" "$candidate" "$w/verified/parent" "$w/recovery"
taskset -c 20-23 "$py" -B "$scripts/faults.py" "$w" "$parent" "$candidate"
cargo fmt --all -- --check
cargo test --locked --lib later_windows
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
cargo build --release --locked
cmp target/measured target/release/wepp-forest-rs
```

The historical native execution comparison stopped at 20 connected tables
on the unchanged parent. The scratch edit admits 21 because native reporting
added H.wat.annual.parquet. The full path, byte, schema and row comparisons
remain active. [Faults](faults.py) adapts the existing Linux write interceptor
to inject ENOSPC on an actual spill and uses SIGTERM on a live waiting event.
[Audit](audit.py) compares every generated path and SHA-256 by input
manifest, verifies reporting digests and streams all four dense calendars
once per distinct input set. It reports logical bytes. Samples count a
hard-linked inode once and can miss peaks between polls.
