# Manual replay and audit

[Decision](package.md) · [Controls](replay.py) · [Decoder](decode.rs) · [Report checks](audit.py)

## Inputs and builds

Remote HEAD resolved to main after fetch. The following Linux binaries were kept separately. The release used the verified local archive at `../wepp-forest-rs-blackwood-120/target/blackwood/v120`. Build the other three from clean worktrees with `cargo build --release --locked --bin wepp-forest-rs`. Keep their absolute paths. Hashes identify the files actually run.

| Run | Source | Executable SHA-256 |
| --- | --- | --- |
| issued | f6724597f9b819397e547bc5b5dbc696094f56ca | 3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c |
| before | 24007a720633ac1a0a9f0299dd94700dd3b013c5 | 01c9dc67d35f8f7090fbd76d7781c87390e4435f7b4b5584710de8b1f1ae3f03 |
| after | fac09dbcd3e1b8269e45f0257db61a11eec72f4d | 2e0563aaa5e64d9d1b3cc12b1c31533c6cafb2ed20b975036a794504cf574c70 |
| reviewed | b931c435cf19513c3f01e50d609abda44840d557 | 3dc056c3c8ed8ada79bdeef5fa6839e08868661df5b05a86dff753cd66458294 |

Use the unchanged parent Git trees `examples/run-files` (d2370910a1f588c1529c26051974a68fd4f366ed), `examples/delicate-game` (99093c2fb4c874617cacac1d7c10944fa7dfbf42) and `tests/fixtures/channel-runon` (e6ae2059fc0429a9de943490893cda7ede045ae5). The breakpoint header uses `tests/fixtures/climate/midnight.cli`. Python 3.12 with pandas, NumPy and PyArrow was available in `../wepppy/.venv`. From this branch with the three binary variables set, use fresh destinations.

```bash
set -euo pipefail
p=docs/work-packages/20261218_hydrograph_routing
s=$(mktemp -d "$PWD/target/replay.XXXXXXXX")
py=../wepppy/.venv/bin/python
"$py" "$p/replay.py" "$issued" "$s/issued" ordinary t0 t600 daily
"$py" "$p/replay.py" "$before" "$s/before"
"$py" "$p/replay.py" "$after" "$s/after"
d=target/release/deps
rustc --edition 2024 -O "$p/decode.rs" -L "$d" \
  --extern openwepp_input_contract="$(echo "$d"/libwepp_forest_input_contract-*.rlib)" -o "$s/decode"
for out in "$s"/*/*/examples/run-files/output; do
    case "$out" in */daily/*) continue ;; esac
    "$s/decode" "$out/H1.hbp" > "$out/bins.csv"
done
"$before" run examples/run-files/p1.run.toml --trace 1 1 >"$s/daily.csv" 2>"$s/trace"
"$py" "$p/audit.py" "$s" "$s"
```

The helper runs `hillslopes examples/run-files/output examples/run-files/p1.run.toml` then `watershed examples/run-files/pw0.run.toml examples/run-files/output`. All controls start at year 1 day 1 and finish day 365. Soil 9003, 248.9 × 372.4 m, explicit PMET, default snow, no groundwater override. Head hill 1 feeds element 2, an 894 m channel of width 0.7 m and slope 0.03. Both R3 coefficients equal one. The timed group zeros the four day-one rainfall fields for the channel and hill. The breakpoint hill uses the t600 rectangle and dry days thereafter, so compare the first storm only with t600. Daily switches balance and removes interval options. Other changes are listed in the helper in seconds and mm.

## Accounting

The reader uses HourlySurfaces and checks every HBP event including summed volume, peak and equivalent duration. It emits wet bins with right edges in seconds. Read omitted bins as zero. Group on hill, calendar year, Julian day and integer `(end_s - 1) / 3600`. Compare six columns independently. A binary64 summation bound uses the number of terms times machine epsilon times the nonnegative total. The pass validator allows 144 × 6 terms for reordering. PS02 volume rounds at 10⁻⁹ m³, with half a unit per rounded field. The writer rescales the interval water to the REAL hour on the accepted daily volume. Allow eight binary32 epsilons for depth, length, width and normalization, four for rate conversion and adding the slow component, relative to the largest bin for the latter subtraction. Check clocks and dry zeros separately.

