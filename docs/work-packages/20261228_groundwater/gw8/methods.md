# Replaying the GW8 comparison

[Results](README.md) · [Input contract](../../../run-files/recharge.md) · [Return to package](../package.md)

Run manually from a complete Forest-RS checkout. Use the [project Python](../../../python.md). The archived sources are read-only. The paths below identify the original workspaces. A new root must have room for the complete hill tables and every timed output. Do not select this workload in routine tests.

## Prerequisites

- [GW0 controls](../gw01/controls.md) and [GW1 local runs](../gw01/methods.md) provide the frozen binary and observation series. Use the original D7a and D7b inputs, including the width correction for Blackwood. Rule uses the direct mapped restriction with a 0.10 mm/h fallback.
- [GW6](../gw6/README.md) supplies regenerated D2 controls and passes. The fork and spill queue use the [GW7a](../gw7a/README.md) reference. The [outlet generation](../../20261228_sediment/outlet/README.md) supplies 13 years of actual recharge for the [fit reference](../../20261228_sediment/fit/README.md). Neither a groundwater estimate nor a remapped old pass can replace recharge.
- Use WEPPpy `cb121cf63` and the isolated [GW7 environment](../gw7/replay.sh). Its interpreter has the project Python packages plus the native wepppyo3 `190f86a` interchange reader. Use the interpreter path without resolving its symlink. Never copy candidate files into the public installation.

```sh
set -euo pipefail
p=docs/work-packages/20261228_groundwater/gw8
a=/workdir/scratch/forest-d7a.ice44
b=/workdir/scratch/forest-d7b-83519a07
before=/workdir/scratch/forest-gw01.cguKnTJ9
gw6=/workdir/scratch/forest-gw6.j4083HpG
gw7a=/workdir/scratch/forest-gw7a.o4mpt5ef
fit=/workdir/scratch/blackwood-gw7a-fit.YNPAhY7O
passes=/workdir/scratch/blackwood-outlet.0LSraUCd/output
wepppy=/workdir/wepppy-gw7a-default
native=/workdir/scratch/forest-gw7.NlLtB1IY/env/bin/python
x=$(mktemp -d /workdir/scratch/gw8-replay.XXXXXXXX)
export TMPDIR="$x"
py=$PWD/.venv/bin/python
exe=$PWD/target/release/wepp-forest-rs
sha256sum -c "$p/../gw01/observations.sha256"
cargo fmt --all --check
cargo test --workspace --locked
cargo test --locked --bin wepp-forest-rs gw3_consumers -- --ignored
cargo build --locked --release
WEPP_FOREST_TEST_BIN="$exe" "$py" -B -m unittest discover -s tools
PYTHONPATH="$wepppy" "$native" -B "$p/fixtures.py" "$wepppy/wepp_runner/bin/wepp_forest_rs_261222"
mkdir "$x/final" "$x/full" "$x/d2" "$x/results"
bash "$p/pair.sh" "$x/final" "$wepppy" "$native" "$gw6" "$gw7a"
mkdir -p "$x/code/target/release"
cp "$exe" "$x/code/target/release/"
"$py" -B "$p/../gw7a/controls.py" "$gw6" "$x"
"$exe" pass-boundary "$x/checks/runs/fork.v3.toml" > "$x/fork.csv"
```

## Generate and verify the complete hill histories

```sh
"$py" -B "$p/histories.py" "$a" "$b" "$x/full" "$exe" Rule D10 D25 Map
"$native" -B "$p/check_passes.py" "$a" "$b" "$x/full" Rule D10 D25 Map
"$py" -B "$p/inputs.py" "$x/full" "$x/results/inputs.csv"
```

## Reconstruct the spill diagnostic

The paired runs start on 1 January 1980. Copy the fitted reference control and replace the explicit channel table with its two-line header. Keep all hydraulics, dated 3.0 passes, channel soil and R3 inputs fixed. The scratch writer records hourly restrictive-layer debits from every OFE. Each day's sum must recover the pass debit. Aggregate the 601 hourly histories to 315 reaches using the original structure. The clock file is reach-major, then Gregorian day, then hour, in little-endian binary64 m³.

For capacity C, opening storage S and scheduled withdrawal W, the largest space available that day is C − (S − W). The cumulative hill supply above this amount must spill even if the channel returns no water. Move only newly guaranteed excess into six equal intervals in the next hour. Keep the last hour, release driven by channel recycling and the remainder of spill in the standard queue. Deduct every advanced volume from closing pending storage. This isolates an earlier spill schedule. It does not implement a fully hourly shallow reservoir or change the production time step.

```sh
mkdir -p "$x/short/d100" "$x/timing"
ln -s "$passes" "$x/short/output"
cp -r "$fit/D100T30/runs" "$x/short/d100/"
head -2 "$fit/D100T30/runs/gw.channel.toml" > "$x/short/d100/runs/gw.channel.toml"
deck=$x/short/d100/runs/width.toml
"$exe" watershed "$deck" "$x/short/d100/out" --threads 10 --pass-memory-mib 4096
git archive 831319f3 Cargo.toml Cargo.lock examples third_party src | tar -x -C "$x/timing"
for name in docs tests README.md diagnostics tools; do ln -s "$PWD/$name" "$x/timing/$name"; done
(cd "$x/timing" && git apply - && cargo build --locked --release) < "$p/clock.patch"
cp "$x/timing/target/release/wepp-forest-rs" "$x/clock-writer"
"$py" -B "$p/earlier.py" "$x/timing"
(cd "$x/timing" && cargo build --locked --release)
# Use the staged Rule inputs from histories.py above.
"$py" -B "$p/clock.py" "$x/full/Rule/runs" "$passes" "$x/clock-writer" "$x/spill2"
(cd "$x/spill2" && "$x/timing/target/release/wepp-forest-rs" watershed "$deck" out --threads 10 --pass-memory-mib 4096)
"$py" -B "$p/evaluate.py" pilot "$x" "$fit" "$x/results"
"$py" -B "$p/prefix.py" "$x" "$before" "$x/prefix"
```

