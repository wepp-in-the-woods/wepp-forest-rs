# Restoring standard Rust on Blackwood

The standard solver in `535a3bf2` completes all 601 hillslopes with the original inputs. The fix is in [the Wave-1 handoff](../../../../src/continuous/erosion.rs). It preserves the WEPP sediment relationships, the zero-flow export check and the distributed solver's full-length treatment. Released 1.3.3 stays unchanged.

## First stop and cause

On H474, 1980 day 184, hour 9, OFE 6 received 0.000137421251435621 m²/s of runon and 0.14903659558914126 kg/m of sediment. The hour ended with zero toe water. The [parent](../standard-pilot.csv) reported 5.636004197283787 × 10⁻⁷ kg/m of export and stopped.

Forest `dac3c950`, `src/xinflo.for` lines 150–153, places the end of flow at `−qostar = efflen / slplen` for zero outflow. The standard hourly water calculation selected the whole 59.65 m receiver. Its f32 effective length was 59.650001525878906 m. The f64 denominator retained the input length. That put the stopping point beyond the last sediment station. This is the same precision issue seen in the [early distributed adapter](../../20261222_s1_wave1/methods.md), now demonstrated on the standard path.

When a dry receiver with runon uses its full length at hydraulic precision, pass the original reach length for both operands. This makes the ratio exactly one. Preserve shorter wetted lengths, positive toe flow and the original precision for computing water discharge. Do not clip export or assign the missing mass after the solve.

The [scratch trace](trace.patch) replays each parent's first failure with the same continuity operands, changing only effective length. On H474 the corrected solve deposits 17.094497514074504 kg across 114.7 m with zero detachment and zero export. All [11 stopped hours](dry.csv) have the same rounding direction and now export exactly zero. Incoming mass plus local detachment agrees with deposition to within 2.85 × 10⁻¹⁴ kg. H75 and H202 have no incoming sediment and deposit locally detached material. The [native driver](length.for) calls unmodified XINFLO with the 11 lengths and inflows at zero outflow. All give qostar = −1. This checks the normalization rule. Native daily results alone cannot resolve an hourly stop.

The corrected hourly trace on H474 shows why the day must remain active. Hour 1 of OFE 6 exported 0.008551462508167972 kg/m with 0.0000037927939790065313 m²/s of water. In hour 9, OFE 4 detached 16.608047297393423 kg and OFE 5 added 0.4864502166810775 kg. The five class masses entering OFE 6 sum to 17.094497514074504 kg. All of it deposits in that hour. The prior wet export survives. The full-day OFE 6 runoff was 0.038150486 mm versus 0.04446315 mm in the captured native WAT file. The two histories differ in soil water and lateral flow as well.

## Previously successful hills

The [pass digests](standard-passes.csv) cover every regenerated standard hill. The pilot S7 standard executable at `260dc20c` matches the released 1.3.3 hill executable at `65990305` byte for byte on all 590 successful histories. On the corrected build 577 still match byte for byte. A [payload comparison](audit.py) of the other 13 found [16 hill-days](changed.csv) where the gross exchange fields changed. Every other byte of the decompressed daily payloads matched, including class masses, water and the within-day time series.

The first change is H526 on July 2, 1980. Gross detachment moved from 4.079391438 to 4.079391447 kg. H524 on May 17, 2020 has the largest change, 281.996591054 to 281.996593716 kg for both gross fields. Across 46 years the stored differences sum to +11.487 mg detached and +11.485 mg deposited. The two fields round independently to 10⁻⁹ kg. There is no change in the actual sediment passed downstream on these 590 hills. The 11 previously stopped hills have no completed 1.3.3 histories for comparison.

## Focused verification

`cargo test --locked --lib blackwood_474` reproduces the false positive with mixed operands, checks deposition against incoming mass at and just below full reach, and exercises the wet length handoff. `cargo test --workspace --locked` passed with 667 tests and five ignored. The full replays remain manual. The corrected release executable used for both routes has SHA-256 `b829f2221e803ca203d15c5216b7b013d508775150746df594df36e77470ccd0`. The regression was added after this build and only affects test compilation.

To reproduce the trace after the [manual replay](README.md#reproduction), use the same variables from the repository root. The failed parent processes are expected to return a nonzero exit code.

```bash
"$w/full/model" run "$w/full/standard/runs/p474.run.toml" --trace 1 184 > "$w/474.csv" 2>"$w/474.txt"
mkdir "$w/trace" "$w/native"
git archive e9afe2c6 | tar -C "$w/trace" -x
patch -d "$w/trace" -p1 < "$sp/trace.patch"
(cd "$w/trace" && cargo build --release --locked)
for i in 75 160 202 274 382 424 448 474 522 542 589; do
    "$w/trace/target/release/wepp-forest-rs" write-pass \
        "$w/full/standard/runs/p$i.run.toml" >/dev/null 2>"$w/trace$i.log" || true
done
git -C /workdir/wepp-forest archive dac3c950 src/xinflo.for 'src/*.inc' | tar -x -C "$w/native"
cp "$sp/length.for" "$w/native/src"
(cd "$w/native/src" && grep '^      include' xinflo.for >includes.inc && \
    gfortran -std=legacy -o length length.for xinflo.for)
"$p" -B "$sp/trace.py" "$w" "$w/results/dry.csv"
```
