# Reproduce the 2 m performance baseline

Use Linux x86-64 with Cargo, the [project Python](../../python.md), GNU
objdump, perf with DWARF unwinding, the archived [eight inputs](../20261221_hydrology_architecture/cases.csv)
and the [corrected controls](../20261222_controls/package.md#reproduce-manually).
Production sources match Rust `674b0e54b7708434e53f53895a8143543916c332`.
The checkout at measurement was `bb00a38d`. Use a fresh scratch directory.
The sample commands require permission to record user-space CPU cycles.

```sh
set -euo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_profile
a=docs/work-packages/20261221_hydrology_architecture
ref=/home/workdir/controls-0lrvhKVr/clean
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --offline --locked
cp target/release/wepp-forest-rs "$w/model"
git -C ../wepp-forest show b96bfced25b7388e930100693f5549df93375a99:release/wepp_261207_hill > "$w/native"
echo "3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7  $w/native" | sha256sum -c -
chmod +x "$w/native"
taskset -c 6 "$p" -B "$s/timing.py" "$w"
"$p" -B "$s/scores.py" "$w"
taskset -c 8 bash "$s/sample.sh" "$w" "$ref" sample
taskset -c 12 bash "$s/sample.sh" "$w" "$ref" stacks
"$p" -B "$s/cycles.py" "$w"
```

## Timing

The [frozen protocol](../20261221_hydrology_architecture/protocol.md)
defines groups and scoring. [Timing](timing.py) stages one fresh directory
per execution. All three modes include startup, full history and normal
output. Staging, hashing, conversion, compilation and checking are outside
the clock. Native reads the archived stdin and writes the requested text
reports with HBP or a text pass. Rust uses one worker, hourly balance,
H1 identity, Parquet and HBP. Both Rust modes include P11 chemistry and
the ledger in the full series. Common work omits those consumers on
1617 and 1660. Native has no matching chemistry output. The two Rust modes
differ only in the distributed option. These are operational costs across
different reporting systems.

The host was an Intel Xeon E5-2697 v2 on Linux 6.8.0-155-generic, rustc
1.92.0 and perf 6.8.12. One timing job ran at a time on CPU 6. OpenMP,
Rayon and OpenBLAS thread limits were one. Separate diagnostics overlapped
on other physical cores, so host frequency and shared resources can vary.
[Raw measurements](raw.csv) give monotonic seconds, wait4 user plus system
seconds and maximum RSS in KiB including the launcher, CPU, binary hashes,
execution order, exit and completion. Input hashes are in the linked manifest.
Native must print successful completion and produce the requested pass.

[Scoring](scores.py) excludes round zero and alternates order across the
three scored rounds. Use the median of paired ratios per deck. Median
times are separate, so their quotient can differ. Report nearest-rank
p95 of deck ratios, the worst pair and summed wall times divided by the
summed native times. Challenges have one execution per mode, no warm-up
and no aggregate score. Stage 1 speedups use the frozen trial by round
from [base](../20261221_hydrology_architecture/base.csv) and
[common](../20261221_hydrology_architecture/common.csv). For challenges
only, the manifest's Stage 1 reference came from concurrent work.
These historical ratios give context and do not qualify a speedup.

## Cycle attribution

[Sampling](sample.sh) runs each full distributed history twice more
without changing the executable. The first pass records exclusive symbols
at 997 Hz. The second collects call stacks with 8 KiB of stack per sample.
The initial stack run lost records on both long histories. Repeat with
an 8 MiB perf ring buffer and use the complete recordings. The retained
profiles are in `/home/workdir/profile-HVKslBmR/recheck`. Its parent
holds the timings.

[Reduction](cycles.py) keeps the 15 leading exclusive symbols per profile.
It assigns each stack's cycle period to one group, including any math
library work called from that group. For strip shear, match the
`Physics::cell` and `erosion_shears` frames and distinguish the two
call sites in `erosion_rill_hydraulics`. The build's two calls are at
0x4d5272 and 0x4d52b2 in execution order. perf reports the address just
before the return address. Compare its page offset against disassembly
to allow for relocation. Recheck this mapping after a compiler or build
change. The remainder follows the priority listed in the script. Inlining
and truncated stacks limit attribution, particularly on short P11 runs.
Do not sum the flat and stack percentages.
