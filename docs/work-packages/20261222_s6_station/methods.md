# S6 manual replay

[Results](package.md) · [S5 protocol](../20261222_s5_coupled/methods.md) ·
[Requirements](../../requirements/distributed-hydrology-performance.md#coupled-development)

## Why the station shortcut works

The [S5 projection](../20261222_s5_coupled/couple.py) starts from
Rust `19fd5030709fb06106fd37afb2d47973f6e34d5c`. The S6 checkout
started at `f04571ec202df22cfca0579dd7b2516187c1b90d`. The relevant
openWEPP sources at `ce22bcd` are the direct runtime continuity and
operand modules. [station.py](station.py) modifies only archived copies.

Apply [empty.rs](empty.rs) in the segment loop, after the existing
XCRIT classification and incoming rate calculation. Require all of
the following.

- No deposition at entry, using the actual sign of the incoming rate.
- Exactly zero inlet load and exactly zero interrill supply.
- The segment is below critical shear throughout. The normal dispatch
  passes zero erodibility for this regime.
- Flow supports the full length. A flow end inside the profile stays
  on the original route.

Under these conditions [EROSTEP](../../../third_party/openwepp/erosion/erosion_continuity.rs#L1325)
returns an unchanged zero load before checking for a capacity crossing.
By induction the same holds at every subsequent station and the
segment end. The derivative and midpoint rate are zero. Leave the
freshly initialized load and rate entries in place. Fill the original
transport capacities, point regions, quadrature zones and last index.
Retain both closure checks, all enrichment, and every nonzero inlet
including subnormals. Segment classification, mesh, interval selection
and the retry rule are unchanged.

The probe clones the entering grid on each shortcut and executes the
original dispatch too. Require equal full grids, terminal rate and load
and no deposition onset. This uses numerical equality, which treats
signed zeros alike. Binary reporting and trace comparisons additionally
test exact reproducibility. The [S4 replay](controls.py) applies the
same check to both clocks, controlled shifts and refinements. It
archives the original S4 model revision and keeps the S4 transient
consumers. The S5 replay checks the optimized candidate with actual
Wave-1 consumers.

## Crossing width

At each accepted incoming packet, [Physics::accept](../../../src/continuous/erosion/timed.rs#L305)
retains only the updated upper width. Extract the Gilley calculation
from [SHEARS](../../../third_party/openwepp/erosion/erosion_operands.rs#L703)
and call it with the same ordered discharge operations. Keep the
temporary-rill growth and spacing cap for every packet. The optimized
path omits friction and iterative depth at this site. No check of
convergence of that unused depth is made in the clean build. The probe
requires the original call to succeed and compares the width bits at
each crossing. All shear evaluations consumed by erosion and hydraulic
reporting remain, including inter-OFE continuity. No change to Yalin.

## Reproduce

Use the same local deck archive and project environment as S5. The
original S6 directory was `/home/workdir/s6-fMRHOkD6`. Comparison
inputs are the S4 and S5 verified directories plus the S0 production
audit. Rebuild these from their packages if needed. Use unmodified
Python assertions. Run the following from the repository root.

```bash
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s6_station
s5=docs/work-packages/20261222_s5_coupled
s4=docs/work-packages/20261222_s4_transfers
a=docs/work-packages/20261221_hydrology_architecture
pr=docs/work-packages/20261222_profile
prior=/home/workdir/s4-bdXZ05Zu/verified
ref=/home/workdir/s5-lK0jvLWV
old=/home/workdir/s0-YwCmuoQO/final/probe/1143/log
fixture=/home/workdir/outlet-clock-I1mMi7tg/fixed/net/1/1143
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --locked --offline
cp "$ref/native" "$w/native"
for mode in clean probe; do
    "$p" -B "$s/station.py" "$w/$mode" width "$mode"
    "$p" -B "$s5/run.py" "$w" "$mode"
done
cp "$s5/pass.rs" "$w/probe/tree/examples/s5_pass.rs"
(cd "$w/probe/tree" && cargo build --release --locked --offline --example s5_pass)
"$p" -B "$s5/consumers.py" "$w" "$prior"
"$p" -B "$s5/chemistry.py" "$w"
"$p" -B "$s5/friction.py" "$w" "$old"
"$p" -B "$s/controls.py" "$w/controls"
"$p" -B "$s4/boundaries.py" "$w/controls"
"$p" -B "$s/evidence.py" "$w" "$prior" "$ref"
cmp "$s/matches.csv" "$w/matches.csv"
"$p" -B "$s/network.py" "$w" "$fixture"
"$p" -B "$s/paths.py" "$w"
"$p" -B "$s/outlet.py" "$w"
cmp "$s/paths.csv" "$w/paths.csv"
cmp "$s/outlet.csv" "$w/outlet.csv"
taskset -c 6 "$p" -B "$s5/run.py" "$w" time
taskset -c 6 "$p" -B "$s5/run.py" "$w" chemistry
bash "$pr/sample.sh" "$w/clean" "$w/clean/check" stacks
"$p" -B "$s5/score.py" "$w"
"$p" -B "$s/evidence.py" "$w"
```

[evidence.py](evidence.py) compares every audit line except the deck
and WQ path announcements and added SHORT counters. It also checks
every requested file and all five S5 evidence tables. The S4 comparison
uses the full original verified traces including shifted pulses,
station retries, source tags and class supply. The separate S4 boundary
tests exercise clock and blend predicates.

The [network comparison](network.py) uses the existing
[three-reach side configuration](../20261222_outlet_clock/methods.md)
with candidate 1143 as H1 and the original 925 H2 held fixed. Enable
optional outlet timing. In a separate diagnostic executable replace
only the two decoded H1 concentration times with their transient
values. Hold both passes intact. [Trace both paths](paths.py) and
require each traced run to reproduce its own uninstrumented output.
[Compare all files](outlet.py) and match report rows by date.

## Timing and screening

Use forest, Intel Xeon E5-2697 v2, Linux 6.8.0-155-generic, rustc and
Cargo 1.92.0, Python 3.12.3 and perf 6.8.12. Use the S5 measurement,
scoring and sampling scripts unchanged. Each measured pair has a
fresh staging directory, one worker and CPU 6. Exclude warm-ups and
all profiling from scores. Runtime savings against S5 use the two
historical Rust medians. Only the within-round native ratios decide
the budgets. Margin in seconds uses eight times median native wall
time for planning.

Native Forest is `b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill`.
[Raw measurements](raw.csv) include native and clean SHA-256. The
probe and S4 diagnostic SHA-256 values were
`58d0a74033b9be4c59ed1adc3ab1474b60a4a2797f0cdf11c52033adce178136`
and `d3e49d43049364514621df083b0bc851c5fda2e4daa2c3b208c8ff0bff15236e`.
Build paths affect hashes.

For the [exploratory runs](screen.csv), separately build each variant
in a fresh directory. The compact variant is labeled pilot in the file.
These are one-off screens with an exact S5 product check, excluded from
the final score.

```bash
for v in zero block compact; do
    "$p" -B "$s/station.py" "$w/$v" "$v" clean
    taskset -c 6 "$p" -B "$s/screen.py" "$w/$v"
done
```
