#!/usr/bin/env bash
# Run from the Rust checkout with wepp-forest alongside.
set -euo pipefail
export PATH=/usr/bin:/bin:$PATH
p=$PWD/docs/work-packages/20261212_thaw_mixing
a=docs/work-packages/20261212_grazing_cycle_area
b=docs/work-packages/20261212_first_hour_frost_ice
d=$(mktemp -d)
echo "Scratch results in $d"
git -C ../wepp-forest archive 2de9d13a68038ce3b7cdba57af5d874a1945bc09 src fpm-src "$a" "$b" | tar -x -C "$d"
mkdir "$d/rs"
git archive aaa60721b6763a833d634464b169fce4c91d9913 | tar -x -C "$d/rs"
(cd "$d" && gfortran -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
    -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I src \
    "$p/mixing.for" src/{mlttp,locate,wepp_observe}.for -o mixing)
"$d/mixing" <<< .0005850853376024353
rc=0
"$d/mixing" <<< .000537114625 || rc=$?
test "$rc" = 2
cat "$p/mixing.rs" >> "$d/rs/src/continuous/frost.rs"
(cd "$d/rs" && cargo build --release --locked)
rc=0
(cd "$d/rs" && cargo test --release --lib --locked day5_mixed_thaw_path -- --nocapture) >"$d/test.log" 2>&1 || rc=$?
test "$rc" = 101
grep 'cell 1 ice' "$d/test.log"
grep -q 'day5_mixed_thaw_path ... FAILED' "$d/test.log"
for f in "$a" "$b"; do patch -d "$d" -p1 --fuzz=0 <"$d/$f/trace.diff"; done
sed -i "/^      mlteng = qhtout$/r $p/trace.inc" "$d/src/mlttp.for"
make -C "$d/src" clean
make -C "$d/src" -j8 wepp_hill >"$d/build.log" 2>&1
python3 "$d/$b/replay.py" "$d/src/wepp_hill" "$d/decks" --rust "$d/rs/target/release/wepp-forest-rs"
python3 "$p/check.py" "$d/decks/five-year/native.log"
