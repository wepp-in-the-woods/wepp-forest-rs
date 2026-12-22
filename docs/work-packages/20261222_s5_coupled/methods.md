# Reproduce S5

[Results](package.md) · [Pinned histories](../20261221_hydrology_architecture/cases.csv) · [S4 methods](../20261222_s4_transfers/methods.md)

## Scope

[The scratch build](couple.py) archives Rust
`19fd5030709fb06106fd37afb2d47973f6e34d5c` and applies S4's
source ledger, positive-load blend and clock. Remove the transient
sediment advance, competing clocks, shifted controls and duplicate
length trials. Keep the hydraulic replay, inlet acceptance, hourly
width update and 2 m water solver. Only the verification binary emits
the extra traces. The projection leaves unused routines and compiler
warnings. It covers these rainfed hillslopes without furrows. There
is no production switch for it.

Pass accepted, deposited, exported and pending source loads to the
existing chemistry exchange. [Report assembly](publish.rs) keeps
positive and negative station changes separate. Only the interrill
report reads the scalar accumulated in the first interrill slot.
Class and chemical transfers use the S4 ledger. Each accepted direct
packet receives its share of the interval class export by volume.
Toe return has no sediment. The ten-minute slot follows the original
packet endpoint. Incoming packets at the exact end of an interval
remain available for the next interval, including across midnight.

## Verification

[consumers.py](consumers.py) compares the instrumented replay to the
S4 verified trial, which ran the transient consumers alongside Wave-1.
Check the old products against the corrected controls. Hash the S0
daily water observations in order and compare the hydraulic digest
and all counters. Hash the S4 span mass, bin, supply, source and bed
records in order, excluding synthetic shifts. These checks tie the
candidate to the prior independent water and mineral balances.

Check dates, common columns and output hashes. Reconstruct per-OFE
and outlet kg from reported kg/m and input width on reported rows.
Check daily class mass from concentration and volume, simulation
class fractions and daily station detachment and deposition.
[pass.rs](pass.rs) uses strict HBP parsing and the downstream
HillDay decoder. Check every record, including common-year padding.
Compare class kg on each ten-minute interval and total kg each hour
against the independent sum of one- and five-minute outlet loads.
No positive hourly-bin outlet load occurs in these cases.

Parquet retains gross station totals on days with internal activity.
HBP carries a sediment payload only for stored surface events.
[Completed detachment](../../../src/continuous/erosion/timed.rs#L691)
recognizes the change in transit and equals deposition plus delivery.
Check payload concentrations on the writer's stored volume convention.
Allow half the 10⁻⁹ storage increment on rounded m³ and kg. For
regrouped nonnegative sums use the conservative history-scale relative
allowance γ(n) = nu / (1 − nu), u = 2⁻⁵³ and n equal to accepted steps
plus sediment solves. This comparison supplements the independent
[S4 conservation checks](../20261222_s4_transfers/methods.md).

[chemistry.py](chemistry.py) converts each OFE's kg/ha to kg and
checks consecutive stocks, local source and sink terms, dissolved,
attached and lateral transfers, and closing queues. Only 1617 has a
tile column. Cancel internal links at the hill boundary. Check each
species separately using the model's 10⁻¹² relative balance allowance
and the local 1 kg/ha scale floor. Daily hill reports are area means
over all OFEs. Their runoff and sediment include internal transfers.
Only the last OFE contributes those exports to the hill ledger.

[friction.py](friction.py) uses the [S0 production audit](../20261222_s0_water/methods.md#production-and-consumer-checks)
to identify the transient mineral activity on OFE 3. Recompute the
length-weighted [rill friction](../../../src/event.rs#L45) sum F from
management on OFEs 3–5 and then 4–5. The zero-shear plane contributes
no radius. The Manning term depends on √F and time on its 0.75 power.
Compare the observed ratio to (F₄₋₅ / F₃₋₅)³ᐟ⁸. Allow binary32 rounding
for both evaluations, counting eight operations per plane for drag,
length weighting and addition. No S0 mask enters either executable.

## Measurement

Measured on forest, Intel Xeon E5-2697 v2, Linux 6.8.0-155-generic,
Rust and Cargo 1.92.0, project Python 3.12.3 and perf 6.8.12.
[run.py](run.py) uses the [existing harness](../20261222_profile/timing.py)
on CPU 6 with one worker. Time wall and process CPU from launch through
exit, including parsing, simulation and output. Exclude staging, builds,
hashing, tracing and profiles. Keep hourly Forest intact. Warm up both
executables once per history. Measure three alternating pairs, native
first in rounds one and three. The separate P11 series alternates
chemistry on and off with the same binary. Report paired differences.

[score.py](score.py) takes medians within decks and nearest-rank p95
over deck scores, the maximum for either group size. For the separate
997 Hz user-cycle profile on CPU 12, attribute each sample period once
to the first matching stack category in order of WQ, EROD, remaining
station trial, remaining interval sweep and other. Percentages depend
on unwinding and inlining. Use the paired experiment for P11 cost.

## Commands

From the repository root use cached Cargo dependencies, the project
Python environment, the local archive, the Forest checkout and access
to perf. Reuse the [S4 verified replay](../20261222_s4_transfers/methods.md#reproduce)
and the S0 production audit. Replace the two prior paths if rebuilt.
The original S5 directory was `/home/workdir/s5-lK0jvLWV`.

```bash
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s5_coupled
a=docs/work-packages/20261221_hydrology_architecture
pr=docs/work-packages/20261222_profile
prior=/home/workdir/s4-bdXZ05Zu/verified
old=/home/workdir/s0-YwCmuoQO/final/probe/1143/log
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --locked --offline
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
chmod +x "$w/native"
for mode in probe clean; do
    "$p" -B "$s/couple.py" "$w" "$mode"
    "$p" -B "$s/run.py" "$w" "$mode"
done
cp "$s/pass.rs" "$w/probe/tree/examples/s5_pass.rs"
(cd "$w/probe/tree" && cargo build --release --locked --offline --example s5_pass)
"$p" -B "$s/consumers.py" "$w" "$prior"
"$p" -B "$s/chemistry.py" "$w"
"$p" -B "$s/friction.py" "$w" "$old"
for f in consumers products chemistry timing_fields friction; do
    cmp "$s/$f.csv" "$w/$f.csv"
done
taskset -c 6 "$p" -B "$s/run.py" "$w" time
taskset -c 6 "$p" -B "$s/run.py" "$w" chemistry
bash "$pr/sample.sh" "$w/clean" "$w/clean/check" stacks
"$p" -B "$s/score.py" "$w"
sha256sum "$w/native" "$w/clean/model" "$w/probe/model"
```

The harness verifies native SHA-256
`3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7`.
The measured clean binary was
`aaf9a7beb473e20064c7e2b5795a26f2d2a17dbe570c14e379fbadc52912e13d`
and the verification binary was
`07bbb23ee74a6ed5e5963b37ab52666739578b60d0febc6dba298f4ba979e16d`.
Scratch paths affect binary hashes. Regeneration matched the clean
source exactly. The probe gained one explanatory comment after build.
