# Reproduce the S7 qualification

[Decision and measurements](package.md) · [Requirements](../../requirements/distributed-hydrology-performance.md)

Use the project Python with NumPy and PyArrow, the archived deck inputs
and the offline Cargo cache on forest. The original scratch directory was
`/home/workdir/s7-D9rRcZY0`. Run at the S7 evidence commit containing
these scripts. Its production sources match model commit
`03c3fd2206c14d7ade0f51c884aa5ccb2468a1f1`. The diagnostic builds
used staged tree `de31b77ca4f5eb7623cca8fe329dda7f48908a1f` before
adding the integration assertion and user documentation. Parent
`16404b35995585e8cd440b671cec72fb9d8e94a1` has the same
production sources as the unmodified [S6 starting point](../20261222_s6_station/methods.md).
The erosion sources derive from openWEPP `ce22bcd`. Forest
`b96bfced25b7388e930100693f5549df93375a99` supplies SHEARS and ENRICH
lineage and the native Linux executable.

## Model and history checks

The external references below are completed manual studies. To regenerate
them use the [S4](../20261222_s4_transfers/methods.md),
[S6](../20261222_s6_station/methods.md), [depth](../20261222_depth/methods.md)
and [connected routing](../20261222_connected_routing/methods.md) methods
at their respective pins. The patch scripts work on Git archives only.
Keep Python assertions enabled.

```bash
set -euo pipefail
p=.venv/bin/python
prefix=docs/work-packages/20261222
s=${prefix}_s7_wave1
s5=${prefix}_s5_coupled
s0=${prefix}_s0_water
a=docs/work-packages/20261221_hydrology_architecture
prior=/home/workdir/s4-bdXZ05Zu/verified
s6=/home/workdir/s6-fMRHOkD6
std=/home/workdir/depth-fLUxhh3f
site=/home/workdir/connect-gw-I8oy2B
w=$(mktemp -d)
pin=03c3fd2206c14d7ade0f51c884aa5ccb2468a1f1
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo fmt --all -- --check
cargo test --workspace --locked --offline --no-fail-fast -j 8
cargo test --locked --offline --test subhourly_clock
cargo test --locked --offline --release --lib -j 8
cargo build --release --locked --offline -j 8
mkdir "$w/clean" "$w/s0" "$w/sides"
cp target/release/wepp-forest-rs "$w/clean/model"
WEPP_FOREST_TEST_BIN="$w/clean/model" "$p" -B -m unittest discover -s tools
python3 -B tools/test_subhourly.py -v
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/native" | sha256sum -c -
chmod +x "$w/native"
cp "$w/native" "$w/s0/"
"$p" -B "$s5/run.py" "$w" clean
"$p" -B "$s/probe.py" "$w" "$pin"
"$p" -B "$s5/run.py" "$w" probe
"$p" -B "$s/verify.py" "$w" "$prior"
"$p" -B "$s/controls.py" "$w" "$s6/controls"
"$p" -B "$s5/chemistry.py" "$w"
cmp "$w/chemistry.csv" "$s5/chemistry.csv"
cmp "$w/consumers.csv" "$s/consumers.csv"
"$p" -B "$s/compatibility.py" "$w" "$std" "$s6"
```

[Probe](probe.py) adds S0 water observations and S4 source, bed,
composition and mineral records around the integrated solver. It runs
the accepted history once and keeps controlled comparisons separate.
[Verify](verify.py) calls the [S5 checks](../20261222_s5_coupled/consumers.py),
including the strict downstream pass reader. The water digest and the
ordered source, bed, class and mineral digest must equal the independently
audited S4 history. Compare all 92 files in the probe, clean executable
and measured runs. S5 checked the water digest correctly but reused the
variable for a volume vector in its CSV writer. The S7 table preserves
the validated digest. The first integrated build added interval interrill
mass directly to the daily total. It changed only `IR-det` rounding on
1617, 1660 and 1143. Restoring the hourly subtotal recovered exact bytes.

[Controls](controls.py) compares the 1641 day 2686 trials to S6's
verified S4 replay. Translate the water, forcing and crossings by
0–59 minutes, preserving the original entering state and geometry.
Exercise the adaptive rule, a fixed one-minute control and each ordered
change among 1, 5 and 60 minutes at an hour and at midnight. Compare
duration, peak classifier shear, normalized loads, class fluxes, sources,
individual tagged deposits and scalar balance records. S4 shared a
temporary bed between two diagnostic alternatives. S7 isolates them.
The cumulative bed comparison uses the uninterrupted main histories.