In a disposable copy instrument the positive `direct` branch in `erosion/timed.rs` immediately before `record_departure`. Print step end, dt, direct m³ and balance.exported kg. Integrate each quantity by differencing the cumulative fraction clamp((edge − end)/dt + 1, 0, 1) at successive edges. Account for hour-close returns separately. For ordinary Grand Lake interpolate the printed REAL cumulative excess in binary64 at all 145 edges. Multiply the normalized increments by traced hourly toe depth × length × width and by each traced terminal load × width × its hourly class fractions (inspect HourlyChain slots before splitting). Read `sources.amounts` before `step_on_grid`, subtract daily slow water / 144, and compare `channel_interval::route` local arrays before summing parents. The side slots were empty. On the nine production-grid storms, maximum absolute departure differences were 2.83 × 10⁻⁵ m³ and 6.22 × 10⁻¹³ kg. Inlet differences were at most 2.36 × 10⁻⁵ m³ and zero kg. Scratch probe SHA-256 was 75d6b44b5ca29714a8415d39004341d3031e7d723b0617592bff159bab74efd1.

The audit joins the original Parquet and CSV records. Integrate mean discharge × dt, compare outlet kg against the five step masses and EBE, then check opening + supply − export − closing. For each source and class on network element 0, test change in loose bed against deposition less pickup, and change in bed plus suspension against arrivals plus fresh erosion less export. Stored outflow is already included in total outflow. The changes table uses the first date with largest absolute daily change, signed later minus earlier. Period columns sum daily amounts and stock changes, and take the maximum of peaks. Storm table times run from the first midnight. Display precision is 12 significant digits.

## Grid sensitivity in disposable copies only

Use the same sources as after. Replace 144 by 720 or 1440 in the interval arrays, counts and validator in pass_day, pass_store, channel, continuous/channel_water, continuous/erosion/timed and the vendored HBP parser types and payload_validator. Set channel DT, channel allocation and withdrawal step and record_departure STEP to 120 or 60 s. Set hourly PER_HOUR, channel water hour loops and rejection index, and validator hour chunks to 30 or 60. Keep six fields per row, 24 soil steps, all event/source clocks and two R3 updates per accepted step. Match chan.inp. Build in each copy and compile the reader against that copy. These experimental files have incompatible counts. Never distribute them. Run the nine hourly cases as above under `grid120/target/replay` and `grid60/target/replay` beneath the audit root with RAYON_NUM_THREADS=1 and RUST_MIN_STACK=16777216. Reaggregate each group to the same 600 s edges before comparing.

| Trial | SHA-256 |
| --- | --- |
| 120 s | 88b1d3b91f0257561872e7c7952c58d04877f7ad395a048a252ff1ae8dcaed66 |
| 60 s | 51ebfa223a33a2fa0594154d677d9bae80df6b41310bfb7b69b22c6f2fe0696a |
| Separate 120 s sensitivities | b5a6b3a488968c9a330a2baef735fbaf26a63a5d26fcbf9951627960d4b223d0 |

For `hold` replace each consecutive five-row block with its six column means repeated five times immediately before assigning intervals. For `wave` instead include day_index == 0 in the hourly routing gate, using the same CLIGEN shape. Keep the trials separate under grid120/target. Measure elapsed time around both CLI calls after staging, alternating binaries for five new ordinary runs. These are sensitivity tests. Only the cumulative integrations and analytical fixtures supply independent timing checks.

## Blackwood

