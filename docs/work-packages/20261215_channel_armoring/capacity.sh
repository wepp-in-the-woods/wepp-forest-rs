#!/usr/bin/env bash
# Run after run.sh. Use its completed scratch location as the only argument.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
study=$(realpath -e "$1")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir "$study/capacity"
cd "$study/capacity"
ln -s "$study/black" black
cp -r "$study/build" build
for var in "${!WEPP_@}"; do unset "$var"; done
unset STRESS
file=build/src/channel_capacity.rs
test "$(grep -c '= WS18_YALCON ' "$file")" -eq 1
sed -i 's/= WS18_YALCON / = *SCALE.get_or_init(|| std::env::var("SCALE").unwrap().parse().unwrap()) * WS18_YALCON /' "$file"
echo 'static SCALE: std::sync::OnceLock<f64> = std::sync::OnceLock::new();' >> "$file"
CARGO_TARGET_DIR="$PWD/target" cargo build --release --locked --manifest-path build/Cargo.toml
for x in 1 0.1 0.5 2 10; do
    ARMOR=0 SCALE="$x" AUDIT="$PWD/black_y$x.bin" target/release/wepp-forest-rs \
        watershed "$PWD/black/runs/pw0.run" "$PWD/black_y$x" --threads 3 >"y$x.log" 2>&1 &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
for x in 1 0.1 0.5 2 10; do
    for f in chan.out chanwb.out; do cmp "black/routed/$f" "black_y$x/$f"; done
done
cmp black/routed/water_events.csv black_y1/water_events.csv
"$py" -B "$pkg/capacity.py" "$study"
diff -u "$pkg/capacity.csv" capacity.csv