On 1143 day 1189 the probe also routes five cloned OFEs at five minutes
to exercise both original station refusals. Verify the duration, station
count, detachment and deposition against S3. The five additional route
calls initially tripped the S5 equality check. Verify exactly five
marked copies and exclude those calls only from the production count.
The original clocks, source ledger, water digest and output checks still
apply to every production call.

## Water projection

[Water](water.py) reuses the [S0 projection](../20261222_s0_water/methods.md)
and excludes the new erosion-only minute array and scheduling. The
reference still runs all consumers. Rebuild its mineral-presence bits
before staging the other two variants. These bits preserve the reporting
branch at zero shear. They carry no flows or erosion rates. Starting
the water staging before this file existed failed in scratch. All
timing directories were fresh after verification. The reporting mask
makes the cost conditional on these histories. The projection cannot
produce usable watershed passes.

```bash
for mode in ref probe water; do
    "$p" -B "$s/water.py" "$w/s0" "$mode" "$pin"
    "$p" -B "$s0/replay.py" "$w/s0" "$mode"
    if [ "$mode" = ref ]; then
        "$p" -B "$s/water.py" "$w/s0" mask
    fi
done
"$p" -B "$s/water.py" "$w/s0" verify
cmp "$s0/budgets.csv" "$w/s0/budgets.csv"
cmp "$s/water/verified.csv" "$w/s0/verified.csv"
```

The [initial timing](water/initial/raw.csv) retained a never-populated
minute vector and its three recording checks in hourly water. To repeat
that variant use another empty scratch directory with the same native
executable and append `initial` after `"$pin"` on the build line for
probe and water. Run the same verification and timing commands. The
final water diagnostic removes that observer entirely. Its ref and
mask inputs were shared with the first build. In [build hashes](builds.sha256)
`s0` denotes the original directory and `water-final` the repeat.
The coupled executable retains the minute recorder throughout.

## Connected checks

[Compatibility](compatibility.py) runs eight standard Rust histories
and two additional P11 runs without chemistry. It repeats the S6
three-reach timing case with the original 925 pass and new 1143 pass.
The following independent checks regenerate both tributaries, then
exercise an intact watershed. Keep these outside CI.

```bash
for tool in run observe audit; do
    "$p" -B "${prefix}_kamloops/$tool.py" "$w/kamloops"
done
side=${prefix}_side_inflows
"$p" -B "$side/run.py" "$site" "$w/sides"
"$p" -B "$side/observe.py" "$w/sides"
"$p" -B "$side/verify.py" "$w/sides"
for f in "$s"/{kamloops,sides}/*.csv; do
    cmp "$f" "$w/${f#"$s/"}"
done
```

Use the [Kamloops](../20261222_kamloops/methods.md) and
[tributary](../20261222_side_inflows/package.md#reproduce-manually)
interval and budget checks unchanged. Their scratch observers are
pinned historical channel builds. Require agreement with the newly
routed production results. Both one-worker and eight-worker runs use
the integrated executable. Compare side positions, check accepted
inflows by class and source, and reconcile changes in storage,
suspension, bed and remaining substrate against the outlet.

## Timing

On forest, Linux 6.8.0-155-generic, Xeon E5-2697 v2, rustc and Cargo
1.92.0, Python 3.12.3. Run each series serially with no other study
jobs. Use CPU 6, one worker, one warm-up pair, then three alternating
pairs per history. Include startup through final output. Exclude input
staging, builds, probes and checking. Native retains hourly erosion,
its original reports and pass. The two P11 histories include extra
chemistry and reporting in coupled Rust. The paired P11 check disables
only chemistry for its comparison. Binary paths can affect SHA-256.

```bash
taskset -c 6 "$p" -B "$s5/run.py" "$w" time
taskset -c 6 "$p" -B "$s5/run.py" "$w" chemistry
"$p" -B - "$s5" "$w" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import score
score.score(Path(sys.argv[2]))
PY
taskset -c 6 "$p" -B "$s0/replay.py" "$w/s0" time water
"$p" -B "$s0/score.py" "$w/s0"
```

The corrected projection lost 0.228 s off CPU on the third measured
485 run. The delay could reverse the decision. Following the
[contention rule](../../requirements/distributed-hydrology-performance.md#runtime),
repeat the entire corrected series once unchanged. Keep the first
series under `water/contention`. The following commands use the same
verified controls, executable and inputs with new timing directories.

```bash
r="$w/repeat"
mkdir -p "$r/water"
ln -s "$w"/s0/{probe,mask,native,budgets.csv,verified.csv} "$r/"
ln -s "$w/s0/water/model" "$r/water/model"
taskset -c 6 "$p" -B "$s0/replay.py" "$r" time water
"$p" -B "$s0/score.py" "$r"
```
