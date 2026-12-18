# Manual geometry replay

[Decision and results](package.md) · [Audit](audit.csv) · [Daily extremes](extremes.csv)

## Identities and scope

Remote HEAD resolved to main at bfb10f28035ff98351a7299e375f50e57d64179d after fetch, exactly the reviewed parent. Use a clean parent checkout for its release build. The revision 2 branch adds a Rust test, diagnostics and guidance. There is no executable source change outside tests. These are the Linux SHA-256 values measured here. Build locations and source line numbers can affect them.

| Build | SHA-256 |
| --- | --- |
| Preserved parent | dd3bc58df00aedd7bb57916d84f8cd54dbeb5194698cdd1271355c93ffa85710 |
| Parent with [scratch observer](observer.patch) | 5868ca4bb7b07175d7da0f5402abd4fa26b3e2dbeb312549a54eea8cd58c7e6c |
| Rebuilt with test | 7807f62acfe5c0b83664d240b9ab54778159f0e51eb7011407fd723cc9963790 |

Blackwood uses the paired archive from `r3-candidate` at 23b8192bea328e73a6efc12cf6c88dc2c0baa83d. See its 20261217_accumulation, 20261217_manual_outcrop, 20261217_substrate and 20261217_blackwood_production packages and methods. The early 0.00860684 trial changed only the sediment section. Later coupled tests changed individual grades under strong pickup without a common fall constraint. Neither supplies a parent for this comparison.

