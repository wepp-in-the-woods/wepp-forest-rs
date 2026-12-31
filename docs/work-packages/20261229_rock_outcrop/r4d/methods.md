# R4d · How to repeat the Cedar benchmark

29 December 2026 · [Findings](README.md) · [Interactive report](performance.html) · [Campaign](../package.md)

## Cases and ownership

All three cases retain the [R4 Cedar Map inputs](../r4/README.md#experimental-design), including climate, management, channel geometry, groundwater, MC4 and R3. Time the entire 1980–2003 history including initialization. Each pass set covers 864 hills and 8,766 days. Each route covers 371 reaches. The contrast between cases includes physical differences. Check scientific identity **within** each case.

- A retains the historical mineral profiles.
- D0 uses spatial OFE assignments, the mineral proxy where needed and intact rock fractions under the assigned vegetation.
- D1 adds lateral resurfacing at selected contacts. It checks the reader on a third water and sediment history. One run per build cannot qualify its speed.

The frozen hill executable is Forest-RS `babcf255` with the [R2 experiment](../r2/solver.patch). Both hill arms generate the same diagnostic products as R4. The frozen watershed control is GW8 `831319f3`. The original reader here is the R4c release build of `e6593dd4` with annual reads. The experimental release build applies [this complete patch](candidate.patch) to `e6593dd4`. Keep the R4c patch out of this build. The [build manifest](results/builds.json) pins binaries, R4 pass receipts, output fingerprints and channel diagnostics. The [R4 manifest](../r4/results/router.sha256) pins the hill solver and network inputs.

## Reader and admission

The writer, HBP 3.0 layout, zlib level, validation, block checks and on-disk bytes stay fixed. The reader tests every daily concentration, hourly mass and ten-minute class mass for exact zero after validation. Positive amounts retain the dense representation. It keeps the gross ledger, daily values, hourly timing and all 144 double-precision water volumes. On a zero-export event it supplies five zero classes on demand. Every water pulse still drives channel routing. The [R4c channel check](../r4c/README.md#why-r3-still-runs) explains why a network can export sediment on a day when no hill does.

The new event structure holds timing and references without copying the three daily volumes already stored on the day. On this 64-bit build the common event state drops from 288 bytes in R4c to 272 bytes. The original took 280. Under 3.0, charge 72 bytes per calendar day plus 7,280 bytes per dense event or 1,424 per compact event. The previous dense reader charged 7,288 bytes for every event. Annual allocations exclude transient parser buffers, reserved vector capacity, compressed input and the rest of the routing process. Measure resident memory independently.

For 2.x keep the former allocation reservation even though the event is smaller. The 2.0, 2.1 and 2.2 event charges remain 280, 388 and 7,288 bytes. The focused test puts 68,000 dense 2.2 events across 864 × 365 days into 518,289,920 decoded bytes with 18,580,992 compressed bytes. The batch fits exactly at 512 MiB. One byte less available excludes the year. One byte more charged fails admission. [Connected D2](results/legacy.csv) checks an archived 2.2 route at 512 MiB against its [GW8 result](../../20261228_groundwater/gw8/results/D2-samples.csv). That run checks compatibility only.

## Measurement

The release builds used Rust 1.92.0. The local host has two Intel Xeon E5-2697 v2 sockets, 24 physical cores in total and ext4 scratch storage. Run each workload alone. Warm each combination once in block 0 and exclude it from scoring. Use fresh output directories. Publish the five measured routing pairs, the median and worst within-pair ratios. At operator request, stop after the first measured hill pair. Treat that ratio as a screen. It cannot establish run-to-run variability or qualify a five-pair budget. Apply the [campaign limits](../performance.md#r4d--decide-what-to-retain) separately to the two wall times. Only the complete watershed command has the tighter 1.02 target.

**Network.** Run [the driver](bench_network.py) at 10 threads on CPUs 16–25 with a 4,096 MiB pass budget and read-ahead off. Before each trial read every HBP file into the local page cache. Observe opens in the pass directory with Linux inotify during each command. The count measures file opens. It cannot establish physical reads, NFS traffic or cold-cache latency. Measure process launch through exit with GNU time, including validation, routing, sediment and reporting. CPU is user plus system time. Peak RSS covers the watershed process, including its threads.

Run both D1 controls first in block −1. Odd measured blocks then run D0 original, D0 compact, A frozen, A original and A compact. Reverse the full order in even blocks, including warm-up. This gives three adjacent comparisons in each block. A single run can serve in two comparisons, so those estimates are correlated. The same-reader D0 versus A contrasts in the downloads are additional within-block diagnostics with intervening runs.

**Hills.** Run [fresh hill batches](bench_hills.py) on CPUs 1–11 and 13–23 with 22 workers. Stage fractions and warm input files before timing. Order hills by decreasing length times OFE count as in R4. Warm up D0 then A. Measure A then D0 once. The original five-pair driver stopped at a deliberately reserved output directory before launching block 2. The replay script now ends after block 1. Elapsed time covers worker pool creation through the last exit. Sum GNU time user and system seconds across all hill commands. Report the highest individual process RSS in each batch. The simultaneous pool footprint is unknown. The per-hill table shows each measured command and D0 minus A CPU seconds.

## Verification

1. Check the [frozen generation](../r4a/freeze.py), soil, fraction and pass digests and [recharge receipts](../r4/results/receipts.csv) before timing. For fresh hills match each HBP, terminal and water file to its [archived hash](../r4/results/handoff.csv.gz). Compare the state and balance log after dropping the command header and external timing. Delete only the verified duplicates created by that batch. Retain the worker measurements and hashes.
2. Run the [field probe](verify_days.sh) on each original pass. Compare both conversions of the same validated records, including absent events, hourly water, peaks, timing, gross sediment exchange, source weights, lateral flow and bottom recharge. Check every ten-minute water bit pattern and every class value. Check charge against retained memory. The [two carryover days](../r4c/results/carryover.csv) must also reproduce. Test midnight, year rollover, tiny positive sediment and invalid inputs in the release binary tests.
3. Compare the first route for every combination with archived R4. The [checkpoint verifier](../../20261228_groundwater/read_ahead/verify.py) checks digests and the expected executable identity before comparing the full state without identity-dependent hashes. All ordinary file hashes and stderr must match. Later repeats require the exact same complete fingerprint for their build and case. [Balance results](results/cases.csv) carry forward the [R4 audit](../r4/results/audit.csv) of the identical outputs. They include the original numerical residuals.
4. Experimental rock passes support flux replay. Test restart separately with the supported fork and pending-spill controls. Restart each on the other read policy and worker count and require the full output fingerprint and diagnostics to match. Do not reconstruct exposure from mineral snapshots.

## Reproduction

Run from the repository root with the [project Python environment](../../../python.md). The offline checks need no model runs. The report also offers CSV downloads.

```sh
E=docs/work-packages/20261229_rock_outcrop/r4d
PY=$PWD/.venv/bin/python
(cd "$E" && sha256sum --quiet --check evidence.sha256)
"$PY" -B "$E/analyze.py"
TMP=$(mktemp -d)
"$PY" -B "$E/report.py" "$E/results" "$TMP/performance.html"
cmp "$E/performance.html" "$TMP/performance.html"
```

The manual experiment needs the [R4 archive](../r4/README.md#reproduction), [R4c original executable](../r4c/README.md), [GW8 controls](../../20261228_groundwater/read_ahead/README.md) and a private local work directory. The scratch paths identify this run. Keep other readers out of the watched pass directories. Allow several hours. The final archive command replaces the local R4d results, so use a disposable checkout for a new series.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1
X=/workdir/scratch/cedar-r4.VOLm1xJg
I=/workdir/scratch/forest-gw8.cUfVUdSA
F=/workdir/scratch/forest-gw7a.o4mpt5ef/checks
T=/workdir/scratch/cedar-r4c.DZhF2xRR
C=/wc1/runs/wa/warming-championship
L=/workdir/scratch/forest-gw01.cguKnTJ9/scale/runs/gw.toml
W=$(mktemp -d /workdir/scratch/cedar-r4d.XXXXXXXX)
mkdir "$W/code" "$W/results"
"$PY" -B "$E/../r4a/freeze.py" "$X" "$I" "$C"
git archive e6593dd4 Cargo.toml Cargo.lock src third_party examples | tar -x -C "$W/code"
for dir in tests diagnostics docs; do ln -s "$PWD/$dir" "$W/code/$dir"; done
cp "$T/base" "$W/base"
cp "$I/final/pair/wepp_forest_rs_261228" "$W/frozen"
patch -s -d "$W/code" -p1 < "$E/candidate.patch"
(cd "$W/code" && cargo build --locked --release &&
 cargo test --locked --release --bin wepp-forest-rs -- --include-ignored --nocapture)
cp "$W/code/target/release/wepp-forest-rs" "$W/compact"
"$PY" -B "$E/../r4c/routes.py" "$F" "$W" restart
bash "$E/verify_days.sh" "$X" "$W"
"$PY" -B "$E/fields.py" "$W"
"$PY" -B "$E/bench_network.py" prepare "$X" "$W"
"$PY" -B "$E/bench_network.py" run "$X" "$W"
"$PY" -B "$E/bench_hills.py" "$X" "$W"
"$PY" -B "$E/legacy.py" "$L" "$W"
"$PY" -B "$E/analyze.py" "$W"
"$PY" -B "$E/report.py" "$E/results" "$E/performance.html"
```