## Full histories and speed

The generating binary was built from `babcf255`. The router and the paired installation used `831319f3`, which adds the diagnostic CSV and sidecar check. Both revisions have the same hillslope writer. A rebuild changes the executable and receipt hashes. Compare scientific content across builds and check all receipt identities against the actual files in each generation.

```sh
"$py" -B "$p/science.py" "$a" "$b" "$x/full" "$before/baseline" "$exe" Rule D10 D25 Map
"$py" -B "$p/evaluate.py" full "$x" "$before" "$x/science" Rule D10 D25 Map
# Reserve the host before starting the timed section.
"$py" -B "$p/wet.py" "$b/blackwood" "$x/full/Rule" "$before/baseline" "$exe" "$x/wet"
bash "$p/d2.sh" "$x/d2" "$before" "$gw6"
"$py" -B "$p/bench.py" "$a" "$b" "$x/full" "$before/baseline" "$exe" D10 Rule Map
"$py" -B "$p/gates.py" "$x" "$before" "$gw6" "$x/results" D10 Rule Map
```

First check all GW0 hashes. Compare full day payloads, including dry padding, both hourly arrays, all 144 class intervals and every state other than retired hill groundwater. Check the projection against the binary debit. Reuse the original GW1 local route as the historical reference. Change only the generated channel footer on HBP 2.2 in a separate sensitivity. Run 0%, 50% and 100% local return at fixed storage, turnover, hillslope generation and sediment settings. No groundwater nor sediment refit is part of this comparison.

Compute source attribution from the terminal per-class bed and suspended inventories on stderr. The initial stocks must be empty. Subtract each source's final retained mass from its cumulative fresh input and compare the sum with total export. Repeated bed pickup does not count as fresh detachment. This attribution applies to a complete history only. Every recharge route must recover the sum of the checked pass debits. All timing and annual totals include initialization. Seasonal flow means use the same reported gauge dates.

Use contiguous measured sediment days from January 1982 through 29 September 1992. Count events independently at the 90th, 95th and 99th observed daily percentiles with one, two or three clear days. The central comparison uses the 95th percentile and two clear days. Retain the original 36 windows as a second view. Discharge uses the full available record beginning in 1982, including estimated days. Compute low-week errors on the dates of the lowest observed July–September seven-day mean each year. Compute the median seven-day discharge ratio ending on stretches of seven successive observed daily decreases within summer.

Use the [runtime protocol](../../../requirements/groundwater.md#watershed-runtime-budget). The first pair warms the builds. Score the next five pairs using the median of within-pair ratios. Pinned D2 uses CPUs 16–23 and 512 MiB. The long decks use CPUs 16–25 and 4096 MiB. Compare output hashes for legacy parity and deterministic repeats. Compare a timed recharge history with its independently audited full history. Preserve failures. Rebuild the standalone page with `python3 -B docs/work-packages/20261228_groundwater/gw8/report.py` after copying the reduced result tables into the package.

### Timing environment and identities

The host had 48 logical CPUs, Intel Xeon E5-2697 v2 at 2.70 GHz, Linux 6.8.0-155-generic and rustc 1.92.0. Use locked release builds and local storage. Pin D2 to CPUs 16–23 at eight workers and 512 MiB, full watersheds to 16–25 at ten workers and 4,096 MiB, and hill 581 to CPU 16. Run the comparisons serially. For hill 581, repeat 0 warms the executables, then three pairs alternate order. For watersheds, repeat 1 warms the executables and repeats 2–6 give the five ratios. D2 archive and paired correspond to legacy and recharge.

The baseline SHA-256 is `56d7979f8546c42976868e2df1cb5c4f2998ca6e9c92421ad0595c8259837180`, the full hill generator is `b15192bc41e39b5aedcfd06ed190077672a088950f0af90c62fb845fa94ffbfd` and the final candidate is `e9b8887ee134091758bef93e820b3978f49e2913491e18277f8ecb23d016f565`. D2 and the wet hill use the final candidate. Legacy comparisons use unmodified pass bytes. The stored GW1 reference runs are the local controls previously checked against GW0. D2 uses its matched GW6 pair. The first analysis attempt overflowed a short integer when composing the year and Julian day for the three reach examples. Widen the year before multiplying by 1,000. The repeated reduction reads unchanged outputs.

For the requested-duration comparison and publication, run the following after the complete scientific checks. The network event files have a separate directory to preserve the pilot.

```sh
"$py" -B "$p/overlap.py" "$x/short/d100/out" "$x/full/Rule/f100/output" "$x/results/overlap.csv"
"$exe" write-pass "$x/spill2/runs/p16.run.toml" > "$x/short16.hbp"
cmp "$x/short16.hbp" "$passes/H16.hbp"
mkdir -p "$p/results/network"
cp "$x"/prefix/{daily,loads,discharge,events,patterns}.csv "$p/results/"
cp "$x"/science/{flow,months,budgets,closure,windows,sections,reaches}.csv "$p/results/"
cp "$x"/science/{events,patterns,annual,duration}.csv "$p/results/network/"
cp "$x"/results/{pilot,inputs,overlap,runtime}.csv "$x"/results/*-samples.csv "$x/results/D2-audit.json" "$x/wet/wet.csv" "$p/results/"
"$py" -B "$p/report.py"
```