The sorted runs digest is 6157316233376f02cb191826f016b75763dcd13dbfc7637b6a7480fd2f7e14aa. The 381 and 591 management files match Armored Bare 553. Keep 624 hills at soil 9002, hill 243 and channel soil 7778, PMET, snow, groundwater and climate fixed. Use the corrected WBT widths, original profiles, Manning roughness 0.04 (bare 0.03), 19 Pa threshold, erodibility 10⁻⁶ s/m and 900 m substrate depth. No exchange overrides. Retain [default R3](../20261217_default_r3/package.md), two updates per 600 s water interval, HBP 2.2, hourly balance, [reviewed CLIGEN and timed departures](../20261218_hydrograph_routing/package.md#scientific-review), and reporting-only P6b. No [short-storm clock](../20261218_short_storm_peaks/field-and-spacing.md), peakflow suite or chemistry trial.

## Criteria set before comparison

Require unique IDs, directed connectivity, shared node heights and unchanged
total fall between fixed anchors for a connected alternative. Allow half a
last place per rounded value, plus floating-point spacing, propagated
through length times mean and addition. Keep the archived non-geometry
files byte-identical and require exact deterministic controls. Check water
and five classes by origin with operation counts and term magnitudes as
described below. Use the discharges, bed changes and yields as consequences
of each scenario. They supply no independent target for choosing a slope.

## Reproduce by hand

Run from this branch on the study host with Bash, Python 3.12, NumPy 1.26, pandas 2.3, Rasterio, DuckDB, Cargo, rustc and gfortran. Allow 25 GB for scratch. All full histories start cold. The shell variables below select paths only. [CLI settings](../20261218_production_cli/package.md) belong in the referenced decks.

```bash
set -euo pipefail
p="$PWD/docs/work-packages/20261218_channel_geometry"
pin=bfb10f28035ff98351a7299e375f50e57d64179d
r=$(realpath ../wepp-forest-rs-remobilization-r3-candidate)
f=$(realpath ../wepp-forest-rs-blackwood-120/target/blackwood/fresh)
a="$r/target/outcrop/current"
u=/wc1/runs/de/declassified-ruse
mkdir -p target
s=$(mktemp -d "$PWD/target/geometry.XXXXXXXX")
echo "9cb5aebe2517058ed55430944ea21481ec51fd033d18a8171ece2a1aad94c3d9  $a/SHA256SUMS" | sha256sum -c -
(cd "$a" && sha256sum --quiet -c SHA256SUMS)
(cd "$f" && sha256sum --quiet -c "$p/geometry.sha256")
(cd "$u" && sha256sum --quiet -c "$p/topaz.sha256")
mkdir "$s"/{base,probe}
git archive "$pin" src Cargo.lock Cargo.toml third_party examples | tar x -C "$s/probe"
(cd "$s/probe"
 cargo build --release --locked --bin wepp-forest-rs
 cp target/release/wepp-forest-rs "$s/parent")
cp -r "$a/runs" "$s/base/"
BIN="$s/parent"
(cd "$s/base"
 time "$BIN" hillslopes output runs/p[0-9]*.run.toml
 (cd output && LC_ALL=C sha256sum H*.hbp >../passes)
 time "$BIN" watershed runs/pw0.run.toml reports --threads 6
 sha256sum -c "$p/parent.sha256")
d="$s/probe/target/release/deps"
rustc --edition 2024 -O "$p/../20261218_hydrograph_routing/decode.rs" -L "$d" \
  --extern openwepp_input_contract="$(echo "$d"/libwepp_forest_input_contract-*.rlib)" -o "$s/decode"
"$s/decode" "$s"/base/output/H*.hbp | gzip -1 >"$s/base/bins.csv.gz"
tile=USGS_1M_10_x74y434_CA_SierraNevada_B22.tif
ln -s "$r/target/substrate/$tile" "$s/$tile"
python -B "$r/docs/work-packages/20261217_substrate/terrain.py" "$s" "$r/target/outcrop" "$f/geometry/dem"
cmp "$p/terrain.csv" "$s/terrain.csv"
python -B "$p/audit.py" "$f" "$s" "$u"
python -B "$p/profiles.py" "$f" "$s" "$s/$tile"
(cd "$s" && sha256sum -c "$p/cases.sha256")
```

The archived passes have the same minor version. 580 of 625 differed. The decoder checks hill identity, hourly peak, equivalent duration and event totals. The production pass store validates every date against climate, including dry days. We checked all headers and compared decoded daily masses with network arrivals. The five totals in kg were 24,167.809826, 219,681.586969, 157,135.707897, 331,948.269311 and 652,482.374855. Total direct volume was 42,778,272.545 m³. The largest daily class discrepancy was 1.75 × 10⁻¹⁰ kg with the serial DuckDB reduction. Different summation orders affect the last digits.

```bash
(cd "$s/probe"
 patch -p1 < "$p/observer.patch"
 cargo build --release --locked --bin wepp-forest-rs)
observer="$s/probe/target/release/wepp-forest-rs"
cargo build --release --locked --bin wepp-forest-rs
bin="$PWD/target/release/wepp-forest-rs"
sha256sum "$BIN" "$observer" "$bin"
for case in noop precision single joined all15 all30 held; do
    bash "$p/replay.sh" "$s" "$case" "$observer"
done
diff -qr "$s"/{base,noop}/reports
cp "$s/joined.slp" "$s/clean.slp"
bash "$p/replay.sh" "$s" clean "$bin"
diff -qr "$s"/{clean,joined}/reports
for case in noop joined; do
    (mkdir "$s/wave-$case"
     cd "$s/wave-$case"
     cp -r "../$case/runs" .
     ln -s ../base/output output
     sed -i 's/format = "text"/format = "parquet"/' runs/pw0.run.toml
     echo 'steps = "steps.csv"' >> runs/pw0.run.toml
     time "$bin" watershed runs/pw0.run.toml reports --threads 6)
done
(cd "$s/base/output" && sha256sum --quiet -c ../passes)
python -B "$p/native.py" ../wepp-forest "$s"
python -B "$p/report.py" "$s"
python -B "$p/waves.py" "$s"
bash "$p/controls.sh" "$s" "$bin" "$u"
for file in audit anchors budgets checks classes displacement extremes offpath waves; do
    cmp "$p/$file.csv" "$s/$file.csv"
done
```

The [runner](replay.sh) uses new directories and checks pass hashes and every non-slope input. The no-op parses and reprints all ordinates at source precision and matches the archived file exactly. Both four-file text comparisons passed. The two Parquet replays request steps and activate outlet time of concentration, which is absent from the text path. Both bed files matched the corresponding text runs byte for byte. Mean discharge times 600 s summed to within 0.032 m³ of the daily routed volume. [Controls](controls.sh) use the converted private Mallorca copy and the repository Grand Lake example. The former's legacy file omits a slot expected by convert_run.py. Initially the converter assigned `No` and `pw0.str` to the structure and channel, and the watershed failed to open the input. The helper corrects those two references to the archived `pw0.str` and `pw0.chn`. This separate converter issue warrants its own legacy layout fixture.

## Accounting

The observer writes binary64 rows in report order after each day. Read the first 16 fields and five groups of 17 using [report.py](report.py). It captures MC4 storage, previous duration, fluxes, peak and time, cumulative cut, maximum effective shear, zero-flow deposits and the rejected portion of both R3 substeps. The held run substitutes the parent's previous duration at each entry using the no-op trace. Every other run uses unmodified weather memory. Keep this patch in scratch.

- [Budgets](budgets.csv) use dry kg, m³, m³/s, Pa and seconds since midnight. Element 0 sums the network with outlet peak, volume and export. Inlet there subtracts all parent volumes from reported inlets, so last-place REAL differences remain. Local and loss are signed channel terms. Water, bed and suspension are closing stocks. Opening and gain refer to the loose bed. Load includes parent transfers at a reach. Settling equals deposition less dry and capacity rejection. Peak shear is the maximum on interval means, converted back with the model's 0.021 factor. The dates identify the first highest daily crest. Period volumes use promoted binary32 values. Summing the shortest round-trip text decimals directly yields 195043528.854 m³ on the parent, versus 195043529.064 m³ after restoring binary32.
- [Checks](checks.csv) give maximum absolute daily residuals unless marked sum. Reach water is inlet + local − loss − outlet − storage change. The network cancels internal transfers. The printed_balance column is the unrounded REAL balance passed to reporting. Allow at most six REAL operations per interval times 144 times epsilon times the sum of absolute fluxes, storage and change. Actual maxima were below one such scaled epsilon. The archived chanwb.out supplies reach 950 alone at 0.01 m³ resolution.
- [Classes](classes.csv) separate hillslope and channel origin. Check the bed and bed plus suspension balances for every source, day, class and reach. Include parent transfers once, stored exports once and fresh supply once. Production enforces 32 binary64 epsilons per two-update exchange with a subnormal allowance. The diagnostic screens daily maxima against the largest reported stock plus supplies times epsilon times (32 × 144 × 2 + 325), allowing both sides and network summation. The cut check compares cumulative fresh supply against substrate depletion. Report checks compare summed observer rows with element zero. No claims about individual sediment ages follow from these tags.
- [Extremes](extremes.csv) give first largest absolute daily changes relative to noop. Period columns give totals, peak maxima or closing stocks. [Displacement](displacement.csv) ranks the ten largest absolute changes in final bed. [Off-path](offpath.csv) gives first changed day, maximum previous-duration difference in seconds, paired peaks on the day of largest peak difference and period fresh erosion. [Waves](waves.csv) uses the greatest absolute difference between outlet interval means and separately between WSHTC estimates in hours. Summaries retain 12 significant digits.