Use the [paired input archive](../20261217_default_r3/package.md#reproduce-manually) without any edits. The verified SHA256SUMS digest was 9cb5aebe2517058ed55430944ea21481ec51fd033d18a8171ece2a1aad94c3d9. The runs-only digest was 6157316233376f02cb191826f016b75763dcd13dbfc7637b6a7480fd2f7e14aa from sorted relative paths (`find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum`). Hold corrected WBT widths, original gradients including 910, 624 soil 9002 hills, 7778 on hill 243 and the channel, PMET, groundwater, snow and Armored Bare 381 and 591 fixed. Regenerate all 625 passes per binary and run all 325 reaches, January 1980 through December 1986 from cold start.

```bash
archive=$(realpath ../wepp-forest-rs-remobilization-r3-candidate/target/outcrop/current)
(cd "$archive" && sha256sum --quiet -c SHA256SUMS)
for name in b0 b1; do
    bin=$before
    if [ "$name" = b1 ]; then bin=$after; fi
    mkdir "$s/$name"
    cp -r "$archive/runs" "$s/$name/"
    (cd "$s/$name"
     time RAYON_NUM_THREADS=16 "$bin" hillslopes output runs/p[0-9]*.run.toml
     time "$bin" watershed runs/pw0.run.toml reports --threads 6
     "$s/decode" output/H*.hbp | gzip -1 >bins.csv.gz)
done
diff -qr "$s/b0/output/interchange" "$s/b1/output/interchange"
"$py" "$p/audit.py" "$s" "$s"
```

The archived text configuration reports outlet reach 950 and network sediment. Use element 0 for network stocks and arrivals. `chanwb.out` reports the outlet reach only to 0.01 m³. Loss totals here are for that reach. Daily flow and peak in water_events.csv are round-trip REAL. Compare chan.out seconds for the solved peak. Keep these histories manual.

## Receiver diagnostic

Use the same variables as above, adding `reviewed` for the corrected binary.
The source tree for `diagnostics/hillslopes/roads/mcminnville` is
`06c06ac9c2415b997ae8c7af44eb9137a7bf2ebb`. The road run file blob is
`335792ea182139985a73f6b59e8839a77ecb0dfc`. Replay from 2000 day 1
with hourly balance, soil 9002, PMET, groundwater and the original snow
settings. [receiver.sh](receiver.sh) uses the pinned file layout to trim
only the third OFE and stage a synthetic one-channel run in scratch.

```bash
for name in after reviewed; do
    bin=${!name}
    "$bin" hillslopes "$s/$name-road" --write-pass 1 tests/fixtures/run-files/road.run.toml
    "$s/decode" "$s/$name-road/H1.hbp" >"$s/$name-road.csv"
    bash "$p/receiver.sh" "$bin" "$s/decode" "$s/$name-cut"
done
diff -qr "$s/after-road/interchange" "$s/reviewed-road/interchange"
"$after" run tests/fixtures/run-files/road.run.toml --trace 15 113 >"$s/road.csv" 2>"$s/road.trace"
PYTHONPATH="$p" "$py" -B - "$s" <<'PY'
from pathlib import Path
import sys
from audit import differences, grand
root = Path(sys.argv[1])
a, b = [grand(root / name, 600)[1] for name in ("after-cut", "reviewed-cut")]
for row in differences("receiver", a, b):
    print(*row)
PY
```

In a disposable fac09db build, log the calendar year and Julian day before
`chain.arrivals`. In `direct_delivery`, record hour, length, entering,
total, resolved, generated and the six local increments whenever entering
is positive and resolved exceeds generated times length. The 2014 day 113
trace assigns all local excess to the bin ending 11400 s. Independently
predict the decrease by taking the surplus
(0.0019587633324 − 0.00001747533679 × 4.57000017) m² times the width
43.1052284 m times 5/6. The predicted 0.067492049 m³ and decoded
0.067492055 m³ differ by less than one REAL epsilon times the old bin.
Return and surviving runon cancel in this comparison.

For Grand Lake run replay.py again under a fresh root using reviewed.
Compare each examples/run-files/output tree to after, excluding the
manually added bins.csv. For Blackwood repeat just the hillslopes command
above in a fresh copy and compare the complete output tree against b1.
