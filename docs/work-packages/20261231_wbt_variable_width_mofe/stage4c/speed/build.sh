set -eu
cd "$F"
for arm in "$@"; do
  scratch="$Z/src-$arm"
  mkdir "$scratch"
  git archive 393823976 Cargo.toml Cargo.lock src third_party examples | tar xf - -C "$scratch"
  "$PY" "$V/candidate.py" "$scratch" "$arm"
  (cd "$scratch"; cargo build --release --offline -j 10 --locked --target-dir "${BUILD_TARGET:-$Z/probe/target}") > "$Z/$arm-build.log" 2>&1
  cp "${BUILD_TARGET:-$Z/probe/target}/release/wepp-forest-rs" "$Z/$arm"
  "$PY" "$V/short.py" "$arm" > "$Z/$arm.log" &
done
wait
